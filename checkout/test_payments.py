import json
from io import BytesIO, StringIO
from unittest.mock import patch
from urllib.error import HTTPError
from uuid import uuid4

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from .models import Order, Payment
from .pix_gateway import PixPayment


@override_settings(JUNTOSEFAZ_MODE='staging', JUNTOSEFAZ_TOKEN='token-ficticio')
class OrderPaymentTests(TestCase):
    def setUp(self):
        self.order = Order.objects.create(
            product_id='cafe-em-casa',
            product_name='Café em Casa',
            amount_cents=4735,
            buyer_name='Pessoa Teste',
            buyer_email='pessoa@example.com',
        )
        self.create_url = reverse('checkout:create-payment', args=[self.order.pk])
        self.detail_url = reverse('checkout:order-detail', args=[self.order.pk])
        patcher = patch('checkout.pix_gateway.build_opener')
        self.open = patcher.start().return_value.open
        self.addCleanup(patcher.stop)
        self.response = self.open.return_value.__enter__.return_value
        self.gateway_result(201, 'pending', pix_code='SIMULATED_PIX_NOT_PAYABLE_payments_demo')

    def gateway_result(self, http_status, status, **fields):
        self.response.status = http_status
        self.response.read.return_value = json.dumps({
            'id': 'payments_demo',
            'status': status,
            'environment': 'staging',
            'simulated': True,
            **fields,
        }).encode()

    def test_persists_staging_pix_with_order_amount_and_reuses_pending_payment(self):
        created = self.client.post(self.create_url, {'amount_cents': 1}, content_type='application/json')

        self.assertEqual(created.status_code, 201)
        request = self.open.call_args.args[0]
        self.assertEqual(json.loads(request.data), {
            'amount': 47.35, 'currency': 'BRL', 'reference': str(self.order.pk), 'method': 'pix',
        })
        payment = self.order.payments.get()
        self.assertEqual(payment.external_id, 'payments_demo')
        self.assertEqual(payment.amount_cents, 4735)
        self.assertEqual(created.json(), {
            'id': payment.pk,
            'mode': 'staging',
            'status': 'pending',
            'amount_cents': 4735,
            'currency': 'BRL',
            'pix_code': 'SIMULATED_PIX_NOT_PAYABLE_payments_demo',
        })
        repeated = self.client.post(self.create_url)
        self.assertEqual(repeated.status_code, 200)
        self.assertEqual(repeated.json(), created.json())
        order = Client().get(self.detail_url).json()
        self.assertEqual(order['status'], 'pending')
        self.assertEqual(order['payment'], created.json())
        self.open.assert_called_once()

    def test_gateway_timeout_preserves_order_until_explicit_retry(self):
        original_order = self.client.get(self.detail_url).json()
        self.open.side_effect = TimeoutError

        result = self.client.post(self.create_url)

        self.assertEqual(result.status_code, 504)
        self.assertEqual(result.json()['code'], 'timeout')
        self.assertFalse(self.order.payments.exists())
        order = Client().get(self.detail_url).json()
        self.assertEqual(order, original_order)
        self.assertEqual(order['status'], 'awaiting_payment')
        self.assertIsNone(order['payment'])
        self.open.assert_called_once()

        self.open.side_effect = None
        retry = self.client.post(self.create_url)

        self.assertEqual(retry.status_code, 201)
        self.assertEqual(retry.json()['status'], 'pending')
        self.assertEqual(self.order.payments.get().pk, retry.json()['id'])
        self.assertEqual(self.open.call_count, 2)

    def test_malformed_gateway_response_does_not_create_payment(self):
        self.response.read.return_value = b'{"id":'

        result = self.client.post(self.create_url)

        self.assertEqual(result.status_code, 502)
        self.assertEqual(result.json()['code'], 'unexpected_response')
        self.assertFalse(self.order.payments.exists())
        self.assertEqual(Client().get(self.detail_url).json()['status'], 'awaiting_payment')

    def test_unavailable_gateway_preserves_cancelled_payment_when_retrying(self):
        self.assertEqual(self.client.post(self.create_url).status_code, 201)
        self.gateway_result(200, 'cancelled')
        call_command('demo_payment_status', str(self.order.pk), 'cancel', stdout=StringIO())
        cancelled_order = self.client.get(self.detail_url).json()
        self.assertEqual(cancelled_order['status'], 'cancelled')
        self.open.reset_mock()
        self.open.side_effect = HTTPError('', 503, 'erro interno', {}, BytesIO(b'detalhe interno'))

        retry = self.client.post(self.create_url)

        self.assertEqual(retry.status_code, 503)
        self.assertEqual(retry.json()['code'], 'unavailable')
        self.assertNotContains(retry, 'detalhe interno', status_code=503)
        self.assertEqual(Client().get(self.detail_url).json(), cancelled_order)
        self.assertEqual(self.order.payments.count(), 1)
        self.open.assert_called_once()

    def test_creation_requires_pending_response_from_gateway(self):
        self.gateway_result(201, 'approved', pix_code='SIMULATED_PIX_NOT_PAYABLE_payments_demo')

        result = self.client.post(self.create_url)

        self.assertEqual(result.status_code, 502)
        self.assertEqual(result.json()['code'], 'unexpected_response')
        self.assertFalse(self.order.payments.exists())

    def test_payment_endpoint_checks_order_method_and_csrf(self):
        missing_url = reverse('checkout:create-payment', args=[uuid4()])
        self.assertEqual(self.client.post(missing_url).status_code, 404)
        self.assertEqual(self.client.get(self.create_url).status_code, 405)
        self.assertEqual(Client(enforce_csrf_checks=True).post(self.create_url).status_code, 403)
        self.open.assert_not_called()

    def test_order_link_provides_csrf_and_restores_pending_pix(self):
        order_url = reverse('checkout:order-page', args=[self.order.pk])
        client = Client(enforce_csrf_checks=True)
        self.assertContains(client.get(order_url), 'Aguardando pagamento')

        created = client.post(self.create_url, headers={'X-CSRFToken': client.cookies['csrftoken'].value})
        self.assertEqual(created.status_code, 201)

        reopened = Client().get(order_url)
        self.assertContains(reopened, 'Pix pendente')
        self.assertContains(reopened, 'Sandbox da Juntos Se Faz')
        self.assertContains(reopened, created.json()['pix_code'])
        self.assertContains(reopened, '<button type="submit" hidden>Gerar Pix de teste</button>', html=True)

    @override_settings(JUNTOSEFAZ_MODE='mock', JUNTOSEFAZ_TOKEN='')
    def test_demo_can_decline_cancel_and_approve_without_network_in_mock_mode(self):
        for action, status, label in (
            ('decline', 'declined', 'Recusado'),
            ('cancel', 'cancelled', 'Cancelado'),
            ('approve', 'approved', 'Aprovado em teste'),
        ):
            with self.subTest(action=action):
                created = self.client.post(self.create_url)
                self.assertEqual(created.status_code, 201)
                payment = self.order.payments.get(pk=created.json()['id'])
                self.assertIsNone(payment.external_id)
                self.assertEqual(payment.mode, 'mock')

                call_command('demo_payment_status', str(self.order.pk), action, stdout=StringIO())

                order = self.client.get(self.detail_url).json()
                self.assertEqual(order['status'], status)
                self.assertEqual(order['payment']['id'], payment.pk)
                self.assertContains(self.client.get(order['page_url']), label)

        repeated = self.client.post(self.create_url)
        self.assertEqual(repeated.status_code, 200)
        self.assertEqual(repeated.json()['status'], 'approved')
        self.assertEqual(self.order.payments.count(), 3)
        self.open.assert_not_called()

    def test_staging_demo_validates_id_and_status_before_saving(self):
        self.assertEqual(self.client.post(self.create_url).status_code, 201)
        for status, external_id in (('approved', 'payments_other'), ('declined', 'payments_demo')):
            with self.subTest(status=status, external_id=external_id):
                self.gateway_result(200, status, id=external_id)
                with self.assertRaises(CommandError):
                    call_command('demo_payment_status', str(self.order.pk), 'approve', stdout=StringIO())
                self.assertEqual(self.order.payments.get().status, 'pending')

        self.gateway_result(200, 'approved')
        call_command('demo_payment_status', str(self.order.pk), 'approve', stdout=StringIO())
        request = self.open.call_args.args[0]
        self.assertEqual(request.get_method(), 'POST')
        self.assertEqual(request.full_url, 'https://www.juntosefaz.com.br/gateway/api/v1/payments/payments_demo/approve')
        self.assertEqual(self.order.payments.get().status, 'approved')

        self.open.reset_mock()
        with self.assertRaisesMessage(CommandError, 'Apenas um Pix pendente pode mudar de estado.'):
            call_command('demo_payment_status', str(self.order.pk), 'cancel', stdout=StringIO())
        self.open.assert_not_called()
        self.assertEqual(self.order.payments.get().status, 'approved')

    def test_creation_returns_payment_saved_by_another_request_during_gateway_call(self):
        def finish_concurrent_request(**kwargs):
            Payment.objects.create(
                order=self.order, mode='staging', status='pending', amount_cents=4735,
                external_id='payments_first', pix_code='first-code',
            )
            return PixPayment('payments_second', 'pending', 'second-code', 'staging')

        with patch('checkout.payments.create_pix_payment', side_effect=finish_concurrent_request):
            result = self.client.post(self.create_url)

        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()['pix_code'], 'first-code')
        self.assertEqual(self.order.payments.get().external_id, 'payments_first')
