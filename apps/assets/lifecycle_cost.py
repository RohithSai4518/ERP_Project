"""
Nexus ERP - Total Cost of Ownership (TCO) & Asset Lifecycle Replacement Optimizer
Calculates cumulative operating and maintenance costs, cost-per-hour metrics,
and models the optimal financial economic replacement boundary for capital assets.
"""

from decimal import Decimal
from apps.assets.models import Asset

class AssetLifecycleOptimizer:
    """
    Computes Total Cost of Ownership (TCO) and replacement thresholds.
    """

    @classmethod
    def calculate_tco(cls, asset: Asset, estimated_operating_hours: int = 8000) -> dict:
        """
        Total Cost of Ownership = Acquisition Cost + Cumulative Maintenance - Salvage Recovery
        """
        acq_cost = asset.purchase_cost
        maint_costs = sum((m.cost for m in asset.maintenance_logs.all()), Decimal('0.00'))
        salvage = asset.salvage_value

        tco_total = acq_cost + maint_costs - salvage
        cost_per_hour = (tco_total / Decimal(str(estimated_operating_hours))).quantize(Decimal('0.01')) if estimated_operating_hours > 0 else Decimal('0.00')

        # Maintenance to Acquisition Ratio
        maint_ratio_pct = ((maint_costs / acq_cost) * Decimal('100.0')).quantize(Decimal('0.01')) if acq_cost > 0 else Decimal('0.00')

        replacement_recommended = False
        if maint_ratio_pct >= Decimal('50.0') or asset.current_book_value <= (salvage * Decimal('1.1')):
            replacement_recommended = True

        return {
            'asset_code': asset.asset_code,
            'asset_name': asset.name,
            'acquisition_cost': acq_cost,
            'cumulative_maintenance_cost': maint_costs,
            'salvage_value': salvage,
            'total_cost_of_ownership': tco_total,
            'estimated_operating_hours': estimated_operating_hours,
            'cost_per_operating_hour': cost_per_hour,
            'maintenance_to_cost_ratio_percent': maint_ratio_pct,
            'is_replacement_recommended': replacement_recommended
        }
