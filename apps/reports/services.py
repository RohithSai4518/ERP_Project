import csv
from decimal import Decimal
from datetime import date, timedelta
from django.http import HttpResponse
from django.utils import timezone
from django.db.models import Sum
from apps.sales.models import CustomerInvoice, InvoiceStatus
from apps.procurement.models import SupplierInvoice
from apps.inventory.models import StockLevel
from apps.payroll.models import PayrollPeriod, Payslip

class ReportExportEngine:
    """
    Core analytics and report generation engine with CSV export utilities.
    """

    @classmethod
    def get_ar_aging_report(cls) -> dict:
        """
        Accounts Receivable Aging Analysis:
        Classifies outstanding customer balances into 0-30, 31-60, 61-90, 90+ days past due.
        """
        today = timezone.now().date()
        invoices = CustomerInvoice.objects.exclude(status=InvoiceStatus.PAID).select_related('customer')

        aging_buckets = {
            'current': Decimal('0.00'),
            'days_1_30': Decimal('0.00'),
            'days_31_60': Decimal('0.00'),
            'days_61_90': Decimal('0.00'),
            'days_90_plus': Decimal('0.00'),
            'total': Decimal('0.00'),
        }

        invoice_lines = []

        for inv in invoices:
            balance = inv.balance_due
            if balance <= Decimal('0.00'):
                continue

            overdue_days = max(0, (today - inv.due_date).days)
            bucket = 'current'
            if overdue_days > 90:
                bucket = 'days_90_plus'
            elif overdue_days > 60:
                bucket = 'days_61_90'
            elif overdue_days > 30:
                bucket = 'days_31_60'
            elif overdue_days > 0:
                bucket = 'days_1_30'

            aging_buckets[bucket] += balance
            aging_buckets['total'] += balance

            invoice_lines.append({
                'invoice_number': inv.invoice_number,
                'customer': inv.customer.name,
                'invoice_date': inv.invoice_date,
                'due_date': inv.due_date,
                'overdue_days': overdue_days,
                'total_amount': inv.total_amount,
                'balance_due': balance,
                'bucket': bucket,
            })

        return {
            'buckets': aging_buckets,
            'lines': invoice_lines,
        }

    @classmethod
    def get_inventory_valuation_report(cls) -> dict:
        """
        Calculates total inventory valuation itemized by product and warehouse.
        """
        stock_levels = StockLevel.objects.select_related('product', 'warehouse', 'product__category').all()
        lines = []
        total_val = Decimal('0.00')

        for sl in stock_levels:
            val = (sl.quantity_on_hand * sl.product.cost_price).quantize(Decimal('0.01'))
            total_val += val
            lines.append({
                'sku': sl.product.sku,
                'name': sl.product.name,
                'category': sl.product.category.name if sl.product.category else 'General',
                'warehouse': sl.warehouse.name,
                'on_hand': sl.quantity_on_hand,
                'unit_cost': sl.product.cost_price,
                'total_value': val,
            })

        return {
            'total_valuation': total_val,
            'lines': lines,
        }

    @classmethod
    def generate_csv_response(cls, headers: list[str], rows: list[list], filename: str) -> HttpResponse:
        """
        Streams a structured CSV file download response.
        """
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{filename}.csv"'
        
        writer = csv.writer(response)
        writer.writerow(headers)
        for row in rows:
            writer.writerow(row)
            
        return response
