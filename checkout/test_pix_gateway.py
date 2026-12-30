import json
from io import BytesIO, StringIO
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from django.core.management import call_command
from django.test import SimpleTestCase, override_settings

from .pix_gateway import PixGatewayError, create_pix_payment


@override_settings(JUNTOSEFAZ_MODE='staging', JUNTOSEFAZ_TOKEN='token-ficticio')
class PixGatewayTests(SimpleTestCase):
    def setUp(self):
        patcher = patch('checkout.pix_gateway.build_opener')
        self.open = patcher.start().return_value.open
        self.addCleanup(patcher.stop)
        self.response = self.open.return_value.__enter__.return_value
        self.response.status = 201
        self.payment_data = {
            'id': 'payments_demo',
            'status': 'pending',
            'pix_code': 'SIMULATED_PIX_NOT_PAYABLE_payments_demo',
            'environment': 'staging',
            'simulated': True,
        }

    def test_creates_pix_with_brl_amount_and_order_reference(self):
        self.response.read.return_value = json.dumps(self.payment_data).encode()

        payment = create_pix_payment(amount_cents=3995, order_reference='pedido-demo')

        request = self.open.call_args.args[0]
        self.assertEqual(request.get_method(), 'POST')
        self.assertEqual(request.full_url, 'https://www.juntosefaz.com.br/gateway/api/v1/payments')
        self.assertEqual(request.get_header('Authorization'), 'Bearer token-ficticio')
        self.assertEqual(request.get_header('Content-type'), 'application/json')
        self.assertEqual(self.open.call_args.kwargs['timeout'], 10)
        self.assertEqual(json.loads(request.data), {
            'amount': 39.95, 'currency': 'BRL', 'reference': 'pedido-demo', 'method': 'pix',
        })
        self.assertEqual(payment.id, self.payment_data['id'])
        self.assertEqual(payment.status, 'pending')
        self.assertEqual(payment.pix_code, self.payment_data['pix_code'])
        self.assertEqual(payment.mode, 'staging')

    def test_maps_http_errors_without_exposing_response_body_or_retrying(self):
        for status, code in ((401, 'invalid_token'), (403, 'invalid_token'), (429, 'rate_limited'),
                             (503, 'unavailable'), (504, 'timeout'), (302, 'unexpected_response')):
            with self.subTest(status=status):
                self.open.reset_mock()
                body = BytesIO(b'resposta-interna')
                self.open.side_effect = HTTPError('', status, 'mensagem-interna', {}, body)

                with self.assertRaises(PixGatewayError) as failure:
                    create_pix_payment(amount_cents=2900, order_reference='pedido-demo')

                self.assertEqual(failure.exception.code, code)
                self.assertNotIn('interna', str(failure.exception))
                self.assertTrue(body.closed)
                self.open.assert_called_once()

    def test_distinguishes_timeouts_from_network_failures(self):
        for network_error, code in ((TimeoutError(), 'timeout'), (URLError(TimeoutError()), 'timeout'),
                                    (URLError('conexão recusada'), 'unavailable')):
            with self.subTest(network_error=network_error):
                self.open.side_effect = network_error
                with self.assertRaises(PixGatewayError) as failure:
                    create_pix_payment(amount_cents=2900, order_reference='pedido-demo')
                self.assertEqual(failure.exception.code, code)

    def test_rejects_unexpected_responses(self):
        cases = (
            (200, json.dumps(self.payment_data).encode()),
            (201, b'<html>'),
            (201, b'[]'),
            (201, json.dumps(dict(self.payment_data, id=' ')).encode()),
            (201, json.dumps(dict(self.payment_data, status='unknown')).encode()),
            (201, json.dumps(dict(self.payment_data, pix_code=None)).encode()),
            (201, json.dumps(dict(self.payment_data, environment='production')).encode()),
            (201, json.dumps(dict(self.payment_data, simulated=False)).encode()),
        )
        for status, body in cases:
            with self.subTest(status=status, body=body):
                self.response.status = status
                self.response.read.return_value = body
                with self.assertRaises(PixGatewayError) as failure:
                    create_pix_payment(amount_cents=2900, order_reference='pedido-demo')
                self.assertEqual(failure.exception.code, 'unexpected_response')

    @override_settings(JUNTOSEFAZ_TOKEN='')
    def test_missing_token_does_not_fall_back_to_mock(self):
        with self.assertRaises(PixGatewayError) as failure:
            create_pix_payment(amount_cents=2900, order_reference='pedido-demo')

        self.assertEqual(failure.exception.code, 'missing_token')
        self.open.assert_not_called()

    @override_settings(JUNTOSEFAZ_MODE='mock', JUNTOSEFAZ_TOKEN='')
    def test_demo_outputs_only_simulated_payment_fields_without_network(self):
        stdout = StringIO()
        call_command('demo_pix', stdout=stdout)

        payment = json.loads(stdout.getvalue())
        self.assertEqual(set(payment), {'id', 'status', 'pix_code', 'mode'})
        self.assertEqual(payment['mode'], 'mock')
        self.assertEqual(payment['status'], 'pending')
        self.assertTrue(payment['id'].startswith('mock_'))
        self.assertEqual(payment['pix_code'], f"SIMULATED_PIX_NOT_PAYABLE_{payment['id']}")
        self.open.assert_not_called()
