"""
Unit Tests for apps.sales.services.credit_limit_manager:
Tests Customer Credit Limit Utilization, AR Exposure, and Automated Order Holds.
"""

from decimal import Decimal
from django.test import TestCase
from apps.organization.models import Currency
from apps.crm.models import CustomerCategory, Customer
from apps.sales.models import CustomerInvoice
from apps.sales.services.credit_limit_manager import CreditLimitManager

class CreditLimitTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.cat = CustomerCategory.objects.create(name="Standard", code="STD")
        self.customer = Customer.objects.create(
            customer_code="CUST-CREDIT-01",
            name="Apex Dynamics",
            category=self.cat,
            credit_limit=Decimal('50000.00'),
            currency=self.usd
        )

    def test_credit_exposure_within_limit(self):
        res = CreditLimitManager.evaluate_customer_credit_exposure(self.customer, prospective_order_amount=Decimal('20000.00'))
        self.assertFalse(res['is_credit_hold_required'])
        self.assertEqual(res['available_credit'], Decimal('30000.00'))
        self.assertEqual(res['recommendation'], 'APPROVE_ORDER')

    def test_credit_exposure_exceeded_triggers_hold(self):
        res = CreditLimitManager.evaluate_customer_credit_exposure(self.customer, prospective_order_amount=Decimal('60000.00'))
        self.assertTrue(res['is_credit_hold_required'])
        self.assertEqual(res['available_credit'], Decimal('0.00'))
        self.assertIn('BLOCK_ORDER', res['recommendation'])
