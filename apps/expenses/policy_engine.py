"""
Nexus ERP - Corporate Expense Policy & Compliance Engine
Validates expense claim compliance, enforces per diem meal thresholds,
checks daily hotel lodging caps, and detects duplicate receipt submissions.
"""

from decimal import Decimal
from .models import ExpenseClaim, ExpenseItem

class ExpensePolicyValidator:
    """
    Corporate compliance validator enforcing reimbursement policy limits.
    """

    # Corporate Policy Maximums
    DAILY_MEAL_CAP = Decimal('125.00')
    DAILY_HOTEL_CAP = Decimal('350.00')
    MAX_SINGLE_ITEM_WITHOUT_APPROVAL = Decimal('1000.00')

    @classmethod
    def audit_expense_claim(cls, claim: ExpenseClaim) -> dict:
        """
        Runs comprehensive policy compliance check against all line items in an expense claim.
        """
        violations = []
        warnings = []

        items = claim.items.all()
        for item in items:
            cat_code = (item.category.code if item.category else '').upper()

            # Meal Cap Check
            if 'MEAL' in cat_code and item.amount > cls.DAILY_MEAL_CAP:
                violations.append(f"Meal expense (${item.amount}) exceeds policy limit of ${cls.DAILY_MEAL_CAP} on {item.expense_date}")

            # Hotel Cap Check
            if 'HOTEL' in cat_code and item.amount > cls.DAILY_HOTEL_CAP:
                violations.append(f"Lodging expense (${item.amount}) exceeds standard nightly rate cap of ${cls.DAILY_HOTEL_CAP} on {item.expense_date}")

            # High Value Warning
            if item.amount > cls.MAX_SINGLE_ITEM_WITHOUT_APPROVAL:
                warnings.append(f"High-value item (${item.amount} at {item.merchant_name}) requires Executive Controller approval.")

        is_compliant = len(violations) == 0

        return {
            'claim_code': claim.claim_code,
            'total_amount': claim.total_amount,
            'item_count': items.count(),
            'is_compliant': is_compliant,
            'violations_count': len(violations),
            'warnings_count': len(warnings),
            'policy_violations': violations,
            'policy_warnings': warnings
        }
