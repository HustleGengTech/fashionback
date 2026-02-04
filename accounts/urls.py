from django.urls import path
from .views import (
    register_customer,
    login_user,
    refresh_token,
    create_cashier,
    user_profile,
    admin_change_password,
    list_cashiers,
    reset_cashier_password,cashier_change_password,
    customer_change_password,
    customer_forgot_password_verify_phone,
    customer_forgot_password_verify_username,
    edit_profile,
)

urlpatterns = [
    path('register/', register_customer),
    path('login/', login_user),
    path('token/refresh/', refresh_token),

    path('create-cashier/', create_cashier),
    path('profile/', user_profile),
    path("admin/change-password/", admin_change_password),
    path("cashiers/", list_cashiers),
    path("cashiers/<int:cashier_id>/reset-password/", reset_cashier_password),
    path("cashier/change-password/", cashier_change_password),
    path("customer/forgot-password/username/", customer_forgot_password_verify_username),
    path("customer/forgot-password/phone/", customer_forgot_password_verify_phone),
    path("customer/change-password/", customer_change_password),
    path("customer/profile/", edit_profile),
]
