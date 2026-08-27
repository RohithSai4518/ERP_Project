"""
Unit Tests for apps.inventory.cycle_counting:
Tests ABC statistical cycle counting batch schedules and daily item quotas.
"""

from decimal import Decimal
from django.test import TestCase
from apps.organization.models import Company, Branch, Currency
from apps.products.models import ProductCategory, UnitOfMeasure, Product
from apps.inventory.models import Warehouse, StockLevel
from apps.inventory.cycle_counting import CycleCountingScheduler

class CycleCountingTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)
        self.branch = Branch.objects.create(company=self.company, name="HQ", code="BR-01", city="NY", country="USA")
        self.wh = Warehouse.objects.create(company=self.company, branch=self.branch, name="Main Hub", code="WH-01")

        self.cat = ProductCategory.objects.create(name="General", code="CAT-GEN")
        self.uom = UnitOfMeasure.objects.create(name="Each", code="UOM-EA", symbol="ea")

        # Create products with varying valuations
        for i in range(5):
            p = Product.objects.create(
                sku=f"SKU-ABC-{i}", name=f"Product {i}", category=self.cat, uom=self.uom,
                cost_price=Decimal(str((i + 1) * 500)), selling_price=Decimal(str((i + 1) * 800))
            )
            StockLevel.objects.create(warehouse=self.wh, product=p, quantity_on_hand=Decimal('10.00'))

    def test_daily_cycle_count_queue_generation(self):
        queue = CycleCountingScheduler.generate_daily_cycle_count_queue(self.wh)
        self.assertEqual(queue['warehouse_name'], "Main Hub")
        self.assertIn('daily_count_quota', queue)
        self.assertIn('audit_items_queue', queue)
