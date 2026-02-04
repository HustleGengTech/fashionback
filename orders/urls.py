from django.urls import path
from .views import (
    add_to_cart,
    view_cart,
    remove_from_cart,
    checkout,
    incoming_orders,
    update_order_status,
    update_cart_item,
    user_order_history,
    cashier_sales_dashboard,
    sales_summary,
    pending_orders,
    accept_order,
    cashier_sales_summary,
    admin_sales_summary,
    admin_sales_totals,
    cashier_list,
)

urlpatterns = [
    path('cart/add/', add_to_cart),
    path('cart/', view_cart),
    path('cart/<int:cart_item_id>/remove/', remove_from_cart),
    path('cart/<int:cart_item_id>/update/', update_cart_item),
    path('checkout/', checkout),

    path('incoming/', incoming_orders),
    path('incoming/<int:order_id>/status/', update_order_status),
    path('my-orders/', user_order_history),
    path('sales/my-dashboard/', cashier_sales_dashboard),
    path('sales/my/', cashier_sales_summary),
    path('sales/summary/', sales_summary),
    path('pending/', pending_orders),
    path('accept/<int:order_id>/', accept_order),
    path('admin/sales/', admin_sales_summary),
    path('admin/sales/totals/', admin_sales_totals),
    path('cashiers/', cashier_list, name='cashier-list'),

]
