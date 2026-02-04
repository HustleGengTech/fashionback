from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework import status
from django.utils import timezone
import json
from .models import Product, ProductMedia,Category
from .serializers import (
    ProductSerializer,
    PublicProductSerializer,SingleProductSerializer,CategorySerializer
)
from .permissions import IsAdmin
from django.views.decorators.csrf import csrf_exempt
from rest_framework import status as http_status
from status.models import Status


@csrf_exempt
@api_view(['POST'])
@permission_classes([IsAuthenticated, IsAdmin])
def create_product(request):
    serializer = ProductSerializer(data=request.data)
    
    if serializer.is_valid():
        product = serializer.save()

        # ---------------- AUTOMATIC STATUS CREATION ----------------
        if product.show_on_status:
            Status.objects.create(
                product=product,
                # add any other fields required by your Status model
            )

        return Response(serializer.data, status=http_status.HTTP_201_CREATED)
    
    return Response(serializer.errors, status=http_status.HTTP_400_BAD_REQUEST)

@csrf_exempt
@api_view(['PATCH'])
@permission_classes([IsAuthenticated, IsAdmin])
def update_product(request, pk):
    try:
        product = Product.objects.get(pk=pk)
    except Product.DoesNotExist:
        return Response({"detail": "Product not found"}, status=status.HTTP_404_NOT_FOUND)

    # Basic fields
    product.title = request.data.get("title", product.title)
    product.description = request.data.get("description", product.description)
    product.price = request.data.get("price", product.price)
    product.is_available = request.data.get("is_available", product.is_available) in ["true", True]
    product.show_on_status = request.data.get("show_on_status", product.show_on_status) in ["true", True]
    product.is_published = request.data.get("is_published", product.is_published) in ["true", True]

    # Category
    category_id = request.data.get("category")
    if category_id:
        try:
            category = Category.objects.get(id=category_id)
            product.category = category
        except Category.DoesNotExist:
            return Response({"detail": "Category not found"}, status=status.HTTP_400_BAD_REQUEST)

    # Installment price
    installment_price = request.data.get("installment_price")
    if installment_price:
        product.installment_price = installment_price

    product.save()

    # ---------------- MEDIA HANDLING ----------------

    # Delete selected images
    delete_images = request.data.get("delete_images")
    if delete_images:
        try:
            ids_to_delete = json.loads(delete_images)
            ProductMedia.objects.filter(id__in=ids_to_delete, product=product).delete()
        except:
            pass

    # Delete video
    if request.data.get("delete_video") == "true":
        ProductMedia.objects.filter(product=product, media_type="VIDEO").delete()

    # Add new images
    for f in request.FILES.getlist("images"):
        ProductMedia.objects.create(product=product, media_type="IMAGE", file=f)

    # Add new video (replace existing if any)
    video_file = request.FILES.get("video")
    if video_file:
        ProductMedia.objects.filter(product=product, media_type="VIDEO").delete()
        ProductMedia.objects.create(product=product, media_type="VIDEO", file=video_file)

    serializer = ProductSerializer(product)
    return Response(serializer.data, status=status.HTTP_200_OK)

@csrf_exempt
@api_view(['DELETE'])
@permission_classes([IsAuthenticated, IsAdmin])
def delete_product(request, pk):
    try:
        product = Product.objects.get(pk=pk)
    except Product.DoesNotExist:
        return Response({"detail": "Product not found"}, status=status.HTTP_404_NOT_FOUND)

    product.delete()
    return Response({"detail": "Product deleted successfully"}, status=status.HTTP_204_NO_CONTENT)

@csrf_exempt
@api_view(['POST'])
@permission_classes([IsAuthenticated, IsAdmin])
def toggle_publish_product(request, product_id):
    try:
        product = Product.objects.get(id=product_id)
    except Product.DoesNotExist:
        return Response({'error': 'Not found'}, status=404)

    product.is_published = not product.is_published
    product.save()

    return Response({
        'is_published': product.is_published
    })


@api_view(['GET'])
@permission_classes([AllowAny])
def product_list(request):
    products = Product.objects.filter(
        is_published=True,
        is_deleted=False
    ).order_by('-created_at')

    serializer = ProductSerializer(products, many=True, context={'request': request})
    return Response(serializer.data)

@api_view(['GET'])
@permission_classes([IsAuthenticated, IsAdmin])  # only admin/authorized staff can access
def full_product_list(request):
    """
    Fetch all products, regardless of published status or deletion,
    so admin can manage them from frontend.
    """
    products = Product.objects.filter(is_deleted=False).order_by('-created_at')  # get all non-deleted products

    serializer = ProductSerializer(products, many=True, context={'request': request})
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([AllowAny])
def product_detail(request, product_id):
    try:
        product = Product.objects.get(
            id=product_id,
            is_published=True,
            is_deleted=False
        )
    except Product.DoesNotExist:
        return Response({'error': 'Not found'}, status=404)

    # ✅ Pass request context for absolute URLs in nested media serializer
    serializer = SingleProductSerializer(product, context={'request': request})
    return Response(serializer.data)



@api_view(['GET'])
@permission_classes([IsAuthenticated, IsAdmin])  # or IsAuthenticated if you prefer
def list_categories(request):
    categories = Category.objects.all().order_by('name')
    serializer = CategorySerializer(categories, many=True)
    return Response(serializer.data)