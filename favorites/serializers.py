from rest_framework import serializers
from .models import Favorite
from products.serializers import PublicProductSerializer

class FavoriteSerializer(serializers.ModelSerializer):
    product_details = PublicProductSerializer(source='product', read_only=True)

    class Meta:
        model = Favorite
        fields = ['id', 'product', 'product_details', 'created_at']
