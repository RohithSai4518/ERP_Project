"""
Unit Tests for apps.organization:
Company, Multi-branch, Department hierarchies, Fiscal Periods, and Tax Rates.
"""

import datetime
from decimal import Decimal
from django.test import TestCase
from apps.organization.models import Company, Branch, Department, FiscalPeriod, TaxRate, Currency

class OrganizationTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(
            code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True
        )
        self.company = Company.objects.create(
            name="Apex Technologies Inc.",
            legal_name="Apex Technologies Incorporated",
            base_currency=self.usd
        )
        self.hq_branch = Branch.objects.create(
            company=self.company,
            name="HQ New York",
            code="BR-NY-01",
            city="New York",
            country="USA",
            is_headquarters=True
        )
        self.parent_dept = Department.objects.create(
            company=self.company,
            name="Engineering",
            code="DEP-ENG"
        )
        self.child_dept = Department.objects.create(
            company=self.company,
            name="DevOps & Infrastructure",
            code="DEP-OPS",
            parent_department=self.parent_dept
        )

    def test_company_creation(self):
        self.assertEqual(str(self.company), "Apex Technologies Inc.")
        self.assertEqual(self.company.base_currency.code, "USD")

    def test_branch_and_departments(self):
        self.assertEqual(self.hq_branch.company, self.company)
        self.assertTrue(self.hq_branch.is_headquarters)
        self.assertEqual(self.child_dept.parent_department, self.parent_dept)
        self.assertIn(self.child_dept, self.parent_dept.subdepartments.all())

    def test_fiscal_period_calculations(self):
        fp = FiscalPeriod.objects.create(
            company=self.company,
            name="Period 01 - Jan 2026",
            code="FP-2026-01",
            fiscal_year=2026,
            period_number=1,
            start_date=datetime.date(2026, 1, 1),
            end_date=datetime.date(2026, 1, 31),
            is_closed=False
        )
        self.assertEqual(fp.fiscal_year, 2026)
        self.assertFalse(fp.is_closed)

    def test_tax_rate_calculation(self):
        tax = TaxRate.objects.create(
            name="Sales Tax 10%",
            code="TAX-10",
            rate_percent=Decimal('10.00'),
            is_sales_tax=True
        )
        taxable_amount = Decimal('250.00')
        tax_val = (taxable_amount * (tax.rate_percent / Decimal('100.0'))).quantize(Decimal('0.01'))
        self.assertEqual(tax_val, Decimal('25.00'))
