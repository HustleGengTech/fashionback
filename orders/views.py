from django.shortcuts import render
from rest_framework.decorators import api_view, permission_classes,authentication_classes
from rest_framework.permissions import IsAuthenticated,IsAdminUser
from rest_framework.response import Response
from rest_framework import status as drf_status
from django.utils.crypto import get_random_string
from .models import CartItem, Order, OrderItem
from .serializers import CartItemSerializer, OrderSerializer,SaleSerializer
from products.models import Product
from sales.views import create_sale
from rest_framework_simplejwt.authentication import JWTAuthentication
from django.db import transaction
from .utils import generate_unique_reference
from sales.utils import create_sale
from sales.models import Sale
from django.db.models import Sum
from datetime import timedelta
from django.utils.timezone import now
from rest_framework import status
import uuid
from datetime import datetime, time, timedelta
from django.utils.timezone import now, make_aware
from django.utils.dateparse import parse_date
from django.contrib.auth import get_user_model
from accounts.serializers import UserSerializer  # assuming you have this



User = get_user_model()


@api_view(['POST'])
@authentication_classes([JWTAuthentication]) 
@permission_classes([IsAuthenticated])
def add_to_cart(request):
    product_id = request.data.get('product_id')
    quantity = int(request.data.get('quantity', 1))

    try:
        product = Product.objects.get(id=product_id, is_published=True, is_available=True)
    except Product.DoesNotExist:
        return Response({'error': 'Product not available'}, status=404)

    # Add to cart or increment quantity if already exists
    cart_item, created = CartItem.objects.get_or_create(
        user=request.user,
        product=product,
        defaults={'quantity': quantity}
    )

    if not created:
        cart_item.quantity += quantity
        cart_item.save()

    return Response(CartItemSerializer(cart_item).data)


@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def update_cart_item(request, cart_item_id):
    try:
        cart_item = CartItem.objects.get(id=cart_item_id, user=request.user)
    except CartItem.DoesNotExist:
        return Response({'error': 'Cart item not found'}, status=404)

    quantity = int(request.data.get('quantity', cart_item.quantity))
    if quantity < 1:
        return Response({'error': 'Quantity must be at least 1'}, status=400)

    cart_item.quantity = quantity
    cart_item.save()
    return Response(CartItemSerializer(cart_item).data)


@api_view(['GET'])
@authentication_classes([JWTAuthentication]) 
@permission_classes([IsAuthenticated])
def view_cart(request):
    cart_items = CartItem.objects.filter(user=request.user)
    serializer = CartItemSerializer(
        cart_items, 
        many=True, 
        context={'request': request}  # 🔥 add this
    )
    return Response({
        "count": cart_items.count(),
        "items": serializer.data
    })




@api_view(['DELETE'])
@authentication_classes([JWTAuthentication]) 
@permission_classes([IsAuthenticated])
def remove_from_cart(request, cart_item_id):
    try:
        cart_item = CartItem.objects.get(id=cart_item_id, user=request.user)
    except CartItem.DoesNotExist:
        return Response({"error": "Item not found"}, status=404)

    cart_item.delete()
    return Response({"success": "Item removed"})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@transaction.atomic
def checkout(request):
    user = request.user
    cart_items = CartItem.objects.filter(user=user)

    if not cart_items.exists():
        return Response({"error": "Cart is empty"}, status=400)

    total_amount = sum(
        item.product.price * item.quantity for item in cart_items
    )

    invoice_number = generate_unique_reference()

    order = Order.objects.create(
        user=user,
        total_amount=total_amount,
        invoice_number=invoice_number,
        status=Order.PENDING  # ✅ FIXED
    )

    for item in cart_items:
        OrderItem.objects.create(
            order=order,
            product=item.product,
            quantity=item.quantity,
            price=item.product.price
        )

    cart_items.delete()

    return Response({
        "message": "Order placed and awaiting confirmation",
        "order": OrderSerializer(order).data
    }, status=201)



@api_view(['GET'])
@permission_classes([IsAuthenticated])
def incoming_orders(request):
    if request.user.role not in ['ADMIN', 'CASHIER']:
        return Response({'error': 'Forbidden'}, status=403)

    orders = Order.objects.filter(status='PENDING')
    serializer = OrderSerializer(orders, many=True)
    return Response(serializer.data)



