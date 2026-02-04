from rest_framework.decorators import api_view, permission_classes
from django.shortcuts import get_object_or_404
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Sum
from datetime import datetime

from .models import Sale
from .serializers import SaleSerializer
from .permissions import IsAdmin

from decimal import Decimal
from django.db.models import Sum
from django.db.models.functions import Coalesce
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAdminUser

from accounts.models import User
from .models import Sale
from installments.models import InstallmentRequest
from accounts.serializers import CustomerSerializer

def create_sale(user, product, total_amount, sale_type, reference):
    Sale.objects.create(
        user=user,
        product=product,
        total_amount=total_amount,
        sale_type=sale_type,
        reference=reference
    )


@api_view(['GET'])
@permission_classes([IsAdmin])
def sales_list(request):
    sales = Sale.objects.all()

    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    sale_type = request.GET.get('type')

    if sale_type:
        sales = sales.filter(sale_type=sale_type)

    if start_date:
        sales = sales.filter(created_at__date__gte=start_date)

    if end_date:
        sales = sales.filter(created_at__date__lte=end_date)

    serializer = SaleSerializer(sales, many=True)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAdmin])
def sales_summary(request):
    data = Sale.objects.aggregate(
        total_sales=Sum('total_amount')
    )

    return Response({
        'total_sales': data['total_sales'] or 0
    })


@api_view(["GET"])
@permission_classes([IsAdminUser])
def customer_list(request):
    search = request.query_params.get("search", "")

    customers = User.objects.filter(
        role=User.Role.CUSTOMER
    ).select_related("profile")

    if search:
        customers = customers.filter(
            username__icontains=search
        ) | customers.filter(
            email__icontains=search
        )

    serializer = CustomerSerializer(customers, many=True)
    return Response(serializer.data)


from decimal import Decimal
from django.db.models import Sum
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response

from accounts.models import User
from sales.models import Sale
from installments.models import InstallmentRequest

from accounts.serializers import CustomerSerializer
from sales.serializers import SaleSerializer


@api_view(["GET"])
@permission_classes([IsAdminUser])
def customer_detail(request, customer_id):
    customer = get_object_or_404(
        User.objects.select_related("profile"),
        id=customer_id,
        role=User.Role.CUSTOMER
    )

    # 🔹 DIRECT SALES
    direct_total = Sale.objects.filter(
        user=customer,
        sale_type=Sale.DIRECT
    ).aggregate(
        total=Coalesce(Sum("total_amount"), Decimal("0.00"))
    )["total"]

    # 🔹 COMPLETED INSTALLMENT SALES (REAL MONEY)
    installment_completed = Sale.objects.filter(
        user=customer,
        sale_type=Sale.INSTALLMENT
    ).aggregate(
        total=Coalesce(Sum("total_amount"), Decimal("0.00"))
    )["total"]

    # 🔹 ONGOING INSTALLMENTS (DISPLAY ONLY)
    ongoing_installments = InstallmentRequest.objects.filter(
        user=customer,
        status="accepted"
    )

    ongoing_total = ongoing_installments.aggregate(
        total=Coalesce(Sum("total_price"), Decimal("0.00"))
    )["total"]

    # 🔹 GRAND TOTAL = REAL MONEY ONLY
    grand_total = direct_total + installment_completed

    sales = Sale.objects.filter(user=customer).order_by("-created_at")

    return Response({
        "customer": CustomerSerializer(customer).data,
        "financials": {
            "direct_sales_total": direct_total,
            "installment_completed_total": installment_completed,
            "ongoing_installment_commitment": ongoing_total,
            "grand_total": grand_total,
        },
        "sales": SaleSerializer(sales, many=True).data,
    })
