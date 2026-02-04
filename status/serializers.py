from rest_framework import serializers
from .models import Status
from products.serializers import ProductMediaSerializer,PublicProductSerializer


class StatusSerializer(serializers.ModelSerializer):
    status_media = serializers.SerializerMethodField()
    product_details = PublicProductSerializer(source='product', read_only=True)

    class Meta:
        model = Status
        fields = [
            'id',
            'product',
            "product_details",
            'status_media',
            'duration_hours',
            "show_on_status",
            'created_at',
        ]

    def get_status_media(self, obj):
        media_qs = obj.product.media.all()

        if not media_qs.exists():
            return None

        # 1️⃣ Check for video by extension
        for media in media_qs:
            file_url = media.file.url.lower()
            if file_url.endswith(('.mp4', '.mov', '.webm', '.mkv')):
                return {
                    'type': 'video',
                    'url': self._absolute_url(media.file.url)
                }

        # 2️⃣ Otherwise return first image
        for media in media_qs:
            file_url = media.file.url.lower()
            if file_url.endswith(('.jpg', '.jpeg', '.png', '.jfif', '.webp')):
                return {
                    'type': 'image',
                    'url': self._absolute_url(media.file.url)
                }

        return None

    def _absolute_url(self, relative_url):
        request = self.context.get('request')
        if request:
            return request.build_absolute_uri(relative_url)
        return relative_url


