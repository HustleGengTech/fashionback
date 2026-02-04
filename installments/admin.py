from django.contrib import admin
from .models import InstallmentPayment,InstallmentRequest,WishlistItem

# Register your models here.
admin.site.register(InstallmentPayment)
admin.site.register(InstallmentRequest)
admin.site.register(WishlistItem)