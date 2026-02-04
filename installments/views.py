from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from sales.models import Sale


from .models import InstallmentRequest, InstallmentPayment
from .serializers import (
    InstallmentSerializer,
    InstallmentRequestCreateSerializer
)
from accounts.serializers import UserSerializer
from .permissions import IsAdminOrCashier
from sales.views import create_sale
from .models import WishlistItem,InstallmentRequest
from .serializers import WishlistItemSerializer
from products.models import Product
from django.contrib.auth import get_user_model
from decimal import Decimal


User = get_user_model()


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def request_installment(request):
    serializer = InstallmentRequestCreateSerializer(data=request.data, context={'request': request})
    if serializer.is_valid():
        installment = serializer.save()
        return Response(InstallmentSerializer(installment).data, status=201)
    return Response(serializer.errors, status=400)


@api_view(['GET'])
@permission_classes([IsAdminOrCashier])
def all_installments(request):
     # Get only pending requests
    installments = InstallmentRequest.objects.filter(status='PENDING').order_by('-created_at')
    
    # Pass context so image URLs work in frontend
    serializer = InstallmentSerializer(installments, many=True, context={'request': request})
    
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAdminOrCashier])
def update_installment_status(request, installment_id):
    try:
        installment = InstallmentRequest.objects.get(id=installment_id)
    except InstallmentRequest.DoesNotExist:
        return Response({'error': 'Not found'}, status=404)

    status_choice = request.data.get('status')

    if status_choice not in ['ACCEPTED', 'DECLINED']:
        return Response({'error': 'Invalid status'}, status=400)

    installment.status = status_choice
    installment.save()

    return Response(InstallmentSerializer(installment).data)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def my_installments(request):
    installments = InstallmentRequest.objects.filter(user=request.user).order_by('-created_at')
    serializer = InstallmentSerializer(installments, many=True, context={'request': request})  # <-- pass context here
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAdminOrCashier])
def record_installment_payment(request, installment_id):
    try:
        installment = InstallmentRequest.objects.get(
            id=installment_id,
            status='ACCEPTED'
        )
    except InstallmentRequest.DoesNotExist:
        return Response({'error': 'Installment not valid'}, status=404)

    amount = request.data.get('amount')
    if not amount:
        return Response({'error': 'Amount required'}, status=400)

    amount = Decimal(amount)

    InstallmentPayment.objects.create(
        installment=installment,
        amount=amount,
        recorded_by=request.user
    )

    installment.amount_paid += amount

    # ✅ FULLY PAID
    if installment.amount_paid >= installment.total_price:
        installment.status = 'COMPLETED'

        # ✅ CREATE SALE FROM INSTALLMENT
        Sale.objects.create(
            installment=installment,
            user=installment.user,
            sale_type=Sale.INSTALLMENT,
            total_amount=installment.total_price,
            confirmed_by=request.user
        )

    installment.save()

    serializer = InstallmentSerializer(
        installment,
        context={'request': request}
    )
    return Response(serializer.data)



@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_installment_status(request, product_id):
    """Check if the user already has an installment request for this product"""
    try:
        installment = InstallmentRequest.objects.get(user=request.user, product_id=product_id)
        return Response({
            "status": installment.status
        })
    except InstallmentRequest.DoesNotExist:
        return Response({"status": None})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def add_to_wishlist(request):
    product_id = request.data.get('product_id')
    if not product_id:
        return Response({"error": "Product ID is required"}, status=status.HTTP_400_BAD_REQUEST)

    try:
        product = Product.objects.get(id=product_id, is_available=True, is_published=True)
    except Product.DoesNotExist:
        return Response({"error": "Product not found"}, status=status.HTTP_404_NOT_FOUND)

    wishlist_item, created = WishlistItem.objects.get_or_create(user=request.user, product=product)

    if not created:
        return Response({"message": "Product already in wishlist"}, status=status.HTTP_200_OK)

    serializer = WishlistItemSerializer(wishlist_item, context={'request': request})
    return Response(serializer.data, status=status.HTTP_201_CREATED)

@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def remove_from_wishlist(request, product_id):
    try:
        wishlist_item = WishlistItem.objects.get(user=request.user, product_id=product_id)
        wishlist_item.delete()
        return Response({"message": "Removed from wishlist"}, status=status.HTTP_200_OK)
    except WishlistItem.DoesNotExist:
        return Response({"error": "Product not in wishlist"}, status=status.HTTP_404_NOT_FOUND)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def list_wishlist(request):
    wishlist = WishlistItem.objects.filter(user=request.user).order_by('-created_at')
    serializer = WishlistItemSerializer(wishlist, many=True, context={'request': request})
    return Response(serializer.data)




@api_view(['POST'])
@permission_classes([IsAdminOrCashier])
def update_installment_status(request, installment_id):
    try:
        installment = InstallmentRequest.objects.get(id=installment_id)
    except InstallmentRequest.DoesNotExist:
        return Response({'error': 'Installment not found'}, status=404)

    status_value = request.data.get('status')
    if status_value not in ['ACCEPTED', 'DECLINED']:
        return Response({'error': 'Invalid status'}, status=400)

    installment.status = status_value
    installment.save()
    return Response(InstallmentSerializer(installment).data)



@api_view(['GET'])
@permission_classes([IsAdminOrCashier])
def search_users_with_installments(request):
    q = request.GET.get('q', '').strip()

    if not q:
        return Response([])

    users = User.objects.filter(username__icontains=q)[:10]
    serializer = UserSerializer(users, many=True)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAdminOrCashier])
def user_installments(request, user_id):
    installments = InstallmentRequest.objects.filter(
        user_id=user_id,
        status='ACCEPTED'
    ).select_related('product', 'user').prefetch_related('payments')

    serializer = InstallmentSerializer(
        installments,
        many=True,
        context={'request': request}  # ✅ REQUIRED for image URLs
    )
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def accepted_installments(request):
    installments = InstallmentRequest.objects.filter(status='ACCEPTED').order_by('-id')
    
    # ✅ Pass context so DRF can build full image URLs
    serializer = InstallmentSerializer(installments, many=True, context={'request': request})
    
    return Response(serializer.data)



