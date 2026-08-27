"""
Unit Tests for Financial Reporting & Balance Sheet Equilibrium:
Validates that generated Income Statements and Balance Sheets accurately calculate
Gross Profit, Operating Income, Net Income, and Total Assets == Total Liabilities + Equity.
"""

from decimal import Decimal
from django.test import TestCase
from apps.organization.models import Company, Currency
from apps.accounting.models import Account, AccountType, AccountSubtype, JournalEntry, JournalEntryLine, EntryType
from apps.accounting.services import DoubleEntryEngine

class ReportingFinancialStatementsTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)

        # Accounts Setup
        self.cash = Account.objects.create(company=self.company, code="1010", name="Cash", account_type=AccountType.ASSET, subtype=AccountSubtype.CASH_BANK, currency=self.usd, balance_debit=Decimal('150000.00'))
        self.ap = Account.objects.create(company=self.company, code="2010", name="AP", account_type=AccountType.LIABILITY, subtype=AccountSubtype.ACCOUNTS_PAYABLE, currency=self.usd, balance_credit=Decimal('50000.00'))
        self.equity = Account.objects.create(company=self.company, code="3010", name="Common Stock", account_type=AccountType.EQUITY, subtype=AccountSubtype.EQUITY_COMMON, currency=self.usd, balance_credit=Decimal('50000.00'))
        self.rev = Account.objects.create(company=self.company, code="4010", name="Sales", account_type=AccountType.REVENUE, subtype=AccountSubtype.OPERATING_REVENUE, currency=self.usd, balance_credit=Decimal('100000.00'))
        self.cogs = Account.objects.create(company=self.company, code="5010", name="COGS", account_type=AccountType.EXPENSE, subtype=AccountSubtype.COST_OF_GOODS_SOLD, currency=self.usd, balance_debit=Decimal('40000.00'))
        self.opex = Account.objects.create(company=self.company, code="6010", name="Rent", account_type=AccountType.EXPENSE, subtype=AccountSubtype.OPERATING_EXPENSE, currency=self.usd, balance_debit=Decimal('10000.00'))

    def test_income_statement_and_balance_sheet_equilibrium(self):
        # 1. Income Statement Verification
        # Revenue = 100k, COGS = 40k -> Gross Profit = 60k
        # OPEX = 10k -> Net Income = 50k
        pnl = DoubleEntryEngine.get_income_statement(self.company)
        self.assertEqual(pnl['total_revenue'], Decimal('100000.00'))
        self.assertEqual(pnl['gross_profit'], Decimal('60000.00'))
        self.assertEqual(pnl['net_income'], Decimal('50000.00'))

        # 2. Balance Sheet Verification
        # Total Assets = 150k (Cash)
        # Total Liabilities = 50k (AP)
        # Total Equity = 50k (Common Stock) + 50k (Current Net Income) = 100k
        # Total Liabilities + Equity = 50k + 100k = 150k == Total Assets!
        bs = DoubleEntryEngine.get_balance_sheet(self.company)
        self.assertEqual(bs['total_assets'], Decimal('150000.00'))
        self.assertEqual(bs['total_liabilities'], Decimal('50000.00'))
        self.assertEqual(bs['total_equity'], Decimal('100000.00'))
        self.assertTrue(bs['is_balanced'])
