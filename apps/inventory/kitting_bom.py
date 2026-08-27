"""
Nexus ERP - Bill of Materials (BOM) & Kitting Assembly Engine
Manages multi-level product assemblies, component shortages, work orders,
and automated inventory conversion from raw materials into finished kits.
"""

from decimal import Decimal
from typing import NamedTuple
from apps.products.models import Product
from .models import Warehouse, StockLevel
from .services import InventoryService

class BOMComponent(NamedTuple):
    component_product: Product
    quantity_required: Decimal
    scrap_factor_percent: Decimal = Decimal('0.00')

class KittingAssemblyEngine:
    """
    Bill of Materials explosion and assembly work order engine.
    """

    @classmethod
    def check_component_availability(cls, warehouse: Warehouse, components: list[BOMComponent], target_build_quantity: Decimal) -> dict:
        """
        Verifies whether sufficient raw component stock exists to assemble the target kit quantity.
        """
        can_build = True
        max_possible_build = Decimal('999999.00')
        shortages = []
        component_details = []

        for comp in components:
            gross_qty_per_unit = comp.quantity_required * (Decimal('1.0') + (comp.scrap_factor_percent / Decimal('100.0')))
            total_required = (gross_qty_per_unit * target_build_quantity).quantize(Decimal('0.01'))

            sl = StockLevel.objects.filter(warehouse=warehouse, product=comp.component_product).first()
            available = sl.quantity_available if sl else Decimal('0.00')

            possible_from_this = (available / gross_qty_per_unit).quantize(Decimal('1.0'), rounding='ROUND_FLOOR') if gross_qty_per_unit > 0 else Decimal('0.00')
            max_possible_build = min(max_possible_build, possible_from_this)

            is_short = available < total_required
            if is_short:
                can_build = False
                shortages.append({
                    'component_sku': comp.component_product.sku,
                    'component_name': comp.component_product.name,
                    'required_quantity': total_required,
                    'available_quantity': available,
                    'shortage_deficit': total_required - available
                })

            component_details.append({
                'component_sku': comp.component_product.sku,
                'component_name': comp.component_product.name,
                'quantity_per_kit': comp.quantity_required,
                'total_required': total_required,
                'available_in_stock': available,
                'is_sufficient': not is_short
            })

        return {
            'target_build_quantity': target_build_quantity,
            'can_build': can_build,
            'max_possible_build_quantity': max_possible_build if max_possible_build < Decimal('999999.00') else Decimal('0.00'),
            'shortages_count': len(shortages),
            'shortages': shortages,
            'components_status': component_details
        }
