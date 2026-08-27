"""
Unit Tests for apps.sales.subscription_billing:
Tests MRR/ARR metric aggregation and Prorated Mid-Cycle Upgrade calculations.
"""

from decimal import Decimal
from django.test import TestCase
from apps.sales.subscription_billing import SubscriptionBillingEngine

class SubscriptionBillingTestCase(TestCase):
    def test_mrr_and_arr_aggregation(self):
        contracts = [
            {'billing_frequency': 'monthly', 'recurring_amount': Decimal('500.00')},
            {'billing_frequency': 'annual', 'recurring_amount': Decimal('12000.00')}, # $1,000 / mo
            {'billing_frequency': 'quarterly', 'recurring_amount': Decimal('3000.00')}, # $1,000 / mo
        ]

        res = SubscriptionBillingEngine.calculate_mrr_and_arr(contracts)
        # Total MRR = 500 + 1000 + 1000 = $2,500.00
        self.assertEqual(res['monthly_recurring_revenue_mrr'], Decimal('2500.00'))
        # Total ARR = $2,500 * 12 = $30,000.00
        self.assertEqual(res['annual_recurring_revenue_arr'], Decimal('30000.00'))
        # ARPA = 2500 / 3 = 833.33
        self.assertEqual(res['average_revenue_per_account_arpa'], Decimal('833.33'))

    def test_prorated_upgrade_calculation(self):
        # Upgrading from $100/mo to $400/mo on Day 16 of a 30-day month
        # Delta = $300/mo. Remaining days = 30 - 16 + 1 = 15 days (half month)
        # Prorated charge = $300 * (15/30) = $150.00
        prorated = SubscriptionBillingEngine.calculate_prorated_upgrade(
            old_monthly_rate=Decimal('100.00'),
            new_monthly_rate=Decimal('400.00'),
            effective_day_of_month=16,
            days_in_month=30
        )
        self.assertEqual(prorated, Decimal('150.00'))
