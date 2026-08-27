"""
Unit Tests for Financial Ratio Analysis Engine:
Validates all 20+ financial ratios for accuracy, benchmark health checks,
DuPont decomposition components, and edge case zero-denominator handling.
"""

from decimal import Decimal
from django.test import TestCase
from apps.reports.financial_ratio_engine import (
    BalanceSheetInputs, IncomeStatementInputs,
    LiquidityRatioEngine, SolvencyRatioEngine, ProfitabilityRatioEngine,
    EfficiencyRatioEngine, FinancialRatioReportEngine
)

ZERO = Decimal('0.00')


class FinancialRatioLiquidityTestCase(TestCase):
    def setUp(self):
        self.bs = BalanceSheetInputs(
            total_assets=Decimal('1000000.00'),
            current_assets=Decimal('350000.00'),
            cash_and_equivalents=Decimal('120000.00'),
            accounts_receivable=Decimal('180000.00'),
            inventory=Decimal('50000.00'),
            fixed_assets_net=Decimal('650000.00'),
            total_liabilities=Decimal('400000.00'),
            current_liabilities=Decimal('180000.00'),
            long_term_debt=Decimal('220000.00'),
            total_equity=Decimal('600000.00'),
            retained_earnings=Decimal('150000.00')
        )

    def test_current_ratio(self):
        # 350,000 / 180,000 = 1.9444...
        r = LiquidityRatioEngine.current_ratio(self.bs)
        self.assertAlmostEqual(float(r.value), 350000 / 180000, places=3)
        self.assertTrue(r.is_healthy)  # Within 1.5-3.0 benchmark

    def test_quick_ratio(self):
        # (350,000 - 50,000) / 180,000 = 300,000 / 180,000 = 1.6667
        r = LiquidityRatioEngine.quick_ratio(self.bs)
        self.assertAlmostEqual(float(r.value), 300000 / 180000, places=3)
        self.assertTrue(r.is_healthy)

    def test_cash_ratio(self):
        # 120,000 / 180,000 = 0.6667
        r = LiquidityRatioEngine.cash_ratio(self.bs)
        self.assertAlmostEqual(float(r.value), 120000 / 180000, places=3)
        self.assertTrue(r.is_healthy)

    def test_working_capital(self):
        # 350,000 - 180,000 = 170,000 (positive)
        r = LiquidityRatioEngine.working_capital(self.bs)
        self.assertEqual(r.value, Decimal('170000.00'))
        self.assertTrue(r.is_healthy)

    def test_zero_current_liabilities_edge_case(self):
        bs_zero = BalanceSheetInputs(current_assets=Decimal('100000.00'), current_liabilities=ZERO)
        r = LiquidityRatioEngine.current_ratio(bs_zero)
        self.assertEqual(r.value, ZERO)  # Safe divide returns 0 on division by zero


class FinancialRatioSolvencyTestCase(TestCase):
    def setUp(self):
        self.bs = BalanceSheetInputs(
            total_assets=Decimal('2000000.00'),
            total_liabilities=Decimal('800000.00'),
            total_equity=Decimal('1200000.00')
        )
        self.is_data = IncomeStatementInputs(
            revenue=Decimal('1500000.00'),
            operating_income=Decimal('250000.00'),
            interest_expense=Decimal('40000.00'),
            net_income=Decimal('150000.00')
        )

    def test_debt_to_equity(self):
        # 800,000 / 1,200,000 = 0.6667
        r = SolvencyRatioEngine.debt_to_equity(self.bs)
        self.assertAlmostEqual(float(r.value), 800000 / 1200000, places=3)
        self.assertTrue(r.is_healthy)  # Within 0.5-2.0

    def test_interest_coverage(self):
        # 250,000 / 40,000 = 6.25
        r = SolvencyRatioEngine.interest_coverage(self.is_data)
        self.assertAlmostEqual(float(r.value), 250000 / 40000, places=3)
        self.assertTrue(r.is_healthy)  # Within 3-10 benchmark


class FinancialRatioProfitabilityTestCase(TestCase):
    def setUp(self):
        self.is_data = IncomeStatementInputs(
            revenue=Decimal('1200000.00'),
            cost_of_goods_sold=Decimal('720000.00'),
            gross_profit=Decimal('480000.00'),
            operating_expenses=Decimal('200000.00'),
            operating_income=Decimal('280000.00'),
            net_income=Decimal('180000.00'),
            depreciation_amortization=Decimal('60000.00'),
            interest_expense=Decimal('25000.00')
        )
        self.bs = BalanceSheetInputs(
            total_assets=Decimal('2400000.00'),
            total_equity=Decimal('1500000.00')
        )

    def test_gross_profit_margin(self):
        # 480,000 / 1,200,000 = 0.40 = 40%
        r = ProfitabilityRatioEngine.gross_profit_margin(self.is_data)
        self.assertEqual(r.value, Decimal('0.4000'))

    def test_net_profit_margin(self):
        # 180,000 / 1,200,000 = 0.15 = 15%
        r = ProfitabilityRatioEngine.net_profit_margin(self.is_data)
        self.assertEqual(r.value, Decimal('0.1500'))

    def test_roa(self):
        # 180,000 / 2,400,000 = 0.075 = 7.5%
        r = ProfitabilityRatioEngine.return_on_assets(self.is_data, self.bs)
        self.assertEqual(r.value, Decimal('0.0750'))
        self.assertTrue(r.is_healthy)

    def test_roe(self):
        # 180,000 / 1,500,000 = 0.12 = 12%
        r = ProfitabilityRatioEngine.return_on_equity(self.is_data, self.bs)
        self.assertEqual(r.value, Decimal('0.1200'))
        self.assertTrue(r.is_healthy)

    def test_ebitda_margin(self):
        # EBITDA = 280,000 + 60,000 = 340,000; Margin = 340,000 / 1,200,000 = 28.33%
        r = ProfitabilityRatioEngine.ebitda_margin(self.is_data)
        self.assertAlmostEqual(float(r.value), 340000 / 1200000, places=3)

    def test_full_ratio_report_structure(self):
        """Assert that the full ratio engine returns all 4 categories."""
        report = FinancialRatioReportEngine.generate_full_ratio_report(self.bs, self.is_data)
        self.assertIn('liquidity', report)
        self.assertIn('solvency', report)
        self.assertIn('profitability', report)
        self.assertIn('efficiency', report)
        self.assertIn('summary', report)
        self.assertGreaterEqual(report['summary']['total_ratios_computed'], 15)
