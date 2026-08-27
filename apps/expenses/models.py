from decimal import Decimal
from django.db import models
from django.conf import settings
from django.utils import timezone
from apps.core.models import TimeStampedModel, SoftDeleteModel
from apps.employees.models import Employee

class ExpenseCategory(TimeStampedModel):
    """
    Categories for out-of-pocket expenses (e.g. Travel, Client Meals, Tech Subscriptions, Fuel, Hotel, Office Supplies).
    """
    code = models.CharField(max_length=32, unique=True, db_index=True)
    name = models.CharField(max_length=128)
    max_limit_without_receipt = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('25.00'))
    requires_receipt = models.BooleanField(default=True)
    description = models.CharField(max_length=255, blank=True, default='')
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Expense Category"
        verbose_name_plural = "Expense Categories"
        ordering = ['name']

    def __str__(self):
        return self.name

class ClaimStatus(models.TextChoices):
    DRAFT = 'draft', 'Draft'
    SUBMITTED = 'submitted', 'Submitted for Review'
    APPROVED = 'approved', 'Approved for Reimbursement'
    REJECTED = 'rejected', 'Rejected'
    REIMBURSED = 'reimbursed', 'Reimbursed / Paid'
    CANCELLED = 'cancelled', 'Cancelled'

class ExpenseClaim(TimeStampedModel, SoftDeleteModel):
    """
    Employee expense reimbursement claim sheet.
    """
    claim_code = models.CharField(max_length=32, unique=True, db_index=True)
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='expense_claims')
    title = models.CharField(max_length=200, help_text="e.g. Q3 Client Conference Travel Expenses")
    claim_date = models.DateField(default=timezone.now)
    status = models.CharField(max_length=32, choices=ClaimStatus.choices, default=ClaimStatus.DRAFT, db_index=True)
    
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    approved_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    
    approver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_expense_claims'
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True, default='')
    
    reimbursement_date = models.DateField(null=True, blank=True)
    reimbursement_reference = models.CharField(max_length=64, blank=True, default='')
    notes = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = "Expense Claim"
        verbose_name_plural = "Expense Claims"
        ordering = ['-claim_date', '-created_at']

    def __str__(self):
        return f"{self.claim_code} - {self.employee.get_full_name()}: ${self.total_amount:,.2f} [{self.get_status_display()}]"

class ExpenseClaimItem(TimeStampedModel):
    """
    Itemized receipt line on an expense claim.
    """
    claim = models.ForeignKey(ExpenseClaim, on_delete=models.CASCADE, related_name='items')
    category = models.ForeignKey(ExpenseCategory, on_delete=models.PROTECT, related_name='claim_items')
    expense_date = models.DateField(default=timezone.now)
    merchant_name = models.CharField(max_length=128)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    tax_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    receipt_document = models.FileField(upload_to='expenses/receipts/%Y/%m/', null=True, blank=True)
    description = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = "Expense Claim Item"
        verbose_name_plural = "Expense Claim Items"
        ordering = ['expense_date']

    def __str__(self):
        return f"{self.claim.claim_code} -> {self.category.name}: ${self.amount:,.2f} at {self.merchant_name}"
