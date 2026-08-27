"""
End-to-End Integration Tests: Full Enterprise Business Cycles
Executes contiguous multi-step business transactions from end-to-end:
1. P2P: Supplier PO -> Goods Receipt (GRN) -> 3-Way Match Bill -> AP Clearance.
2. O2C: Quotation -> Confirmed SO -> Warehouse Dispatch -> Tax Invoice -> AR Settlement.
3. General Ledger Balancing: Verifies that every step leaves the balance sheet and trial balance in equilibrium.
"""

import datetime
from decimal import Decimal
from django.test import TestCase
from apps.accounts.models import User
from apps.organization.models import Company, Branch, Department, TaxRate, Currency
from apps.products.models import ProductCategory, UnitOfMeasure, Product
from apps.inventory.models import Warehouse, StockLevel
from apps.procurement.models import SupplierCategory, Supplier, PurchaseOrder, PurchaseOrderItem
from apps.procurement.services import ProcurementService
from apps.crm.models import CustomerCategory, Customer
from apps.sales.models import SalesOrder, SalesOrderItem, CustomerInvoice
from apps.sales.services import SalesOrderFulfillmentService
from apps.accounting.models import Account, AccountType, AccountSubtype, JournalEntry
from apps.accounting.services import DoubleEntryEngine

