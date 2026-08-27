"""
Nexus ERP - Sales Representative Commission & Quota Attainment Engine
Calculates tiered commission payouts, quota accelerators, and margin-weighted bonuses.
"""

from decimal import Decimal
from apps.accounts.models import User
from .models import SalesOrder

class SalesCommissionEngine:
    """
    Computes commission incentives for sales representatives based on closed-won revenue,
    quota attainment tiers, and accelerators.
    """

    BASE_COMMISSION_RATE = Decimal('0.05')       # 5% Baseline
    ACCELERATOR_TIER_1 = Decimal('0.075')        # 7.5% for 100%-125% of Quota
    ACCELERATOR_TIER_2 = Decimal('0.10')         # 10% for >125% of Quota

    @classmethod
    def calculate_rep_commissions(cls, sales_rep: User, monthly_quota: Decimal, confirmed_orders: list[SalesOrder]) -> dict:
        """
        Calculates monthly commission payout with quota accelerator multipliers.
        """
        total_booked_revenue = sum((so.subtotal for so in confirmed_orders), Decimal('0.00'))

        attainment_pct = ((total_booked_revenue / monthly_quota) * Decimal('100.0')).quantize(Decimal('0.01')) if monthly_quota > 0 else Decimal('100.0')

        total_commission = Decimal('0.00')

        if total_booked_revenue <= monthly_quota:
            # Under or at quota
            total_commission = (total_booked_revenue * cls.BASE_COMMISSION_RATE).quantize(Decimal('0.01'))
        elif total_booked_revenue <= (monthly_quota * Decimal('1.25')):
            # Base up to 100%
            base_comm = monthly_quota * cls.BASE_COMMISSION_RATE
            excess = total_booked_revenue - monthly_quota
            acc_comm = excess * cls.ACCELERATOR_TIER_1
            total_commission = (base_comm + acc_comm).quantize(Decimal('0.01'))
        else:
            # High achiever (>125%)
            base_comm = monthly_quota * cls.BASE_COMMISSION_RATE
            tier1_excess = monthly_quota * Decimal('0.25')
            tier1_comm = tier1_excess * cls.ACCELERATOR_TIER_1
            tier2_excess = total_booked_revenue - (monthly_quota * Decimal('1.25'))
            tier2_comm = tier2_excess * cls.ACCELERATOR_TIER_2
            total_commission = (base_comm + tier1_comm + tier2_comm).quantize(Decimal('0.01'))

        return {
            'sales_rep': sales_rep.username,
            'monthly_quota': monthly_quota,
            'total_booked_revenue': total_booked_revenue,
            'quota_attainment_percent': attainment_pct,
            'effective_commission_payout': total_commission,
            'is_accelerator_unlocked': (total_booked_revenue > monthly_quota)
        }
