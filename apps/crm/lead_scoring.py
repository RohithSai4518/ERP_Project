"""
Nexus ERP - Predictive Lead Scoring & Opportunity Qualification Engine
Computes multi-factor heuristic quality scores and conversion probabilities
based on BANT (Budget, Authority, Need, Timeline) and engagement signals.
"""

from decimal import Decimal
from apps.crm.models import Lead, Opportunity

class LeadScoringEngine:
    """
    Lead qualification and opportunity probability calculation engine.
    """

    @classmethod
    def calculate_lead_score(cls, lead: Lead) -> dict:
        """
        Calculates 100-point BANT and fit score for an inbound sales lead.
        """
        score = 0
        factors = []

        # 1. Contact Quality (Max 25 pts)
        if lead.email and '@' in lead.email and not lead.email.endswith(('@gmail.com', '@yahoo.com', '@hotmail.com')):
            score += 15
            factors.append(('Corporate Domain Email Verified', 15))
        elif lead.email:
            score += 5
            factors.append(('Personal Email Provided', 5))

        if lead.phone:
            score += 10
            factors.append(('Direct Telephone Line Provided', 10))

        # 2. Company & Title Fit (Max 25 pts)
        if lead.company_name:
            score += 10
            factors.append(('Company Name Specified', 10))

        if lead.job_title:
            title_lower = lead.job_title.lower()
            if any(t in title_lower for t in ['director', 'vp', 'head', 'chief', 'ceo', 'cfo', 'cto', 'president', 'manager']):
                score += 15
                factors.append(('Decision Maker / Executive Title', 15))
            else:
                score += 5
                factors.append(('Standard Job Title', 5))

        # 3. Estimated Value / Budget Scope (Max 30 pts)
        if lead.estimated_value >= Decimal('50000.00'):
            score += 30
            factors.append(('High-Value Deal Scope ($50k+)', 30))
        elif lead.estimated_value >= Decimal('10000.00'):
            score += 20
            factors.append(('Mid-Value Deal Scope ($10k-$50k)', 20))
        elif lead.estimated_value > Decimal('0.00'):
            score += 10
            factors.append(('Small Deal Scope (<$10k)', 10))

        # 4. Lead Source Quality (Max 20 pts)
        source_scores = {
            'referral': 20,
            'direct': 15,
            'organic': 12,
            'campaign': 10,
            'cold_call': 5,
        }
        src_pt = source_scores.get(lead.source, 10)
        score += src_pt
        factors.append((f'Lead Source ({lead.get_source_display()})', src_pt))

        # Grading Tier
        if score >= 80:
            grade = 'A - Sales Qualified Hot Lead (SQL)'
            action = 'Immediate Account Executive Outreach Required within 2 Hours'
        elif score >= 60:
            grade = 'B - Marketing Qualified Lead (MQL)'
            action = 'Assign to BDR for Discovery Call & Demo Scheduling'
        elif score >= 40:
            grade = 'C - Nurture Lead'
            action = 'Enroll in Automated Drip Campaign'
        else:
            grade = 'D - Unqualified / Low Intent'
            action = 'Review and Archive if non-responsive'

        return {
            'total_score': score,
            'grade': grade,
            'recommended_action': action,
            'scoring_breakdown': factors,
        }
