"""
Unit Tests for apps.attendance.roster_generator:
Tests Automated Monthly Shift Rostering and Staff Schedule allocation.
"""

import datetime
from django.test import TestCase
from apps.accounts.models import User
from apps.organization.models import Company, Branch, Department, Currency
from apps.employees.models import JobPosition, Employee
from apps.attendance.models import Shift
from apps.attendance.roster_generator import ShiftRosterScheduler

class RosterGeneratorTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=1.0, is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)
        self.branch = Branch.objects.create(company=self.company, name="HQ", code="BR-01", city="NY", country="USA")
        self.dept = Department.objects.create(company=self.company, name="Ops", code="DEP-OPS")
        self.pos = JobPosition.objects.create(title="Operator", code="POS-OP", department=self.dept)

        self.u1 = User.objects.create_user(username="staff1", email="s1@nexus.internal")
        self.u2 = User.objects.create_user(username="staff2", email="s2@nexus.internal")

        self.e1 = Employee.objects.create(user=self.u1, employee_number="EMP-S1", first_name="Staff", last_name="One", email="s1@nexus.internal", gender="Male", date_of_birth=datetime.date(1990, 1, 1), hire_date=datetime.date(2021, 1, 1), branch=self.branch, department=self.dept, job_position=self.pos, status="active")
        self.e2 = Employee.objects.create(user=self.u2, employee_number="EMP-S2", first_name="Staff", last_name="Two", email="s2@nexus.internal", gender="Female", date_of_birth=datetime.date(1992, 1, 1), hire_date=datetime.date(2021, 1, 1), branch=self.branch, department=self.dept, job_position=self.pos, status="active")

        self.shift_d = Shift.objects.create(name="Day", code="SHIFT-DAY", start_time=datetime.time(9, 0), end_time=datetime.time(17, 0))

    def test_monthly_roster_generation(self):
        roster = ShiftRosterScheduler.generate_monthly_roster([self.e1, self.e2], [self.shift_d], year=2026, month=8)
        self.assertEqual(roster['year'], 2026)
        self.assertEqual(roster['month'], 8)
        self.assertEqual(roster['total_calendar_days'], 31)
        self.assertEqual(roster['total_scheduled_staff'], 2)
        self.assertIn("2026-08-01", roster['daily_rosters'])
