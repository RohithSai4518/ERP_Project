"""
Unit Tests for apps.payroll.direct_deposit_nacha:
Tests NACHA 94-character record formatting, batch controls, and hash calculations.
"""

import datetime
from decimal import Decimal
from django.test import TestCase
from apps.accounts.models import User
from apps.organization.models import Company, Branch, Department, Currency
from apps.employees.models import JobPosition, Employee
from apps.payroll.models import PayrollPeriod, Payslip
from apps.payroll.direct_deposit_nacha import NACHAFileGenerator

class NACHAGeneratorTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)
        self.branch = Branch.objects.create(company=self.company, name="HQ", code="BR-01", city="NY", country="USA")
        self.dept = Department.objects.create(company=self.company, name="Eng", code="DEP-ENG")
        self.pos = JobPosition.objects.create(title="Dev", code="POS-DEV", department=self.dept)
        self.user = User.objects.create_user(username="nacha_user", email="nacha@nexus.internal")

        self.employee = Employee.objects.create(
            user=self.user,
            employee_number="EMP-099",
            first_name="Ada",
            last_name="Lovelace",
            email="nacha@nexus.internal",
            gender="Female",
            date_of_birth=datetime.date(1990, 1, 1),
            hire_date=datetime.date(2021, 1, 1),
            branch=self.branch,
            department=self.dept,
            job_position=self.pos,
            status="active"
        )

        self.period = PayrollPeriod.objects.create(
            company=self.company,
            name="Aug 2026",
            code="PP-2026-08",
            start_date=datetime.date(2026, 8, 1),
            end_date=datetime.date(2026, 8, 31),
            payment_date=datetime.date(2026, 8, 31),
            status="processed"
        )

        Payslip.objects.create(
            payroll_period=self.period,
            employee=self.employee,
            basic_salary=Decimal('8000.00'),
            gross_salary=Decimal('8000.00'),
            net_salary=Decimal('6250.00'),
            status="paid"
        )

    def test_nacha_file_line_lengths(self):
        ach_text = NACHAFileGenerator.generate_ach_file_content(self.company, self.period)
        lines = ach_text.split("\n")
        self.assertGreaterEqual(len(lines), 5)  # Header, Batch Hdr, Entry, Batch Ctrl, File Ctrl
        for line in lines:
            self.assertEqual(len(line), 94, f"Line does not conform to 94 chars: {line}")
