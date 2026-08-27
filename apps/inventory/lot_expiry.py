"""
Nexus ERP - Batch Lot Traceability & FEFO (First-Expired, First-Out) Shelf-Life Engine
Monitors product expiration dates, quarantine statuses, and optimal lot allocation.
"""

import datetime
from decimal import Decimal
from .models import StockLevel, StockValuationLayer

class LotExpiryEngine:
    """
    Quality control and lot shelf-life tracking engine implementing FEFO rules.
    """

    @classmethod
    def get_expiring_lots(cls, days_threshold: int = 60) -> list[dict]:
        """
        Returns all stock valuation layers expiring within the specified number of days.
        """
        today = datetime.date.today()
        cutoff = today + datetime.timedelta(days=days_threshold)

        layers = StockValuationLayer.objects.filter(
            remaining_quantity__gt=Decimal('0.00'),
            expiration_date__isnull=False,
            expiration_date__lte=cutoff
        ).select_related('stock_level__product', 'stock_level__warehouse').order_by('expiration_date')

        expiring_list = []
        for layer in layers:
            days_left = (layer.expiration_date - today).days
            expiring_list.append({
                'layer_id': layer.id,
                'batch_number': layer.batch_number,
                'product_sku': layer.stock_level.product.sku,
                'product_name': layer.stock_level.product.name,
                'warehouse': layer.stock_level.warehouse.name,
                'remaining_quantity': layer.remaining_quantity,
                'unit_cost': layer.unit_cost,
                'total_value': (layer.remaining_quantity * layer.unit_cost).quantize(Decimal('0.01')),
                'expiration_date': layer.expiration_date,
                'days_until_expiry': days_left,
                'status': 'EXPIRED' if days_left < 0 else ('CRITICAL' if days_left <= 15 else 'WARNING')
            })

        return expiring_list

    @classmethod
    def allocate_fefo_lots(cls, stock_level: StockLevel, requested_quantity: Decimal) -> list[tuple[StockValuationLayer, Decimal]]:
        """
        Allocates stock from valuation layers sorted by earliest expiration date (FEFO).
        Falls back to FIFO if expiration dates are identical.
        """
        layers = stock_level.valuation_layers.filter(
            remaining_quantity__gt=Decimal('0.00')
        ).order_by('expiration_date', 'receipt_date')

        allocated = []
        remaining_to_allocate = requested_quantity

        for layer in layers:
            if remaining_to_allocate <= Decimal('0.00'):
                break

            take_qty = min(layer.remaining_quantity, remaining_to_allocate)
            allocated.append((layer, take_qty))
            remaining_to_allocate -= take_qty

        return allocated
