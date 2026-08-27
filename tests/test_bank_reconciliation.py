"""
Unit Tests for apps.accounting.bank_reconciliation:
Tests Automated Bank Statement Matching, Reconciliation Variances, and Clearing Audits.
"""

from decimal import Decimal
from django.test import TestCase
from apps.accounts.models import User
from apps.organization.models import Company, Currency
from apps.accounting.models import Account, AccountType, AccountSubtype, BankAccount, JournalEntry, JournalEntryLine, EntryType
from apps.accounting.bank_reconciliation import BankReconciliationEngine, BankStatementLine

class BankReconciliationTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)
        self.user = User.objects.create_user(username="treasurer", email="treasury@nexus.internal")

        self.cash_acct = Account.objects.create(
            company=self.company,
            code="1020",
            name="Chase Checking",
            account_type=AccountType.ASSET,
            subtype=AccountSubtype.CASH_BANK,
            currency=self.usd
        )
        self.bank_acct = BankAccount.objects.create(
            company=self.company,
            bank_name="JPMorgan Chase",
            account_number="CHASE-9999",
            ledger_account=self.cash_acct,
            currency=self.usd,
            current_balance=Decimal('10000.00')
        )

        # Post a $5,000 deposit to GL
        jv = JournalEntry.objects.create(
            company=self.company,
            entry_number="JV-REC-01",
            entry_type=EntryType.BANK,
            reference_document="WIRE-8812",
            is_posted=True,
            is_balanced=True,
            total_debit=Decimal('5000.00'),
            total_credit=Decimal('5000.00')
        )
        JournalEntryLine.objects.create(journal_entry=jv, account=self.cash_acct, debit_amount=Decimal('5000.00'), credit_amount=Decimal('0.00'))
        self.cash_acct.balance_debit = Decimal('5000.00')
        self.cash_acct.save()

    def test_bank_statement_matching(self):
        feed = [
            BankStatementLine(
                transaction_date="2026-08-01",
                reference_id="WIRE-8812",
                description="Incoming Customer Wire",
                amount=Decimal('5000.00'),
                bank_balance=Decimal('5000.00')
            )
        ]

        res = BankReconciliationEngine.match_statement_lines(self.bank_acct, feed)
        self.assertEqual(res['matched_count'], 1)
        self.assertEqual(res['unmatched_bank_count'], 0)
        self.assertEqual(res['unmatched_gl_count'], 0)
        self.assertTrue(res['is_fully_reconciled'])
