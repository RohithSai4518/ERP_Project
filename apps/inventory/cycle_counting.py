"""
Nexus ERP - ABC Statistical Cycle Counting & Inventory Audit Engine
Schedules recurring periodic physical inventory counts based on Pareto ABC velocity classifications
to maintain $\ge 99\%$ inventory record accuracy without full warehouse shutdowns.
"""

from decimal import Decimal
from apps.inventory.models import Warehouse, StockLevel
from apps.inventory.forecasting import InventoryForecastingEngine

class CycleCountingScheduler:
    """
    Automated cycle count batch generation based on ABC frequency policies:
    - Class A items: Counted Monthly (12 times / year)
    - Class B items: Counted Quarterly (4 times / year)
    - Class C items: Counted Semi-Annually (2 times / year)
    """

    COUNT_FREQUENCIES = {
        'A': 12,
        'B': 4,
        'C': 2,
    }

    @classmethod
    def generate_daily_cycle_count_queue(cls, warehouse: Warehouse, working_days_per_year: int = 250) -> dict:
        """
        Generates daily batch of SKUs due for physical stock audit.
        """
        abc_data = InventoryForecastingEngine.perform_abc_inventory_analysis()
        counts = abc_data['counts']

        # Calculate daily count requirements per class
        daily_a = max(1, (counts['A'] * cls.COUNT_FREQUENCIES['A']) // working_days_per_year) if counts['A'] > 0 else 0
        daily_b = max(1, (counts['B'] * cls.COUNT_FREQUENCIES['B']) // working_days_per_year) if counts['B'] > 0 else 0
        daily_c = max(1, (counts['C'] * cls.COUNT_FREQUENCIES['C']) // working_days_per_year) if counts['C'] > 0 else 0

        target_a_items = abc_data['class_a'][:daily_a]
        target_b_items = abc_data['class_b'][:daily_b]
        target_c_items = abc_data['class_c'][:daily_c]

        daily_queue = target_a_items + target_b_items + target_c_items

        return {
            'warehouse_name': warehouse.name,
            'total_portfolio_skus': sum(counts.values()),
            'daily_count_quota': {
                'Class_A_Daily': daily_a,
                'Class_B_Daily': daily_b,
                'Class_C_Daily': daily_c,
                'Total_Daily_Items': len(daily_queue)
            },
            'audit_items_queue': daily_queue
        }
