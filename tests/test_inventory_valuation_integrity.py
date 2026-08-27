"""
Unit Tests for Inventory Valuation Integrity & Multi-Layer Depletion:
Validates that continuous multi-layer FIFO stock consumption maintains exact COGS
and preserves the core inventory accounting identity across complex multi-receipt sequences.
"""

from decimal import Decimal
from django.test import TestCase
from apps.organization.models import Company, Branch, Currency
from apps.products.models import ProductCategory, UnitOfMeasure, Product
from apps.inventory.models import Warehouse, StockLevel, StockValuationLayer
from apps.inventory.services import InventoryService

class InventoryValuationIntegrityTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)
        self.branch = Branch.objects.create(company=self.company, name="HQ", code="BR-01", city="NY", country="USA")
        self.wh = Warehouse.objects.create(company=self.company, branch=self.branch, name="Main Hub", code="WH-01")

        self.cat = ProductCategory.objects.create(name="Optics", code="CAT-OPT")
        self.uom = UnitOfMeasure.objects.create(name="Each", code="UOM-EA", symbol="ea")
        self.product = Product.objects.create(
            sku="SKU-OPT-100G", name="100G Transceiver", category=self.cat, uom=self.uom,
            cost_price=Decimal('100.00'), selling_price=Decimal('250.00')
        )

    def test_three_layer_fifo_depletion_cycle(self):
        # Layer 1: 10 units @ $100 = $1,000
        # Layer 2: 15 units @ $120 = $1,800
        # Layer 3: 20 units @ $150 = $3,000
        # Total units received: 45 units. Total inventory cost basis = $5,800
        l1 = InventoryService.record_receipt(self.wh, self.product, Decimal('10.00'), Decimal('100.00'), "PO-01", "LOT-01")
        l2 = InventoryService.record_receipt(self.wh, self.product, Decimal('15.00'), Decimal('120.00'), "PO-02", "LOT-02")
        l3 = InventoryService.record_receipt(self.wh, self.product, Decimal('20.00'), Decimal('150.00'), "PO-03", "LOT-03")

        sl = StockLevel.objects.get(warehouse=self.wh, product=self.product)
        self.assertEqual(sl.quantity_on_hand, Decimal('45.00'))

        # Issue 1: Consume 18 units
        # Should consume 10 units @ $100 ($1,000) + 8 units @ $120 ($960) -> COGS = $1,960
        cogs_1, consumed_1 = InventoryService.record_issue(self.wh, self.product, Decimal('18.00'), "SO-01")
        self.assertEqual(cogs_1, Decimal('1960.00'))
        self.assertEqual(len(consumed_1), 2)

        # Remaining stock: 27 units (7 from L2 @ $120 + 20 from L3 @ $150 = $840 + $3000 = $3,840)
        sl.refresh_from_db()
        self.assertEqual(sl.quantity_on_hand, Decimal('27.00'))

        # Issue 2: Consume 15 units
        # Should consume remaining 7 units @ $120 ($840) + 8 units @ $150 ($1,200) -> COGS = $2,040
        cogs_2, consumed_2 = InventoryService.record_issue(self.wh, self.product, Decimal('15.00'), "SO-02")
        self.assertEqual(cogs_2, Decimal('2040.00'))

        # Remaining stock: exactly 12 units (all from L3 @ $150 = $1,800)
        sl.refresh_from_db()
        self.assertEqual(sl.quantity_on_hand, Decimal('12.00'))

        # Valuation layers remaining check
        active_layers = StockValuationLayer.objects.filter(stock_level=sl, remaining_quantity__gt=0)
        self.assertEqual(active_layers.count(), 1)
        self.assertEqual(active_layers.first().batch_number, "LOT-03")
        self.assertEqual(active_layers.first().remaining_quantity, Decimal('12.00'))
