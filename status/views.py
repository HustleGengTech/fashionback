from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated,AllowAny
from rest_framework.response import Response
from rest_framework import status as drf_status
from django.utils import timezone
from django.utils.timezone import now
from datetime import timedelta
from rest_framework import status as http_status
from .models import Status
from .serializers import StatusSerializer
from products.models import Product
from products.permissions import IsAdmin
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from rest_framework import status as http_status
from .models import Status, Product
from .serializers import StatusSerializer


@api_view(['POST'])
@permission_classes([IsAdmin])
def toggle_status(request, product_id):
    try:
        product = Product.objects.get(id=product_id, is_deleted=False)
    except Product.DoesNotExist:
        return Response({'error': 'Product not found'}, status=404)

    # Check if status exists
    status_obj, created = Status.objects.get_or_create(product=product)
    status_obj.show_on_status = not status_obj.show_on_status
    status_obj.save()

    return Response({
        'product': product.title,
        'show_on_status': status_obj.show_on_status
    })


@api_view(['GET'])
@permission_classes([AllowAny])
def active_status(request):
    expiry_time = now() - timedelta(hours=24)

    statuses = Status.objects.filter(
        created_at__gte=expiry_time,
        product__is_published=True,
        product__show_on_status=True,
        product__is_deleted=False,
    ).order_by('-created_at')

    serializer = StatusSerializer(
        statuses,
        many=True,
        context={'request': request}  # 🔥 VERY IMPORTANT
    )
    return Response(serializer.data, status=http_status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def view_status(request, status_id):
    user = request.user

    try:
        status_obj = Status.objects.get(id=status_id, show_on_status=True)
    except Status.DoesNotExist:
        return Response({'error': 'Status not found'}, status=404)

    # If it's view-once, move to front next time
    if user not in status_obj.view_once_users.all():
        status_obj.view_once_users.add(user)

    # Normal viewers
    status_obj.viewers.add(user)
    status_obj.save()

    return Response({'message': 'Status viewed'})





# ---------------- FETCH ALL STATUSES ----------------
@api_view(['GET'])
@permission_classes([IsAuthenticated, IsAdminUser])
def all_statuses(request):
    statuses = Status.objects.filter(
        product__is_deleted=False
    ).select_related('product').order_by('-created_at')

    serializer = StatusSerializer(
        statuses,
        many=True,
        context={'request': request}
    )
    return Response(serializer.data)

# ---------------- CREATE STATUS ----------------
@api_view(['POST'])
@permission_classes([IsAuthenticated, IsAdminUser])
def create_status(request):
    """
    Create a new status for a product.
    Example request data: { "product_id": 1 }
    """
    product_id = request.data.get("product_id")
    if not product_id:
        return Response({"detail": "product_id is required"}, status=http_status.HTTP_400_BAD_REQUEST)

    try:
        product = Product.objects.get(id=product_id, is_deleted=False)
    except Product.DoesNotExist:
        return Response({"detail": "Product not found"}, status=http_status.HTTP_404_NOT_FOUND)

    status_obj = Status.objects.create(product=product)
    serializer = StatusSerializer(status_obj, context={'request': request})
    return Response(serializer.data, status=http_status.HTTP_201_CREATED)

# ---------------- UPDATE STATUS ----------------
@api_view(['PATCH'])
@permission_classes([IsAuthenticated, IsAdminUser])
def update_status(request, pk):
    """
    Update a status. Can toggle is_active or other fields.
    Example request data: { "is_active": true }
    """
    try:
        status_obj = Status.objects.get(pk=pk)
    except Status.DoesNotExist:
        return Response({"detail": "Status not found"}, status=http_status.HTTP_404_NOT_FOUND)

    is_active = request.data.get('is_active')
    if is_active is not None:
        status_obj.is_active = is_active in ["true", True]
        status_obj.save()

    serializer = StatusSerializer(status_obj, context={'request': request})
    return Response(serializer.data, status=http_status.HTTP_200_OK)

# ---------------- DELETE STATUS ----------------
@api_view(['DELETE'])
@permission_classes([IsAuthenticated, IsAdminUser])
def delete_status(request, pk):
    """
    Delete a status without deleting the product.
    """
    try:
        status_obj = Status.objects.get(pk=pk)
    except Status.DoesNotExist:
        return Response({"detail": "Status not found"}, status=http_status.HTTP_404_NOT_FOUND)

    status_obj.delete()
    return Response({"detail": "Status deleted"}, status=http_status.HTTP_204_NO_CONTENT)
