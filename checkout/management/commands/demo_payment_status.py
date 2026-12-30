from uuid import UUID

from django.core.management.base import BaseCommand, CommandError

from checkout.models import Payment
from checkout.payments import PaymentTransitionError, change_payment_status
from checkout.pix_gateway import PAYMENT_ACTION_STATUSES, PixGatewayError


class Command(BaseCommand):
    help = 'Demonstra a aprovação, a recusa ou o cancelamento do Pix de teste de um pedido.'

    def add_arguments(self, parser):
        parser.add_argument('order_id', type=UUID, help='UUID do pedido')
        parser.add_argument('action', choices=PAYMENT_ACTION_STATUSES)

    def handle(self, *args, **options):
        order_id = options['order_id']
        payment = Payment.objects.filter(order_id=order_id).last()
        if payment is None:
            raise CommandError('Não há um Pix de teste para esse pedido.')

        try:
            status = change_payment_status(payment, options['action'])
        except (PaymentTransitionError, PixGatewayError) as error:
            raise CommandError(str(error)) from None

        self.stdout.write(f'Pedido {order_id}: Pix {payment.pk} atualizado para {status} ({payment.mode}).')
