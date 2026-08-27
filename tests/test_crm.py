"""
Unit Tests for apps.crm:
Customer directory, Credit limit tracking, Leads, Predictive scoring, and Opportunity stages.
"""

from decimal import Decimal
from django.test import TestCase
from apps.accounts.models import User
from apps.organization.models import Currency
from apps.crm.models import CustomerCategory, Customer, OpportunityStage, Opportunity, Lead
from apps.crm.lead_scoring import LeadScoringEngine

class CRMTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.category = CustomerCategory.objects.create(name="Strategic Enterprise", code="CAT-STRAT", discount_percentage=Decimal('15.00'))
        self.customer = Customer.objects.create(
            customer_code="CUST-501",
            name="MegaCorp Global Logistics",
            category=self.category,
            email="procurement@megacorp.internal",
            credit_limit=Decimal('200000.00'),
            payment_terms_days=30,
            currency=self.usd
        )
        self.stage_new = OpportunityStage.objects.create(name="Discovery", stage_order=1, probability_percent=25)
        self.stage_won = OpportunityStage.objects.create(name="Won", stage_order=4, probability_percent=100, is_won=True)

    def test_customer_creation_and_credit_limit(self):
        self.assertEqual(self.customer.customer_code, "CUST-501")
        self.assertEqual(self.customer.credit_limit, Decimal('200000.00'))
        self.assertEqual(self.customer.category.discount_percentage, Decimal('15.00'))

    def test_predictive_lead_scoring_engine(self):
        lead = Lead.objects.create(
            first_name="Arthur",
            last_name="Dent",
            email="a.dent@hitchhiker-corp.com",
            company_name="Hitchhiker Industries",
            job_title="Chief Technology Officer",
            estimated_value=Decimal('75000.00'),
            source="referral",
            status="qualified"
        )
        score_res = LeadScoringEngine.calculate_lead_score(lead)
        self.assertGreaterEqual(score_res['total_score'], 80)
        self.assertIn("A - Sales Qualified", score_res['grade'])

    def test_opportunity_stage_progression(self):
        opp = Opportunity.objects.create(
            title="Cloud Migration Phase 1",
            customer=self.customer,
            stage=self.stage_new,
            expected_revenue=Decimal('120000.00'),
            probability_percent=25
        )
        self.assertEqual(opp.stage.name, "Discovery")
        opp.stage = self.stage_won
        opp.probability_percent = 100
        opp.save()
        opp.refresh_from_db()
        self.assertTrue(opp.stage.is_won)
