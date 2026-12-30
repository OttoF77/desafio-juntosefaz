import uuid

from django.test import Client, TestCase
from django.urls import reverse

from .catalog import PRODUCT
from .models import Order


class OrderTests(TestCase):
    def test_create_and_read_order_at_catalog_price(self):
        client = Client(enforce_csrf_checks=True)
        storefront = client.get(reverse('checkout:storefront'))
        checkout_url = reverse('checkout:checkout-page')
        self.assertContains(storefront, PRODUCT['name'])
        self.assertContains(storefront, PRODUCT['description'])
        self.assertContains(storefront, f'href="{checkout_url}"')
        self.assertContains(storefront, 'Comprar e-book')
        self.assertContains(storefront, PRODUCT['cover'])
        self.assertNotContains(storefront, 'id="order-form"')

        checkout = client.get(checkout_url)
        self.assertContains(checkout, PRODUCT['name'])
        self.assertContains(checkout, f"E-book · {PRODUCT['format']}")
        self.assertContains(checkout, 'id="order-form"')
        reais, centavos = divmod(PRODUCT['amount_cents'], 100)
        for page in (storefront, checkout):
            self.assertContains(page, f'R$ {reais},{centavos:02d}')

        response = client.post(reverse('checkout:create-order'), {
            'product_id': PRODUCT['id'],
            'buyer_name': 'Ana Teste',
            'buyer_email': 'ana@example.com',
            'amount_cents': 1,
        }, content_type='application/json', headers={
            'X-CSRFToken': client.cookies['csrftoken'].value,
        })

        self.assertEqual(response.status_code, 201)
        order = Order.objects.get(pk=response.json()['id'])
        self.assertEqual(order.amount_cents, PRODUCT['amount_cents'])
        detail = client.get(response['Location'])
        self.assertEqual(detail.json()['status'], 'awaiting_payment')
        self.assertNotIn('buyer_email', detail.json())
        self.assertContains(client.get(detail.json()['page_url']), 'Pedido criado')

    def test_invalid_checkout_creates_no_order(self):
        response = self.client.post(reverse('checkout:create-order'), {
            'product_id': PRODUCT['id'],
            'buyer_name': ' ',
            'buyer_email': 'invalid',
        }, content_type='application/json')

        self.assertEqual(response.status_code, 400)
        self.assertIn('buyer_name', response.json()['fields'])
        self.assertIn('buyer_email', response.json()['fields'])
        self.assertFalse(Order.objects.exists())

    def test_unknown_order_returns_json_not_found(self):
        response = self.client.get(reverse('checkout:order-detail', args=[uuid.uuid4()]))

        self.assertEqual(response.status_code, 404)
        self.assertIn('error', response.json())
