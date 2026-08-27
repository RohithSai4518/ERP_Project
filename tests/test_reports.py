"""
Unit Tests for apps.reports:
A/R Aging Analysis, Inventory Valuation, and Streaming CSV Export services.
"""

from decimal import Decimal
from django.test import TestCase
from apps.reports.services import ReportsAnalyticsService

class ReportsTestCase(TestCase):
    def test_ar_aging_report_structure(self):
        report = ReportsAnalyticsService.generate_ar_aging_report()
        self.assertIn('buckets', report)
        self.assertIn('lines', report)
        self.assertIn('current', report['buckets'])
        self.assertIn('days_31_60', report['buckets'])
        self.assertIn('days_61_90', report['buckets'])
        self.assertIn('days_90_plus', report['buckets'])
        self.assertIn('total', report['buckets'])

    def test_inventory_valuation_report_structure(self):
        report = ReportsAnalyticsService.generate_inventory_valuation_report()
        self.assertIn('lines', report)
        self.assertIn('total_valuation', report)
