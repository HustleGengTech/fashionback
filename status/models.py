from django.db import models
from django.conf import settings
from products.models import Product
from django.utils import timezone
from datetime import timedelta

User = settings.AUTH_USER_MODEL


class Status(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='statuses'
    )
    show_on_status = models.BooleanField(default=False)

    # Duration in hours
    duration_hours = models.PositiveIntegerField(default=24)

    created_at = models.DateTimeField(auto_now_add=True)

    # Track who viewed it
    viewers = models.ManyToManyField(User, blank=True, related_name='viewed_status')

    

    def is_active(self):
        return timezone.now() <= self.created_at + timedelta(hours=self.duration_hours)

    def __str__(self):
        return f"Status for {self.product.title}"
