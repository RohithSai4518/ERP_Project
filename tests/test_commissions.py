"""
Unit Tests for apps.sales.commissions:
Tests Sales Rep Commission tiers, Quota accelerators, and Over-attainment payouts.
"""

from decimal import Decimal
from django.test import TestCase
from apps.accounts.models import User
from apps.sales.commissions import SalesCommissionEngine

class MockSalesOrder:
    def __init__(self, subtotal):
        self.subtotal = Decimal(str(subtotal))

class SalesCommissionsTestCase(TestCase):
    def setUp(self):
        self.rep = User.objects.create_user(username="top_closer", email="closer@nexus.internal")

    def test_standard_quota_attainment_commission(self):
        quota = Decimal('100000.00')
        orders = [MockSalesOrder(50000.00), MockSalesOrder(50000.00)] # $100k total (100% quota)
        
        # 5% of 100k = $5,000
        res = SalesCommissionEngine.calculate_rep_commissions(self.rep, quota, orders)
        self.assertEqual(res['quota_attainment_percent'], Decimal('100.00'))
        self.assertEqual(res['effective_commission_payout'], Decimal('5000.00'))
        self.assertFalse(res['is_accelerator_unlocked'])

    def test_accelerator_over_quota_commission(self):
        quota = Decimal('100000.00')
        orders = [MockSalesOrder(120000.00)] # $120k total (120% quota)
        
        # Base 100k @ 5% ($5,000) + Excess 20k @ 7.5% ($1,500) = $6,500
        res = SalesCommissionEngine.calculate_rep_commissions(self.rep, quota, orders)
        self.assertEqual(res['quota_attainment_percent'], Decimal('120.00'))
        self.assertEqual(res['effective_commission_payout'], Decimal('6500.00'))
        self.assertTrue(res['is_accelerator_unlocked'])
