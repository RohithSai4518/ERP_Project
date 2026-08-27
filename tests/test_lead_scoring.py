"""
Unit Tests for apps.crm.lead_scoring:
Tests BANT Multi-Factor Lead Scoring Heuristics and Priority Tier Grading.
"""

from decimal import Decimal
from django.test import TestCase
from apps.crm.models import Lead
from apps.crm.lead_scoring import LeadScoringEngine

class LeadScoringTestCase(TestCase):
    def test_hot_enterprise_lead_scoring(self):
        lead = Lead.objects.create(
            first_name="Bruce",
            last_name="Wayne",
            email="bruce.wayne@wayneenterprises.com",
            phone="+1 555-0100",
            company_name="Wayne Enterprises",
            job_title="Chief Executive Officer",
            estimated_value=Decimal('100000.00'),
            source="referral"
        )
        res = LeadScoringEngine.calculate_lead_score(lead)
        self.assertGreaterEqual(res['total_score'], 80)
        self.assertIn('Hot Lead', res['grade'])

    def test_unqualified_lead_scoring(self):
        lead = Lead.objects.create(
            first_name="Anonymous",
            last_name="User",
            email="anon@gmail.com",
            job_title="Student",
            estimated_value=Decimal('0.00'),
            source="cold_call"
        )
        res = LeadScoringEngine.calculate_lead_score(lead)
        self.assertLess(res['total_score'], 40)
        self.assertIn('Unqualified', res['grade'])
