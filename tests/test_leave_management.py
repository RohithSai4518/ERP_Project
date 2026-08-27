"""
Unit Tests for apps.leave_management:
Leave types, Allocations, Balance checking, Working-day calculators, and Approval workflows.
"""

import datetime
from decimal import Decimal
from django.test import TestCase
from apps.accounts.models import User
from apps.organization.models import Company, Branch, Department, Currency
from apps.employees.models import JobPosition, Employee
from apps.leave_management.models import LeaveType, LeaveAllocation, LeaveRequest, PublicHoliday
from apps.leave_management.services import LeaveManagementService

class LeaveManagementTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)
        self.branch = Branch.objects.create(company=self.company, name="HQ", code="BR-01", city="NY", country="USA")
        self.dept = Department.objects.create(company=self.company, name="Engineering", code="DEP-ENG")
        self.pos = JobPosition.objects.create(title="Engineer", code="POS-ENG", department=self.dept)
        self.u1 = User.objects.create_user(username="emily", email="emily@nexus.internal")
        self.u2 = User.objects.create_user(username="mgr", email="mgr@nexus.internal")

        self.employee = Employee.objects.create(
            user=self.u1,
            employee_number="EMP-020",
            first_name="Emily",
            last_name="Watson",
            email="emily@nexus.internal",
            gender="Female",
            date_of_birth=datetime.date(1993, 4, 12),
            hire_date=datetime.date(2021, 1, 1),
            branch=self.branch,
            department=self.dept,
            job_position=self.pos,
            status="active"
        )

        self.leave_type = LeaveType.objects.create(
            name="Paid Annual Leave",
            code="LT-ANNUAL",
            annual_allowance_days=Decimal('20.00'),
            is_paid=True
        )

        self.allocation = LeaveAllocation.objects.create(
            employee=self.employee,
            leave_type=self.leave_type,
            year=2026,
            allocated_days=Decimal('20.00'),
            used_days=Decimal('0.00')
        )

    def test_leave_balance_calculation(self):
        self.assertEqual(self.allocation.remaining_days, Decimal('20.00'))

    def test_working_days_calculation_excluding_weekends(self):
        # Mon Aug 17, 2026 to Fri Aug 21, 2026 (5 working days)
        start = datetime.date(2026, 8, 17)
        end = datetime.date(2026, 8, 21)
        days = LeaveManagementService.calculate_working_days(start, end)
        self.assertEqual(days, Decimal('5.00'))

    def test_leave_approval_workflow(self):
        start = datetime.date(2026, 8, 17)
        end = datetime.date(2026, 8, 19) # 3 days
        req = LeaveRequest.objects.create(
            employee=self.employee,
            leave_type=self.leave_type,
            start_date=start,
            end_date=end,
            number_of_days=Decimal('3.00'),
            reason="Family summer vacation",
            status="submitted"
        )
        self.assertEqual(req.status, "submitted")

        # Approve request
        LeaveManagementService.approve_leave_request(req, approved_by=self.u2)
        req.refresh_from_db()
        self.assertEqual(req.status, "approved")
        self.assertEqual(req.approved_by, self.u2)

        # Verify allocation deduction
        self.allocation.refresh_from_db()
        self.assertEqual(self.allocation.used_days, Decimal('3.00'))
        self.assertEqual(self.allocation.remaining_days, Decimal('17.00'))
