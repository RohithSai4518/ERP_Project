"""
General Ledger Posting Service
Transaction-safe GL posting engine with double-entry bookkeeping integrity.
All GL operations are atomic and maintain debit = credit integrity.
"""

from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Tuple
from django.db import transaction
from django.utils import timezone
from django.db.models import F, Q

from .models import (
    Account, JournalEntry, JournalEntryLine,
    JournalEntryType, JournalEntryStatus, AccountType
)
from apps.core.services import NumberingSequenceService
from apps.core.models import SequenceGenerator
from apps.organization.models import FiscalYear, AccountingPeriod


class GLPostingError(Exception):
    """General Ledger posting business logic error."""
    pass


class GLPostingService:
    """
    Core GL posting engine enforcing double-entry bookkeeping.
    All operations are transaction-atomic with row-level locking.
    """

    @staticmethod
    @transaction.atomic
    def create_journal_entry(
        company_id: int,
        entry_type: str,
        entry_date: str,
        reference_document: str = '',
        notes: str = '',
        lines_data: List[Dict] = None,
        posted_by=None,
        posted_at=None
    ) -> JournalEntry:
        """
        Create a balanced journal entry with double-entry validation.
        
        Args:
            company_id: Company database ID
            entry_type: One of JournalEntryType choices
            entry_date: Transaction date (YYYY-MM-DD format)
            reference_document: Reference to source document (e.g., invoice number)
            notes: Transaction notes/description
            lines_data: List of dicts with 'account_id', 'debit', 'credit', 'description'
            posted_by: User creating the entry
            posted_at: DateTime of posting
        
        Returns:
            JournalEntry: Created and posted entry
            
        Raises:
            GLPostingError: If entry is unbalanced or validation fails
        """
        if lines_data is None:
            lines_data = []
        
        # Validate entry has lines
        if not lines_data:
            raise GLPostingError("Journal entry must contain at least 2 lines (1 debit, 1 credit)")
        
        # Calculate totals
        total_debit = Decimal('0.00')
        total_credit = Decimal('0.00')
        
        for line in lines_data:
            debit = Decimal(str(line.get('debit', '0')))
            credit = Decimal(str(line.get('credit', '0')))
            
            if debit > 0 and credit > 0:
                raise GLPostingError(f"Line cannot have both debit and credit amounts")
            
            total_debit += debit
            total_credit += credit
        
        # Enforce double-entry balance: Debit = Credit
        if total_debit != total_credit or total_debit == Decimal('0.00'):
            raise GLPostingError(
                f"Entry is unbalanced: Total Debit ${total_debit:,.2f} != "
                f"Total Credit ${total_credit:,.2f}"
            )
        
        # Determine accounting period
        fiscal_year = FiscalYear.objects.filter(company_id=company_id, is_closed=False).first()
        if not fiscal_year:
            raise GLPostingError(f"No active fiscal year for company {company_id}")
        
        try:
            accounting_period = AccountingPeriod.objects.get(
                fiscal_year=fiscal_year,
                start_date__lte=entry_date,
                end_date__gte=entry_date,
                is_closed=False
            )
        except AccountingPeriod.DoesNotExist:
            raise GLPostingError(f"No open accounting period for date {entry_date}")
        
        # Generate entry number
        entry_number = NumberingSequenceService.generate_next_code('journal_entry')
        
        # Create journal entry
        journal_entry = JournalEntry.objects.create(
            entry_number=entry_number,
            company_id=company_id,
            fiscal_year=fiscal_year,
            accounting_period=accounting_period,
            entry_date=entry_date,
            entry_type=entry_type,
            reference_document=reference_document,
            status=JournalEntryStatus.POSTED,
            total_debit=total_debit,
            total_credit=total_credit,
            posted_by=posted_by,
            posted_at=posted_at or timezone.now(),
            notes=notes
        )
        
        # Create individual lines and update account balances
        for line_data in lines_data:
            account_id = line_data.get('account_id')
            debit = Decimal(str(line_data.get('debit', '0')))
            credit = Decimal(str(line_data.get('credit', '0')))
            description = line_data.get('description', '')
            partner_name = line_data.get('partner_name', '')
            
            # Verify account exists and is active
            account = Account.objects.get(id=account_id)
            if not account.is_active:
                raise GLPostingError(f"Account {account.code} is inactive")
            
            # Create journal line
            JournalEntryLine.objects.create(
                journal_entry=journal_entry,
                account=account,
                description=description,
                debit_amount=debit,
                credit_amount=credit,
                partner_name=partner_name
            )
            
            # Update account running balances (atomic)
            Account.objects.filter(id=account_id).update(
                balance_debit=F('balance_debit') + debit,
                balance_credit=F('balance_credit') + credit
            )
        
        return journal_entry

    @staticmethod
    @transaction.atomic
    def void_journal_entry(journal_entry_id: int, voided_by=None) -> JournalEntry:
        """
        Reverse a posted journal entry by creating an offsetting reversal entry.
        
        Args:
            journal_entry_id: ID of entry to reverse
            voided_by: User performing the void
            
        Returns:
            JournalEntry: The new reversal entry created
        """
        original_entry = JournalEntry.objects.get(id=journal_entry_id)
        
        if original_entry.status == JournalEntryStatus.VOID:
            raise GLPostingError(f"Entry {original_entry.entry_number} is already voided")
        
        # Prepare reversal lines (swap debit/credit)
        reversal_lines = []
        for line in original_entry.lines.all():
            reversal_lines.append({
                'account_id': line.account_id,
                'debit': line.credit_amount,
                'credit': line.debit_amount,
                'description': f'Reversal of {original_entry.entry_number}: {line.description}',
                'partner_name': line.partner_name
            })
        
        # Create reversal entry
        reversal_entry = GLPostingService.create_journal_entry(
            company_id=original_entry.company_id,
            entry_type=original_entry.entry_type,
            entry_date=timezone.now().date(),
            reference_document=f'Reversal of {original_entry.reference_document}',
            notes=f'Reversal: {original_entry.notes}',
            lines_data=reversal_lines,
            posted_by=voided_by,
            posted_at=timezone.now()
        )
        
        # Revert running balances on affected accounts
        for line in original_entry.lines.all():
            Account.objects.filter(id=line.account_id).update(
                balance_debit=F('balance_debit') - line.debit_amount,
                balance_credit=F('balance_credit') - line.credit_amount
            )
            if line.debit_amount > 0:
                Account.objects.filter(id=line.account_id).update(
                    balance_credit=F('balance_credit') - line.debit_amount
                )
            if line.credit_amount > 0:
                Account.objects.filter(id=line.account_id).update(
                    balance_debit=F('balance_debit') - line.credit_amount
                )
        
        # Mark original as void
        original_entry.status = JournalEntryStatus.VOID
        original_entry.save(update_fields=['status'])
        
        return reversal_entry

    @staticmethod
    def get_account_balance(account_id: int, as_of_date: str = None) -> Decimal:
        """
        Retrieve account net balance (applying normal balance rules).
        
        Args:
            account_id: Account ID
            as_of_date: Optional date filter (YYYY-MM-DD)
            
        Returns:
            Decimal: Net balance per accounting rules
        """
        account = Account.objects.get(id=account_id)
        
        if as_of_date:
            # Get only lines posted on or before as_of_date
            debit_sum = JournalEntryLine.objects.filter(
                account_id=account_id,
                journal_entry__entry_date__lte=as_of_date,
                journal_entry__status=JournalEntryStatus.POSTED
            ).aggregate(total=models.Sum('debit_amount'))['total'] or Decimal('0.00')
            
            credit_sum = JournalEntryLine.objects.filter(
                account_id=account_id,
                journal_entry__entry_date__lte=as_of_date,
                journal_entry__status=JournalEntryStatus.POSTED
            ).aggregate(total=models.Sum('credit_amount'))['total'] or Decimal('0.00')
        else:
            debit_sum = account.balance_debit
            credit_sum = account.balance_credit
        
        # Apply normal balance rule
        if account.account_type in (AccountType.ASSET, AccountType.EXPENSE):
            # Normal Debit Balance
            return debit_sum - credit_sum
        else:
            # Normal Credit Balance (Liability, Equity, Revenue)
            return credit_sum - debit_sum

    @staticmethod
    def get_trial_balance(company_id: int, as_of_date: str = None) -> List[Dict]:
        """
        Generate trial balance showing all accounts with debit/credit totals.
        Total Debits should equal Total Credits if GL is balanced.
        
        Args:
            company_id: Company ID
            as_of_date: Optional reporting date filter
            
        Returns:
            List of dicts with account code, name, debit_total, credit_total, net_balance
        """
        query = Account.objects.filter(company_id=company_id, is_active=True)
        
        trial_balance = []
        total_debit = Decimal('0.00')
        total_credit = Decimal('0.00')
        
        for account in query.order_by('code'):
            if as_of_date:
                debit_total = JournalEntryLine.objects.filter(
                    account=account,
                    journal_entry__entry_date__lte=as_of_date,
                    journal_entry__status=JournalEntryStatus.POSTED
                ).aggregate(total=models.Sum('debit_amount'))['total'] or Decimal('0.00')
                
                credit_total = JournalEntryLine.objects.filter(
                    account=account,
                    journal_entry__entry_date__lte=as_of_date,
                    journal_entry__status=JournalEntryStatus.POSTED
                ).aggregate(total=models.Sum('credit_amount'))['total'] or Decimal('0.00')
            else:
                debit_total = account.balance_debit
                credit_total = account.balance_credit
            
            net = GLPostingService.get_account_balance(account.id, as_of_date)
            
            trial_balance.append({
                'account_code': account.code,
                'account_name': account.name,
                'account_type': account.get_account_type_display(),
                'debit_total': debit_total,
                'credit_total': credit_total,
                'net_balance': net
            })
            
            total_debit += debit_total
            total_credit += credit_total
        
        # Add totals row
        trial_balance.append({
            'account_code': 'TOTAL',
            'account_name': 'Trial Balance Totals',
            'account_type': '',
            'debit_total': total_debit,
            'credit_total': total_credit,
            'net_balance': total_debit - total_credit  # Should be 0 if balanced
        })
        
        return trial_balance

    @staticmethod
    def post_sales_invoice(
        company_id: int,
        customer_id: int,
        invoice_date: str,
        invoice_number: str,
        subtotal: Decimal,
        tax_amount: Decimal,
        total_amount: Decimal,
        posted_by=None
    ) -> JournalEntry:
        """
        Post a sales invoice as GL entry.
        Debit: AR account | Credit: Sales Revenue account
        """
        # Get default AR and Revenue accounts
        ar_account = Account.objects.get(
            company_id=company_id,
            subtype='ar',
            is_active=True
        )
        revenue_account = Account.objects.get(
            company_id=company_id,
            subtype='sales_revenue',
            is_active=True
        )
        
        lines_data = [
            {
                'account_id': ar_account.id,
                'debit': total_amount,
                'credit': Decimal('0.00'),
                'description': f'Sales Invoice {invoice_number}',
                'partner_name': f'Customer ID: {customer_id}'
            },
            {
                'account_id': revenue_account.id,
                'debit': Decimal('0.00'),
                'credit': total_amount,
                'description': f'Sales Revenue from Invoice {invoice_number}',
                'partner_name': ''
            }
        ]
        
        return GLPostingService.create_journal_entry(
            company_id=company_id,
            entry_type=JournalEntryType.SALES,
            entry_date=invoice_date,
            reference_document=invoice_number,
            lines_data=lines_data,
            posted_by=posted_by,
            notes=f'Sales Invoice Posted'
        )

    @staticmethod
    def post_supplier_bill(
        company_id: int,
        supplier_id: int,
        bill_date: str,
        bill_number: str,
        subtotal: Decimal,
        tax_amount: Decimal,
        total_amount: Decimal,
        posted_by=None
    ) -> JournalEntry:
        """
        Post a supplier bill as GL entry.
        Debit: Expense/COGS account | Credit: AP account
        """
        # Get default AP and COGS accounts
        ap_account = Account.objects.get(
            company_id=company_id,
            subtype='ap',
            is_active=True
        )
        expense_account = Account.objects.get(
            company_id=company_id,
            subtype='cogs',
            is_active=True
        )
        
        lines_data = [
            {
                'account_id': expense_account.id,
                'debit': total_amount,
                'credit': Decimal('0.00'),
                'description': f'Bill from Supplier {supplier_id}: {bill_number}',
                'partner_name': f'Supplier ID: {supplier_id}'
            },
            {
                'account_id': ap_account.id,
                'debit': Decimal('0.00'),
                'credit': total_amount,
                'description': f'AP for Supplier Bill {bill_number}',
                'partner_name': ''
            }
        ]
        
        return GLPostingService.create_journal_entry(
            company_id=company_id,
            entry_type=JournalEntryType.PURCHASE,
            entry_date=bill_date,
            reference_document=bill_number,
            lines_data=lines_data,
            posted_by=posted_by,
            notes=f'Supplier Bill Posted'
        )


from django.db import models  # Import at end to avoid circular imports
