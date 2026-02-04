from django.db import models
from django.conf import settings
from products.models import Product

User = settings.AUTH_USER_MODEL


class InstallmentRequest(models.Model):
    PENDING = 'PENDING'
    ACCEPTED = 'ACCEPTED'
    DECLINED = 'DECLINED'
    COMPLETED = 'COMPLETED'

    STATUS_CHOICES = (
        (PENDING, 'Pending'),
        (ACCEPTED, 'Accepted'),
        (DECLINED, 'Declined'),
        (COMPLETED, 'Completed'),
    )

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='installments'
    )
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name='installments'
    )

    total_price = models.DecimalField(max_digits=12, decimal_places=2)
    amount_paid = models.DecimalField(
        max_digits=12, decimal_places=2, default=0
    )

    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default=PENDING
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def balance(self):
        return self.total_price - self.amount_paid

    def __str__(self):
        return f"{self.user} - {self.product} ({self.status})"


class InstallmentPayment(models.Model):
    installment = models.ForeignKey(
        InstallmentRequest,
        on_delete=models.CASCADE,
        related_name='payments'
    )

    amount = models.DecimalField(max_digits=12, decimal_places=2)
    recorded_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.amount} paid on {self.installment}"


class WishlistItem(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='wishlist')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='wishlisted_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'product')  # prevents duplicates

    def __str__(self):
        return f"{self.user} - {self.product.title}"