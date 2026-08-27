"""Regression tests for executive analytics and planning services."""

from datetime import date
from decimal import Decimal
from django.test import TestCase
from apps.reports.enterprise_analytics import (
    CashFlowForecastService,
    DecimalMath,
    DateRange,
    SalesFunnelAnalytics,
    SupplierScorecardService,
)
from apps.accounts.models import User
from apps.crm.models import Customer, Opportunity, PipelineStage
from apps.organization.models import Company, CurrencyConfiguration
from apps.procurement.models import Supplier


class DecimalMathTests(TestCase):
    def test_money_rounds_half_up(self):
        self.assertEqual(DecimalMath.money("10.005"), Decimal("10.01"))

    def test_percent_handles_zero_denominator(self):
        self.assertEqual(DecimalMath.percent(10, 0), Decimal("0.00"))


class DateRangeTests(TestCase):
    def test_contains_is_inclusive(self):
        period = DateRange(date(2026, 1, 1), date(2026, 1, 31))
        self.assertTrue(period.contains(date(2026, 1, 1)))
        self.assertTrue(period.contains(date(2026, 1, 31)))
        self.assertFalse(period.contains(date(2026, 2, 1)))


class SalesFunnelAnalyticsTests(TestCase):
    def setUp(self):
        currency = CurrencyConfiguration.objects.create(code="TST", name="Test Dollar", symbol="$", is_base_currency=True)
        self.company = Company.objects.create(code="ANALYTICS", name="Analytics Company", tax_identifier="AN-1", currency=currency)
        self.user = User.objects.create_user(username="analytics", email="analytics@example.com", password="StrongPass123!")
        self.customer = Customer.objects.create(company=self.company, customer_code="C-1", name="Customer One", currency=currency)
        self.open_stage = PipelineStage.objects.create(code="DISCOVERY", name="Discovery", order_sequence=1, win_probability_percent=40)
        self.won_stage = PipelineStage.objects.create(code="WON", name="Won", order_sequence=2, win_probability_percent=100, is_won=True)
        Opportunity.objects.create(opportunity_code="OP-1", title="Open Deal", customer=self.customer, stage=self.open_stage, deal_amount=Decimal("1000.00"), assigned_to=self.user)
        Opportunity.objects.create(opportunity_code="OP-2", title="Won Deal", customer=self.customer, stage=self.won_stage, deal_amount=Decimal("500.00"), assigned_to=self.user)

    def test_summary_calculates_weighted_pipeline_and_win_rate(self):
        report = SalesFunnelAnalytics.summarize(as_of=date(2026, 8, 27))
        self.assertEqual(report["total_pipeline"], Decimal("1500.00"))
        self.assertEqual(report["weighted_pipeline"], Decimal("900.00"))
        self.assertEqual(report["active_opportunities"], 1)
        self.assertEqual(report["win_rate"], Decimal("100.00"))

    def test_customer_concentration_returns_share(self):
        rows = SalesFunnelAnalytics.customer_concentration()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["share"], Decimal("100.00"))


class CashFlowForecastTests(TestCase):
    def test_empty_forecast_is_balanced(self):
        report = CashFlowForecastService.forecast(as_of=date(2026, 8, 27), horizon_days=30)
        self.assertEqual(report["total_inflows"], Decimal("0.00"))
        self.assertEqual(report["total_outflows"], Decimal("0.00"))
        self.assertEqual(report["net_change"], Decimal("0.00"))


class SupplierScorecardTests(TestCase):
    def test_empty_supplier_scorecard_is_empty(self):
        self.assertEqual(SupplierScorecardService.build(), [])
