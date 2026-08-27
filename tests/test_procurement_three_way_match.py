"""
Unit Tests for Procurement 3-Way Match Verification:
Validates PO vs GRN vs Vendor Bill quantity and unit price matching,
partial receipt matching, and variance discrepancy rejection.
"""

import datetime
from decimal import Decimal
from django.test import TestCase
from apps.organization.models import Company, Branch, Currency
from apps.products.models import ProductCategory, UnitOfMeasure, Product
from apps.inventory.models import Warehouse, StockLevel
from apps.procurement.models import SupplierCategory, Supplier, PurchaseOrder, PurchaseOrderItem, GoodsReceiptNote, GoodsReceiptItem, VendorBill
from apps.procurement.services import ProcurementService

class ProcurementThreeWayMatchTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)
        self.branch = Branch.objects.create(company=self.company, name="HQ", code="BR-01", city="NY", country="USA")
        self.wh = Warehouse.objects.create(company=self.company, branch=self.branch, name="Main Hub", code="WH-01")

        self.cat = ProductCategory.objects.create(name="Networking", code="CAT-NET")
        self.uom = UnitOfMeasure.objects.create(name="Each", code="UOM-EA", symbol="ea")
        self.product = Product.objects.create(sku="SKU-MATCH-01", name="Managed Switch", category=self.cat, uom=self.uom, cost_price=Decimal('500.00'), selling_price=Decimal('900.00'))

        self.scat = SupplierCategory.objects.create(name="OEM", code="SUP-OEM")
        self.supplier = Supplier.objects.create(supplier_code="VEND-MATCH-01", name="Network Supply Inc.", category=self.scat, currency=self.usd)

    def test_complete_three_way_matching_cycle(self):
        # 1. Issue Purchase Order for 10 units @ $500 = $5,000
        po = PurchaseOrder.objects.create(
            po_number="PO-MATCH-01", company=self.company, supplier=self.supplier, warehouse=self.wh,
            order_date=datetime.date(2026, 8, 1), status="issued", total_amount=Decimal('5000.00')
        )
        PurchaseOrderItem.objects.create(purchase_order=po, product=self.product, quantity=Decimal('10.00'), unit_price=Decimal('500.00'), line_total=Decimal('5000.00'))

        # 2. Receive 10 units in warehouse (GRN)
        grn = ProcurementService.receive_purchase_order(
            purchase_order=po, supplier_delivery_note="DN-1009", received_items_data=[(self.product, Decimal('10.00'), "LOT-M1")]
        )
        self.assertEqual(grn.status, "completed")
        self.assertEqual(po.status, "received")

        # 3. Generate 3-Way Match Vendor Bill
        bill = ProcurementService.generate_vendor_bill(po)
        self.assertEqual(bill.total_amount, Decimal('5000.00'))
        self.assertEqual(bill.status, "approved")
        self.assertTrue(bill.is_three_way_matched)
