"""
Nexus ERP REST API Views
Production-grade viewsets with full business logic integration.
"""

from rest_framework import viewsets, permissions, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend

from apps.accounts.models import User
from apps.organization.models import Company, Department
from apps.employees.models import Employee
from apps.crm.models import Customer, Lead, Opportunity
from apps.products.models import Product
from apps.inventory.models import Warehouse, StockLevel
from apps.procurement.models import Supplier, PurchaseOrder
from apps.sales.models import SalesOrder, Quotation
from apps.accounting.models import Account, JournalEntry
from apps.payroll.models import Payslip, SalaryComponent
from apps.projects.models import Project, Task
from apps.assets.models import Asset
from apps.expenses.models import ExpenseClaim
from apps.support.models import SupportTicket

from .serializers import *

# Import business logic services
from apps.accounting.gl_posting_service import GLPostingService
from apps.inventory.inventory_valuation_service import InventoryValuationService


class IsAuthenticatedAndActive(permissions.BasePermission):
    """Verify user is active and authenticated."""
    def has_permission(self, request, view):
        return request.user and request.user.is_active


# ==================== Accounting ViewSets ====================

class AccountViewSet(viewsets.ReadOnlyModelViewSet):
    """Chart of Accounts with filtering and reporting."""
    queryset = Account.objects.all()
    serializer_class = AccountSerializer
    permission_classes = [IsAuthenticatedAndActive]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['company', 'account_type', 'subtype', 'is_active']
    search_fields = ['code', 'name', 'description']
    ordering_fields = ['code', 'name']
    ordering = ['code']


