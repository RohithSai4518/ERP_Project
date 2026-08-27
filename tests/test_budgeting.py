"""
Unit Tests for apps.accounting.budgeting:
Tests Department Budget vs Actual Variance calculations, burn rates, and forecasts.
"""

from decimal import Decimal
from django.test import TestCase
from apps.organization.models import Company, Department, Currency
from apps.accounting.budgeting import BudgetVarianceEngine

class BudgetingTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)
        self.dept = Department.objects.create(company=self.company, name="Engineering", code="DEP-ENG")

    def test_budget_variance_calculation(self):
        # Annual Budget = $400,000. Q3 (75% completed) -> Prorated budget = $300,000
        res = BudgetVarianceEngine.calculate_budget_variance(
            department=self.dept,
            annual_budget=Decimal('400000.00'),
            current_quarter=3
        )
        self.assertEqual(res['department_code'], "DEP-ENG")
        self.assertEqual(res['ytd_prorated_budget'], Decimal('300000.00'))
        self.assertIn('variance_status', res)
        self.assertIn('projected_annual_spend', res)
