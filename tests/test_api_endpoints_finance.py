"""
API Integration Tests: Finance, General Ledger & Invoices Endpoints
Tests REST API endpoints for Chart of Accounts, Invoices, and Journal Vouchers.
"""

import datetime
from decimal import Decimal
from django.test import TestCase
from django.test.client import Client
from apps.accounts.models import User
from apps.organization.models import Company, Currency
from apps.accounting.models import Account, AccountType, AccountSubtype, JournalEntry, EntryType
from apps.crm.models import CustomerCategory, Customer
from apps.sales.models import CustomerInvoice

class APIFinanceEndpointsTestCase(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="api_fin_user", email="fin_api@nexus.internal")
        self.client.force_login(self.user)

        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)

        self.cash = Account.objects.create(company=self.company, code="1010", name="Operating Cash", account_type=AccountType.ASSET, subtype=AccountSubtype.CASH_BANK, currency=self.usd)
        
        self.cat = CustomerCategory.objects.create(name="Enterprise", code="ENT")
        self.cust = Customer.objects.create(customer_code="CUST-FIN-01", name="Global Defense", category=self.cat, currency=self.usd)

        self.inv = CustomerInvoice.objects.create(
            company=self.company, invoice_number="INV-API-001", customer=self.cust,
            invoice_date=datetime.date(2026, 8, 1), due_date=datetime.date(2026, 8, 31),
            total_amount=Decimal('5000.00'), status="sent"
        )

    def test_get_accounts_api(self):
        resp = self.client.get('/api/v1/accounts/')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertGreaterEqual(len(data), 1)
        self.assertEqual(data[0]['code'], "1010")

    def test_get_invoices_api(self):
        resp = self.client.get('/api/v1/invoices/')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data[0]['invoice_number'], "INV-API-001")
        self.assertEqual(data[0]['total_amount'], "5000.00")
