from django.urls import path
from .views import (
    create_product,
    update_product,
    delete_product,
    toggle_publish_product,
    product_list,
    product_detail,
    list_categories,
    full_product_list,
)

urlpatterns = [
    path('create/product/', create_product),
    path('update/product/<int:pk>/', update_product),
    path('delete/product/<int:pk>/', delete_product),
    path('admin/<int:product_id>/publish/', toggle_publish_product),

    path('products/', product_list),
    path('products/<int:product_id>/', product_detail),
    path('categories/', list_categories, name='list-categories'),
    path("products/all/", full_product_list, name="full-product-list"),
]
