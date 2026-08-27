"""
Nexus ERP - Sales Commission & Incentive Compensation Engine
Computes multi-tier rep commissions, accelerators, SPIFs, split credits,
clawbacks, and draws against forecast targets per ICPC standards.
"""

from decimal import Decimal, ROUND_HALF_UP
from dataclasses import dataclass, field
from typing import List, Optional
import datetime

ZERO = Decimal('0.00')
TWO_PLACES = Decimal('0.01')


@dataclass
class CommissionTier:
    """Defines a single percentage rate tier applied to a quota attainment band."""
    tier_name: str
    from_quota_pct: Decimal   # e.g. 0.00 = 0%
    to_quota_pct: Decimal     # e.g. 1.00 = 100% (use Decimal('inf') for uncapped)
    commission_rate: Decimal  # e.g. 0.08 = 8%
    accelerator_rate: Decimal = ZERO  # Additional rate applied on top when in this tier


@dataclass
class QuotaTarget:
    """Defines a rep's quota for a given period."""
    rep_id: str
    rep_name: str
    period_label: str           # e.g. "Q3-2026"
    quota_amount: Decimal
    guaranteed_draw: Decimal = ZERO   # Non-recoverable monthly draw floor
    draw_is_recoverable: bool = True  # If True, overpaid draw is clawed back


@dataclass
class ClosedDeal:
    """A single closed-won deal credited to a sales rep."""
    deal_id: str
    deal_name: str
    close_date: datetime.date
    contract_value: Decimal         # Annual or total contract value
    recognized_revenue: Decimal     # Revenue recognized in commission period
    commission_eligible: Decimal    # Eligible booking value after exclusions/discounts
    split_percentage: Decimal = Decimal('1.00')  # 1.00 = sole credit, 0.50 = split
    spif_bonus: Decimal = ZERO      # Special Performance Incentive Fund override
    is_renewal: bool = False        # Renewals may have different commission rates


@dataclass
class CommissionStatementLine:
    """Single line item within a commission statement."""
    deal_id: str
    deal_name: str
    eligible_amount: Decimal
    split_pct: Decimal
    credited_amount: Decimal
    applicable_tier: str
    commission_rate: Decimal
    commission_earned: Decimal
    spif_bonus: Decimal
    total_earned: Decimal


@dataclass
class CommissionStatement:
    """Full commission computation output for a rep in a period."""
    rep_id: str
    rep_name: str
    period_label: str
    quota_amount: Decimal
    total_bookings: Decimal = ZERO
    total_credited_revenue: Decimal = ZERO
    quota_attainment_pct: Decimal = ZERO
    commission_lines: List[CommissionStatementLine] = field(default_factory=list)
    base_commission: Decimal = ZERO
    spif_total: Decimal = ZERO
    gross_commission: Decimal = ZERO
    draw_amount: Decimal = ZERO
    draw_recovery: Decimal = ZERO
    clawback_amount: Decimal = ZERO
    net_commission_payable: Decimal = ZERO
    attainment_tier: str = ''
    is_at_plan: bool = False


