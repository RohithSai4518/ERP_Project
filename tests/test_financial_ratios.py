"""
Unit Tests for apps.accounting.financial_ratios:
Tests Liquidity, Profitability, Solvency, and Working Capital Ratios.
"""

from decimal import Decimal
from django.test import TestCase
from apps.organization.models import Company, Currency
from apps.accounting.models import Account, AccountType, AccountSubtype, JournalEntry, EntryType
from apps.accounting.services import DoubleEntryEngine
from apps.accounting.financial_ratios import FinancialRatiosEngine

class FinancialRatiosTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)

        # Setup Accounts
        self.cash = Account.objects.create(company=self.company, code="1010", name="Cash", account_type=AccountType.ASSET, subtype=AccountSubtype.CASH_BANK, currency=self.usd, balance_debit=Decimal('50000.00'))
        self.ar = Account.objects.create(company=self.company, code="1100", name="AR", account_type=AccountType.ASSET, subtype=AccountSubtype.ACCOUNTS_RECEIVABLE, currency=self.usd, balance_debit=Decimal('20000.00'))
        self.inv = Account.objects.create(company=self.company, code="1200", name="Inventory", account_type=AccountType.ASSET, subtype=AccountSubtype.INVENTORY, currency=self.usd, balance_debit=Decimal('30000.00'))
        self.ap = Account.objects.create(company=self.company, code="2010", name="AP", account_type=AccountType.LIABILITY, subtype=AccountSubtype.ACCOUNTS_PAYABLE, currency=self.usd, balance_credit=Decimal('25000.00'))
        self.equity = Account.objects.create(company=self.company, code="3010", name="Capital", account_type=AccountType.EQUITY, subtype=AccountSubtype.EQUITY_COMMON, currency=self.usd, balance_credit=Decimal('75000.00'))
        self.rev = Account.objects.create(company=self.company, code="4010", name="Sales", account_type=AccountType.REVENUE, subtype=AccountSubtype.OPERATING_REVENUE, currency=self.usd, balance_credit=Decimal('100000.00'))
        self.cogs = Account.objects.create(company=self.company, code="5010", name="COGS", account_type=AccountType.EXPENSE, subtype=AccountSubtype.COST_OF_GOODS_SOLD, currency=self.usd, balance_debit=Decimal('60000.00'))
        self.opex = Account.objects.create(company=self.company, code="6010", name="Salaries", account_type=AccountType.EXPENSE, subtype=AccountSubtype.OPERATING_EXPENSE, currency=self.usd, balance_debit=Decimal('20000.00'))

    def test_ratios_computation(self):
        ratios = FinancialRatiosEngine.compute_all_ratios(self.company)
        
        # Current Assets = 50k + 20k + 30k = 100k
        # Current Liabilities = 25k
        # Current Ratio = 100k / 25k = 4.0
        self.assertEqual(ratios['liquidity']['current_ratio'], Decimal('4.00'))

        # Quick Ratio = (50k + 20k) / 25k = 70k / 25k = 2.80
        self.assertEqual(ratios['liquidity']['quick_ratio'], Decimal('2.80'))

        # Working Capital = 100k - 25k = 75k
        self.assertEqual(ratios['liquidity']['working_capital'], Decimal('75000.00'))

        # Gross Margin = (100k - 60k) / 100k = 40.0%
        self.assertEqual(ratios['profitability']['gross_margin_percent'], Decimal('40.00'))

        # Net Margin = (100k - 60k - 20k) / 100k = 20.0%
        self.assertEqual(ratios['profitability']['net_profit_margin_percent'], Decimal('20.00'))
