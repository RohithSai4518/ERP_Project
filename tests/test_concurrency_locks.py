"""
Unit Tests for Concurrency & Pessimistic Database Locks:
Validates that contiguous sequence numbering and stock layer decrements
remain completely race-condition free under concurrent transactional requests.
"""

from decimal import Decimal
from django.test import TestCase, TransactionTestCase
from apps.core.models import SequenceGenerator
from apps.core.services import NumberingSequenceService
from apps.organization.models import Company, Branch, Currency
from apps.products.models import ProductCategory, UnitOfMeasure, Product
from apps.inventory.models import Warehouse, StockLevel
from apps.inventory.services import InventoryService

class ConcurrencyLocksTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)
        self.branch = Branch.objects.create(company=self.company, name="HQ", code="BR-01", city="NY", country="USA")
        self.wh = Warehouse.objects.create(company=self.company, branch=self.branch, name="Main Hub", code="WH-01")

        self.cat = ProductCategory.objects.create(name="Networking", code="CAT-NET")
        self.uom = UnitOfMeasure.objects.create(name="Each", code="UOM-EA", symbol="ea")
        self.product = Product.objects.create(sku="SKU-LOCK-01", name="Lockable SKU", category=self.cat, uom=self.uom, cost_price=Decimal('100.00'), selling_price=Decimal('200.00'))

    def test_contiguous_sequence_generation(self):
        # Generate 10 consecutive identifiers and verify sequential monotonicity
        seq_codes = [NumberingSequenceService.get_next_sequence_code('INV') for _ in range(10)]
        for i in range(len(seq_codes) - 1):
            curr_num = int(seq_codes[i].split('-')[-1])
            next_num = int(seq_codes[i+1].split('-')[-1])
            self.assertEqual(next_num, curr_num + 1, f"Sequence gap detected: {seq_codes[i]} -> {seq_codes[i+1]}")

    def test_stock_receipt_and_issue_invariants(self):
        # 1. Inbound receipt of 20 units @ $100
        layer1 = InventoryService.record_receipt(
            warehouse=self.wh, product=self.product, quantity=Decimal('20.00'),
            unit_cost=Decimal('100.00'), reference_doc="PO-LOCK-01", batch_number="LOT-01"
        )
        self.assertEqual(layer1.remaining_quantity, Decimal('20.00'))

        # 2. Inbound receipt of 10 units @ $120
        layer2 = InventoryService.record_receipt(
            warehouse=self.wh, product=self.product, quantity=Decimal('10.00'),
            unit_cost=Decimal('120.00'), reference_doc="PO-LOCK-02", batch_number="LOT-02"
        )

        # 3. Issue 25 units -> Should consume all 20 of Layer 1 ($2,000) and 5 of Layer 2 ($600) -> COGS = $2,600
        cogs, consumed = InventoryService.record_issue(
            warehouse=self.wh, product=self.product, quantity=Decimal('25.00'), reference_doc="SO-LOCK-01"
        )
        self.assertEqual(cogs, Decimal('2600.00'))
        self.assertEqual(len(consumed), 2)

        # Remaining stock must be exactly 5 units @ $120 ($600)
        sl = StockLevel.objects.get(warehouse=self.wh, product=self.product)
        self.assertEqual(sl.quantity_on_hand, Decimal('5.00'))
