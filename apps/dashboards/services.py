from decimal import Decimal
from datetime import date, timedelta
from django.db.models import Sum, Count, F, Q
from django.utils import timezone
from apps.organization.services import OrganizationService
from apps.crm.models import Customer, Opportunity, PipelineStage
from apps.sales.models import SalesOrder, CustomerInvoice, PaymentReceived, InvoiceStatus
from apps.procurement.models import PurchaseOrder, SupplierInvoice
from apps.inventory.models import Warehouse, StockLevel, StockMovement
from apps.accounting.models import Account, AccountType, BankAccount
from apps.employees.models import Employee
from apps.attendance.models import DailyAttendance
from apps.leave_management.models import LeaveRequest
from apps.projects.models import Project, Task
from apps.support.models import SupportTicket, TicketStatus

class DashboardAnalyticsEngine:
    """
    High-performance business intelligence and metrics aggregation engine for executive and operational cockpits.
    """

    @classmethod
    def get_executive_summary(cls) -> dict:
        """
        Aggregates high-level enterprise health metrics across all functional departments.
        """
        company = OrganizationService.get_default_company()
        today = timezone.now().date()
        first_day_of_month = date(today.year, today.month, 1)

        # Revenue and Invoicing
        monthly_invoices = CustomerInvoice.objects.filter(invoice_date__gte=first_day_of_month)
        monthly_revenue = monthly_invoices.aggregate(total=Sum('total_amount'))['total'] or Decimal('0.00')

        # Total Receivables & Payables
        total_ar = sum(inv.balance_due for inv in CustomerInvoice.objects.exclude(status=InvoiceStatus.PAID))
        total_ap = sum(bill.outstanding_balance for bill in SupplierInvoice.objects.exclude(payment_status='paid'))

        # Cash in Banks
        cash_total = BankAccount.objects.aggregate(total=Sum('current_balance'))['total'] or Decimal('0.00')

        # Headcount & Today's Attendance
        active_employees = Employee.objects.filter(status='active').count()
        today_present = DailyAttendance.objects.filter(date=today, status__in=['present', 'late', 'half_day']).count()
        attendance_rate = int((today_present / active_employees * 100)) if active_employees > 0 else 100

        # Active Sales Pipeline
        pipeline_val = Opportunity.objects.exclude(stage__is_won=True).exclude(stage__is_lost=True).aggregate(total=Sum('deal_amount'))['total'] or Decimal('0.00')

        # Active Projects & Tasks
        active_projects_count = Project.objects.filter(status__in=['planning', 'in_progress']).count()
        open_tasks_count = Task.objects.filter(is_completed=False).count()

        # Support Tickets
        open_tickets = SupportTicket.objects.filter(status__in=[TicketStatus.OPEN, TicketStatus.IN_PROGRESS]).count()

        # Total Inventory Value
        stock_levels = StockLevel.objects.select_related('product').all()
        inventory_valuation = sum((sl.quantity_on_hand * sl.product.cost_price for sl in stock_levels), Decimal('0.00'))

        return {
            'company_name': company.name if company else 'Nexus ERP',
            'monthly_revenue': monthly_revenue,
            'total_ar': total_ar,
            'total_ap': total_ap,
            'cash_balance': cash_total,
            'active_employees': active_employees,
            'attendance_rate': attendance_rate,
            'pipeline_value': pipeline_val,
            'active_projects': active_projects_count,
            'open_tasks': open_tasks_count,
            'open_tickets': open_tickets,
            'inventory_valuation': inventory_valuation,
        }

    @classmethod
    def get_sales_charts_data(cls) -> dict:
        """
        Generates 6-month revenue trend and top customer breakdown for Chart.js.
        """
        today = timezone.now().date()
        months_labels = []
        monthly_sales = []

        for i in range(5, -1, -1):
            # Calculate target month
            month_date = today.replace(day=1) - timedelta(days=i * 30)
            m_start = date(month_date.year, month_date.month, 1)
            next_m = (m_start.replace(day=28) + timedelta(days=4)).replace(day=1)
            
            month_label = m_start.strftime('%b %Y')
            months_labels.append(month_label)

            sales_total = CustomerInvoice.objects.filter(
                invoice_date__gte=m_start,
                invoice_date__lt=next_m
            ).aggregate(total=Sum('total_amount'))['total'] or Decimal('0.00')

            monthly_sales.append(float(sales_total))

        # Top 5 Customers by Revenue
        top_custs = Customer.objects.annotate(
            total_spent=Sum('invoices__total_amount')
        ).filter(total_spent__gt=0).order_by('-total_spent')[:5]

        cust_labels = [c.name for c in top_custs]
        cust_values = [float(c.total_spent or 0) for c in top_custs]

        return {
            'revenue_trend': {
                'labels': months_labels,
                'data': monthly_sales,
            },
            'top_customers': {
                'labels': cust_labels,
                'data': cust_values,
            }
        }