class JournalEntryViewSet(viewsets.ReadOnlyModelViewSet):
    """General ledger posting and retrieval with GL business logic."""
    queryset = JournalEntry.objects.prefetch_related('lines').all()
    serializer_class = JournalEntrySerializer
    permission_classes = [IsAuthenticatedAndActive]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['company', 'entry_type', 'status', 'entry_date']
    ordering_fields = ['entry_date']
    ordering = ['-entry_date']
    
    @action(detail=False, methods=['get'])
    def trial_balance(self, request):
        """Retrieve trial balance for a company."""
        company_id = request.query_params.get('company_id')
        as_of_date = request.query_params.get('as_of_date')
        
        if not company_id:
            return Response({'error': 'company_id required'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            trial_balance_data = GLPostingService.get_trial_balance(company_id, as_of_date)
            serializer = TrialBalanceReportSerializer(trial_balance_data, many=True)
            return Response(serializer.data)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class PayslipViewSet(viewsets.ReadOnlyModelViewSet):
    """Employee payslip reporting."""
    queryset = Payslip.objects.prefetch_related('lines').all()
    serializer_class = PayslipSerializer
    permission_classes = [IsAuthenticatedAndActive]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['employee', 'payroll_period', 'status']
    ordering_fields = ['payslip_date']
    ordering = ['-payslip_date']
    
    @action(detail=False, methods=['get'])
    def by_employee(self, request):
        """Get all payslips for a specific employee."""
        employee_id = request.query_params.get('employee_id')
        if not employee_id:
            return Response({'error': 'employee_id required'}, status=status.HTTP_400_BAD_REQUEST)
        payslips = Payslip.objects.filter(employee_id=employee_id).order_by('-payslip_date')
        serializer = self.get_serializer(payslips, many=True)
        return Response(serializer.data)


# ==================== Inventory ViewSets ====================

class StockLevelViewSet(viewsets.ReadOnlyModelViewSet):
    """Inventory stock levels and valuation reporting."""
    queryset = StockLevel.objects.select_related('product', 'warehouse').all()
    serializer_class = StockLevelSerializer
    permission_classes = [IsAuthenticatedAndActive]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['product', 'warehouse']
    ordering_fields = ['product__sku']
    
    @action(detail=False, methods=['get'])
    def valuation_report(self, request):
        """Get inventory valuation report (FIFO/Moving Average costed)."""
        company_id = request.query_params.get('company_id')
        warehouse_id = request.query_params.get('warehouse_id')
        
        if not company_id:
            return Response({'error': 'company_id required'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            report = InventoryValuationService.get_stock_valuation_report(company_id, warehouse_id)
            serializer = InventoryValuationReportSerializer(report, many=True)
            return Response(serializer.data)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


# ==================== Standard CRUD ViewSets ====================

class UserViewSet(viewsets.ModelViewSet):
    """User account management."""
    queryset = User.objects.all().order_by('-date_joined')
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticatedAndActive]
    filter_backends = [filters.SearchFilter]
    search_fields = ['username', 'email', 'first_name', 'last_name']


class CompanyViewSet(viewsets.ReadOnlyModelViewSet):
    """Company master data (read-only)."""
    queryset = Company.objects.all()
    serializer_class = CompanySerializer
    permission_classes = [IsAuthenticatedAndActive]


class DepartmentViewSet(viewsets.ModelViewSet):
    """Organization departments."""
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    permission_classes = [IsAuthenticatedAndActive]


class EmployeeViewSet(viewsets.ReadOnlyModelViewSet):
    """Employee master data (read-only)."""
    queryset = Employee.objects.select_related('company', 'department').all()
    serializer_class = EmployeeSerializer
    permission_classes = [IsAuthenticatedAndActive]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['company', 'department', 'employment_status']
    search_fields = ['employee_id', 'first_name', 'last_name', 'work_email']


class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    """Product master data (read-only)."""
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [IsAuthenticatedAndActive]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['category']
    search_fields = ['sku', 'name', 'description']


class WarehouseViewSet(viewsets.ReadOnlyModelViewSet):
    """Warehouse locations (read-only)."""
    queryset = Warehouse.objects.all()
    permission_classes = [IsAuthenticatedAndActive]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['company', 'is_active']


class SupplierViewSet(viewsets.ReadOnlyModelViewSet):
    """Supplier/vendor master data (read-only)."""
    queryset = Supplier.objects.select_related('company').all()
    serializer_class = SupplierSerializer
    permission_classes = [IsAuthenticatedAndActive]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['company']
    search_fields = ['supplier_code', 'name', 'email']


class PurchaseOrderViewSet(viewsets.ReadOnlyModelViewSet):
    """Purchase orders (read-only)."""
    queryset = PurchaseOrder.objects.prefetch_related('lines').select_related('supplier').all()
    serializer_class = PurchaseOrderSerializer
    permission_classes = [IsAuthenticatedAndActive]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['supplier', 'status']
    ordering_fields = ['po_date']
    ordering = ['-po_date']


class SalesOrderViewSet(viewsets.ReadOnlyModelViewSet):
    """Sales orders (read-only)."""
    queryset = SalesOrder.objects.prefetch_related('lines').select_related('customer').all()
    serializer_class = SalesOrderSerializer
    permission_classes = [IsAuthenticatedAndActive]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['customer', 'status']
    ordering_fields = ['so_date']
    ordering = ['-so_date']


class SalaryComponentViewSet(viewsets.ReadOnlyModelViewSet):
    """Salary component master data (read-only)."""
    queryset = SalaryComponent.objects.all()
    serializer_class = SalaryComponentSerializer
    permission_classes = [IsAuthenticatedAndActive]
    filter_backends = [filters.SearchFilter]
    search_fields = ['code', 'name']


class ProjectViewSet(viewsets.ModelViewSet):
    """Project management."""
    queryset = Project.objects.all()
    permission_classes = [IsAuthenticatedAndActive]


class TaskViewSet(viewsets.ModelViewSet):
    """Project tasks."""
    queryset = Task.objects.all()
    permission_classes = [IsAuthenticatedAndActive]


class AssetViewSet(viewsets.ModelViewSet):
    """Fixed assets."""
    queryset = Asset.objects.all()
    permission_classes = [IsAuthenticatedAndActive]


class ExpenseClaimViewSet(viewsets.ModelViewSet):
    """Employee expense claims."""
    queryset = ExpenseClaim.objects.all()
    permission_classes = [IsAuthenticatedAndActive]


class SupportTicketViewSet(viewsets.ModelViewSet):
    """Support tickets."""
    queryset = SupportTicket.objects.all()
    permission_classes = [IsAuthenticatedAndActive]

class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all().order_by('-date_joined')
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [filters.SearchFilter]
    search_fields = ['username', 'email', 'first_name', 'last_name']

class CompanyViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Company.objects.all()
    serializer_class = CompanySerializer
    permission_classes = [permissions.IsAuthenticated]

class DepartmentViewSet(viewsets.ModelViewSet):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    permission_classes = [permissions.IsAuthenticated]

class EmployeeViewSet(viewsets.ModelViewSet):
    queryset = Employee.objects.select_related('department', 'job_position').all()
    serializer_class = EmployeeSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [filters.SearchFilter]
    search_fields = ['employee_number', 'first_name', 'last_name', 'email']

class CompanyViewSet(viewsets.ModelViewSet):
    queryset = Company.objects.all()
    serializer_class = CompanySerializer
    permission_classes = [permissions.IsAuthenticated]

class BranchViewSet(viewsets.ModelViewSet):
    queryset = Branch.objects.all()
    serializer_class = BranchSerializer
    permission_classes = [permissions.IsAuthenticated]

class DepartmentViewSet(viewsets.ModelViewSet):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    permission_classes = [permissions.IsAuthenticated]

class CustomerViewSet(viewsets.ModelViewSet):
    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [filters.SearchFilter]
    search_fields = ['customer_code', 'name', 'email']

class LeadViewSet(viewsets.ModelViewSet):
    queryset = Lead.objects.all()
    serializer_class = LeadSerializer
    permission_classes = [permissions.IsAuthenticated]

class OpportunityViewSet(viewsets.ModelViewSet):
    queryset = Opportunity.objects.all()
    serializer_class = OpportunitySerializer
    permission_classes = [permissions.IsAuthenticated]

class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [filters.SearchFilter]
    search_fields = ['sku', 'name', 'barcode']

class WarehouseViewSet(viewsets.ModelViewSet):
    queryset = Warehouse.objects.all()
    serializer_class = WarehouseSerializer
    permission_classes = [permissions.IsAuthenticated]

class StockLevelViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = StockLevel.objects.select_related('product', 'warehouse').all()
    serializer_class = StockLevelSerializer
    permission_classes = [permissions.IsAuthenticated]

class SupplierViewSet(viewsets.ModelViewSet):
    queryset = Supplier.objects.all()
    serializer_class = SupplierSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [filters.SearchFilter]
    search_fields = ['supplier_code', 'name', 'email']

class PurchaseOrderViewSet(viewsets.ModelViewSet):
    queryset = PurchaseOrder.objects.select_related('supplier').all()
    serializer_class = PurchaseOrderSerializer
    permission_classes = [permissions.IsAuthenticated]

class SalesOrderViewSet(viewsets.ModelViewSet):
    queryset = SalesOrder.objects.select_related('customer').all()
    serializer_class = SalesOrderSerializer
    permission_classes = [permissions.IsAuthenticated]

class CustomerInvoiceViewSet(viewsets.ModelViewSet):
    queryset = CustomerInvoice.objects.select_related('customer').all()
    serializer_class = CustomerInvoiceSerializer
    permission_classes = [permissions.IsAuthenticated]

class AccountViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Account.objects.all()
    serializer_class = AccountSerializer
    permission_classes = [permissions.IsAuthenticated]

class JournalEntryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = JournalEntry.objects.all()
    serializer_class = JournalEntrySerializer
    permission_classes = [permissions.IsAuthenticated]

class ProjectViewSet(viewsets.ModelViewSet):
    queryset = Project.objects.all()
    serializer_class = ProjectSerializer
    permission_classes = [permissions.IsAuthenticated]

class TaskViewSet(viewsets.ModelViewSet):
    queryset = Task.objects.all()
    serializer_class = TaskSerializer
    permission_classes = [permissions.IsAuthenticated]

class AssetViewSet(viewsets.ModelViewSet):
    queryset = Asset.objects.all()
    serializer_class = AssetSerializer
    permission_classes = [permissions.IsAuthenticated]

class ExpenseClaimViewSet(viewsets.ModelViewSet):
    queryset = ExpenseClaim.objects.all()
    serializer_class = ExpenseClaimSerializer
    permission_classes = [permissions.IsAuthenticated]

class SupportTicketViewSet(viewsets.ModelViewSet):
    queryset = SupportTicket.objects.all()
    serializer_class = SupportTicketSerializer
    permission_classes = [permissions.IsAuthenticated]
