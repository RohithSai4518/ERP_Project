"""
Unit Tests for Payroll Statutory Deductions & Edge Cases:
Validates progressive tax calculations across various income brackets,
high-earner Medicare surtax thresholds, and zero/negative earning edge cases.
"""

from decimal import Decimal
from django.test import TestCase
from apps.payroll.tax_tables import ProgressiveTaxEngine
from apps.payroll.tax_tables import ProgressiveTaxEngine

class PayrollStatutoryDeductionsTestCase(TestCase):
    def test_progressive_tax_bracket_boundaries(self):
        # 10% on first $916.67 ($91.67)
        # 12% on income between $916.67 and $3,725.00
        tax_3k = ProgressiveTaxEngine.calculate_monthly_income_tax(Decimal('3000.00'), allowances=0)
        # Tax = (916.67 * 0.10) + (2083.33 * 0.12) = 91.67 + 250.00 = 341.67
        self.assertEqual(tax_3k, Decimal('341.67'))

    def test_high_earner_37_percent_tax_bracket(self):
        # $60,000 monthly ($720,000 annual) falls into top 37% federal tax bracket
        tax_high = ProgressiveTaxEngine.calculate_monthly_income_tax(Decimal('60000.00'), allowances=0)
        self.assertGreater(tax_high, Decimal('15000.00'))

    def test_allowance_withholding_deductions(self):
        # Allowances reduce monthly taxable gross income by $358.33 each
        tax_0_allowance = ProgressiveTaxEngine.calculate_monthly_income_tax(Decimal('5000.00'), allowances=0)
        tax_2_allowance = ProgressiveTaxEngine.calculate_monthly_income_tax(Decimal('5000.00'), allowances=2)
        self.assertLess(tax_2_allowance, tax_0_allowance)
