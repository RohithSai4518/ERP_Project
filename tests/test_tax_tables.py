"""
Unit Tests for apps.payroll.tax_tables:
Tests Progressive Federal Tax Brackets, FICA Limits, and Net Pay Breakdowns.
"""

from decimal import Decimal
from django.test import TestCase
from apps.payroll.tax_tables import ProgressiveTaxEngine

class TaxTablesTestCase(TestCase):
    def test_zero_or_negative_gross_income_tax(self):
        self.assertEqual(ProgressiveTaxEngine.calculate_monthly_income_tax(Decimal('0.00')), Decimal('0.00'))
        self.assertEqual(ProgressiveTaxEngine.calculate_monthly_income_tax(Decimal('-500.00')), Decimal('0.00'))

    def test_first_bracket_income_tax(self):
        # $800 gross with 0 allowances -> 10% = $80.00
        tax = ProgressiveTaxEngine.calculate_monthly_income_tax(Decimal('800.00'), allowances=0)
        self.assertEqual(tax, Decimal('80.00'))

    def test_fica_withholdings_within_and_above_cap(self):
        # Within Social Security cap ($10,000)
        ss, med = ProgressiveTaxEngine.calculate_fica_withholdings(Decimal('10000.00'))
        self.assertEqual(ss, Decimal('620.00'))     # 6.2%
        self.assertEqual(med, Decimal('145.00'))    # 1.45%

        # Above Additional Medicare threshold ($20,000)
        # SS capped at $14,050 * 6.2% = $871.10
        # Med = 20,000 * 1.45% = 290.00 + (20,000 - 16,666.67) * 0.9% ($30.00) = $320.00
        ss_high, med_high = ProgressiveTaxEngine.calculate_fica_withholdings(Decimal('20000.00'))
        self.assertEqual(ss_high, Decimal('871.10'))
        self.assertGreater(med_high, Decimal('290.00'))

    def test_full_payroll_breakdown_integrity(self):
        res = ProgressiveTaxEngine.calculate_full_payroll_breakdown(
            basic_salary=Decimal('5000.00'),
            allowances=Decimal('1000.00'),
            bonuses=Decimal('500.00'),
            deductions=Decimal('100.00'),
            allowances_count=1
        )
        self.assertEqual(res['gross_earnings'], Decimal('6500.00'))
        self.assertEqual(
            res['gross_earnings'] - res['total_deductions'],
            res['net_disbursement']
        )
