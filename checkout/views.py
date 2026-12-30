import json

from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from .catalog import PRODUCT
from .forms import OrderForm
from .models import Order, Payment
from .payments import start_payment
from .pix_gateway import PixGatewayError


PAYMENT_ERROR_STATUS = {
    'invalid_mode': 503,
    'missing_token': 503,
    'invalid_token': 503,
    'unavailable': 503,
    'rate_limited': 503,
    'timeout': 504,
}


@require_GET
def storefront(request):
    return render(request, 'checkout/storefront.html', product_context())


@require_GET
def checkout_page(request):
    return render(request, 'checkout/checkout.html', product_context())


def product_context():
    return {
        'product': PRODUCT,
        'price': format_price(PRODUCT['amount_cents']),
    }


def format_price(amount_cents):
    reais, centavos = divmod(amount_cents, 100)
    return f'{reais},{centavos:02d}'


@require_GET
@never_cache
def order_page(request, order_id):
    order = get_object_or_404(Order, pk=order_id)
    return render(request, 'checkout/order.html', {
        'order': order,
        'price': format_price(order.amount_cents),
        'payment': order.payments.last(),
        'payment_labels': {
            'status': {'awaiting_payment': 'Aguardando pagamento', **dict(Payment.Status.choices)},
            'mode': dict(Payment.Mode.choices),
        },
    })


@require_GET
def products(request):
    return JsonResponse({'products': [PRODUCT]})


@require_POST
def create_order(request):
    try:
        data = json.loads(request.body)
    except (UnicodeDecodeError, json.JSONDecodeError):
        return JsonResponse({'error': 'Envie um objeto JSON válido.'}, status=400)

    if not isinstance(data, dict):
        return JsonResponse({'error': 'Envie um objeto JSON válido.'}, status=400)

    form = OrderForm({key: value for key, value in data.items() if isinstance(value, str)})
    if not form.is_valid():
        return JsonResponse({'error': 'Confira os dados do pedido.', 'fields': form.errors}, status=400)

    order = Order.objects.create(
        product_id=PRODUCT['id'],
        product_name=PRODUCT['name'],
        amount_cents=PRODUCT['amount_cents'],
        buyer_name=form.cleaned_data['buyer_name'],
        buyer_email=form.cleaned_data['buyer_email'],
    )
    response = JsonResponse(order_data(order), status=201)
    response['Location'] = reverse('checkout:order-detail', args=[order.id])
    return response


@require_GET
@never_cache
def order_detail(request, order_id):
    order = Order.objects.filter(pk=order_id).first()
    if order is None:
        return JsonResponse({'error': 'Pedido não encontrado.'}, status=404)
    return JsonResponse(order_data(order, order.payments.last()))


@require_POST
@never_cache
def create_payment(request, order_id):
    order = Order.objects.filter(pk=order_id).first()
    if order is None:
        return JsonResponse({'error': 'Pedido não encontrado.'}, status=404)

    try:
        payment, created = start_payment(order)
    except PixGatewayError as error:
        return JsonResponse(
            {'error': str(error), 'code': error.code},
            status=PAYMENT_ERROR_STATUS.get(error.code, 502),
        )
    return JsonResponse(payment_data(payment), status=201 if created else 200)


def order_data(order, payment=None):
    return {
        'id': str(order.id),
        'product': {'id': order.product_id, 'name': order.product_name},
        'amount_cents': order.amount_cents,
        'currency': 'BRL',
        'status': payment.status if payment else 'awaiting_payment',
        'payment': payment_data(payment) if payment else None,
        'page_url': reverse('checkout:order-page', args=[order.id]),
    }


def payment_data(payment):
    return {
        'id': payment.id,
        'mode': payment.mode,
        'status': payment.status,
        'amount_cents': payment.amount_cents,
        'currency': 'BRL',
        'pix_code': payment.pix_code,
    }
