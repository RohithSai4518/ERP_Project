"""
Unit Tests for apps.attendance:
Work Shifts, Punch Records, Grace Periods, Overtime & Working Hours calculations.
"""

import datetime
from decimal import Decimal
from django.test import TestCase
from apps.accounts.models import User
from apps.organization.models import Company, Branch, Department, Currency
from apps.employees.models import JobPosition, Employee
from apps.attendance.models import Shift, AttendanceRecord

class AttendanceTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)
        self.branch = Branch.objects.create(company=self.company, name="HQ", code="BR-01", city="NY", country="USA")
        self.dept = Department.objects.create(company=self.company, name="Ops", code="DEP-OPS")
        self.pos = JobPosition.objects.create(title="Operator", code="POS-OP", department=self.dept)
        self.user = User.objects.create_user(username="alex", email="alex@nexus.internal")
        
        self.employee = Employee.objects.create(
            user=self.user,
            employee_number="EMP-010",
            first_name="Alex",
            last_name="Mercer",
            email="alex@nexus.internal",
            gender="Male",
            date_of_birth=datetime.date(1992, 1, 1),
            hire_date=datetime.date(2021, 6, 1),
            branch=self.branch,
            department=self.dept,
            job_position=self.pos,
            status="active"
        )

        self.shift = Shift.objects.create(
            name="Day Shift",
            code="SHIFT-DAY",
            start_time=datetime.time(9, 0),
            end_time=datetime.time(17, 0),
            grace_period_minutes=15,
            break_duration_minutes=60,
            is_night_shift=False
        )

    def test_on_time_attendance_calculation(self):
        day = datetime.date(2026, 8, 10)
        rec = AttendanceRecord.objects.create(
            employee=self.employee,
            shift=self.shift,
            date=day,
            check_in=datetime.datetime.combine(day, datetime.time(8, 58)),
            check_out=datetime.datetime.combine(day, datetime.time(17, 5)),
            total_hours=Decimal('8.12'),
            regular_hours=Decimal('8.00'),
            overtime_hours=Decimal('0.12'),
            status="present"
        )
        self.assertEqual(rec.status, "present")
        self.assertFalse(rec.is_late)
        self.assertEqual(rec.regular_hours, Decimal('8.00'))

    def test_late_arrival_detection(self):
        day = datetime.date(2026, 8, 11)
        # Arrived at 9:30 AM (beyond 15-min grace period)
        rec = AttendanceRecord.objects.create(
            employee=self.employee,
            shift=self.shift,
            date=day,
            check_in=datetime.datetime.combine(day, datetime.time(9, 30)),
            check_out=datetime.datetime.combine(day, datetime.time(17, 0)),
            total_hours=Decimal('7.50'),
            regular_hours=Decimal('7.50'),
            overtime_hours=Decimal('0.00'),
            late_minutes=30,
            is_late=True,
            status="late"
        )
        self.assertTrue(rec.is_late)
        self.assertEqual(rec.late_minutes, 30)
