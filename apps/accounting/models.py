from decimal import Decimal
from django.db import models
from django.conf import settings
from django.utils import timezone
from apps.core.models import TimeStampedModel
from apps.organization.models import Company, FiscalYear, AccountingPeriod, CurrencyConfiguration

class AccountType(models.TextChoices):
    ASSET = 'asset', 'Asset (1xxx)'
    LIABILITY = 'liability', 'Liability (2xxx)'
    EQUITY = 'equity', 'Equity (3xxx)'
    REVENUE = 'revenue', 'Revenue / Income (4xxx)'
    EXPENSE = 'expense', 'Expense / Cost of Sales (5xxx / 6xxx)'

class AccountSubtype(models.TextChoices):
    # Assets
    CASH_BANK = 'cash_bank', 'Cash and Cash Equivalents'
    ACCOUNTS_RECEIVABLE = 'ar', 'Accounts Receivable'
    INVENTORY = 'inventory', 'Inventory Asset'
    CURRENT_ASSET = 'current_asset', 'Other Current Asset'
    FIXED_ASSET = 'fixed_asset', 'Property, Plant & Equipment (Fixed Asset)'
    ACCUMULATED_DEPRECIATION = 'accum_depr', 'Accumulated Depreciation'
    
    # Liabilities
    ACCOUNTS_PAYABLE = 'ap', 'Accounts Payable'
    CREDIT_CARD = 'credit_card', 'Credit Card / Line of Credit'
    TAX_PAYABLE = 'tax_payable', 'Sales / Payroll Tax Payable'
    CURRENT_LIABILITY = 'current_liability', 'Other Current Liability'
    LONG_TERM_LIABILITY = 'long_term_liability', 'Long-term Liability'
    
    # Equity
    OWNER_EQUITY = 'owner_equity', "Owner's / Share Capital"
    RETAINED_EARNINGS = 'retained_earnings', 'Retained Earnings'
    
    # Revenue
    SALES_REVENUE = 'sales_revenue', 'Operating Sales Revenue'
    SERVICE_REVENUE = 'service_revenue', 'Service / Consulting Revenue'
    OTHER_INCOME = 'other_income', 'Other Income / Interest'
    
    # Expenses
    COST_OF_GOODS_SOLD = 'cogs', 'Cost of Goods Sold (COGS)'
    PAYROLL_EXPENSE = 'payroll_expense', 'Salaries & Employee Benefits'
    RENT_UTILITIES = 'rent_utilities', 'Rent & Utilities'
    DEPRECIATION_EXPENSE = 'depr_expense', 'Depreciation Expense'
    MARKETING_EXPENSE = 'marketing', 'Advertising & Marketing'
    OPERATING_EXPENSE = 'operating_expense', 'General & Administrative Expense'
    TAX_EXPENSE = 'tax_expense', 'Tax Expense'

class Account(TimeStampedModel):
    """
    Chart of Accounts (COA) master ledger account.
    """
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name='accounts')
    code = models.CharField(max_length=32, db_index=True, help_text="e.g. 1010, 1200, 2010, 4010, 5010")
    name = models.CharField(max_length=128)
    account_type = models.CharField(max_length=16, choices=AccountType.choices, db_index=True)
    subtype = models.CharField(max_length=32, choices=AccountSubtype.choices)
    parent = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='sub_accounts')
    
    is_reconcilable = models.BooleanField(default=False, help_text="Bank, AR, and AP accounts subject to reconciliation")
    is_system_account = models.BooleanField(default=False, help_text="Core system default accounts cannot be deleted")
    is_active = models.BooleanField(default=True)
    description = models.CharField(max_length=255, blank=True, default='')

    # Cached running balances
    balance_debit = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal('0.00'))
    balance_credit = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal('0.00'))

    class Meta:
        verbose_name = "Chart of Accounts Account"
        verbose_name_plural = "Chart of Accounts Accounts"
        unique_together = ('company', 'code')
        ordering = ['code']

    def __str__(self):
        return f"{self.code} - {self.name} [{self.get_account_type_display()}]"

    @property
    def net_balance(self) -> Decimal:
        """Computes normal balance based on fundamental accounting equation."""
        if self.account_type in (AccountType.ASSET, AccountType.EXPENSE):
            # Normal Debit Balance
            return self.balance_debit - self.balance_credit
        else:
            # Normal Credit Balance (Liability, Equity, Revenue)
            return self.balance_credit - self.balance_debit

class JournalEntryStatus(models.TextChoices):
    DRAFT = 'draft', 'Draft'
    POSTED = 'posted', 'Posted to General Ledger'
    VOID = 'void', 'Void / Reversal'

