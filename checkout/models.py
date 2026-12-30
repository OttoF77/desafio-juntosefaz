import uuid

from django.db import models


class Order(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    product_id = models.SlugField()
    product_name = models.CharField(max_length=120)
    amount_cents = models.PositiveIntegerField()
    buyer_name = models.CharField(max_length=120)
    buyer_email = models.EmailField()
    created_at = models.DateTimeField(auto_now_add=True)


class Payment(models.Model):
    class Mode(models.TextChoices):
        STAGING = 'staging', 'Sandbox da Juntos Se Faz'
        MOCK = 'mock', 'Simulação local'

    class Status(models.TextChoices):
        PENDING = 'pending', 'Pix pendente'
        APPROVED = 'approved', 'Aprovado em teste'
        DECLINED = 'declined', 'Recusado'
        CANCELLED = 'cancelled', 'Cancelado'
        FAILED = 'failed', 'Falha no pagamento'

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='payments')
    mode = models.CharField(max_length=7, choices=Mode)
    status = models.CharField(max_length=9, choices=Status)
    amount_cents = models.PositiveIntegerField()
    external_id = models.CharField(max_length=128, null=True, blank=True)
    pix_code = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=('order',),
                condition=models.Q(status__in=('pending', 'approved')),
                name='checkout_one_active_payment_per_order',
            ),
        ]
