from rest_framework import serializers
from .models import CartItem, Order, OrderItem
from products.serializers import PublicProductSerializer,Product
from sales.models import Sale
from installments.models import InstallmentRequest

class CartItemSerializer(serializers.ModelSerializer):
    product_details = PublicProductSerializer(source='product', read_only=True)
    total_price = serializers.SerializerMethodField()

    class Meta:
        model = CartItem
        fields = ['id', 'product', 'product_details', 'quantity', 'use_installment', 'total_price']

    def get_total_price(self, obj):
        return obj.total_price()


class OrderItemSerializer(serializers.ModelSerializer):
    product_details = PublicProductSerializer(source='product', read_only=True)

    class Meta:
        model = OrderItem
        fields = ['id', 'product', 'product_details', 'quantity', 'price', 'use_installment']

class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    product_details = PublicProductSerializer(source='product', read_only=True)
    
    class Meta:
        model = Order
        fields = ['id', 'invoice_number', 'status', 'total_amount','product_details', 'items', 'created_at']


class InstallmentProductSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    quantity = serializers.IntegerField()
    price = serializers.DecimalField(max_digits=12, decimal_places=2)
    product_details = serializers.DictField()


class ProductSerializer(serializers.ModelSerializer):
    image = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = ['id', 'title', 'image']

    def get_image(self, obj):
        cover = obj.media.filter(
            media_type='IMAGE',
            is_cover=True
        ).first()

        if cover and cover.file:
            request = self.context.get('request')
            return request.build_absolute_uri(cover.file.url)

        return None



class SaleSerializer(serializers.ModelSerializer):
    order = OrderSerializer(read_only=True)
    confirmed_by = serializers.StringRelatedField()
    installment_items = serializers.SerializerMethodField()

    class Meta:
        model = Sale
        fields = [
            'id',
            'order',
            'sale_type',
            'confirmed_by',
            'total_amount',
            'created_at',
            'installment_items',
        ]

    def get_installment_items(self, obj):
        if obj.sale_type != 'INSTALLMENT':
            return []

        installment = getattr(obj, 'installment', None)
        if not installment:
            return []

        product = installment.product
        if not product:
            return []

        request = self.context.get('request')

        # 🔥 Get product image (cover first, fallback to any image)
        media_qs = product.media.filter(media_type='IMAGE')
        cover = media_qs.filter(is_cover=True).first()
        media = cover or media_qs.first()

        image = None
        if media and media.file:
            if request:
                image = request.build_absolute_uri(media.file.url)
            else:
                image = media.file.url

        return [{
            "id": installment.id,
            "quantity": 1,
            "price": installment.total_price,
            "product_details": {
                "id": product.id,
                "title": product.title,
                "image": image,
            }
        }]


    
