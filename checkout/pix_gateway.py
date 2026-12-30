import json
from dataclasses import dataclass
from http import HTTPStatus
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener
from uuid import uuid4

from django.conf import settings


PAYMENTS_URL = 'https://www.juntosefaz.com.br/gateway/api/v1/payments'
REQUEST_TIMEOUT = 10
PAYMENT_STATUSES = ('pending', 'approved', 'declined', 'failed')


@dataclass(frozen=True)
class PixPayment:
    id: str
    status: str
    pix_code: str
    mode: str


class PixGatewayError(Exception):
    """Falha identificável com uma mensagem que pode ser exibida no checkout."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


class _NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Mantém o cabeçalho Authorization restrito ao endpoint de staging.
        return None


def create_pix_payment(*, amount_cents: int, order_reference: str) -> PixPayment:
    mode = settings.JUNTOSEFAZ_MODE
    if mode == 'mock':
        payment_id = f'mock_{uuid4().hex}'
        return PixPayment(payment_id, 'pending', f'SIMULATED_PIX_NOT_PAYABLE_{payment_id}', mode)
    if mode != 'staging':
        raise PixGatewayError('invalid_mode', 'O modo do Pix de teste está configurado incorretamente.')

    token = settings.JUNTOSEFAZ_TOKEN.strip()
    if not token:
        raise PixGatewayError('missing_token', 'A credencial do Pix de teste ainda não foi configurada.')

    request = Request(
        PAYMENTS_URL,
        data=json.dumps({
            'amount': amount_cents / 100,
            'currency': 'BRL',
            'reference': order_reference,
            'method': 'pix',
        }).encode('utf-8'),
        headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'},
        method='POST',
    )
    try:
        with build_opener(_NoRedirects()).open(request, timeout=REQUEST_TIMEOUT) as response:
            if response.status != HTTPStatus.CREATED:
                raise _unexpected_response()
            data = json.loads(response.read())
    except HTTPError as error:
        error.close()
        raise _http_error(error.code) from None
    except URLError as error:
        if isinstance(error.reason, TimeoutError):
            raise _timeout() from None
        raise _unavailable() from None
    except TimeoutError:
        raise _timeout() from None
    except (OSError, HTTPException):
        raise _unavailable() from None
    except (ValueError, RecursionError):
        raise _unexpected_response() from None

    if not isinstance(data, dict):
        raise _unexpected_response()
    payment_id = data.get('id')
    status = data.get('status')
    pix_code = data.get('pix_code')
    if (
        not isinstance(payment_id, str) or not payment_id.strip()
        or status not in PAYMENT_STATUSES
        or not isinstance(pix_code, str) or not pix_code.strip()
        or data.get('environment') != 'staging'
        or data.get('simulated') is not True
    ):
        raise _unexpected_response()
    return PixPayment(payment_id, status, pix_code, mode)


def _http_error(status: int) -> PixGatewayError:
    if status in (HTTPStatus.UNAUTHORIZED, HTTPStatus.FORBIDDEN):
        return PixGatewayError('invalid_token', 'A credencial do Pix de teste foi recusada pelo sandbox.')
    if status == HTTPStatus.TOO_MANY_REQUESTS:
        return PixGatewayError('rate_limited', 'Limite de solicitações do Pix de teste atingido. Aguarde e tente novamente.')
    if status in (HTTPStatus.REQUEST_TIMEOUT, HTTPStatus.GATEWAY_TIMEOUT):
        return _timeout()
    if 500 <= status < 600:
        return _unavailable()
    return _unexpected_response()


def _timeout() -> PixGatewayError:
    return PixGatewayError('timeout', 'O sandbox do Pix de teste demorou a responder. Tente novamente.')


def _unavailable() -> PixGatewayError:
    return PixGatewayError('unavailable', 'O sandbox do Pix de teste está indisponível. Tente novamente mais tarde.')


def _unexpected_response() -> PixGatewayError:
    return PixGatewayError('unexpected_response', 'O sandbox retornou uma resposta inesperada ao gerar o Pix de teste.')
