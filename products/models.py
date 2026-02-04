from django.db import models
from django.conf import settings

User = settings.AUTH_USER_MODEL

class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name
    
class Product(models.Model):
    title = models.CharField(max_length=255)
    description = models.TextField()
    
    price = models.DecimalField(max_digits=12, decimal_places=2)
    installment_price = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )

    is_available = models.BooleanField(default=True)
    is_published = models.BooleanField(default=False)
    show_on_status = models.BooleanField(default=False)

    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name='products'
    )
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True, blank=True, related_name='products'
    )

    is_deleted = models.BooleanField(default=False)   # soft delete
    deleted_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title


class ProductMedia(models.Model):
    IMAGE = 'IMAGE'
    VIDEO = 'VIDEO'

    MEDIA_TYPE_CHOICES = (
        (IMAGE, 'Image'),
        (VIDEO, 'Video'),
    )

    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name='media'
    )

    media_type = models.CharField(
        max_length=10, choices=MEDIA_TYPE_CHOICES
    )

    file = models.FileField(upload_to='products/')
    is_cover = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
