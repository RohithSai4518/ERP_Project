"""
Unit Tests for Database Query Benchmarks & Performance Limits:
Validates that critical ERP views execute within strict database query count bounds
and do not suffer from N+1 relationship query degradation.
"""

from decimal import Decimal
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.db import connection
from apps.organization.models import Company, Branch, Currency
from apps.products.models import ProductCategory, UnitOfMeasure, Product
from apps.inventory.models import Warehouse, StockLevel
from apps.crm.models import CustomerCategory, Customer
from apps.sales.models import SalesOrder, SalesOrderItem, CustomerInvoice
from apps.accounting.models import Account, AccountType, AccountSubtype, JournalEntry, JournalEntryLine, EntryType
from apps.accounting.services import DoubleEntryEngine

class PerformanceBenchmarksTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)
        self.branch = Branch.objects.create(company=self.company, name="HQ", code="BR-01", city="NY", country="USA")
        self.wh = Warehouse.objects.create(company=self.company, branch=self.branch, name="Main Hub", code="WH-01")

        self.cat = ProductCategory.objects.create(name="Hardware", code="CAT-HW")
        self.uom = UnitOfMeasure.objects.create(name="Each", code="UOM-EA", symbol="ea")

        # Create 50 products and stock levels
        self.products = []
        for i in range(50):
            p = Product.objects.create(
                sku=f"SKU-PERF-{i:03d}",
                name=f"Enterprise Component {i}",
                category=self.cat,
                uom=self.uom,
                cost_price=Decimal('100.00'),
                selling_price=Decimal('200.00')
            )
            StockLevel.objects.create(warehouse=self.wh, product=p, quantity_on_hand=Decimal('25.00'))
            self.products.append(p)

        # Setup General Ledger Accounts
        self.cash = Account.objects.create(company=self.company, code="1010", name="Cash", account_type=AccountType.ASSET, subtype=AccountSubtype.CASH_BANK, currency=self.usd)
        self.rev = Account.objects.create(company=self.company, code="4010", name="Revenue", account_type=AccountType.REVENUE, subtype=AccountSubtype.OPERATING_REVENUE, currency=self.usd)

        # Create 20 balanced journal entries
        for j in range(20):
            jv = JournalEntry.objects.create(
                company=self.company,
                entry_number=f"JV-PERF-{j:03d}",
                entry_type=EntryType.GENERAL,
                is_posted=True,
                is_balanced=True,
                total_debit=Decimal('1000.00'),
                total_credit=Decimal('1000.00')
            )
            JournalEntryLine.objects.create(journal_entry=jv, account=self.cash, debit_amount=Decimal('1000.00'), credit_amount=Decimal('0.00'))
            JournalEntryLine.objects.create(journal_entry=jv, account=self.rev, debit_amount=Decimal('0.00'), credit_amount=Decimal('1000.00'))

    def test_trial_balance_query_efficiency(self):
        """Asserts that generating Trial Balance takes a fixed, small number of database queries."""
        with CaptureQueriesContext(connection) as ctx:
            tb = DoubleEntryEngine.get_trial_balance(self.company)
            self.assertTrue(tb['is_balanced'])
        
        # Should execute in under 10 queries regardless of line count
        self.assertLessEqual(len(ctx.captured_queries), 10, f"Too many queries executed: {len(ctx.captured_queries)}")

    def test_product_catalog_listing_query_efficiency(self):
        """Asserts that listing catalog products with select_related executes in a single SQL query."""
        with CaptureQueriesContext(connection) as ctx:
            items = list(Product.objects.select_related('category', 'uom').all())
            self.assertEqual(len(items), 50)
            # Access related attributes to ensure no deferred N+1 queries
            names = [f"{p.name} ({p.category.name if p.category else ''}) [{p.uom.name if p.uom else ''}]" for p in items]
            self.assertEqual(len(names), 50)

        self.assertLessEqual(len(ctx.captured_queries), 2)
