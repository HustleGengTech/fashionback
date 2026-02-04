from rest_framework import serializers
from .models import Product, ProductMedia, Category



class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name']

class ProductMediaSerializer(serializers.ModelSerializer):
    file = serializers.SerializerMethodField()

    class Meta:
        model = ProductMedia
        fields = ['id', 'media_type', 'file', 'is_cover']

    def get_file(self, obj):
        request = self.context.get('request')
        if obj.file and request:
            return request.build_absolute_uri(obj.file.url)
        return None


class ProductSerializer(serializers.ModelSerializer):
    media = ProductMediaSerializer(many=True, read_only=True)
    
    # Write-only fields for files
    images = serializers.ListField(
        child=serializers.ImageField(), write_only=True, required=False
    )
    video = serializers.FileField(write_only=True, required=False)
    cover_index = serializers.IntegerField(write_only=True, required=False)

    # Category as PK (or use SlugRelatedField for name)
    category = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(),
        allow_null=True,
        required=False
    )

    class Meta:
        model = Product
        fields = [
            'id', 'title', 'description', 'price', 'installment_price',
            'category', 'is_available', 'show_on_status', 'is_published',
            'media', 'images', 'video', 'cover_index'
        ]

    def create(self, validated_data):
        images_data = validated_data.pop('images', [])
        video_data = validated_data.pop('video', None)
        cover_index = validated_data.pop('cover_index', 0)

        # Create the product
        product = Product.objects.create(**validated_data)

        # Create ProductMedia objects for images
        for i, img in enumerate(images_data):
            ProductMedia.objects.create(
                product=product,
                media_type=ProductMedia.IMAGE,
                file=img,
                is_cover=(i == cover_index)
            )

        # Create ProductMedia object for video if provided
        if video_data:
            ProductMedia.objects.create(
                product=product,
                media_type=ProductMedia.VIDEO,
                file=video_data,
                is_cover=False
            )

        return product

class PublicProductSerializer(serializers.ModelSerializer):
    media = ProductMediaSerializer(many=True)
    image = serializers.SerializerMethodField()
    

    class Meta:
        model = Product
        fields = [
            'id',
            'title',
            'description',
            'price',
            'installment_price',
            'is_available',
            'media',
            'image'
        ]

    def get_image(self, obj):
        # try to return cover image first
        cover = obj.media.filter(media_type='IMAGE', is_cover=True).first()
        if not cover:
            cover = obj.media.filter(media_type='IMAGE').first()
        if cover:
            request = self.context.get('request')
            url = cover.file.url
            return request.build_absolute_uri(url) if request else url
        return None


class SingleProductSerializer(serializers.ModelSerializer):
    media = ProductMediaSerializer(many=True, read_only=True)

    class Meta:
        model = Product
        fields = [
            'id',
            'title',
            'description',
            'price',
            'installment_price',
            'is_available',
            'media',
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # ensure context is passed to nested media serializer
        if 'context' in kwargs:
            self.fields['media'].context.update(kwargs['context'])