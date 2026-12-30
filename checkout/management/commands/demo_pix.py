import json
from dataclasses import asdict
from uuid import uuid4

from django.core.management.base import BaseCommand, CommandError

from checkout.catalog import PRODUCT
from checkout.pix_gateway import PixGatewayError, create_pix_payment


class Command(BaseCommand):
    help = 'Gera um Pix de teste para um pedido fictício e exibe o resultado sanitizado.'

    def handle(self, *args, **options):
        try:
            payment = create_pix_payment(
                amount_cents=PRODUCT['amount_cents'],
                order_reference=f'demo-{uuid4()}',
            )
        except PixGatewayError as error:
            raise CommandError(str(error)) from None

        self.stdout.write(json.dumps(asdict(payment)))
