from decimal import Decimal
from datetime import date
from django.db import transaction
from django.utils import timezone
from apps.core.services import NumberingSequenceService
from apps.organization.models import Company, FiscalYear, AccountingPeriod
from .models import (
    Account, AccountType, AccountSubtype,
    JournalEntry, JournalEntryLine, JournalEntryStatus, JournalEntryType,
    BankAccount
)

class DoubleEntryEngine:
    """
    Precision double-entry bookkeeping engine enforcing fundamental accounting rules:
    Total Debits == Total Credits, Account Balance updates, and Financial Statement generation.
    """

    STANDARD_COA = [
        # ASSETS (1xxx)
        ('1010', 'Operating Bank Account - Main', AccountType.ASSET, AccountSubtype.CASH_BANK, True),
        ('1020', 'Payroll Bank Account', AccountType.ASSET, AccountSubtype.CASH_BANK, True),
        ('1030', 'Petty Cash', AccountType.ASSET, AccountSubtype.CASH_BANK, True),
        ('1200', 'Accounts Receivable (A/R)', AccountType.ASSET, AccountSubtype.ACCOUNTS_RECEIVABLE, True),
        ('1300', 'Inventory Asset', AccountType.ASSET, AccountSubtype.INVENTORY, True),
        ('1400', 'Prepaid Expenses', AccountType.ASSET, AccountSubtype.CURRENT_ASSET, False),
        ('1500', 'Office & IT Equipment', AccountType.ASSET, AccountSubtype.FIXED_ASSET, False),
        ('1510', 'Machinery & Furniture', AccountType.ASSET, AccountSubtype.FIXED_ASSET, False),
        ('1590', 'Accumulated Depreciation', AccountType.ASSET, AccountSubtype.ACCUMULATED_DEPRECIATION, False),

        # LIABILITIES (2xxx)
        ('2010', 'Accounts Payable (A/P)', AccountType.LIABILITY, AccountSubtype.ACCOUNTS_PAYABLE, True),
        ('2100', 'Sales Tax (VAT/GST) Payable', AccountType.LIABILITY, AccountSubtype.TAX_PAYABLE, True),
        ('2110', 'Payroll Tax (PAYE) Withholding', AccountType.LIABILITY, AccountSubtype.TAX_PAYABLE, True),
        ('2120', 'Accrued Payroll & Benefits', AccountType.LIABILITY, AccountSubtype.CURRENT_LIABILITY, True),
        ('2500', 'Commercial Bank Loan', AccountType.LIABILITY, AccountSubtype.LONG_TERM_LIABILITY, False),

        # EQUITY (3xxx)
        ('3010', 'Common Stock / Contributed Capital', AccountType.EQUITY, AccountSubtype.OWNER_EQUITY, False),
        ('3200', 'Retained Earnings', AccountType.EQUITY, AccountSubtype.RETAINED_EARNINGS, False),

        # REVENUE (4xxx)
        ('4010', 'Product Sales Revenue', AccountType.REVENUE, AccountSubtype.SALES_REVENUE, False),
        ('4020', 'Service & Support Revenue', AccountType.REVENUE, AccountSubtype.SERVICE_REVENUE, False),
        ('4900', 'Interest & Other Income', AccountType.REVENUE, AccountSubtype.OTHER_INCOME, False),

        # COST OF SALES / EXPENSES (5xxx & 6xxx)
        ('5010', 'Cost of Goods Sold (COGS)', AccountType.EXPENSE, AccountSubtype.COST_OF_GOODS_SOLD, False),
        ('6010', 'Salaries & Wages Expense', AccountType.EXPENSE, AccountSubtype.PAYROLL_EXPENSE, False),
        ('6020', 'Employee Health & Benefits', AccountType.EXPENSE, AccountSubtype.PAYROLL_EXPENSE, False),
        ('6100', 'Facility Rent Expense', AccountType.EXPENSE, AccountSubtype.RENT_UTILITIES, False),
        ('6150', 'Utilities & Electricity', AccountType.EXPENSE, AccountSubtype.RENT_UTILITIES, False),
        ('6200', 'Marketing & Advertising', AccountType.EXPENSE, AccountSubtype.MARKETING_EXPENSE, False),
        ('6300', 'Travel & Client Entertainment', AccountType.EXPENSE, AccountSubtype.OPERATING_EXPENSE, False),
        ('6400', 'Depreciation Expense', AccountType.EXPENSE, AccountSubtype.DEPRECIATION_EXPENSE, False),
        ('6500', 'Office Supplies & Software Subscriptions', AccountType.EXPENSE, AccountSubtype.OPERATING_EXPENSE, False),
        ('6900', 'Bank & Merchant Processing Fees', AccountType.EXPENSE, AccountSubtype.OPERATING_EXPENSE, False),
    ]

    @classmethod
    def setup_chart_of_accounts(cls, company: Company):
        """Initializes standard master chart of accounts for a company."""
        for code, name, acct_type, subtype, is_rec in cls.STANDARD_COA:
            Account.objects.get_or_create(
                company=company,
                code=code,
                defaults={
                    'name': name,
                    'account_type': acct_type,
                    'subtype': subtype,
                    'is_reconcilable': is_rec,
                    'is_system_account': True,
                    'is_active': True,
                }
            )

        # Create Default Bank Account linked to 1010
        cash_account = Account.objects.filter(company=company, code='1010').first()
        if cash_account:
            BankAccount.objects.get_or_create(
                company=company,
                ledger_account=cash_account,
                defaults={
                    'bank_name': 'Silicon Valley Commercial Bank',
                    'account_number': '9876543210',
                    'routing_code': '121000358',
                    'currency': company.currency,
                    'current_balance': Decimal('100000.00'),
                }
            )

    @classmethod
    @transaction.atomic
    def post_journal_entry(cls, company: Company, entry_date: date, lines_data: list[dict], entry_type: str = JournalEntryType.GENERAL, reference_doc: str = '', user=None, notes: str = '') -> JournalEntry:
        """
        Creates and posts a balanced journal entry, locking affected accounts and updating running balances.
        Each item in lines_data: {'account': Account, 'debit': Decimal, 'credit': Decimal, 'description': str, 'partner_name': str}
        """
        total_debit = Decimal('0.00')
        total_credit = Decimal('0.00')

        for line in lines_data:
            total_debit += Decimal(str(line.get('debit', '0.00')))
            total_credit += Decimal(str(line.get('credit', '0.00')))

        total_debit = total_debit.quantize(Decimal('0.01'))
        total_credit = total_credit.quantize(Decimal('0.01'))

        # STRICT VALIDATION: Debit must equal Credit and be strictly positive
        if total_debit != total_credit:
            raise ValueError(f"Journal Entry is out of balance! Total Debits (${total_debit:,.2f}) != Total Credits (${total_credit:,.2f})")
        if total_debit <= Decimal('0.00'):
            raise ValueError("Journal Entry transaction amount must be greater than zero.")

        # Find or create fiscal year
        fy = FiscalYear.objects.filter(
            company=company,
            start_date__lte=entry_date,
            end_date__gte=entry_date
        ).first()

        if not fy:
            fy, _ = FiscalYear.objects.get_or_create(
                company=company,
                code=f"FY-{entry_date.year}",
                defaults={
                    'name': f"Fiscal Year {entry_date.year}",
                    'start_date': date(entry_date.year, 1, 1),
                    'end_date': date(entry_date.year, 12, 31),
                    'is_current': True
                }
            )

        period = AccountingPeriod.objects.filter(
            fiscal_year=fy,
            start_date__lte=entry_date,
            end_date__gte=entry_date
        ).first()

        entry_number = NumberingSequenceService.generate_next_code('journal_entry', custom_prefix='JV-')

        jv = JournalEntry.objects.create(
            entry_number=entry_number,
            company=company,
            fiscal_year=fy,
            accounting_period=period,
            entry_date=entry_date,
            entry_type=entry_type,
            reference_document=reference_doc,
            status=JournalEntryStatus.POSTED,
            total_debit=total_debit,
            total_credit=total_credit,
            posted_by=user,
            posted_at=timezone.now(),
            notes=notes
        )

        for line in lines_data:
            acct = line['account']
            dr = Decimal(str(line.get('debit', '0.00'))).quantize(Decimal('0.01'))
            cr = Decimal(str(line.get('credit', '0.00'))).quantize(Decimal('0.01'))

            JournalEntryLine.objects.create(
                journal_entry=jv,
                account=acct,
                description=line.get('description', ''),
                debit_amount=dr,
                credit_amount=cr,
                partner_name=line.get('partner_name', '')
            )

            # Update account running balances with lock
            account_locked = Account.objects.select_for_update().get(id=acct.id)
            account_locked.balance_debit += dr
            account_locked.balance_credit += cr
            account_locked.save(update_fields=['balance_debit', 'balance_credit', 'updated_at'])

        return jv

    @classmethod
    def get_trial_balance(cls, company: Company, as_of_date: date = None) -> dict:
        """
        Generates Trial Balance verifying debit/credit equality across all accounts.
        """
        accounts = Account.objects.filter(company=company, is_active=True).order_by('code')
        trial_lines = []
        total_dr = Decimal('0.00')
        total_cr = Decimal('0.00')

        for acct in accounts:
            net_bal = acct.net_balance
            if net_bal != Decimal('0.00') or acct.balance_debit > 0 or acct.balance_credit > 0:
                if acct.account_type in (AccountType.ASSET, AccountType.EXPENSE):
                    dr_val = max(Decimal('0.00'), net_bal)
                    cr_val = max(Decimal('0.00'), -net_bal)
                else:
                    dr_val = max(Decimal('0.00'), -net_bal)
                    cr_val = max(Decimal('0.00'), net_bal)

                trial_lines.append({
                    'code': acct.code,
                    'name': acct.name,
                    'type': acct.get_account_type_display(),
                    'debit': dr_val,
                    'credit': cr_val,
                })
                total_dr += dr_val
                total_cr += cr_val

        return {
            'as_of_date': as_of_date or timezone.now().date(),
            'lines': trial_lines,
            'total_debit': total_dr,
            'total_credit': total_cr,
            'is_balanced': total_dr == total_cr
        }

    @classmethod
    def get_income_statement(cls, company: Company, start_date: date = None, end_date: date = None) -> dict:
        """
        Generates Profit & Loss / Income Statement:
        Revenues - COGS = Gross Profit - Operating Expenses = Net Income.
        """
        accounts = Account.objects.filter(company=company, is_active=True)

        revenue_lines = []
        cogs_lines = []
        expense_lines = []

        total_revenue = Decimal('0.00')
        total_cogs = Decimal('0.00')
        total_expenses = Decimal('0.00')

        for acct in accounts:
            bal = acct.net_balance
            if acct.account_type == AccountType.REVENUE and bal > Decimal('0.00'):
                revenue_lines.append({'code': acct.code, 'name': acct.name, 'amount': bal})
                total_revenue += bal
            elif acct.subtype == AccountSubtype.COST_OF_GOODS_SOLD and bal > Decimal('0.00'):
                cogs_lines.append({'code': acct.code, 'name': acct.name, 'amount': bal})
                total_cogs += bal
            elif acct.account_type == AccountType.EXPENSE and acct.subtype != AccountSubtype.COST_OF_GOODS_SOLD and bal > Decimal('0.00'):
                expense_lines.append({'code': acct.code, 'name': acct.name, 'amount': bal})
                total_expenses += bal

        gross_profit = total_revenue - total_cogs
        net_income = gross_profit - total_expenses

        return {
            'revenues': revenue_lines,
            'total_revenue': total_revenue,
            'cogs': cogs_lines,
            'total_cogs': total_cogs,
            'gross_profit': gross_profit,
            'expenses': expense_lines,
            'total_expenses': total_expenses,
            'net_income': net_income,
        }

    @classmethod
    def get_balance_sheet(cls, company: Company, as_of_date: date = None) -> dict:
        """
        Generates Balance Sheet statement:
        Assets = Liabilities + Equity (including Net Profit).
        """
        accounts = Account.objects.filter(company=company, is_active=True)

        asset_lines = []
        liability_lines = []
        equity_lines = []

        total_assets = Decimal('0.00')
        total_liabilities = Decimal('0.00')
        total_equity = Decimal('0.00')

        for acct in accounts:
            bal = acct.net_balance
            if acct.account_type == AccountType.ASSET and bal != Decimal('0.00'):
                asset_lines.append({'code': acct.code, 'name': acct.name, 'amount': bal})
                total_assets += bal
            elif acct.account_type == AccountType.LIABILITY and bal != Decimal('0.00'):
                liability_lines.append({'code': acct.code, 'name': acct.name, 'amount': bal})
                total_liabilities += bal
            elif acct.account_type == AccountType.EQUITY and bal != Decimal('0.00'):
                equity_lines.append({'code': acct.code, 'name': acct.name, 'amount': bal})
                total_equity += bal

        # Add current period net income to equity
        pnl = cls.get_income_statement(company)
        net_income = pnl['net_income']
        if net_income != Decimal('0.00'):
            equity_lines.append({'code': 'NET-INC', 'name': 'Current Period Net Income', 'amount': net_income})
            total_equity += net_income

        total_liabilities_and_equity = total_liabilities + total_equity

        return {
            'as_of_date': as_of_date or timezone.now().date(),
            'assets': asset_lines,
            'total_assets': total_assets,
            'liabilities': liability_lines,
            'total_liabilities': total_liabilities,
            'equity': equity_lines,
            'total_equity': total_equity,
            'total_liabilities_and_equity': total_liabilities_and_equity,
            'is_balanced': total_assets == total_liabilities_and_equity
        }
