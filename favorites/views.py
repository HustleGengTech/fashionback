from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status as drf_status

from .models import Favorite
from .serializers import FavoriteSerializer
from products.models import Product


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def add_favorite(request):
    product_id = request.data.get('product_id')

    try:
        product = Product.objects.get(id=product_id, is_deleted=False, is_published=True)
    except Product.DoesNotExist:
        return Response({'error': 'Product not found'}, status=404)

    favorite, created = Favorite.objects.get_or_create(
        user=request.user,
        product=product
    )

    if not created:
        return Response({'message': 'Already in favorites'}, status=400)

    return Response(FavoriteSerializer(favorite).data, status=201)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def view_favorites(request):
    favorites = Favorite.objects.filter(user=request.user)
    serializer = FavoriteSerializer(favorites, many=True)
    return Response(serializer.data)


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def remove_favorite(request, favorite_id):
    try:
        favorite = Favorite.objects.get(id=favorite_id, user=request.user)
    except Favorite.DoesNotExist:
        return Response({'error': 'Favorite not found'}, status=404)

    favorite.delete()
    return Response({'message': 'Removed from favorites'})
