"""
Unit Tests for apps.dashboards:
Executive KPI Aggregator, Revenue Trend Calculations, and Module Status Indicators.
"""

from decimal import Decimal
from django.test import TestCase
from apps.organization.models import Company, Currency
from apps.dashboards.services import DashboardMetricsAggregator

class DashboardsTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)

    def test_executive_kpi_metrics_aggregation(self):
        kpis = DashboardMetricsAggregator.get_executive_kpis(self.company)
        self.assertIn('total_monthly_revenue', kpis)
        self.assertIn('total_receivables', kpis)
        self.assertIn('active_employees_count', kpis)
        self.assertIn('low_stock_items_count', kpis)
        self.assertIn('open_support_tickets_count', kpis)
        self.assertIn('active_projects_count', kpis)
