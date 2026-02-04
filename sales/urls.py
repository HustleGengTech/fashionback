from django.urls import path
from .views import sales_list, sales_summary,customer_list, customer_detail

urlpatterns = [
    path('', sales_list),
    path('summary/', sales_summary),
    path("customers/", customer_list, name="customer-list"),
    path("customers/<int:customer_id>/", customer_detail, name="customer-detail"),
]
