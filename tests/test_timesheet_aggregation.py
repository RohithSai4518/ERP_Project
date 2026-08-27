"""
Unit Tests for apps.attendance.timesheet_aggregation:
Tests Weekly Attendance Summaries, Overtime Totals, and Missing Punch Anomaly Detection.
"""

import datetime
from decimal import Decimal
from django.test import TestCase
from apps.accounts.models import User
from apps.organization.models import Company, Branch, Department, Currency
from apps.employees.models import JobPosition, Employee
from apps.attendance.models import Shift, AttendanceRecord
from apps.attendance.timesheet_aggregation import TimesheetAggregationEngine

class TimesheetAggregationTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)
        self.branch = Branch.objects.create(company=self.company, name="HQ", code="BR-01", city="NY", country="USA")
        self.dept = Department.objects.create(company=self.company, name="Ops", code="DEP-OPS")
        self.pos = JobPosition.objects.create(title="Operator", code="POS-OP", department=self.dept)
        self.user = User.objects.create_user(username="punch_user", email="punch@nexus.internal")

        self.employee = Employee.objects.create(
            user=self.user,
            employee_number="EMP-111",
            first_name="Gordon",
            last_name="Freeman",
            email="punch@nexus.internal",
            gender="Male",
            date_of_birth=datetime.date(1982, 5, 5),
            hire_date=datetime.date(2020, 1, 1),
            branch=self.branch,
            department=self.dept,
            job_position=self.pos,
            status="active"
        )
        self.shift = Shift.objects.create(name="Day", code="SHIFT-D", start_time=datetime.time(9, 0), end_time=datetime.time(17, 0))

    def test_weekly_summary_and_anomaly_detection(self):
        start_date = datetime.date(2026, 8, 17) # Monday
        
        # Mon: 8 hrs
        AttendanceRecord.objects.create(
            employee=self.employee, shift=self.shift, date=start_date,
            check_in=datetime.datetime.combine(start_date, datetime.time(9, 0)),
            check_out=datetime.datetime.combine(start_date, datetime.time(17, 0)),
            regular_hours=Decimal('8.00'), total_hours=Decimal('8.00'), status="present"
        )
        # Tue: Missing check-out punch
        AttendanceRecord.objects.create(
            employee=self.employee, shift=self.shift, date=start_date + datetime.timedelta(days=1),
            check_in=datetime.datetime.combine(start_date + datetime.timedelta(days=1), datetime.time(9, 0)),
            check_out=None, regular_hours=Decimal('0.00'), total_hours=Decimal('0.00'), status="present"
        )

        res = TimesheetAggregationEngine.aggregate_employee_weekly_timesheet(self.employee, start_date)
        self.assertEqual(res['days_present'], 2)
        self.assertEqual(res['total_regular_hours'], Decimal('8.00'))
        self.assertTrue(res['has_compliance_anomalies'])
        self.assertIn("Missing Check-Out Punch", res['anomalies_detected'][0])
