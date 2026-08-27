"""
GL Posting Service Tests
Unit tests for double-entry bookkeeping and GL posting.
"""

import pytest
from decimal import Decimal
from django.test import TestCase
from django.utils import timezone
from django.db import transaction

from apps.accounting.models import (
    Account, JournalEntry, JournalEntryLine, AccountType,
    JournalEntryStatus, JournalEntryType
)
from apps.accounting.gl_posting_service import GLPostingService, GLPostingError
from apps.organization.models import Company, FiscalYear, AccountingPeriod
from django.contrib.auth import get_user_model

User = get_user_model()


@pytest.mark.django_db
class TestGLPostingService(TestCase):
    """Test GL posting service with double-entry validation."""
    
    def setUp(self):
        """Set up test data."""
        # Create test company
        self.company = Company.objects.create(
            name="Test Company",
            legal_name="Test Company Inc.",
            tax_identifier="12-3456789"
        )
        
        # Create fiscal year
        current_year = timezone.now().year
        self.fiscal_year = FiscalYear.objects.create(
            company=self.company,
            year=current_year,
            start_date=f"{current_year}-01-01",
            end_date=f"{current_year}-12-31",
            is_active=True
        )
        
        # Create accounting periods
        for month in range(1, 13):
            start = f"{current_year}-{month:02d}-01"
            end = f"{current_year}-{month:02d}-28" if month != 12 else f"{current_year}-{month:02d}-31"
            AccountingPeriod.objects.create(
                fiscal_year=self.fiscal_year,
                period_month=month,
                period_start_date=start,
                period_end_date=end,
                is_closed=False
            )
        
        # Create accounts
        self.cash_account = Account.objects.create(
            company=self.company,
            code='1010',
            name='Cash and Bank',
            account_type=AccountType.ASSET,
            subtype='cash_bank',
            is_active=True
        )
        
        self.ar_account = Account.objects.create(
            company=self.company,
            code='1200',
            name='Accounts Receivable',
            account_type=AccountType.ASSET,
            subtype='ar',
            is_active=True
        )
        
        self.revenue_account = Account.objects.create(
            company=self.company,
            code='4010',
            name='Sales Revenue',
            account_type=AccountType.REVENUE,
            subtype='sales_revenue',
            is_active=True
        )
        
        # Create test user
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
    
    def test_create_balanced_entry(self):
        """Test creating a balanced journal entry."""
        today = timezone.now().date().isoformat()
        
        entry = GLPostingService.create_journal_entry(
            company_id=self.company.id,
            entry_type=JournalEntryType.GENERAL,
            entry_date=today,
            reference_document='TEST-001',
            notes='Test entry',
            lines_data=[
                {
                    'account_id': self.cash_account.id,
                    'debit': Decimal('1000.00'),
                    'credit': Decimal('0.00'),
                    'description': 'Customer payment received'
                },
                {
                    'account_id': self.ar_account.id,
                    'debit': Decimal('0.00'),
                    'credit': Decimal('1000.00'),
                    'description': 'AR collection'
                }
            ],
            posted_by=self.user
        )
        
        assert entry.id is not None
        assert entry.total_debit == Decimal('1000.00')
        assert entry.total_credit == Decimal('1000.00')
        assert entry.is_balanced
        assert entry.status == JournalEntryStatus.POSTED
        assert entry.lines.count() == 2
    
    def test_unbalanced_entry_raises_error(self):
        """Test that unbalanced entries raise GLPostingError."""
        today = timezone.now().date().isoformat()
        
        with pytest.raises(GLPostingError) as exc_info:
            GLPostingService.create_journal_entry(
                company_id=self.company.id,
                entry_type=JournalEntryType.GENERAL,
                entry_date=today,
                lines_data=[
                    {
                        'account_id': self.cash_account.id,
                        'debit': Decimal('1000.00'),
                        'credit': Decimal('0.00'),
                        'description': 'Debit only'
                    },
                    {
                        'account_id': self.ar_account.id,
                        'debit': Decimal('0.00'),
                        'credit': Decimal('500.00'),
                        'description': 'Insufficient credit'
                    }
                ]
            )
        
        assert 'unbalanced' in str(exc_info.value).lower()
    
    def test_account_balances_updated(self):
        """Test that account running balances are updated correctly."""
        today = timezone.now().date().isoformat()
        
        # Create entry
        GLPostingService.create_journal_entry(
            company_id=self.company.id,
            entry_type=JournalEntryType.GENERAL,
            entry_date=today,
            lines_data=[
                {
                    'account_id': self.cash_account.id,
                    'debit': Decimal('1000.00'),
                    'credit': Decimal('0.00')
                },
                {
                    'account_id': self.ar_account.id,
                    'debit': Decimal('0.00'),
                    'credit': Decimal('1000.00')
                }
            ]
        )
        
        # Refresh accounts
        self.cash_account.refresh_from_db()
        self.ar_account.refresh_from_db()
        
        # Cash should have debit balance of 1000
        assert self.cash_account.balance_debit == Decimal('1000.00')
        assert self.cash_account.net_balance == Decimal('1000.00')
        
        # AR should have credit balance of 1000
        assert self.ar_account.balance_credit == Decimal('1000.00')
        assert self.ar_account.net_balance == -Decimal('1000.00')  # Credit is negative for AR
    
    def test_trial_balance(self):
        """Test trial balance report generation."""
        today = timezone.now().date().isoformat()
        
        # Create two entries to balance out
        GLPostingService.create_journal_entry(
            company_id=self.company.id,
            entry_type=JournalEntryType.GENERAL,
            entry_date=today,
            lines_data=[
                {'account_id': self.cash_account.id, 'debit': Decimal('1000.00'), 'credit': Decimal('0.00')},
                {'account_id': self.revenue_account.id, 'debit': Decimal('0.00'), 'credit': Decimal('1000.00')}
            ]
        )
        
        trial_balance = GLPostingService.get_trial_balance(self.company.id)
        
        # Should have 4 lines (3 accounts + total)
        assert len(trial_balance) == 4
        
        # Total row should have debits = credits
        total_row = trial_balance[-1]
        assert total_row['debit_total'] == total_row['credit_total']
    
    def test_void_entry(self):
        """Test voiding a journal entry creates reversal."""
        today = timezone.now().date().isoformat()
        
        # Create entry
        entry = GLPostingService.create_journal_entry(
            company_id=self.company.id,
            entry_type=JournalEntryType.GENERAL,
            entry_date=today,
            reference_document='VOID-TEST',
            lines_data=[
                {'account_id': self.cash_account.id, 'debit': Decimal('1000.00'), 'credit': Decimal('0.00')},
                {'account_id': self.ar_account.id, 'debit': Decimal('0.00'), 'credit': Decimal('1000.00')}
            ]
        )
        
        # Void it
        reversal = GLPostingService.void_journal_entry(entry.id, voided_by=self.user)
        
        # Original should be voided
        entry.refresh_from_db()
        assert entry.status == JournalEntryStatus.VOID
        
        # Reversal should have opposite amounts
        assert reversal.total_debit == entry.total_credit
        assert reversal.total_credit == entry.total_debit
        
        # Accounts should be back to zero
        self.cash_account.refresh_from_db()
        self.ar_account.refresh_from_db()
        assert self.cash_account.balance_debit == Decimal('0.00')
        assert self.ar_account.balance_credit == Decimal('0.00')
    
    def test_multiple_line_entry(self):
        """Test journal entry with more than 2 lines (e.g., bank transfer split to multiple accounts)."""
        today = timezone.now().date().isoformat()
        
        # Create 4-line entry
        entry = GLPostingService.create_journal_entry(
            company_id=self.company.id,
            entry_type=JournalEntryType.GENERAL,
            entry_date=today,
            lines_data=[
                {'account_id': self.cash_account.id, 'debit': Decimal('1000.00'), 'credit': Decimal('0.00'), 'description': 'Cash'},
                {'account_id': self.ar_account.id, 'debit': Decimal('0.00'), 'credit': Decimal('500.00'), 'description': 'AR credit 1'},
                {'account_id': self.revenue_account.id, 'debit': Decimal('0.00'), 'credit': Decimal('500.00'), 'description': 'Revenue credit'}
            ]
        )
        
        assert entry.lines.count() == 3
        assert entry.is_balanced
