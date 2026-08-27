"""
Nexus ERP - Inbound Freight & Customs Landed Cost Allocation Engine
Apportions freight charges, customs import duties, and port handling fees
across received inventory items based on weight, volume, or purchase value.
"""

from decimal import Decimal
from typing import NamedTuple

class InboundReceiptLine(NamedTuple):
    line_id: str
    product_sku: str
    quantity: Decimal
    unit_purchase_cost: Decimal
    total_weight_kg: Decimal = Decimal('1.00')
    total_volume_cbm: Decimal = Decimal('0.10')

class LandedCostAllocationEngine:
    """
    Allocates supplementary landed costs onto inventory valuation layers.
    Methods: 'VALUE' (by commercial purchase value), 'WEIGHT' (by kg), 'VOLUME' (by cbm).
    """

    @classmethod
    def allocate_landed_costs(cls, lines: list[InboundReceiptLine], total_freight_and_duties: Decimal, allocation_method: str = 'VALUE') -> list[dict]:
        """
        Calculates revised landed unit cost per item.
        """
        if not lines or total_freight_and_duties <= Decimal('0.00'):
            return []

        # 1. Compute basis denominator
        if allocation_method == 'WEIGHT':
            total_basis = sum((l.total_weight_kg for l in lines), Decimal('0.00'))
        elif allocation_method == 'VOLUME':
            total_basis = sum((l.total_volume_cbm for l in lines), Decimal('0.00'))
        else: # Default: 'VALUE'
            total_basis = sum((l.quantity * l.unit_purchase_cost for l in lines), Decimal('0.00'))

        if total_basis <= Decimal('0.00'):
            total_basis = Decimal('1.00')

        allocated_results = []

        for line in lines:
            if allocation_method == 'WEIGHT':
                line_basis = line.total_weight_kg
            elif allocation_method == 'VOLUME':
                line_basis = line.total_volume_cbm
            else:
                line_basis = line.quantity * line.unit_purchase_cost

            share_ratio = line_basis / total_basis
            apportioned_freight = (total_freight_and_duties * share_ratio).quantize(Decimal('0.01'))
            freight_per_unit = (apportioned_freight / line.quantity).quantize(Decimal('0.01')) if line.quantity > 0 else Decimal('0.00')

            original_line_total = line.quantity * line.unit_purchase_cost
            final_landed_unit_cost = line.unit_purchase_cost + freight_per_unit
            final_landed_total = original_line_total + apportioned_freight

            allocated_results.append({
                'line_id': line.line_id,
                'product_sku': line.product_sku,
                'quantity': line.quantity,
                'original_unit_cost': line.unit_purchase_cost,
                'allocated_freight_duty': apportioned_freight,
                'freight_duty_per_unit': freight_per_unit,
                'final_landed_unit_cost': final_landed_unit_cost,
                'final_landed_total_value': final_landed_total
            })

        return allocated_results
