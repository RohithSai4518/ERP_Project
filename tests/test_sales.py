"""
Unit Tests for apps.sales:
Quotations, Sales Orders, Order Fulfillment, Invoicing, and Payment Receipts.
"""

import datetime
from decimal import Decimal
from django.test import TestCase
from apps.accounts.models import User
from apps.organization.models import Company, Branch, Currency
from apps.products.models import ProductCategory, UnitOfMeasure, Product
from apps.inventory.models import Warehouse
from apps.crm.models import CustomerCategory, Customer
from apps.sales.models import Quotation, QuotationItem, SalesOrder, SalesOrderItem, CustomerInvoice, InvoiceItem, PaymentReceipt
from apps.sales.services import SalesOrderFulfillmentService

class SalesTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)
        self.branch = Branch.objects.create(company=self.company, name="HQ", code="BR-01", city="NY", country="USA")
        self.wh = Warehouse.objects.create(company=self.company, branch=self.branch, name="Main Hub", code="WH-01")
        self.user = User.objects.create_user(username="salesrep", email="rep@nexus.internal")

        self.cat = ProductCategory.objects.create(name="Hardware", code="CAT-HW")
        self.uom = UnitOfMeasure.objects.create(name="Each", code="UOM-EA", symbol="ea")
        self.product = Product.objects.create(
            sku="SKU-HW-01",
            name="Enterprise Firewall",
            category=self.cat,
            uom=self.uom,
            cost_price=Decimal('1000.00'),
            selling_price=Decimal('2000.00'),
            status="active"
        )

        self.cust_cat = CustomerCategory.objects.create(name="Commercial", code="CAT-COMM")
        self.customer = Customer.objects.create(
            customer_code="CUST-101",
            name="Alpha Corp",
            category=self.cust_cat,
            currency=self.usd,
            is_active=True
        )

    def test_quotation_conversion_to_sales_order(self):
        q = Quotation.objects.create(
            quotation_number="QT-2026-001",
            customer=self.customer,
            quotation_date=datetime.date(2026, 8, 1),
            valid_until_date=datetime.date(2026, 8, 30),
            status="accepted",
            subtotal=Decimal('4000.00'),
            total_amount=Decimal('4000.00'),
            sales_rep=self.user
        )
        QuotationItem.objects.create(
            quotation=q,
            product=self.product,
            quantity=Decimal('2.00'),
            unit_price=Decimal('2000.00'),
            total_price=Decimal('4000.00')
        )

        so = SalesOrderFulfillmentService.convert_quotation_to_sales_order(q, warehouse=self.wh)
        q.refresh_from_db()
        self.assertEqual(q.status, "converted")
        self.assertEqual(so.customer, self.customer)
        self.assertEqual(so.total_amount, Decimal('4000.00'))
        self.assertEqual(so.items.count(), 1)

    def test_sales_invoice_generation_and_payment(self):
        so = SalesOrder.objects.create(
            so_number="SO-TEST-001",
            customer=self.customer,
            warehouse=self.wh,
            order_date=datetime.date(2026, 8, 1),
            status="delivered",
            subtotal=Decimal('6000.00'),
            total_amount=Decimal('6000.00'),
            sales_rep=self.user
        )
        SalesOrderItem.objects.create(
            sales_order=so,
            product=self.product,
            ordered_quantity=Decimal('3.00'),
            delivered_quantity=Decimal('3.00'),
            unit_price=Decimal('2000.00'),
            total_price=Decimal('6000.00')
        )

        inv = SalesOrderFulfillmentService.create_invoice_from_sales_order(so)
        self.assertEqual(inv.total_amount, Decimal('6000.00'))
        self.assertEqual(inv.status, "draft")

        # Record payment
        pay = PaymentReceipt.objects.create(
            customer_invoice=inv,
            payment_number="REC-TEST-001",
            payment_date=datetime.date(2026, 8, 5),
            amount=Decimal('6000.00'),
            payment_method="check",
            transaction_reference="CHK-998811"
        )
        inv.refresh_from_db()
        self.assertEqual(inv.paid_amount, Decimal('6000.00'))
        self.assertEqual(inv.status, "paid")
        self.assertEqual(inv.balance_due, Decimal('0.00'))
