from django.urls import path
from .views import toggle_status, active_status, view_status
from . import views

urlpatterns = [
    path('admin/<int:product_id>/toggle/', toggle_status),
    path('active/', active_status),
    path('<int:status_id>/view/', view_status),
    path("statuses/", views.all_statuses, name="all-statuses"),
    path("statuses/create/", views.create_status, name="create-status"),
    path("statuses/<int:pk>/update/", views.update_status, name="update-status"),
    path("statuses/<int:pk>/delete/", views.delete_status, name="delete-status"),
]
