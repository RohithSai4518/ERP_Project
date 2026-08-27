"""
Nexus ERP - SaaS & Service Recurring Subscription Billing Engine
Calculates Monthly Recurring Revenue (MRR), Annual Recurring Revenue (ARR),
prorated mid-cycle upgrades/downgrades, and automated recurring billing schedules.
"""

import datetime
from decimal import Decimal
from apps.crm.models import Customer
from apps.products.models import Product

class SubscriptionBillingEngine:
    """
    Recurring revenue management and contract amortization engine.
    """

    @classmethod
    def calculate_mrr_and_arr(cls, active_contracts: list[dict]) -> dict:
        """
        Calculates total MRR, ARR, and average revenue per account (ARPA).
        """
        total_mrr = Decimal('0.00')

        for c in active_contracts:
            billing_freq = c.get('billing_frequency', 'monthly')
            contract_val = Decimal(str(c.get('recurring_amount', '0.00')))

            if billing_freq == 'monthly':
                total_mrr += contract_val
            elif billing_freq == 'annual':
                total_mrr += (contract_val / Decimal('12.0')).quantize(Decimal('0.01'))
            elif billing_freq == 'quarterly':
                total_mrr += (contract_val / Decimal('3.0')).quantize(Decimal('0.01'))

        total_arr = (total_mrr * Decimal('12.0')).quantize(Decimal('0.01'))
        acc_count = len(active_contracts)
        arpa = (total_mrr / Decimal(str(acc_count))).quantize(Decimal('0.01')) if acc_count > 0 else Decimal('0.00')

        return {
            'total_active_subscriptions': acc_count,
            'monthly_recurring_revenue_mrr': total_mrr,
            'annual_recurring_revenue_arr': total_arr,
            'average_revenue_per_account_arpa': arpa
        }

    @classmethod
    def calculate_prorated_upgrade(cls, old_monthly_rate: Decimal, new_monthly_rate: Decimal, effective_day_of_month: int, days_in_month: int = 30) -> Decimal:
        """
        Calculates prorated charge for mid-cycle plan upgrades:
        Proration = ((New Rate - Old Rate) / Days in Month) * Remaining Days
        """
        if new_monthly_rate <= old_monthly_rate:
            return Decimal('0.00')

        rate_delta = new_monthly_rate - old_monthly_rate
        remaining_days = Decimal(str(days_in_month - effective_day_of_month + 1))
        prorated_charge = ((rate_delta / Decimal(str(days_in_month))) * remaining_days).quantize(Decimal('0.01'))
        return prorated_charge
