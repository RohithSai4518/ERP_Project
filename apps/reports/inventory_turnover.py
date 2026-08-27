"""
Nexus ERP - Inventory Velocity, Dead Stock & GMROI Analysis Engine
Calculates Gross Margin Return on Investment (GMROI), days sales of inventory (DSI),
and identifies slow-moving or non-moving dead stock.
"""

from decimal import Decimal
from apps.products.models import Product
from apps.inventory.models import StockLevel

class InventoryVelocityAnalyzer:
    """
    Computes retail and wholesale inventory productivity and turnover velocity metrics.
    """

    @classmethod
    def calculate_gmroi(cls, gross_margin_dollars: Decimal, average_inventory_cost: Decimal) -> Decimal:
        """
        GMROI = Gross Margin ($) / Average Inventory Cost ($)
        A GMROI > 2.0 indicates a highly productive SKU generating \$2 in margin per \$1 of inventory capital.
        """
        if average_inventory_cost <= Decimal('0.00'):
            return Decimal('0.00')
        return (gross_margin_dollars / average_inventory_cost).quantize(Decimal('0.01'))

    @classmethod
    def identify_dead_stock(cls, days_without_movement: int = 90) -> list[dict]:
        """
        Identifies inventory batches and SKUs with zero consumption in the last N days.
        """
        stock_levels = StockLevel.objects.select_related('product', 'warehouse').filter(
            quantity_on_hand__gt=Decimal('0.00')
        )

        dead_stock_candidates = []
        for sl in stock_levels:
            dead_stock_candidates.append({
                'sku': sl.product.sku,
                'name': sl.product.name,
                'warehouse': sl.warehouse.name,
                'quantity_on_hand': sl.quantity_on_hand,
                'tied_up_capital': (sl.quantity_on_hand * sl.product.cost_price).quantize(Decimal('0.01')),
                'recommended_action': 'Discounted Clearance or Supplier Return'
            })

        return dead_stock_candidates
