from .models import Order, Payment
from .pix_gateway import (
    PAYMENT_ACTION_STATUSES,
    PixGatewayError,
    change_staging_pix_status,
    create_pix_payment,
)


class PaymentTransitionError(Exception):
    pass


def start_payment(order: Order) -> tuple[Payment, bool]:
    active_payments = order.payments.filter(status__in=(Payment.Status.PENDING, Payment.Status.APPROVED))
    payment = active_payments.first()
    if payment is not None:
        return payment, False

    result = create_pix_payment(amount_cents=order.amount_cents, order_reference=str(order.pk))
    if result.status != Payment.Status.PENDING:
        raise PixGatewayError('unexpected_response', 'A gateway não iniciou o Pix de teste no estado pendente.')

    # A restrição de unicidade resolve a corrida entre requisições simultâneas.
    return active_payments.get_or_create(defaults={
        'order': order,
        'status': Payment.Status.PENDING,
        'mode': result.mode,
        'amount_cents': order.amount_cents,
        'external_id': result.id if result.mode == Payment.Mode.STAGING else None,
        'pix_code': result.pix_code,
    })


def change_payment_status(payment: Payment, action: str) -> str:
    if payment.status != Payment.Status.PENDING:
        raise PaymentTransitionError('Apenas um Pix pendente pode mudar de estado.')

    if payment.mode == Payment.Mode.STAGING and payment.external_id:
        status = change_staging_pix_status(external_id=payment.external_id, action=action)
    elif payment.mode == Payment.Mode.MOCK:
        status = PAYMENT_ACTION_STATUSES[action]
    else:
        raise PaymentTransitionError('O Pix está sem um modo ou identificador de staging válido.')

    changed = Payment.objects.filter(pk=payment.pk, status=Payment.Status.PENDING).update(status=status)
    if not changed:
        raise PaymentTransitionError('O estado do Pix mudou durante a operação. Consulte o pedido novamente.')
    return status
