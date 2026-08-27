"""
Unit Tests for apps.payroll:
Progressive Tax Engine, Salary Structures, Allowances, Deductions, and Monthly Batch Runs.
"""

import datetime
from decimal import Decimal
from django.test import TestCase
from apps.accounts.models import User
from apps.organization.models import Company, Branch, Department, Currency
from apps.employees.models import JobPosition, Employee
from apps.payroll.models import SalaryStructure, PayrollPeriod, Payslip
from apps.payroll.tax_tables import ProgressiveTaxEngine
from apps.payroll.services import PayrollService

class PayrollTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)
        self.branch = Branch.objects.create(company=self.company, name="HQ", code="BR-01", city="NY", country="USA")
        self.dept = Department.objects.create(company=self.company, name="Eng", code="DEP-ENG")
        self.pos = JobPosition.objects.create(title="Engineer", code="POS-ENG", department=self.dept)
        self.user = User.objects.create_user(username="robert", email="robert@nexus.internal")

        self.employee = Employee.objects.create(
            user=self.user,
            employee_number="EMP-030",
            first_name="Robert",
            last_name="Langdon",
            email="robert@nexus.internal",
            gender="Male",
            date_of_birth=datetime.date(1980, 10, 15),
            hire_date=datetime.date(2020, 1, 1),
            branch=self.branch,
            department=self.dept,
            job_position=self.pos,
            salary=Decimal('120000.00'), # $10,000 / month gross
            status="active"
        )

        self.period = PayrollPeriod.objects.create(
            company=self.company,
            name="August 2026 Payroll",
            code="PP-2026-08",
            start_date=datetime.date(2026, 8, 1),
            end_date=datetime.date(2026, 8, 31),
            payment_date=datetime.date(2026, 8, 31),
            status="draft"
        )

    def test_progressive_tax_engine_calculation(self):
        gross_monthly = Decimal('10000.00')
        tax = ProgressiveTaxEngine.calculate_monthly_income_tax(gross_monthly, allowances=1)
        self.assertGreater(tax, Decimal('0.00'))
        
        # Breakdown
        breakdown = ProgressiveTaxEngine.calculate_full_payroll_breakdown(
            basic_salary=Decimal('8000.00'),
            allowances=Decimal('2000.00'),
            bonuses=Decimal('0.00'),
            deductions=Decimal('150.00'),
            allowances_count=1
        )
        self.assertEqual(breakdown['gross_earnings'], Decimal('10000.00'))
        self.assertGreater(breakdown['net_disbursement'], Decimal('6000.00'))
        self.assertLess(breakdown['net_disbursement'], Decimal('10000.00'))

    def test_payroll_batch_processing_service(self):
        PayrollService.process_payroll_batch(self.period)
        self.period.refresh_from_db()
        self.assertEqual(self.period.status, "processed")
        self.assertEqual(self.period.payslips.count(), 1)

        slip = self.period.payslips.first()
        self.assertEqual(slip.employee, self.employee)
        self.assertGreater(slip.gross_salary, Decimal('0.00'))
        self.assertGreater(slip.net_salary, Decimal('0.00'))
        self.assertEqual(self.period.total_gross_pay, slip.gross_salary)
