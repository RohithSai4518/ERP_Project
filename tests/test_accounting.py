"""
Unit Tests for apps.accounting:
Chart of Accounts, Double-Entry Journal Engine, Trial Balance, P&L, Balance Sheet, and Ratios.
"""

import datetime
from decimal import Decimal
from django.test import TestCase
from django.core.exceptions import ValidationError
from apps.accounts.models import User
from apps.organization.models import Company, Currency
from apps.accounting.models import Account, AccountType, AccountSubtype, JournalEntry, JournalEntryLine, EntryType
from apps.accounting.services import DoubleEntryEngine
from apps.accounting.financial_ratios import FinancialRatiosEngine

class AccountingTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)
        self.user = User.objects.create_user(username="accountant", email="acct@nexus.internal")

        # Basic COA
        self.cash = Account.objects.create(company=self.company, code="1010", name="Operating Cash", account_type=AccountType.ASSET, subtype=AccountSubtype.CASH_BANK, currency=self.usd)
        self.capital = Account.objects.create(company=self.company, code="3010", name="Share Capital", account_type=AccountType.EQUITY, subtype=AccountSubtype.EQUITY_COMMON, currency=self.usd)
        self.revenue = Account.objects.create(company=self.company, code="4010", name="Sales Revenue", account_type=AccountType.REVENUE, subtype=AccountSubtype.OPERATING_REVENUE, currency=self.usd)
        self.ar = Account.objects.create(company=self.company, code="1100", name="Accounts Receivable", account_type=AccountType.ASSET, subtype=AccountSubtype.ACCOUNTS_RECEIVABLE, currency=self.usd)

    def test_double_entry_engine_balanced_voucher(self):
        lines_data = [
            (self.cash, Decimal('50000.00'), Decimal('0.00'), "Capital Investment", ""),
            (self.capital, Decimal('0.00'), Decimal('50000.00'), "Common Stock Issuance", ""),
        ]

        jv = DoubleEntryEngine.create_journal_entry(
            company=self.company,
            entry_type=EntryType.OPENING,
            entry_date=datetime.date(2026, 1, 1),
            reference_doc="INIT-CAPITAL",
            lines_data=lines_data,
            user=self.user
        )

        self.assertTrue(jv.is_posted)
        self.assertTrue(jv.is_balanced)
        self.assertEqual(jv.total_debit, Decimal('50000.00'))
        self.assertEqual(jv.total_credit, Decimal('50000.00'))

        self.cash.refresh_from_db()
        self.capital.refresh_from_db()
        self.assertEqual(self.cash.net_balance, Decimal('50000.00'))
        self.assertEqual(self.capital.net_balance, Decimal('50000.00'))

    def test_unbalanced_journal_entry_raises_validation_error(self):
        # Debit $100, Credit $50 -> Unbalanced
        lines_data = [
            (self.cash, Decimal('100.00'), Decimal('0.00'), "Cash", ""),
            (self.capital, Decimal('0.00'), Decimal('50.00'), "Capital", ""),
        ]

        with self.assertRaises(ValidationError):
            DoubleEntryEngine.create_journal_entry(
                company=self.company,
                entry_type=EntryType.MANUAL,
                entry_date=datetime.date(2026, 8, 1),
                reference_doc="UNBALANCED",
                lines_data=lines_data,
                user=self.user
            )

    def test_financial_statements_generation(self):
        # Post initial capital $50,000
        DoubleEntryEngine.create_journal_entry(
            self.company, EntryType.OPENING, datetime.date(2026, 1, 1), "INIT",
            [(self.cash, Decimal('50000.00'), Decimal('0.00'), "Cash", ""), (self.capital, Decimal('0.00'), Decimal('50000.00'), "Cap", "")],
            self.user
        )
        # Post sale $10,000 to AR
        DoubleEntryEngine.create_journal_entry(
            self.company, EntryType.SALES, datetime.date(2026, 8, 1), "INV-1",
            [(self.ar, Decimal('10000.00'), Decimal('0.00'), "AR", "Client"), (self.revenue, Decimal('0.00'), Decimal('10000.00'), "Rev", "")],
            self.user
        )

        tb = DoubleEntryEngine.get_trial_balance(self.company)
        self.assertTrue(tb['is_balanced'])
        self.assertEqual(tb['total_debit'], Decimal('60000.00'))
        self.assertEqual(tb['total_credit'], Decimal('60000.00'))

        pnl = DoubleEntryEngine.get_income_statement(self.company)
        self.assertEqual(pnl['total_revenue'], Decimal('10000.00'))
        self.assertEqual(pnl['net_income'], Decimal('10000.00'))

        bs = DoubleEntryEngine.get_balance_sheet(self.company)
        self.assertEqual(bs['total_assets'], Decimal('60000.00'))
