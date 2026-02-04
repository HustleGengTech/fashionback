from sales.models import Sale


def create_sale(*, user, total_amount, sale_type, reference):
    """
    Create a sale for an accepted order.
    One sale per order.
    """

    sale, created = Sale.objects.get_or_create(
        reference=reference,
        defaults={
            "user": user,
            "total_amount": total_amount,
            "sale_type": sale_type,
        }
    )

    return sale