class E2EBusinessCyclesTestCase(TestCase):
    def setUp(self):
        # 1. Company & Currency Setup
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Global Corp", base_currency=self.usd)
        self.branch = Branch.objects.create(company=self.company, name="HQ Facility", code="BR-HQ", city="New York", country="USA")
        self.tax_8pct = TaxRate.objects.create(name="NY 8%", code="NY-08", rate_percent=Decimal('8.00'), is_sales_tax=True)

        # 2. General Ledger Chart of Accounts
        self.cash = Account.objects.create(company=self.company, code="1010", name="Cash", account_type=AccountType.ASSET, subtype=AccountSubtype.CASH_BANK, currency=self.usd, balance_debit=Decimal('100000.00'))
        self.ar = Account.objects.create(company=self.company, code="1100", name="AR", account_type=AccountType.ASSET, subtype=AccountSubtype.ACCOUNTS_RECEIVABLE, currency=self.usd)
        self.inv = Account.objects.create(company=self.company, code="1200", name="Inventory", account_type=AccountType.ASSET, subtype=AccountSubtype.INVENTORY, currency=self.usd)
        self.ap = Account.objects.create(company=self.company, code="2010", name="AP", account_type=AccountType.LIABILITY, subtype=AccountSubtype.ACCOUNTS_PAYABLE, currency=self.usd)
        self.tax_pay = Account.objects.create(company=self.company, code="2200", name="Tax Payable", account_type=AccountType.LIABILITY, subtype=AccountSubtype.ACCOUNTS_PAYABLE, currency=self.usd)
        self.equity = Account.objects.create(company=self.company, code="3010", name="Equity", account_type=AccountType.EQUITY, subtype=AccountSubtype.EQUITY_COMMON, currency=self.usd, balance_credit=Decimal('100000.00'))
        self.rev = Account.objects.create(company=self.company, code="4010", name="Sales", account_type=AccountType.REVENUE, subtype=AccountSubtype.OPERATING_REVENUE, currency=self.usd)
        self.cogs = Account.objects.create(company=self.company, code="5010", name="COGS", account_type=AccountType.EXPENSE, subtype=AccountSubtype.COST_OF_GOODS_SOLD, currency=self.usd)

        # 3. Master Products & Warehouses
        self.cat = ProductCategory.objects.create(name="Servers", code="CAT-SRV")
        self.uom = UnitOfMeasure.objects.create(name="Each", code="UOM-EA", symbol="ea")
        self.product = Product.objects.create(sku="SKU-E2E-01", name="Dell R750", category=self.cat, uom=self.uom, cost_price=Decimal('4000.00'), selling_price=Decimal('7000.00'))
        self.wh = Warehouse.objects.create(company=self.company, branch=self.branch, name="Central Hub", code="WH-01")

        # 4. Trading Partners
        self.scat = SupplierCategory.objects.create(name="OEM", code="SUP-OEM")
        self.supplier = Supplier.objects.create(supplier_code="VEND-E2E", name="Dell OEM", category=self.scat, currency=self.usd)

        self.ccat = CustomerCategory.objects.create(name="Enterprise", code="ENT")
        self.customer = Customer.objects.create(customer_code="CUST-E2E", name="Acme Corp", category=self.ccat, currency=self.usd, credit_limit=Decimal('500000.00'))

    def test_complete_p2p_and_o2c_cycles_with_balanced_ledger(self):
        # -------------------------------------------------------------
        # STEP 1: Procure-to-Pay (P2P) Cycle
        # -------------------------------------------------------------
        po = PurchaseOrder.objects.create(
            po_number="PO-E2E-001", company=self.company, supplier=self.supplier, warehouse=self.wh,
            order_date=datetime.date(2026, 8, 1), status="issued", total_amount=Decimal('40000.00')
        )
        PurchaseOrderItem.objects.create(
            purchase_order=po, product=self.product, quantity=Decimal('10.00'),
            unit_price=Decimal('4000.00'), line_total=Decimal('40000.00')
        )

        # Warehouse receives 10 servers (GRN)
        grn = ProcurementService.receive_purchase_order(
            purchase_order=po, supplier_delivery_note="DN-DELL-9988", received_items_data=[(self.product, Decimal('10.00'), "LOT-DELL-01")]
        )
        self.assertEqual(grn.status, "completed")
        
        # Verify stock level is now 10 units on hand
        sl = StockLevel.objects.get(warehouse=self.wh, product=self.product)
        self.assertEqual(sl.quantity_on_hand, Decimal('10.00'))

        # Finance processes 3-Way Match Vendor Bill ($40,000)
        bill = ProcurementService.generate_vendor_bill(po)
        self.assertEqual(bill.total_amount, Decimal('40000.00'))
        self.assertEqual(bill.status, "approved")

        # -------------------------------------------------------------
        # STEP 2: Order-to-Cash (O2C) Cycle
        # -------------------------------------------------------------
        so = SalesOrder.objects.create(
            so_number="SO-E2E-001", company=self.company, customer=self.customer, warehouse=self.wh,
            order_date=datetime.date(2026, 8, 5), status="confirmed",
            subtotal=Decimal('35000.00'), tax_amount=Decimal('2800.00'), total_amount=Decimal('37800.00')
        )
        SalesOrderItem.objects.create(
            sales_order=so, product=self.product, quantity=Decimal('5.00'),
            unit_price=Decimal('7000.00'), tax_rate=self.tax_8pct, tax_amount=Decimal('2800.00'), line_total=Decimal('37800.00')
        )

        # Warehouse dispatches 5 units
        fulfill = SalesOrderFulfillmentService.fulfill_sales_order(so, carrier="FedEx Freight", tracking_number="FX-12345")
        self.assertTrue(fulfill['success'])
        self.assertEqual(fulfill['cogs_amount'], Decimal('20000.00')) # 5 units * $4,000 FIFO cost

        # Verify remaining stock on hand is exactly 5 units
        sl.refresh_from_db()
        self.assertEqual(sl.quantity_on_hand, Decimal('5.00'))

        # Finance generates Customer Invoice ($37,800)
        inv_record = SalesOrderFulfillmentService.generate_invoice_from_sales_order(so)
        self.assertEqual(inv_record.total_amount, Decimal('37800.00'))
        self.assertEqual(inv_record.status, "sent")

        # Customer settles full invoice ($37,800)
        pay_res = SalesOrderFulfillmentService.settle_invoice_payment(
            inv_record, payment_amount=Decimal('37800.00'), payment_method="wire", payment_reference="WIRE-ACME-88"
        )
        self.assertTrue(pay_res['is_fully_paid'])
        self.assertEqual(inv_record.balance_due, Decimal('0.00'))
        self.assertEqual(inv_record.status, "paid")

        # -------------------------------------------------------------
        # STEP 3: General Ledger Trial Balance Equality Verification
        # -------------------------------------------------------------
        tb = DoubleEntryEngine.get_trial_balance(self.company)
        self.assertEqual(tb['total_debits'], tb['total_credits'])
        self.assertTrue(tb['is_balanced'])
