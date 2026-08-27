"""
Unit Tests for apps.inventory.kitting_bom:
Tests Bill of Materials (BOM) explosion, assembly capacity, and component shortages.
"""

from decimal import Decimal
from django.test import TestCase
from apps.organization.models import Company, Branch, Currency
from apps.products.models import ProductCategory, UnitOfMeasure, Product
from apps.inventory.models import Warehouse, StockLevel
from apps.inventory.kitting_bom import KittingAssemblyEngine, BOMComponent

class KittingBOMTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)
        self.branch = Branch.objects.create(company=self.company, name="HQ", code="BR-01", city="NY", country="USA")
        self.wh = Warehouse.objects.create(company=self.company, branch=self.branch, name="Assembly Plant", code="WH-ASY")

        self.cat = ProductCategory.objects.create(name="Components", code="CAT-COMP")
        self.uom = UnitOfMeasure.objects.create(name="Each", code="UOM-EA", symbol="ea")

        self.chassis = Product.objects.create(sku="COMP-CHASSIS-1U", name="1U Server Chassis", category=self.cat, uom=self.uom, cost_price=Decimal('150.00'), selling_price=Decimal('250.00'))
        self.motherboard = Product.objects.create(sku="COMP-MB-DUAL", name="Dual-Socket Motherboard", category=self.cat, uom=self.uom, cost_price=Decimal('350.00'), selling_price=Decimal('500.00'))
        self.dimm_ram = Product.objects.create(sku="COMP-RAM-32G", name="32GB DDR5 ECC DIMM", category=self.cat, uom=self.uom, cost_price=Decimal('80.00'), selling_price=Decimal('130.00'))

        # Stock in warehouse: 10 Chassis, 10 Motherboards, 32 RAM sticks
        StockLevel.objects.create(warehouse=self.wh, product=self.chassis, quantity_on_hand=Decimal('10.00'), quantity_reserved=Decimal('0.00'))
        StockLevel.objects.create(warehouse=self.wh, product=self.motherboard, quantity_on_hand=Decimal('10.00'), quantity_reserved=Decimal('0.00'))
        StockLevel.objects.create(warehouse=self.wh, product=self.dimm_ram, quantity_on_hand=Decimal('32.00'), quantity_reserved=Decimal('0.00'))

    def test_bom_availability_check(self):
        # 1 Server = 1 Chassis, 1 Motherboard, 4 RAM sticks
        bom = [
            BOMComponent(self.chassis, Decimal('1.00')),
            BOMComponent(self.motherboard, Decimal('1.00')),
            BOMComponent(self.dimm_ram, Decimal('4.00')),
        ]

        # Target build: 5 servers (Needs 5 chassis, 5 mobo, 20 ram) -> Sufficient!
        res_5 = KittingAssemblyEngine.check_component_availability(self.wh, bom, target_build_quantity=Decimal('5.00'))
        self.assertTrue(res_5['can_build'])
        self.assertEqual(res_5['shortages_count'], 0)
        # Max buildable is 8 (due to 32 / 4 RAM)
        self.assertEqual(res_5['max_possible_build_quantity'], Decimal('8.00'))

        # Target build: 10 servers (Needs 40 ram, but only 32 available) -> Shortage of 8
        res_10 = KittingAssemblyEngine.check_component_availability(self.wh, bom, target_build_quantity=Decimal('10.00'))
        self.assertFalse(res_10['can_build'])
        self.assertEqual(res_10['shortages_count'], 1)
        self.assertEqual(res_10['shortages'][0]['shortage_deficit'], Decimal('8.00'))
