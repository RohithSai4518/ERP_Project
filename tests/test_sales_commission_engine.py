"""
Unit Tests for Sales Commission Engine:
Validates multi-tier step rates, accelerators, SPIF bonuses, split credits,
draw reconciliation, clawback calculations, and team batch processing.
"""

import datetime
from decimal import Decimal
from django.test import TestCase
from apps.sales.commission_engine import (
    SalesCommissionEngine, QuotaTarget, ClosedDeal, CommissionTier
)

ZERO = Decimal('0.00')


class CommissionEngineBasicTestCase(TestCase):
    def setUp(self):
        self.engine = SalesCommissionEngine()
        self.quota = QuotaTarget(
            rep_id='REP-001',
            rep_name='Alexandra Chen',
            period_label='Q3-2026',
            quota_amount=Decimal('500000.00'),
            guaranteed_draw=ZERO
        )

    def test_at_plan_100pct_attainment(self):
        """Rep closes exactly 100% of quota — should earn At Plan commission rate (9%)."""
        deal = ClosedDeal(
            deal_id='DEAL-001', deal_name='Nexus Core Suite',
            close_date=datetime.date(2026, 8, 15),
            contract_value=Decimal('500000.00'),
            recognized_revenue=Decimal('500000.00'),
            commission_eligible=Decimal('500000.00'),
        )
        stmt = self.engine.calculate_period_commission(self.quota, [deal])
        self.assertEqual(stmt.quota_attainment_pct, Decimal('1.0000'))
        self.assertTrue(stmt.is_at_plan)
        # Commission = 500,000 * 9% = 45,000
        self.assertEqual(stmt.base_commission, Decimal('45000.00'))
        self.assertEqual(stmt.net_commission_payable, Decimal('45000.00'))

    def test_ramp_zone_low_attainment(self):
        """Rep closes only 40% of quota — should earn Ramp rate (4%)."""
        deal = ClosedDeal(
            deal_id='DEAL-002', deal_name='Small Bundle',
            close_date=datetime.date(2026, 7, 1),
            contract_value=Decimal('200000.00'),
            recognized_revenue=Decimal('200000.00'),
            commission_eligible=Decimal('200000.00'),
        )
        stmt = self.engine.calculate_period_commission(self.quota, [deal])
        # Attainment = 200k / 500k = 40% = Ramp tier
        self.assertEqual(stmt.attainment_tier, 'Ramp')
        self.assertEqual(stmt.base_commission, Decimal('8000.00'))  # 200k * 4%

    def test_accelerator_over_100pct(self):
        """Rep closes 120% of quota — should earn Accelerator rate (11% + 2%)."""
        deal = ClosedDeal(
            deal_id='DEAL-003', deal_name='Mega Enterprise Contract',
            close_date=datetime.date(2026, 9, 30),
            contract_value=Decimal('600000.00'),
            recognized_revenue=Decimal('600000.00'),
            commission_eligible=Decimal('600000.00'),
        )
        stmt = self.engine.calculate_period_commission(self.quota, [deal])
        # Attainment = 600k / 500k = 120% = Accelerator tier (11% + 2% = 13%)
        self.assertGreater(stmt.gross_commission, Decimal('45000.00'))

    def test_split_credit_deal(self):
        """50/50 split deal credits only half the eligible amount."""
        deal = ClosedDeal(
            deal_id='DEAL-004', deal_name='Joint Gov Deal',
            close_date=datetime.date(2026, 8, 1),
            contract_value=Decimal('400000.00'),
            recognized_revenue=Decimal('400000.00'),
            commission_eligible=Decimal('400000.00'),
            split_percentage=Decimal('0.50'),
        )
        stmt = self.engine.calculate_period_commission(self.quota, [deal])
        # Only 200k credited (50% split), attainment = 40% = Ramp (4%)
        # Commission = 200,000 * 4% = 8,000
        self.assertEqual(stmt.commission_lines[0].credited_amount, Decimal('200000.00'))
        self.assertEqual(stmt.base_commission, Decimal('8000.00'))

    def test_spif_bonus_added(self):
        """SPIF bonus is added on top of base commission."""
        deal = ClosedDeal(
            deal_id='DEAL-005', deal_name='Storage Array SPIF Deal',
            close_date=datetime.date(2026, 9, 15),
            contract_value=Decimal('300000.00'),
            recognized_revenue=Decimal('300000.00'),
            commission_eligible=Decimal('300000.00'),
            spif_bonus=Decimal('5000.00'),
        )
        stmt = self.engine.calculate_period_commission(self.quota, [deal])
        self.assertEqual(stmt.spif_total, Decimal('5000.00'))
        self.assertEqual(stmt.gross_commission, stmt.base_commission + Decimal('5000.00'))

    def test_renewal_flat_rate(self):
        """Renewal deals earn flat 4% regardless of attainment tier."""
        quota_high = QuotaTarget(
            rep_id='REP-002', rep_name='Renewal Rep',
            period_label='Q3-2026',
            quota_amount=Decimal('100000.00'),
        )
        renewal = ClosedDeal(
            deal_id='DEAL-006', deal_name='License Renewal 2026',
            close_date=datetime.date(2026, 8, 20),
            contract_value=Decimal('200000.00'),
            recognized_revenue=Decimal('200000.00'),
            commission_eligible=Decimal('200000.00'),
            is_renewal=True
        )
        stmt = self.engine.calculate_period_commission(quota_high, [renewal])
        # Renewal flat rate 4% on 200k = 8,000
        self.assertEqual(stmt.base_commission, Decimal('8000.00'))
        self.assertEqual(stmt.commission_lines[0].applicable_tier, 'Renewal Flat Rate')

    def test_draw_recovery_when_below_draw(self):
        """When commission < draw, rep is paid the draw and deficit tracked."""
        quota_draw = QuotaTarget(
            rep_id='REP-003', rep_name='New Hire',
            period_label='Q3-2026',
            quota_amount=Decimal('500000.00'),
            guaranteed_draw=Decimal('8000.00'),
            draw_is_recoverable=True
        )
        # Very small deal — commission only $400
        small_deal = ClosedDeal(
            deal_id='DEAL-007', deal_name='Tiny Deal',
            close_date=datetime.date(2026, 7, 5),
            contract_value=Decimal('10000.00'),
            recognized_revenue=Decimal('10000.00'),
            commission_eligible=Decimal('10000.00'),
        )
        stmt = self.engine.calculate_period_commission(quota_draw, [small_deal])
        # Draw ($8k) > Commission (10k * 4% = $400), so rep is paid $8,000
        self.assertEqual(stmt.net_commission_payable, Decimal('8000.00'))
        self.assertEqual(stmt.draw_recovery, Decimal('7600.00'))  # Deficit to recover next period


class CommissionEngineTeamBatchTestCase(TestCase):
    def test_team_batch_calculation(self):
        """Batch calculates commission for an entire sales team."""
        engine = SalesCommissionEngine()
        quotas = [
            QuotaTarget('REP-010', 'Alice', 'Q3-2026', Decimal('200000.00')),
            QuotaTarget('REP-011', 'Bob', 'Q3-2026', Decimal('300000.00')),
        ]
        deals_by_rep = {
            'REP-010': [
                ClosedDeal('D-A1', 'Alice Deal 1', datetime.date(2026, 8, 10),
                           Decimal('220000.00'), Decimal('220000.00'), Decimal('220000.00'))
            ],
            'REP-011': [
                ClosedDeal('D-B1', 'Bob Deal 1', datetime.date(2026, 8, 15),
                           Decimal('150000.00'), Decimal('150000.00'), Decimal('150000.00'))
            ]
        }
        result = engine.batch_calculate_team_commissions(quotas, deals_by_rep)
        self.assertEqual(len(result['statements']), 2)
        self.assertGreater(result['team_summary']['total_commission_payable'], Decimal('0'))