@api_view(['POST'])
@permission_classes([IsAuthenticated])
@transaction.atomic
def update_order_status(request, order_id):
    if request.user.role not in ["ADMIN", "CASHIER"]:
        return Response({"error": "Permission denied"}, status=403)

    try:
        order = Order.objects.select_for_update().get(id=order_id)
    except Order.DoesNotExist:
        return Response({"error": "Order not found"}, status=404)

    if order.status != Order.PENDING:
        return Response({"error": "Order already processed"}, status=400)

    # Accept order
    order.status = Order.ACCEPTED
    order.save()

    # Create ONE sale for the whole order
    Sale.objects.create(
        user=order.user,
        product=None,                      # ✅ IMPORTANT
        sale_type=Sale.DIRECT,
        total_amount=order.total_amount,
        reference=order.invoice_number
    )

    return Response({
        "message": "Order accepted and recorded as direct sale"
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_order_history(request):
    orders = Order.objects.filter(user=request.user).order_by('-created_at')

    serializer = OrderSerializer(
        orders,
        many=True,
        context={'request': request}  # ✅ THIS IS THE FIX
    )

    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def cashier_sales_dashboard(request):
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')

    sales = (
        Sale.objects
        .select_related('order')
        .filter(
            confirmed_by=request.user,
            sale_type='DIRECT'   # 🔥 CRITICAL FIX
        )
    )

    if start_date and end_date:
        sales = sales.filter(created_at__date__range=[start_date, end_date])

    sales = sales.order_by('-created_at')

    serializer = SaleSerializer(
        sales,
        many=True,
        context={'request': request}
    )
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def cashier_sales_summary(request):
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    sale_type = request.GET.get('sale_type')  # DIRECT / INSTALLMENT / ALL

    sales = (
        Sale.objects
        .select_related('order')
        .filter(confirmed_by=request.user)
    )

    if sale_type in ['DIRECT', 'INSTALLMENT']:
        sales = sales.filter(sale_type=sale_type)

    if start_date and end_date:
        sales = sales.filter(created_at__date__range=[start_date, end_date])

    sales = sales.order_by('-created_at')

    serializer = SaleSerializer(
        sales,
        many=True,
        context={'request': request}
    )
    return Response(serializer.data)



@api_view(['GET'])
@permission_classes([IsAuthenticated])
def sales_summary(request):
    today = now().date()
    week_start = today - timedelta(days=7)
    month_start = today.replace(day=1)

    # Get optional filters
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    sale_type = request.GET.get('sale_type')  # DIRECT / INSTALLMENT / ALL

    # Base queryset
    sales = Sale.objects.filter(confirmed_by=request.user)

    # Filter by sale type if provided
    if sale_type in ['DIRECT', 'INSTALLMENT']:
        sales = sales.filter(sale_type=sale_type)

    # Filter by custom date range if provided
    if start_date and end_date:
        start_dt = make_aware(datetime.combine(
            datetime.strptime(start_date, "%Y-%m-%d"),
            time.min
        ))
        end_dt = make_aware(datetime.combine(
            datetime.strptime(end_date, "%Y-%m-%d"),
            time.max
        ))
        sales = sales.filter(created_at__range=(start_dt, end_dt))

    # Aggregate totals by type
    direct_total = sales.filter(
        sale_type='DIRECT'
    ).aggregate(total=Sum('order__total_amount'))['total'] or 0

    installment_total = sales.filter(
        sale_type='INSTALLMENT'
    ).aggregate(total=Sum('total_amount'))['total'] or 0

    filtered_total = direct_total + installment_total

    # Helper to calculate totals for a given period
    def calculate_period_total(period_qs):
        direct = period_qs.filter(sale_type='DIRECT').aggregate(
            total=Sum('order__total_amount')
        )['total'] or 0
        installment = period_qs.filter(sale_type='INSTALLMENT').aggregate(
            total=Sum('total_amount')
        )['total'] or 0
        return direct + installment

    daily_total = calculate_period_total(
        Sale.objects.filter(
            confirmed_by=request.user,
            created_at__date=today
        )
    )

    weekly_total = calculate_period_total(
        Sale.objects.filter(
            confirmed_by=request.user,
            created_at__date__gte=week_start
        )
    )

    monthly_total = calculate_period_total(
        Sale.objects.filter(
            confirmed_by=request.user,
            created_at__date__gte=month_start
        )
    )

    return Response({
        'filtered_total': filtered_total,
        'direct_total': direct_total,
        'installment_total': installment_total,
        'daily_total': daily_total,
        'weekly_total': weekly_total,
        'monthly_total': monthly_total,
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def pending_orders(request):
    orders = Order.objects.filter(status='PENDING').order_by('-created_at')
    serializer = OrderSerializer(orders, many=True, context={'request': request})
    return Response(serializer.data)



@api_view(['POST'])
@permission_classes([IsAuthenticated])
def accept_order(request, order_id):
    try:
        order = Order.objects.get(id=order_id, status='PENDING')
    except Order.DoesNotExist:
        return Response(
            {'error': 'Order not found or already accepted'},
            status=400
        )

    # mark order accepted
    order.status = 'ACCEPTED'
    order.save()

    Sale.objects.create(
    order=order,
    sale_type=Sale.DIRECT,
    confirmed_by=request.user,
    total_amount=order.total_amount,
    reference=f"SALE-{uuid.uuid4().hex[:10].upper()}"
    )

    return Response(
        {'message': 'Order accepted successfully'},
        status=status.HTTP_201_CREATED
    )




@api_view(['GET'])
@permission_classes([IsAuthenticated, IsAdminUser])
def admin_sales_summary(request):
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    sale_type = request.GET.get('sale_type')  # DIRECT / INSTALLMENT
    cashier_id = request.GET.get('cashier')   # optional

    sales = Sale.objects.select_related('order', 'confirmed_by').all()

    # Sale type filter
    if sale_type in ['DIRECT', 'INSTALLMENT']:
        sales = sales.filter(sale_type=sale_type)

    # Cashier filter
    if cashier_id == "self":
        # Admin wants to see own sales
        sales = sales.filter(confirmed_by=request.user)
    elif cashier_id:
        sales = sales.filter(confirmed_by_id=cashier_id)

    # Date range filter
    if start_date and end_date:
        sales = sales.filter(
            created_at__date__range=[start_date, end_date]
        )

    sales = sales.order_by('-created_at')
    serializer = SaleSerializer(sales, many=True, context={'request': request})
    return Response(serializer.data)




@api_view(['GET'])
@permission_classes([IsAuthenticated, IsAdminUser])
def admin_sales_totals(request):
    today = now().date()
    week_start = today - timedelta(days=7)
    month_start = today.replace(day=1)

    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    sale_type = request.GET.get('sale_type')
    cashier_id = request.GET.get('cashier')

    sales = Sale.objects.all()

    if cashier_id:
        sales = sales.filter(confirmed_by_id=cashier_id)

    if sale_type in ['DIRECT', 'INSTALLMENT']:
        sales = sales.filter(sale_type=sale_type)

    if start_date and end_date:
        start_dt = make_aware(datetime.combine(
            datetime.strptime(start_date, "%Y-%m-%d"),
            time.min
        ))
        end_dt = make_aware(datetime.combine(
            datetime.strptime(end_date, "%Y-%m-%d"),
            time.max
        ))
        sales = sales.filter(created_at__range=(start_dt, end_dt))

    direct_total = sales.filter(
        sale_type='DIRECT'
    ).aggregate(total=Sum('order__total_amount'))['total'] or 0

    installment_total = sales.filter(
        sale_type='INSTALLMENT'
    ).aggregate(total=Sum('total_amount'))['total'] or 0

    filtered_total = direct_total + installment_total

    def calculate_period_total(qs):
        direct = qs.filter(sale_type='DIRECT').aggregate(
            total=Sum('order__total_amount')
        )['total'] or 0
        installment = qs.filter(sale_type='INSTALLMENT').aggregate(
            total=Sum('total_amount')
        )['total'] or 0
        return direct + installment

    daily_total = calculate_period_total(
        Sale.objects.filter(created_at__date=today)
    )

    weekly_total = calculate_period_total(
        Sale.objects.filter(created_at__date__gte=week_start)
    )

    monthly_total = calculate_period_total(
        Sale.objects.filter(created_at__date__gte=month_start)
    )

    return Response({
        'filtered_total': filtered_total,
        'direct_total': direct_total,
        'installment_total': installment_total,
        'daily_total': daily_total,
        'weekly_total': weekly_total,
        'monthly_total': monthly_total,
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsAdminUser])
def cashier_list(request):
    cashiers = User.objects.filter(role='CASHIER')
    serializer = UserSerializer(cashiers, many=True)
    return Response(serializer.data)