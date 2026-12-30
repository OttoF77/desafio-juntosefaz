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
