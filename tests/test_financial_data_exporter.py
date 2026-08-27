"""
Unit Tests for apps.core.exporters.financial_data_exporter:
Tests Standard Audit File for Tax (SAF-T) export structure, COA and General Ledger turn-over.
"""

import datetime
from decimal import Decimal
from django.test import TestCase
from apps.organization.models import Company, Currency
from apps.accounting.models import Account, AccountType, AccountSubtype, JournalEntry, JournalEntryLine, EntryType
from apps.core.exporters.financial_data_exporter import FinancialAuditExporter

class FinancialDataExporterTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", tax_identifier="US-991122", base_currency=self.usd)

        self.cash = Account.objects.create(company=self.company, code="1010", name="Operating Cash", account_type=AccountType.ASSET, subtype=AccountSubtype.CASH_BANK, currency=self.usd)
        self.rev = Account.objects.create(company=self.company, code="4010", name="Software Sales", account_type=AccountType.REVENUE, subtype=AccountSubtype.OPERATING_REVENUE, currency=self.usd)

        # Balanced Journal Entry ($10,000)
        jv = JournalEntry.objects.create(
            company=self.company, entry_number="JV-SAFT-01", entry_date=datetime.date(2026, 8, 1),
            entry_type=EntryType.GENERAL, is_posted=True, is_balanced=True, total_debit=Decimal('10000.00'), total_credit=Decimal('10000.00')
        )
        JournalEntryLine.objects.create(journal_entry=jv, account=self.cash, debit_amount=Decimal('10000.00'), credit_amount=Decimal('0.00'))
        JournalEntryLine.objects.create(journal_entry=jv, account=self.rev, debit_amount=Decimal('0.00'), credit_amount=Decimal('10000.00'))

    def test_saft_export_structure(self):
        package = FinancialAuditExporter.generate_saft_audit_package_json(
            self.company,
            start_date=datetime.date(2026, 1, 1),
            end_date=datetime.date(2026, 12, 31)
        )

        self.assertEqual(package['header']['company_name'], "Nexus Enterprise Corp")
        self.assertIn('master_files', package)
        self.assertEqual(package['general_ledger_entries']['total_transactions_count'], 1)
        self.assertTrue(package['general_ledger_entries']['is_balanced'])
