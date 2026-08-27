"""
Unit Tests for apps.procurement:
Suppliers, Purchase Orders, Goods Receipts (GRN), and 3-Way Match Vendor Invoices.
"""

import datetime
from decimal import Decimal
from django.test import TestCase
from apps.accounts.models import User
from apps.organization.models import Company, Branch, Currency
from apps.products.models import ProductCategory, UnitOfMeasure, Product
from apps.inventory.models import Warehouse
from apps.procurement.models import SupplierCategory, Supplier, PurchaseOrder, PurchaseOrderItem, GoodsReceiptNote, GoodsReceiptItem, SupplierInvoice
from apps.procurement.services import ProcurementService

class ProcurementTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)
        self.branch = Branch.objects.create(company=self.company, name="HQ", code="BR-01", city="NY", country="USA")
        self.wh = Warehouse.objects.create(company=self.company, branch=self.branch, name="Main Hub", code="WH-01")
        self.user = User.objects.create_user(username="buyer", email="buyer@nexus.internal")

        self.cat = ProductCategory.objects.create(name="Optics", code="CAT-OPT")
        self.uom = UnitOfMeasure.objects.create(name="Each", code="UOM-EA", symbol="ea")
        self.product = Product.objects.create(
            sku="SKU-OPT-100",
            name="100G Optical Transceiver",
            category=self.cat,
            uom=self.uom,
            cost_price=Decimal('150.00'),
            selling_price=Decimal('280.00'),
            status="active"
        )

        self.sup_cat = SupplierCategory.objects.create(name="Optics OEM", code="SUP-OPT")
        self.supplier = Supplier.objects.create(
            supplier_code="VEND-100",
            name="Finisar Optics OEM",
            category=self.sup_cat,
            payment_terms_days=30,
            currency=self.usd,
            is_active=True
        )

    def test_purchase_order_flow_and_receipt(self):
        po = PurchaseOrder.objects.create(
            po_number="PO-TEST-001",
            supplier=self.supplier,
            destination_warehouse=self.wh,
            order_date=datetime.date(2026, 8, 1),
            status="draft",
            buyer=self.user
        )
        poi = PurchaseOrderItem.objects.create(
            purchase_order=po,
            product=self.product,
            ordered_quantity=Decimal('10.00'),
            unit_price=Decimal('150.00'),
            total_price=Decimal('1500.00')
        )
        po.total_amount = Decimal('1500.00')
        po.save()

        # Receive Goods (GRN)
        ProcurementService.receive_goods_receipt(
            purchase_order=po,
            received_items=[(poi, Decimal('10.00'))],
            delivery_note="DN-12345",
            user=self.user
        )

        po.refresh_from_db()
        poi.refresh_from_db()
        self.assertEqual(po.status, "received")
        self.assertEqual(poi.received_quantity, Decimal('10.00'))
        self.assertEqual(po.goods_receipts.count(), 1)

    def test_three_way_match_bill_generation(self):
        po = PurchaseOrder.objects.create(
            po_number="PO-TEST-002",
            supplier=self.supplier,
            destination_warehouse=self.wh,
            order_date=datetime.date(2026, 8, 1),
            status="received",
            subtotal=Decimal('3000.00'),
            total_amount=Decimal('3000.00'),
            buyer=self.user
        )
        poi = PurchaseOrderItem.objects.create(
            purchase_order=po,
            product=self.product,
            ordered_quantity=Decimal('20.00'),
            received_quantity=Decimal('20.00'),
            unit_price=Decimal('150.00'),
            total_price=Decimal('3000.00')
        )

        bill = ProcurementService.create_supplier_invoice_from_po(po, vendor_invoice_number="VEND-INV-8891")
        self.assertEqual(bill.supplier, self.supplier)
        self.assertEqual(bill.total_amount, Decimal('3000.00'))
        self.assertEqual(bill.payment_status, "unpaid")
