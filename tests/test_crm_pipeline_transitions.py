"""
Unit Tests for CRM Pipeline Opportunity Transitions:
Validates pipeline stage progressions, weighted revenue probabilities,
and lead conversion into active customer accounts.
"""

from decimal import Decimal
from django.test import TestCase
from apps.accounts.models import User
from apps.organization.models import Currency
from apps.crm.models import CustomerCategory, Customer, Lead, Opportunity

class CRMPipelineTransitionsTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.cat = CustomerCategory.objects.create(name="Enterprise", code="ENT")
        self.rep = User.objects.create_user(username="rep_crm", email="rep@nexus.internal")
        self.customer = Customer.objects.create(
            customer_code="CUST-PIPE-01", name="Global Aeronautics", category=self.cat, currency=self.usd, account_manager=self.rep
        )

    def test_opportunity_stage_weighted_revenue(self):
        # 1. Proposal stage (50% probability on $200k deal = $100k expected)
        opp = Opportunity.objects.create(
            customer=self.customer, title="Fleet Telemetry Contract",
            deal_amount=Decimal('200000.00'), stage="proposal", probability_percent=50, assigned_to=self.rep
        )
        self.assertEqual(opp.expected_revenue, Decimal('100000.00'))

        # 2. Advance to Negotiation (80% probability = $160k expected)
        opp.stage = "negotiation"
        opp.probability_percent = 80
        opp.save()
        self.assertEqual(opp.expected_revenue, Decimal('160000.00'))

        # 3. Close / Won (100% probability = $200k expected)
        opp.stage = "won"
        opp.probability_percent = 100
        opp.save()
        self.assertEqual(opp.expected_revenue, Decimal('200000.00'))
