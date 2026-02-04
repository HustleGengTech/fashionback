from django.urls import path
from .views import add_favorite, view_favorites, remove_favorite

urlpatterns = [
    path('add/', add_favorite),
    path('', view_favorites),
    path('<int:favorite_id>/remove/', remove_favorite),
]
