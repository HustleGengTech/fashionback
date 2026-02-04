from rest_framework import serializers
from .models import InstallmentRequest, InstallmentPayment,WishlistItem
from products.serializers import PublicProductSerializer
from django.contrib.auth import get_user_model


User = get_user_model()


class InstallmentPaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = InstallmentPayment
        fields = ['id', 'amount', 'created_at']



class UserInfoSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email']

class InstallmentPaymentSerializer(serializers.ModelSerializer):
    recorded_by = UserInfoSerializer(read_only=True)

    class Meta:
        model = InstallmentPayment
        fields = ['id', 'amount', 'recorded_by', 'created_at']

class InstallmentSerializer(serializers.ModelSerializer):
    user_info = UserInfoSerializer(source='user', read_only=True)
    payments = InstallmentPaymentSerializer(many=True, read_only=True)
    balance = serializers.DecimalField(
        max_digits=12, decimal_places=2, read_only=True
    )
    product = PublicProductSerializer(read_only=True)
    payment_history = InstallmentPaymentSerializer(source='payments', many=True, read_only=True)


    class Meta:
        model = InstallmentRequest
        fields = ['id', 'product','user_info', 'total_price', 'amount_paid', 'balance', 'status', 'created_at', 'payments','payment_history',]

class InstallmentRequestCreateSerializer(serializers.Serializer):
    product_id = serializers.IntegerField()

    def validate(self, attrs):
        from products.models import Product

        try:
            product = Product.objects.get(
                id=attrs['product_id'],
                is_published=True,
                is_available=True,
                is_deleted=False
            )
        except Product.DoesNotExist:
            raise serializers.ValidationError("Product not available")

        if not product.installment_price:
            raise serializers.ValidationError(
                "Installment not allowed for this product"
            )

        attrs['product'] = product
        return attrs

    def create(self, validated_data):
        user = self.context['request'].user
        product = validated_data['product']

        return InstallmentRequest.objects.create(
            user=user,
            product=product,
            total_price=product.installment_price
        )

class WishlistItemSerializer(serializers.ModelSerializer):
    product = PublicProductSerializer(read_only=True)

    class Meta:
        model = WishlistItem
        fields = ['id', 'product', 'created_at']