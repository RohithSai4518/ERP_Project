"""
Nexus ERP - RFM (Recency, Frequency, Monetary) Customer Health & Churn Risk Engine
Analyzes customer purchase history to segment accounts, compute customer health scores,
and flag early indicators of client churn.
"""

import datetime
from decimal import Decimal
from apps.crm.models import Customer
from apps.sales.models import SalesOrder

class CustomerLifecycleEngine:
    """
    Computes RFM (Recency, Frequency, Monetary) scores and retention health metrics.
    """

    @classmethod
    def calculate_rfm_score(cls, customer: Customer) -> dict:
        """
        Evaluates customer health based on transaction history:
        - Recency (R): Days since last confirmed sales order.
        - Frequency (F): Total count of lifetime sales orders.
        - Monetary (M): Total cumulative revenue booked.
        """
        orders = SalesOrder.objects.filter(customer=customer, status__in=['delivered', 'invoiced'])
        total_orders = orders.count()

        if total_orders == 0:
            return {
                'customer_code': customer.customer_code,
                'customer_name': customer.name,
                'recency_days': 999,
                'order_frequency': 0,
                'monetary_total': Decimal('0.00'),
                'segment': 'New / Prospect',
                'churn_risk': 'High / Unengaged',
                'health_score': 30
            }

        last_order = orders.order_by('-order_date').first()
        today = datetime.date.today()
        recency_days = (today - last_order.order_date).days if last_order else 999
        monetary_total = sum((o.total_amount for o in orders), Decimal('0.00'))

        # Determine Segmentation
        if recency_days <= 30 and total_orders >= 5:
            segment = 'Champions / High Value'
            churn_risk = 'Low Risk'
            health_score = 95
        elif recency_days <= 60 and total_orders >= 2:
            segment = 'Loyal Active Customer'
            churn_risk = 'Low Risk'
            health_score = 80
        elif recency_days <= 90:
            segment = 'Potential Churn Risk'
            churn_risk = 'Moderate Risk'
            health_score = 55
        else:
            segment = 'Hibernating / Lapsed'
            churn_risk = 'High Churn Risk'
            health_score = 25

        return {
            'customer_code': customer.customer_code,
            'customer_name': customer.name,
            'recency_days': recency_days,
            'order_frequency': total_orders,
            'monetary_total': monetary_total,
            'segment': segment,
            'churn_risk': churn_risk,
            'health_score': health_score
        }
