from django.db import models
from django.conf import settings
from orders.models import Order
import uuid
from installments.models import InstallmentRequest


User = settings.AUTH_USER_MODEL


class Sale(models.Model):
    DIRECT = 'DIRECT'
    INSTALLMENT = 'INSTALLMENT'

    SALE_TYPE_CHOICES = (
        (DIRECT, 'Direct Sale'),
        (INSTALLMENT, 'Installment Sale'),
    )

    order = models.OneToOneField(
        Order,
        on_delete=models.CASCADE,
        related_name='sale',
        null=True,
        blank=True
    )

    installment = models.OneToOneField(
        InstallmentRequest,
        on_delete=models.CASCADE,
        related_name='sale',
        null=True,
        blank=True
    )

    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='sales'
    )

    sale_type = models.CharField(
        max_length=20,
        choices=SALE_TYPE_CHOICES
    )

    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    reference = models.CharField(
            max_length=100,
            unique=True,
            editable=False
        )

    confirmed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='confirmed_sales'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.reference} - {self.sale_type}"
    
    def save(self, *args, **kwargs):
        if not self.reference:
            self.reference = f"SALE-{uuid.uuid4().hex[:10].upper()}"
        super().save(*args, **kwargs)
