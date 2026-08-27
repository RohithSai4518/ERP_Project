"""
Unit Tests for apps.expenses.policy_engine:
Tests Corporate Expense Policy Violations (Meal Caps, Hotel Caps, and High-Value Audits).
"""

import datetime
from decimal import Decimal
from django.test import TestCase
from apps.accounts.models import User
from apps.organization.models import Company, Branch, Department, Currency
from apps.employees.models import JobPosition, Employee
from apps.expenses.models import ExpenseCategory, ExpenseClaim, ExpenseItem
from apps.expenses.policy_engine import ExpensePolicyValidator

class ExpensePolicyTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)
        self.branch = Branch.objects.create(company=self.company, name="HQ", code="BR-01", city="NY", country="USA")
        self.dept = Department.objects.create(company=self.company, name="Sales", code="DEP-SALES")
        self.pos = JobPosition.objects.create(title="Rep", code="POS-REP", department=self.dept)
        self.user = User.objects.create_user(username="claimant", email="claimant@nexus.internal")

        self.employee = Employee.objects.create(
            user=self.user,
            employee_number="EMP-130",
            first_name="Marco",
            last_name="Polo",
            email="claimant@nexus.internal",
            gender="Male",
            date_of_birth=datetime.date(1990, 1, 1),
            hire_date=datetime.date(2021, 1, 1),
            branch=self.branch,
            department=self.dept,
            job_position=self.pos,
            status="active"
        )

        self.cat_meal = ExpenseCategory.objects.create(name="Meals", code="EXP-MEAL")

    def test_meal_cap_policy_violation(self):
        claim = ExpenseClaim.objects.create(
            claim_code="EXP-POL-01",
            employee=self.employee,
            title="Dinner meeting",
            claim_date=datetime.date(2026, 8, 1)
        )
        # $250 dinner exceeds $125 cap
        ExpenseItem.objects.create(
            claim=claim,
            category=self.cat_meal,
            merchant_name="Steakhouse",
            expense_date=datetime.date(2026, 8, 1),
            amount=Decimal('250.00'),
            description="Luxury dinner"
        )
        claim.total_amount = Decimal('250.00')
        claim.save()

        audit = ExpensePolicyValidator.audit_expense_claim(claim)
        self.assertFalse(audit['is_compliant'])
        self.assertEqual(audit['violations_count'], 1)
        self.assertIn("exceeds policy limit", audit['policy_violations'][0])
