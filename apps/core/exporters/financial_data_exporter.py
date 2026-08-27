"""
Nexus ERP - Financial Data Exporter & SAF-T Standard Audit File Generator
Exports General Ledger, Chart of Accounts, and Trial Balances into standardized
OECD Standard Audit File for Tax (SAF-T) XML structures and JSON audit payloads.
"""

from decimal import Decimal
import datetime
from apps.organization.models import Company
from apps.accounting.models import Account, JournalEntry, JournalEntryLine

class FinancialAuditExporter:
    """
    Generates standardized audit export files for tax authorities and external CPA auditors.
    """

    @classmethod
    def generate_saft_audit_package_json(cls, company: Company, start_date: datetime.date, end_date: datetime.date) -> dict:
        """
        Builds structured audit dictionary according to OECD SAF-T guidelines.
        """
        accounts = Account.objects.filter(company=company)
        journals = JournalEntry.objects.prefetch_related('lines__account').filter(
            company=company,
            entry_date__gte=start_date,
            entry_date__lte=end_date,
            is_posted=True
        )

        header = {
            'audit_file_version': 'SAF-T 2.0',
            'company_name': company.name,
            'tax_identifier': company.tax_identifier,
            'currency_code': company.base_currency.code if company.base_currency else 'USD',
            'period_start': str(start_date),
            'period_end': str(end_date),
            'export_timestamp': datetime.datetime.now().isoformat(),
        }

        # Master Chart of Accounts
        coa_records = []
        for a in accounts:
            coa_records.append({
                'account_id': a.code,
                'account_description': a.name,
                'standard_account_type': a.account_type,
                'opening_debit_balance': str(a.balance_debit),
                'opening_credit_balance': str(a.balance_credit),
            })

        # General Ledger Transactions
        transaction_records = []
        total_debit_turnover = Decimal('0.00')
        total_credit_turnover = Decimal('0.00')

        for j in journals:
            lines = []
            for ln in j.lines.all():
                total_debit_turnover += ln.debit_amount
                total_credit_turnover += ln.credit_amount
                lines.append({
                    'account_id': ln.account.code,
                    'debit_amount': str(ln.debit_amount),
                    'credit_amount': str(ln.credit_amount),
                    'description': ln.description,
                    'partner_name': ln.partner_name
                })

            transaction_records.append({
                'transaction_id': j.entry_number,
                'transaction_date': str(j.entry_date),
                'transaction_type': j.entry_type,
                'reference_doc': j.reference_document,
                'lines_count': len(lines),
                'lines': lines
            })

        return {
            'header': header,
            'master_files': {
                'chart_of_accounts': coa_records,
            },
            'general_ledger_entries': {
                'total_transactions_count': len(transaction_records),
                'total_debit_turnover': str(total_debit_turnover),
                'total_credit_turnover': str(total_credit_turnover),
                'is_balanced': total_debit_turnover == total_credit_turnover,
                'transactions': transaction_records
            }
        }
