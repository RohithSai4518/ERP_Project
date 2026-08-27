"""
Unit Tests for apps.expenses:
Expense Categories, Itemized Claims, Approvals, and Reimbursement Disbursements.
"""

import datetime
from decimal import Decimal
from django.test import TestCase
from apps.accounts.models import User
from apps.organization.models import Company, Branch, Department, Currency
from apps.employees.models import JobPosition, Employee
from apps.expenses.models import ExpenseCategory, ExpenseClaim, ExpenseItem

class ExpensesTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)
        self.branch = Branch.objects.create(company=self.company, name="HQ", code="BR-01", city="NY", country="USA")
        self.dept = Department.objects.create(company=self.company, name="Sales", code="DEP-SALES")
        self.pos = JobPosition.objects.create(title="Rep", code="POS-REP", department=self.dept)
        self.user = User.objects.create_user(username="salesperson", email="sales@nexus.internal")
        self.approver = User.objects.create_user(username="finance_mgr", email="finmgr@nexus.internal")

        self.employee = Employee.objects.create(
            user=self.user,
            employee_number="EMP-070",
            first_name="Leonardo",
            last_name="DaVinci",
            email="sales@nexus.internal",
            gender="Male",
            date_of_birth=datetime.date(1990, 4, 15),
            hire_date=datetime.date(2021, 1, 1),
            branch=self.branch,
            department=self.dept,
            job_position=self.pos,
            status="active"
        )

        self.cat_flight = ExpenseCategory.objects.create(name="Airfare Travel", code="EXP-AIR")
        self.cat_hotel = ExpenseCategory.objects.create(name="Hotel Lodging", code="EXP-HOTEL")

    def test_expense_claim_lifecycle_and_reimbursement(self):
        claim = ExpenseClaim.objects.create(
            claim_code="EXP-2026-100",
            employee=self.employee,
            title="Q3 Client Summit Chicago",
            claim_date=datetime.date(2026, 8, 1),
            status="draft"
        )

        ExpenseItem.objects.create(
            claim=claim,
            category=self.cat_flight,
            merchant_name="United Airlines",
            expense_date=datetime.date(2026, 8, 1),
            amount=Decimal('450.00'),
            description="NYC to ORD Flight"
        )
        ExpenseItem.objects.create(
            claim=claim,
            category=self.cat_hotel,
            merchant_name="Hilton Chicago",
            expense_date=datetime.date(2026, 8, 2),
            amount=Decimal('320.00'),
            description="1 Night Hotel"
        )

        # Update claim total
        claim.total_amount = sum((i.amount for i in claim.items.all()), Decimal('0.00'))
        claim.save()
        self.assertEqual(claim.total_amount, Decimal('770.00'))

        # Submit
        claim.status = "submitted"
        claim.save()

        # Approve
        claim.status = "approved"
        claim.approved_amount = Decimal('770.00')
        claim.approved_by = self.approver
        claim.save()

        # Disburse
        claim.status = "reimbursed"
        claim.reimbursement_reference = "ACH-EXP-9921"
        claim.save()

        claim.refresh_from_db()
        self.assertEqual(claim.status, "reimbursed")
        self.assertEqual(claim.approved_amount, Decimal('770.00'))
        self.assertEqual(claim.reimbursement_reference, "ACH-EXP-9921")
