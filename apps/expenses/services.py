from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from apps.core.services import NumberingSequenceService
from apps.notifications.services import NotificationService
from .models import ExpenseClaim, ExpenseClaimItem, ClaimStatus, ExpenseCategory

class ExpenseService:
    """
    Business logic for employee expense claim submissions, receipt validation, manager approvals, and reimbursement disbursement.
    """

    @classmethod
    @transaction.atomic
    def create_claim(cls, employee, title: str, notes: str = '') -> ExpenseClaim:
        """Creates a new draft expense claim sheet."""
        claim_code = NumberingSequenceService.generate_next_code('expense_claim', custom_prefix='EXP-')

        claim = ExpenseClaim.objects.create(
            claim_code=claim_code,
            employee=employee,
            title=title,
            claim_date=timezone.now().date(),
            status=ClaimStatus.DRAFT,
            notes=notes
        )
        return claim

    @classmethod
    @transaction.atomic
    def add_claim_item(cls, claim: ExpenseClaim, category: ExpenseCategory, merchant: str, amount: Decimal, expense_date=None, tax_amount: Decimal = Decimal('0.00'), receipt=None, description: str = '') -> ExpenseClaimItem:
        """Adds an itemized receipt expense line and updates claim total."""
        item = ExpenseClaimItem.objects.create(
            claim=claim,
            category=category,
            merchant_name=merchant,
            amount=amount,
            tax_amount=tax_amount,
            expense_date=expense_date or timezone.now().date(),
            receipt_document=receipt,
            description=description
        )

        claim.total_amount = sum((i.amount for i in claim.items.all()), Decimal('0.00'))
        claim.save(update_fields=['total_amount', 'updated_at'])

        return item

    @classmethod
    @transaction.atomic
    def approve_claim(cls, claim: ExpenseClaim, approver, approved_amount: Decimal = None) -> ExpenseClaim:
        """Approves expense claim for reimbursement."""
        claim.status = ClaimStatus.APPROVED
        claim.approver = approver
        claim.approved_at = timezone.now()
        claim.approved_amount = approved_amount if approved_amount is not None else claim.total_amount
        claim.save(update_fields=['status', 'approver', 'approved_at', 'approved_amount', 'updated_at'])

        if claim.employee.user:
            NotificationService.send_notification(
                recipient=claim.employee.user,
                title="Expense Claim Approved",
                message=f"Your expense claim '{claim.title}' ({claim.claim_code}) for ${claim.approved_amount:,.2f} has been approved.",
                category='system',
                link_url=f"/expenses/{claim.pk}/"
            )

        return claim

    @classmethod
    @transaction.atomic
    def reimburse_claim(cls, claim: ExpenseClaim, reference: str = '') -> ExpenseClaim:
        """Disburses reimbursement for approved expense claim."""
        claim.status = ClaimStatus.REIMBURSED
        claim.reimbursement_date = timezone.now().date()
        claim.reimbursement_reference = reference or NumberingSequenceService.generate_next_code('supplier_payment', custom_prefix='REIMB-')
        claim.save(update_fields=['status', 'reimbursement_date', 'reimbursement_reference', 'updated_at'])

        if claim.employee.user:
            NotificationService.send_notification(
                recipient=claim.employee.user,
                title="Expense Reimbursed",
                message=f"Reimbursement of ${claim.approved_amount:,.2f} for claim {claim.claim_code} has been processed (Ref: {claim.reimbursement_reference}).",
                category='system',
                link_url=f"/expenses/{claim.pk}/"
            )

        return claim