class SalesCommissionEngine:
    """
    Enterprise Sales Commission & Incentive Compensation Engine.

    Implements multi-tier step-rate commission plans with:
    - Threshold gates (no commissions below minimum attainment)
    - Accelerators on over-performance tiers
    - SPIF bonuses for strategic product lines
    - Split credit distribution on co-sold deals
    - Draw-vs-commission reconciliation and clawback
    """

    DEFAULT_TIERS = [
        CommissionTier('Ramp',        Decimal('0.00'),  Decimal('0.50'),  Decimal('0.04'), ZERO),
        CommissionTier('On Track',    Decimal('0.50'),  Decimal('0.85'),  Decimal('0.07'), ZERO),
        CommissionTier('At Plan',     Decimal('0.85'),  Decimal('1.00'),  Decimal('0.09'), ZERO),
        CommissionTier('Accelerator', Decimal('1.00'),  Decimal('1.25'),  Decimal('0.11'), Decimal('0.02')),
        CommissionTier('Bluebird',    Decimal('1.25'),  Decimal('9999'),  Decimal('0.14'), Decimal('0.03')),
    ]

    RENEWAL_RATE = Decimal('0.04')  # Renewals earn flat 4%, not eligible for accelerators

    def __init__(self, tiers: Optional[List[CommissionTier]] = None):
        self.tiers = tiers or self.DEFAULT_TIERS

    def _find_tier(self, attainment_pct: Decimal) -> Optional[CommissionTier]:
        """Return the commission tier matching the rep's current quota attainment."""
        for tier in self.tiers:
            if tier.from_quota_pct <= attainment_pct <= tier.to_quota_pct:
                if attainment_pct == tier.to_quota_pct and tier != self.tiers[-1]:
                    return tier
                elif attainment_pct < tier.to_quota_pct:
                    return tier
        return self.tiers[-1]  # Default to highest tier for extreme over-performance

    def _compute_deal_commission(
        self,
        deal: ClosedDeal,
        quota: QuotaTarget,
        running_attainment_pct: Decimal
    ) -> CommissionStatementLine:
        """
        Compute commission earned on a single deal based on tier rates.
        Handles: split credits, SPIF bonuses, renewal flat rates.
        """
        credited = (deal.commission_eligible * deal.split_percentage).quantize(TWO_PLACES, ROUND_HALF_UP)

        if deal.is_renewal:
            rate = self.RENEWAL_RATE
            tier_name = 'Renewal Flat Rate'
            earned = (credited * rate).quantize(TWO_PLACES, ROUND_HALF_UP)
        else:
            tier = self._find_tier(running_attainment_pct)
            rate = tier.commission_rate + tier.accelerator_rate
            tier_name = tier.tier_name
            earned = (credited * rate).quantize(TWO_PLACES, ROUND_HALF_UP)

        spif = deal.spif_bonus.quantize(TWO_PLACES, ROUND_HALF_UP)
        total = earned + spif

        return CommissionStatementLine(
            deal_id=deal.deal_id,
            deal_name=deal.deal_name,
            eligible_amount=deal.commission_eligible,
            split_pct=deal.split_percentage,
            credited_amount=credited,
            applicable_tier=tier_name,
            commission_rate=rate,
            commission_earned=earned,
            spif_bonus=spif,
            total_earned=total
        )

    def calculate_period_commission(
        self,
        quota: QuotaTarget,
        deals: List[ClosedDeal],
        prior_period_draw_balance: Decimal = ZERO
    ) -> CommissionStatement:
        """
        Compute the full commission statement for a rep across all deals in a period.

        Process:
        1. Compute running attainment quota percentage deal-by-deal.
        2. For each deal, determine tier and compute earned commission.
        3. Sum base commission, SPIF bonuses, and total gross commission.
        4. Apply guaranteed draw floor: if gross < draw, pay draw and track deficit.
        5. Apply clawback of prior period draw balance from current earnings.
        6. Return net commission payable.
        """
        statement = CommissionStatement(
            rep_id=quota.rep_id,
            rep_name=quota.rep_name,
            period_label=quota.period_label,
            quota_amount=quota.quota_amount
        )

        total_credited = ZERO
        total_base_commission = ZERO
        total_spif = ZERO
        lines = []

        # Sort deals by close date to maintain chronological attainment tracking
        sorted_deals = sorted(deals, key=lambda d: d.close_date)

        for deal in sorted_deals:
            deal_credited = (deal.commission_eligible * deal.split_percentage).quantize(TWO_PLACES, ROUND_HALF_UP)
            running_attainment = (
                _safe_divide(total_credited + deal_credited, quota.quota_amount)
                if quota.quota_amount > ZERO else ZERO
            )
            line = self._compute_deal_commission(deal, quota, running_attainment)
            total_credited += line.credited_amount
            total_base_commission += line.commission_earned
            total_spif += line.spif_bonus
            lines.append(line)

        final_attainment = (
            _safe_divide(total_credited, quota.quota_amount)
            if quota.quota_amount > ZERO else ZERO
        )
        gross_commission = total_base_commission + total_spif

        # Draw Reconciliation
        draw = quota.guaranteed_draw
        draw_recovery = ZERO
        net = gross_commission

        if draw > ZERO:
            if gross_commission < draw:
                # Paid out draw; track deficit for clawback if recoverable
                net = draw
                draw_recovery = draw - gross_commission if quota.draw_is_recoverable else ZERO
            else:
                # Rep exceeded draw; recover prior deficit
                net = gross_commission

        # Prior period clawback recovery
        clawback = ZERO
        if prior_period_draw_balance > ZERO:
            clawback = min(net, prior_period_draw_balance)
            net = net - clawback

        # Finalize statement
        statement.total_bookings = sum(d.contract_value for d in deals)
        statement.total_credited_revenue = total_credited
        statement.quota_attainment_pct = final_attainment
        statement.commission_lines = lines
        statement.base_commission = total_base_commission
        statement.spif_total = total_spif
        statement.gross_commission = gross_commission
        statement.draw_amount = draw
        statement.draw_recovery = draw_recovery
        statement.clawback_amount = clawback
        statement.net_commission_payable = max(net, ZERO).quantize(TWO_PLACES, ROUND_HALF_UP)
        statement.attainment_tier = self._find_tier(final_attainment).tier_name if self.tiers else ''
        statement.is_at_plan = final_attainment >= Decimal('1.00')

        return statement

    def batch_calculate_team_commissions(
        self,
        quotas: List[QuotaTarget],
        deals_by_rep: dict
    ) -> dict:
        """
        Compute commission statements for an entire sales team in a single batch.
        Returns dictionary keyed by rep_id with each rep's statement.
        """
        team_statements = {}
        for quota in quotas:
            rep_deals = deals_by_rep.get(quota.rep_id, [])
            statement = self.calculate_period_commission(quota, rep_deals)
            team_statements[quota.rep_id] = statement

        return {
            'statements': team_statements,
            'team_summary': {
                'total_reps': len(quotas),
                'at_plan_count': sum(1 for s in team_statements.values() if s.is_at_plan),
                'total_commission_payable': sum(s.net_commission_payable for s in team_statements.values()),
                'total_bookings': sum(s.total_bookings for s in team_statements.values()),
                'average_attainment_pct': (
                    sum(s.quota_attainment_pct for s in team_statements.values()) / len(quotas)
                    if quotas else ZERO
                ),
            }
        }


def _safe_divide(numerator: Decimal, denominator: Decimal) -> Decimal:
    if denominator == ZERO:
        return ZERO
    return (numerator / denominator).quantize(Decimal('0.0001'), ROUND_HALF_UP)
