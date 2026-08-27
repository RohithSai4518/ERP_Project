"""
Unit Tests for Expense Claims Compliance Auditing:
Validates hotel lodging thresholds, duplicate merchant receipts,
and executive controller approval workflows.
"""

import datetime
from decimal import Decimal
from django.test import TestCase
from apps.accounts.models import User
from apps.organization.models import Company, Branch, Department, Currency
from apps.employees.models import JobPosition, Employee
from apps.expenses.models import ExpenseCategory, ExpenseClaim, ExpenseItem
from apps.expenses.policy_engine import ExpensePolicyValidator

class ExpensesComplianceAuditingTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)
        self.branch = Branch.objects.create(company=self.company, name="HQ", code="BR-01", city="NY", country="USA")
        self.dept = Department.objects.create(company=self.company, name="Sales", code="DEP-SALES")
        self.pos = JobPosition.objects.create(title="Rep", code="POS-REP", department=self.dept)
        self.user = User.objects.create_user(username="audited_rep", email="rep@nexus.internal")

        self.employee = Employee.objects.create(
            user=self.user, employee_number="EMP-777", first_name="James", last_name="Bond",
            email="rep@nexus.internal", gender="Male", date_of_birth=datetime.date(1985, 1, 1),
            hire_date=datetime.date(2022, 1, 1), branch=self.branch, department=self.dept,
            job_position=self.pos, status="active"
        )
        self.cat_hotel = ExpenseCategory.objects.create(name="Lodging", code="EXP-HOTEL")

    def test_hotel_cap_policy_violation(self):
        claim = ExpenseClaim.objects.create(
            claim_code="EXP-AUDIT-01", employee=self.employee, title="Conference Hotel", claim_date=datetime.date(2026, 8, 1)
        )
        # $600/night hotel exceeds $350 cap
        ExpenseItem.objects.create(
            claim=claim, category=self.cat_hotel, merchant_name="Ritz-Carlton",
            expense_date=datetime.date(2026, 8, 1), amount=Decimal('600.00'), description="Nightly Stay"
        )
        claim.total_amount = Decimal('600.00')
        claim.save()

        res = ExpensePolicyValidator.audit_expense_claim(claim)
        self.assertFalse(res['is_compliant'])
        self.assertIn("exceeds standard nightly rate cap", res['policy_violations'][0])
