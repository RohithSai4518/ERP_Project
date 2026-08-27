"""
Nexus ERP - Customer Credit Limit & Accounts Receivable Exposure Manager
Evaluates real-time customer credit limit utilization, outstanding unpaid invoices,
unbilled open sales orders, and enforces automated order credit holds.
"""

from decimal import Decimal
from apps.crm.models import Customer
from apps.sales.models import CustomerInvoice, SalesOrder

class CreditLimitManager:
    """
    Automated credit risk controller enforcing credit policy caps before order fulfillment.
    """

    @classmethod
    def evaluate_customer_credit_exposure(cls, customer: Customer, prospective_order_amount: Decimal = Decimal('0.00')) -> dict:
        """
        Computes total credit exposure:
        Exposure = Open AR (Unpaid Invoices) + Unbilled Confirmed Sales Orders + Prospective Order
        """
        credit_limit = customer.credit_limit

        # 1. Outstanding Unpaid Invoices
        open_invoices = CustomerInvoice.objects.filter(customer=customer, status__in=['draft', 'sent', 'overdue'])
        unpaid_ar_balance = sum((inv.balance_due for inv in open_invoices), Decimal('0.00'))

        # 2. Confirmed Unbilled Sales Orders
        open_orders = SalesOrder.objects.filter(customer=customer, status__in=['confirmed', 'processing', 'shipped'])
        unbilled_orders_amount = sum((so.total_amount for so in open_orders), Decimal('0.00'))

        total_exposure = unpaid_ar_balance + unbilled_orders_amount + prospective_order_amount
        available_credit = max(Decimal('0.00'), credit_limit - total_exposure)

        is_credit_limit_exceeded = total_exposure > credit_limit
        credit_utilization_pct = ((total_exposure / credit_limit) * Decimal('100.0')).quantize(Decimal('0.01')) if credit_limit > 0 else Decimal('100.00')

        return {
            'customer_code': customer.customer_code,
            'customer_name': customer.name,
            'credit_limit': credit_limit,
            'unpaid_ar_balance': unpaid_ar_balance,
            'unbilled_orders_amount': unbilled_orders_amount,
            'prospective_order_amount': prospective_order_amount,
            'total_credit_exposure': total_exposure,
            'available_credit': available_credit,
            'credit_utilization_percent': credit_utilization_pct,
            'is_credit_hold_required': is_credit_limit_exceeded,
            'recommendation': 'BLOCK_ORDER / REQUIRE_PREPAYMENT' if is_credit_limit_exceeded else 'APPROVE_ORDER'
        }
