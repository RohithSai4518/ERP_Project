"""
Unit Tests for apps.payroll.benefit_deductions:
Tests 401(k) Employer Matching formula and Section 125 Pre-Tax tax savings.
"""

from decimal import Decimal
from django.test import TestCase
from apps.payroll.benefit_deductions import BenefitDeductionEngine

class BenefitDeductionsTestCase(TestCase):
    def test_401k_match_formula(self):
        # Monthly gross = $10,000. Employee defers 6%.
        # Employee contrib = $600. Employer matches 50% up to 6% = $300.
        res = BenefitDeductionEngine.calculate_401k_match(
            monthly_gross=Decimal('10000.00'),
            employee_deferral_percent=Decimal('6.00'),
            match_rate=Decimal('0.50'),
            match_cap_percent=Decimal('6.00')
        )
        self.assertEqual(res['employee_contribution'], Decimal('600.00'))
        self.assertEqual(res['employer_match_amount'], Decimal('300.00'))
        self.assertEqual(res['total_401k_remitted'], Decimal('900.00'))

    def test_section_125_pretax_savings(self):
        # $500 pretax deduction at 22% marginal + 7.65% FICA = 29.65%
        # Tax savings = $500 * 0.2965 = $148.25
        res = BenefitDeductionEngine.calculate_section_125_pretax_savings(
            monthly_pretax_deductions=Decimal('500.00'),
            marginal_tax_rate=Decimal('0.22'),
            fica_rate=Decimal('0.0765')
        )
        self.assertEqual(res['estimated_monthly_tax_savings'], Decimal('148.25'))
        self.assertEqual(res['net_effective_benefit_cost'], Decimal('351.75'))
