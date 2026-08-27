"""
Unit Tests for apps.payroll.services.statutory_end_of_year:
Tests Annual Employee W-2 Wage Aggregation, SS Tax Caps, and Tax Withholdings.
"""

import datetime
from decimal import Decimal
from django.test import TestCase
from apps.accounts.models import User
from apps.organization.models import Company, Branch, Department, Currency
from apps.employees.models import JobPosition, Employee
from apps.payroll.models import PayrollPeriod, Payslip
from apps.payroll.services.statutory_end_of_year import AnnualTaxReportingEngine

class AnnualW2TestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)
        self.branch = Branch.objects.create(company=self.company, name="HQ", code="BR-01", city="NY", country="USA")
        self.dept = Department.objects.create(company=self.company, name="Eng", code="DEP-ENG")
        self.pos = JobPosition.objects.create(title="Engineer", code="POS-ENG", department=self.dept)
        self.user = User.objects.create_user(username="w2_emp", email="w2@nexus.internal")

        self.employee = Employee.objects.create(
            user=self.user,
            employee_number="EMP-900",
            first_name="Alan",
            last_name="Turing",
            email="w2@nexus.internal",
            gender="Male",
            date_of_birth=datetime.date(1980, 6, 23),
            hire_date=datetime.date(2020, 1, 1),
            branch=self.branch,
            department=self.dept,
            job_position=self.pos,
            status="active"
        )

        self.period = PayrollPeriod.objects.create(
            company=self.company, name="Dec 2026", code="PP-2026-12",
            start_date=datetime.date(2026, 12, 1), end_date=datetime.date(2026, 12, 31),
            payment_date=datetime.date(2026, 12, 31), status="processed"
        )

        Payslip.objects.create(
            payroll_period=self.period, employee=self.employee,
            basic_salary=Decimal('10000.00'), gross_salary=Decimal('10000.00'),
            income_tax=Decimal('1500.00'), net_salary=Decimal('7735.00'), status="paid"
        )

    def test_w2_annual_summary_generation(self):
        w2 = AnnualTaxReportingEngine.generate_employee_w2_summary(self.employee, tax_year=2026)
        self.assertEqual(w2['tax_year'], 2026)
        self.assertEqual(w2['box_1_wages_tips_compensation'], Decimal('10000.00'))
        self.assertEqual(w2['box_2_federal_income_tax_withheld'], Decimal('1500.00'))
        self.assertEqual(w2['box_3_social_security_wages'], Decimal('10000.00'))
        self.assertEqual(w2['box_4_social_security_tax_withheld'], Decimal('620.00'))
        self.assertEqual(w2['box_6_medicare_tax_withheld'], Decimal('145.00'))
