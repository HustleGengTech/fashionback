from rest_framework import serializers
from .models import Sale


class SaleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Sale
        fields = '__all__'


class SaleSerializer(serializers.ModelSerializer):
    sale_type_display = serializers.CharField(
        source="get_sale_type_display",
        read_only=True
    )

    class Meta:
        model = Sale
        fields = (
            "id",
            "reference",
            "sale_type",
            "sale_type_display",
            "total_amount",
            "created_at",
        )


class CustomerFinancialSummarySerializer(serializers.Serializer):
    direct_sales_total = serializers.DecimalField(max_digits=12, decimal_places=2)
    installment_completed_total = serializers.DecimalField(max_digits=12, decimal_places=2)
    installment_accepted_total = serializers.DecimalField(max_digits=12, decimal_places=2)
    grand_total = serializers.DecimalField(max_digits=12, decimal_places=2)