"""
Unit Tests for apps.inventory:
Warehouses, Stock Levels, Movement Ledger, FIFO Valuation Layers, and Transfers.
"""

from decimal import Decimal
from django.test import TestCase
from apps.accounts.models import User
from apps.organization.models import Company, Branch, Currency
from apps.products.models import ProductCategory, UnitOfMeasure, Product
from apps.inventory.models import Warehouse, WarehouseLocation, StockLevel, StockValuationLayer, StockMovement, MovementType, StockTransfer, TransferItem
from apps.inventory.services import InventoryService

class InventoryTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)
        self.branch = Branch.objects.create(company=self.company, name="HQ", code="BR-01", city="NY", country="USA")
        self.user = User.objects.create_user(username="warehouse_user", email="wh@nexus.internal")

        self.wh_source = Warehouse.objects.create(company=self.company, branch=self.branch, name="Main Hub", code="WH-01")
        self.wh_dest = Warehouse.objects.create(company=self.company, branch=self.branch, name="Satellite Depot", code="WH-02")

        self.cat = ProductCategory.objects.create(name="Networking", code="CAT-NET")
        self.uom = UnitOfMeasure.objects.create(name="Each", code="UOM-EA", symbol="ea")
        self.product = Product.objects.create(
            sku="SKU-SWITCH-24",
            name="24-Port Gigabit Switch",
            category=self.cat,
            uom=self.uom,
            cost_price=Decimal('200.00'),
            selling_price=Decimal('350.00'),
            status="active"
        )

    def test_stock_receipt_and_fifo_layer_creation(self):
        # Receive 10 units at $200
        InventoryService.record_receipt(
            warehouse=self.wh_source,
            product=self.product,
            quantity=Decimal('10.00'),
            unit_cost=Decimal('200.00'),
            reference_doc="PO-TEST-01",
            user=self.user
        )

        sl = StockLevel.objects.get(warehouse=self.wh_source, product=self.product)
        self.assertEqual(sl.quantity_on_hand, Decimal('10.00'))
        self.assertEqual(sl.valuation_layers.count(), 1)
        layer = sl.valuation_layers.first()
        self.assertEqual(layer.remaining_quantity, Decimal('10.00'))
        self.assertEqual(layer.unit_cost, Decimal('200.00'))

    def test_fifo_layer_consumption_on_stock_issue(self):
        # Layer 1: 5 units at $100
        InventoryService.record_receipt(self.wh_source, self.product, Decimal('5.00'), Decimal('100.00'), "REC-1", self.user)
        # Layer 2: 5 units at $150
        InventoryService.record_receipt(self.wh_source, self.product, Decimal('5.00'), Decimal('150.00'), "REC-2", self.user)

        # Issue 7 units (should take 5 @ $100 and 2 @ $150 -> Total COGS = 500 + 300 = $800)
        cogs = InventoryService.record_issue(
            warehouse=self.wh_source,
            product=self.product,
            quantity=Decimal('7.00'),
            reference_doc="SO-TEST-01",
            user=self.user
        )

        self.assertEqual(cogs, Decimal('800.00'))
        sl = StockLevel.objects.get(warehouse=self.wh_source, product=self.product)
        self.assertEqual(sl.quantity_on_hand, Decimal('3.00'))

    def test_inter_warehouse_transfer(self):
        # Setup initial stock in source
        InventoryService.record_receipt(self.wh_source, self.product, Decimal('20.00'), Decimal('200.00'), "REC-INIT", self.user)

        transfer = StockTransfer.objects.create(
            transfer_code="TRF-001",
            source_warehouse=self.wh_source,
            destination_warehouse=self.wh_dest,
            requested_by=self.user,
            status="pending"
        )
        TransferItem.objects.create(
            transfer=transfer,
            product=self.product,
            requested_quantity=Decimal('8.00'),
            transferred_quantity=Decimal('8.00')
        )

        InventoryService.execute_transfer(transfer)
        transfer.refresh_from_db()
        self.assertEqual(transfer.status, "completed")

        sl_source = StockLevel.objects.get(warehouse=self.wh_source, product=self.product)
        sl_dest = StockLevel.objects.get(warehouse=self.wh_dest, product=self.product)
        self.assertEqual(sl_source.quantity_on_hand, Decimal('12.00'))
        self.assertEqual(sl_dest.quantity_on_hand, Decimal('8.00'))
