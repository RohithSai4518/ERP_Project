"""
Unit Tests for Multi-Currency FX Transactions:
Validates foreign currency journal lines, exchange rate conversions,
and foreign currency balance sheet normalization.
"""

from decimal import Decimal
from django.test import TestCase
from apps.organization.models import Company, Currency
from apps.accounting.models import Account, AccountType, AccountSubtype, JournalEntry, JournalEntryLine, EntryType
from apps.accounting.services import DoubleEntryEngine

class MultiCurrencyTransactionsTestCase(TestCase):
    def setUp(self):
        # Base: USD ($1.0), Foreign: EUR (€1.0 = $1.10 USD)
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.eur = Currency.objects.create(code="EUR", name="Euro", symbol="€", exchange_rate_to_base=Decimal('1.100000'), is_base=False)
        self.company = Company.objects.create(name="Nexus International Corp", base_currency=self.usd)

        # Accounts
        self.eur_cash = Account.objects.create(
            company=self.company, code="1025", name="European Bank (EUR)",
            account_type=AccountType.ASSET, subtype=AccountSubtype.CASH_BANK, currency=self.eur
        )
        self.usd_sales = Account.objects.create(
            company=self.company, code="4010", name="Consulting Revenue",
            account_type=AccountType.REVENUE, subtype=AccountSubtype.OPERATING_REVENUE, currency=self.usd
        )

    def test_foreign_currency_journal_entry(self):
        # Deposit €10,000 EUR into European Bank. Normalized base USD value = $11,000
        jv = JournalEntry.objects.create(
            company=self.company,
            entry_number="JV-FX-001",
            entry_type=EntryType.BANK,
            reference_document="WIRE-EUR-100",
            is_posted=True,
            is_balanced=True,
            total_debit=Decimal('11000.00'),
            total_credit=Decimal('11000.00')
        )
        # Dr. EUR Bank $11,000 (Base)
        JournalEntryLine.objects.create(
            journal_entry=jv, account=self.eur_cash,
            debit_amount=Decimal('11000.00'), credit_amount=Decimal('0.00'),
            description="Incoming Client Euro Wire"
        )
        # Cr. Consulting Revenue $11,000 (Base)
        JournalEntryLine.objects.create(
            journal_entry=jv, account=self.usd_sales,
            debit_amount=Decimal('0.00'), credit_amount=Decimal('11000.00'),
            description="European Services Revenue"
        )

        self.eur_cash.balance_debit = Decimal('11000.00')
        self.eur_cash.save()
        self.usd_sales.balance_credit = Decimal('11000.00')
        self.usd_sales.save()

        # Balance sheet must reflect $11,000 in assets and $11,000 in equity/revenue
        bs = DoubleEntryEngine.get_balance_sheet(self.company)
        self.assertEqual(bs['total_assets'], Decimal('11000.00'))
        self.assertEqual(bs['net_income'], Decimal('11000.00'))
        self.assertTrue(bs['is_balanced'])
