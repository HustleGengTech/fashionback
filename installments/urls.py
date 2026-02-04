from django.urls import path
from .views import (
    request_installment,
    all_installments,
    my_installments,
    update_installment_status,
    record_installment_payment,
    user_installment_status,
    add_to_wishlist, remove_from_wishlist, list_wishlist
)
from . import views

urlpatterns = [
    path('request/', request_installment),
    path('my/', my_installments),
    path('installments/all_installments/', all_installments),
    path('installments/update_installment_status/<int:installment_id>/status/', update_installment_status),
    path('installments/record_installment_payment/<int:installment_id>/', record_installment_payment),
    path('status/<int:product_id>/', user_installment_status, name='installment-status'),
    path('wishlist/add/', add_to_wishlist, name='add-to-wishlist'),
    path('wishlist/remove/<int:product_id>/', remove_from_wishlist, name='remove-from-wishlist'),
    path('wishlist/', list_wishlist, name='list-wishlist'),
    path('update_installment_status/<int:installment_id>/status/', views.update_installment_status),
    path('installments/search_users/', views.search_users_with_installments),
    path('installments/user/<int:user_id>/accepted_installments/', views.user_installments),
    path('installments/accepted_installments/', views.accepted_installments, name='accepted_installments'),


]
