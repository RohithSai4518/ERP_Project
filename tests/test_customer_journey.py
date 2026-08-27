"""
Unit Tests for apps.crm.customer_journey:
Tests RFM (Recency, Frequency, Monetary) Customer Scoring and Churn Risk Segmentation.
"""

from decimal import Decimal
from django.test import TestCase
from apps.organization.models import Currency
from apps.crm.models import CustomerCategory, Customer
from apps.crm.customer_journey import CustomerLifecycleEngine

class CustomerJourneyTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=1.0, is_base=True)
        self.cat = CustomerCategory.objects.create(name="Enterprise", code="ENT")
        self.customer = Customer.objects.create(
            customer_code="CUST-JOURNEY-01",
            name="Apex Dynamics",
            category=self.cat,
            currency=self.usd
        )

    def test_new_prospect_rfm_score(self):
        rfm = CustomerLifecycleEngine.calculate_rfm_score(self.customer)
        self.assertEqual(rfm['customer_code'], "CUST-JOURNEY-01")
        self.assertEqual(rfm['order_frequency'], 0)
        self.assertEqual(rfm['segment'], 'New / Prospect')
        self.assertEqual(rfm['health_score'], 30)
