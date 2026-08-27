"""
Unit Tests for apps.leave_management.accrual_engine:
Tests Monthly Pro-Rata Accrual rates, Tenure Bonuses, and Allocation adjustments.
"""

import datetime
from decimal import Decimal
from django.test import TestCase
from apps.accounts.models import User
from apps.organization.models import Company, Branch, Department, Currency
from apps.employees.models import JobPosition, Employee
from apps.leave_management.models import LeaveType, LeaveAllocation
from apps.leave_management.accrual_engine import LeaveAccrualEngine

class LeaveAccrualTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)
        self.branch = Branch.objects.create(company=self.company, name="HQ", code="BR-01", city="NY", country="USA")
        self.dept = Department.objects.create(company=self.company, name="HR", code="DEP-HR")
        self.pos = JobPosition.objects.create(title="Specialist", code="POS-HR", department=self.dept)
        self.user = User.objects.create_user(username="accrual_user", email="accrual@nexus.internal")

        # 4 years of service (hired 2022-01-01)
        self.employee = Employee.objects.create(
            user=self.user,
            employee_number="EMP-120",
            first_name="Jean",
            last_name="Luc",
            email="accrual@nexus.internal",
            gender="Male",
            date_of_birth=datetime.date(1975, 7, 13),
            hire_date=datetime.date(2022, 1, 1),
            branch=self.branch,
            department=self.dept,
            job_position=self.pos,
            status="active"
        )

        self.lt = LeaveType.objects.create(name="Vacation", code="VAC", annual_allowance_days=Decimal('12.00'))
        self.alloc = LeaveAllocation.objects.create(
            employee=self.employee,
            leave_type=self.lt,
            year=2026,
            allocated_days=Decimal('0.00'),
            used_days=Decimal('0.00')
        )

    def test_tenure_bonus_and_periodic_accrual(self):
        # 4 years service -> 4 / 2 = 2 bonus days -> 12 + 2 = 14 days annual
        # Monthly accrual = 14 / 12 = 1.17 days
        accrued = LeaveAccrualEngine.process_periodic_accrual(self.alloc)
        self.assertEqual(accrued, Decimal('1.17'))
        self.alloc.refresh_from_db()
        self.assertEqual(self.alloc.allocated_days, Decimal('1.17'))