class JournalEntryType(models.TextChoices):
    GENERAL = 'general', 'General Journal'
    SALES = 'sales', 'Sales Invoice'
    PURCHASE = 'purchase', 'Vendor Bill'
    PAYMENT = 'payment', 'Payment Voucher'
    RECEIPT = 'receipt', 'Receipt Voucher'
    PAYROLL = 'payroll', 'Payroll Disbursement'
    DEPRECIATION = 'depreciation', 'Asset Depreciation'
    CLOSING = 'closing', 'Year-End Closing'

class JournalEntry(TimeStampedModel):
    """
    Standard general ledger double-entry transaction record.
    Enforces total debit = total credit balance.
    """
    entry_number = models.CharField(max_length=32, unique=True, db_index=True)
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name='journal_entries')
    fiscal_year = models.ForeignKey(FiscalYear, on_delete=models.PROTECT, related_name='journal_entries')
    accounting_period = models.ForeignKey(AccountingPeriod, on_delete=models.SET_NULL, null=True, blank=True, related_name='journal_entries')
    
    entry_date = models.DateField(default=timezone.now, db_index=True)
    entry_type = models.CharField(max_length=32, choices=JournalEntryType.choices, default=JournalEntryType.GENERAL, db_index=True)
    reference_document = models.CharField(max_length=64, blank=True, default='', db_index=True, help_text="e.g. INV-2026-0001, BILL-2026-0001, PAY-2026-0001")
    status = models.CharField(max_length=16, choices=JournalEntryStatus.choices, default=JournalEntryStatus.POSTED, db_index=True)
    
    total_debit = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal('0.00'))
    total_credit = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal('0.00'))
    
    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='posted_journal_entries'
    )
    posted_at = models.DateTimeField(default=timezone.now)
    notes = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = "Journal Entry"
        verbose_name_plural = "Journal Entries"
        ordering = ['-entry_date', '-created_at']

    def __str__(self):
        return f"{self.entry_number} ({self.entry_date}): Debit ${self.total_debit:,.2f} = Credit ${self.total_credit:,.2f}"

    @property
    def is_balanced(self) -> bool:
        return self.total_debit == self.total_credit and self.total_debit > Decimal('0.00')

class JournalEntryLine(TimeStampedModel):
    """
    Individual debit or credit ledger line on a journal entry.
    """
    journal_entry = models.ForeignKey(JournalEntry, on_delete=models.CASCADE, related_name='lines')
    account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name='journal_lines')
    description = models.CharField(max_length=255, blank=True, default='')
    
    debit_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    credit_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    partner_name = models.CharField(max_length=128, blank=True, default='', help_text="Customer or Vendor associated with this transaction")

    class Meta:
        verbose_name = "Journal Entry Line"
        verbose_name_plural = "Journal Entry Lines"

    def __str__(self):
        return f"{self.journal_entry.entry_number} -> {self.account.code}: Dr ${self.debit_amount:,.2f} | Cr ${self.credit_amount:,.2f}"

class BankAccount(TimeStampedModel):
    """
    Corporate bank account linked to an asset account in the general ledger.
    """
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name='bank_accounts')
    ledger_account = models.OneToOneField(Account, on_delete=models.PROTECT, related_name='bank_account_link')
    bank_name = models.CharField(max_length=128)
    account_number = models.CharField(max_length=64)
    routing_code = models.CharField(max_length=64, blank=True, default='')
    currency = models.ForeignKey(CurrencyConfiguration, on_delete=models.PROTECT)
    current_balance = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal('0.00'))
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Bank Account"
        verbose_name_plural = "Bank Accounts"
        ordering = ['bank_name']

    def __str__(self):
        return f"{self.bank_name} (Acc: ****{self.account_number[-4:]}) - ${self.current_balance:,.2f}"

class BankTransaction(TimeStampedModel):
    """
    Bank statement transaction line for bank reconciliation.
    """
    TRANSACTION_TYPES = (
        ('deposit', 'Deposit / Inflow'),
        ('withdrawal', 'Withdrawal / Outflow'),
        ('transfer', 'Bank Transfer'),
        ('fee', 'Bank Fee / Charge'),
        ('interest', 'Interest Earned'),
    )

    bank_account = models.ForeignKey(BankAccount, on_delete=models.CASCADE, related_name='transactions')
    transaction_date = models.DateField(default=timezone.now)
    transaction_type = models.CharField(max_length=16, choices=TRANSACTION_TYPES, default='deposit')
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    reference_number = models.CharField(max_length=64, blank=True, default='')
    description = models.CharField(max_length=255, blank=True, default='')
    
    is_reconciled = models.BooleanField(default=False)
    reconciled_at = models.DateTimeField(null=True, blank=True)
    journal_entry = models.ForeignKey(JournalEntry, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        verbose_name = "Bank Transaction"
        verbose_name_plural = "Bank Transactions"
        ordering = ['-transaction_date', '-created_at']

    def __str__(self):
        return f"{self.bank_account.bank_name} - {self.get_transaction_type_display()}: ${self.amount:,.2f} on {self.transaction_date}"
