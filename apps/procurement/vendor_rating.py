"""
Nexus ERP - Supplier Performance & On-Time In-Full (OTIF) Rating Engine
Evaluates vendor delivery punctuality, quality conformity, and pricing adherence.
"""

from decimal import Decimal
from .models import Supplier, PurchaseOrder

class VendorRatingEngine:
    """
    Supplier scorecard engine computing On-Time In-Full (OTIF) delivery metrics
    and weighted quality ratings.
    """

    @classmethod
    def calculate_supplier_scorecard(cls, supplier: Supplier) -> dict:
        """
        Calculates supplier performance scorecard based on historical purchase orders.
        """
        orders = PurchaseOrder.objects.filter(supplier=supplier).prefetch_related('items', 'goods_receipts')
        total_orders = orders.count()

        if total_orders == 0:
            return {
                'supplier_code': supplier.supplier_code,
                'supplier_name': supplier.name,
                'total_orders': 0,
                'otif_percentage': Decimal('100.00'),
                'on_time_rate_percent': Decimal('100.00'),
                'in_full_rate_percent': Decimal('100.00'),
                'overall_score': supplier.rating_score,
                'grade': 'A - Excellent'
            }

        on_time_count = 0
        in_full_count = 0
        otif_count = 0

        for po in orders:
            is_on_time = False
            is_in_full = False

            # Check in-full completion
            items = po.items.all()
            if items.exists():
                all_received = all(i.received_quantity >= i.ordered_quantity for i in items)
                if all_received:
                    is_in_full = True
                    in_full_count += 1

            # Check delivery date against GRN dates
            first_grn = po.goods_receipts.first()
            if first_grn and po.expected_delivery_date:
                if first_grn.received_date <= po.expected_delivery_date:
                    is_on_time = True
                    on_time_count += 1
            elif not po.expected_delivery_date:
                is_on_time = True
                on_time_count += 1

            if is_on_time and is_in_full:
                otif_count += 1

        tot_dec = Decimal(str(total_orders))
        on_time_pct = ((Decimal(str(on_time_count)) / tot_dec) * Decimal('100.0')).quantize(Decimal('0.01'))
        in_full_pct = ((Decimal(str(in_full_count)) / tot_dec) * Decimal('100.0')).quantize(Decimal('0.01'))
        otif_pct = ((Decimal(str(otif_count)) / tot_dec) * Decimal('100.0')).quantize(Decimal('0.01'))

        # Weighted rating out of 5.0
        calculated_score = (
            (on_time_pct * Decimal('0.40')) +
            (in_full_pct * Decimal('0.40')) +
            (Decimal('20.00'))  # baseline
        ) * Decimal('0.05')
        calculated_score = min(Decimal('5.00'), max(Decimal('1.00'), calculated_score.quantize(Decimal('0.01'))))

        grade = 'A - Preferred Partner' if calculated_score >= Decimal('4.5') else (
            'B - Approved Supplier' if calculated_score >= Decimal('3.5') else 'C - Under Performance Review'
        )

        return {
            'supplier_code': supplier.supplier_code,
            'supplier_name': supplier.name,
            'total_orders': total_orders,
            'otif_percentage': otif_pct,
            'on_time_rate_percent': on_time_pct,
            'in_full_rate_percent': in_full_pct,
            'calculated_rating': calculated_score,
            'grade': grade
        }
