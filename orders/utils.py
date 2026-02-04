from django.utils.crypto import get_random_string
from sales.models import Sale

def generate_unique_reference(prefix="ORD"):
    while True:
        reference = f"{prefix}-{get_random_string(10).upper()}"
        if not Sale.objects.filter(reference=reference).exists():
            return reference
