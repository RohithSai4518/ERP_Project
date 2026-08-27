"""
Nexus ERP REST API Serializers
Production-grade serializers for all major modules with full validation.
"""

from decimal import Decimal
from rest_framework import serializers
from django.utils import timezone

from apps.accounts.models import User
from apps.organization.models import Company, Department, Branch, FiscalYear, JobPosition, BusinessLocation
from apps.employees.models import Employee, EmploymentType, EmploymentStatus
from apps.crm.models import Customer, Lead, Opportunity
from apps.products.models import Product, ProductCategory
from apps.inventory.models import Warehouse, StockLevel, WarehouseLocation
from apps.procurement.models import Supplier, SupplierCategory, PurchaseOrder, PurchaseOrderItem, GoodsReceiptNote, SupplierInvoice, PurchaseOrderLine
from apps.sales.models import SalesOrder, SalesOrderItem, Quotation, QuotationItem, CustomerInvoice, SalesOrderLine, QuotationLine
from apps.accounting.models import Account, JournalEntry, JournalEntryLine, BankAccount
from apps.payroll.models import Payslip, PayslipItem, SalaryComponent, SalaryStructure
from apps.projects.models import Project, Task
from apps.assets.models import Asset
from apps.expenses.models import ExpenseClaim
from apps.support.models import SupportTicket
from apps.core.models import SequenceGenerator


# ==================== Organization & Core ====================

class CompanySerializer(serializers.ModelSerializer):
    """Company master data."""
    address = serializers.CharField(source='address_line_1', read_only=True)
    state = serializers.CharField(source='state_province', read_only=True)

    class Meta:
        model = Company
        fields = [
            'id', 'name', 'legal_name', 'tax_identifier', 'address', 'city',
            'state', 'country', 'email', 'phone', 'website', 'is_active'
        ]


class DepartmentSerializer(serializers.ModelSerializer):
    """Organization department."""
    company_name = serializers.CharField(source='company.name', read_only=True)
    
    class Meta:
        model = Department
        fields = ['id', 'code', 'name', 'description', 'company_id', 'company_name']


class BranchSerializer(serializers.ModelSerializer):
    """Organization branch."""
    company_name = serializers.CharField(source='company.name', read_only=True)
    
    class Meta:
        model = Branch
        fields = ['id', 'code', 'name', 'company_id', 'company_name', 'city', 'state', 'country']


class CustomerSerializer(serializers.ModelSerializer):
    """CRM customer."""
    class Meta:
        model = Customer
        fields = ['id', 'customer_code', 'name', 'legal_name', 'email', 'phone', 'website', 'credit_limit', 'status']


class LeadSerializer(serializers.ModelSerializer):
    """CRM lead."""
    class Meta:
        model = Lead
        fields = ['id', 'lead_code', 'contact_name', 'company_name', 'email', 'phone', 'status', 'estimated_value']


class OpportunitySerializer(serializers.ModelSerializer):
    """CRM opportunity."""
    class Meta:
        model = Opportunity
        fields = ['id', 'opportunity_code', 'title', 'deal_amount', 'expected_closing_date']


class SequenceGeneratorSerializer(serializers.ModelSerializer):
    """Document number sequence configuration."""
    reset_frequency_display = serializers.CharField(source='get_reset_frequency_display', read_only=True)
    
    class Meta:
        model = SequenceGenerator
        fields = [
            'id', 'code', 'name', 'prefix', 'suffix', 'padding',
            'next_number', 'reset_frequency', 'reset_frequency_display'
        ]


# ==================== Accounting & GL ====================

class AccountSerializer(serializers.ModelSerializer):
    """Chart of Accounts."""
    account_type_display = serializers.CharField(source='get_account_type_display', read_only=True)
    subtype_display = serializers.CharField(source='get_subtype_display', read_only=True)
    net_balance = serializers.SerializerMethodField()
    
    class Meta:
        model = Account
        fields = [
            'id', 'code', 'name', 'account_type', 'account_type_display',
            'subtype', 'subtype_display', 'is_reconcilable', 'is_system_account',
            'is_active', 'balance_debit', 'balance_credit', 'net_balance', 'description'
        ]
    
    def get_net_balance(self, obj):
        return str(obj.net_balance)


class JournalEntryLineSerializer(serializers.ModelSerializer):
    """GL entry line item."""
    account_code = serializers.CharField(source='account.code', read_only=True)
    account_name = serializers.CharField(source='account.name', read_only=True)
    
    class Meta:
        model = JournalEntryLine
        fields = [
            'id', 'account_id', 'account_code', 'account_name',
            'description', 'debit_amount', 'credit_amount', 'partner_name'
        ]


class JournalEntrySerializer(serializers.ModelSerializer):
    """Complete journal entry with all lines."""
    lines = JournalEntryLineSerializer(many=True, read_only=True)
    entry_type_display = serializers.CharField(source='get_entry_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = JournalEntry
        fields = [
            'id', 'entry_number', 'entry_date', 'entry_type', 'entry_type_display',
            'reference_document', 'status', 'status_display', 'total_debit',
            'total_credit', 'is_balanced', 'lines', 'notes', 'created_at', 'updated_at'
        ]


class JournalEntryCreateSerializer(serializers.Serializer):
    """Create journal entry with validation."""
    company_id = serializers.IntegerField()
    entry_type = serializers.CharField(max_length=32)
    entry_date = serializers.DateField()
    reference_document = serializers.CharField(required=False, allow_blank=True)
    notes = serializers.CharField(required=False, allow_blank=True)
    lines = serializers.ListField(child=serializers.DictField(), min_length=2)


class BankAccountSerializer(serializers.ModelSerializer):
    """Bank account linked to GL."""
    ledger_account_code = serializers.CharField(source='ledger_account.code', read_only=True)
    
    class Meta:
        model = BankAccount
        fields = [
            'id', 'ledger_account_id', 'ledger_account_code', 'bank_name',
            'account_number', 'routing_code', 'current_balance', 'is_active'
        ]


# ==================== Payroll ====================

class SalaryComponentSerializer(serializers.ModelSerializer):
    """Salary earnings/deduction component."""
    component_type_display = serializers.CharField(source='get_component_type_display', read_only=True)
    
    class Meta:
        model = SalaryComponent
        fields = [
            'id', 'code', 'name', 'component_type', 'component_type_display',
            'calculation_type', 'default_rate', 'is_taxable', 'is_statutory', 'is_active'
        ]


class PayslipLineSerializer(serializers.ModelSerializer):
    """Payslip line item."""
    class Meta:
        model = PayslipItem
        fields = ['id', 'component_code', 'component_name', 'component_type', 'amount']


class PayslipSerializer(serializers.ModelSerializer):
    """Employee payslip."""
    lines = PayslipLineSerializer(many=True, read_only=True)
    employee_name = serializers.SerializerMethodField()
    
    class Meta:
        model = Payslip
        fields = [
            'id', 'payslip_number', 'employee_id', 'employee_name',
            'payroll_period_id', 'payslip_date', 'gross_pay', 'total_deductions',
            'net_pay', 'tax_withheld', 'lines', 'status'
        ]
    
    def get_employee_name(self, obj):
        return f"{obj.employee.first_name} {obj.employee.last_name}"


# ==================== Products & Inventory ====================

class ProductCategorySerializer(serializers.ModelSerializer):
    """Product category."""
    class Meta:
        model = ProductCategory
        fields = ['id', 'code', 'name', 'description']


class ProductSerializer(serializers.ModelSerializer):
    """Product master."""
    category_name = serializers.CharField(source='category.name', read_only=True)
    
    class Meta:
        model = Product
        fields = [
            'id', 'sku', 'name', 'description', 'category_id', 'category_name',
            'unit_of_measure', 'standard_cost', 'selling_price', 'reorder_level',
            'is_inventory_tracked', 'is_active'
        ]


class WarehouseSerializer(serializers.ModelSerializer):
    """Warehouse/inventory location."""
    company_name = serializers.CharField(source='company.name', read_only=True)
    manager_name = serializers.SerializerMethodField()
    
    class Meta:
        model = Warehouse
        fields = [
            'id', 'code', 'name', 'company_id', 'company_name',
            'address', 'city', 'state', 'country', 'manager_id', 'manager_name', 'is_active'
        ]
    
    def get_manager_name(self, obj):
        return f"{obj.manager.first_name} {obj.manager.last_name}" if obj.manager else None


class StockLevelSerializer(serializers.ModelSerializer):
    """Inventory stock by warehouse."""
    product_sku = serializers.CharField(source='product.sku', read_only=True)
    product_name = serializers.CharField(source='product.name', read_only=True)
    warehouse_code = serializers.CharField(source='warehouse.code', read_only=True)
    
    class Meta:
        model = StockLevel
        fields = [
            'id', 'product_id', 'product_sku', 'product_name',
            'warehouse_id', 'warehouse_code', 'quantity_on_hand',
            'quantity_reserved', 'average_unit_cost', 'total_cost'
        ]


# ==================== Sales ====================

class SalesOrderLineSerializer(serializers.ModelSerializer):
    """Sales order line item."""
    product_name = serializers.CharField(source='product.name', read_only=True)
    
    class Meta:
        model = SalesOrderLine
        fields = [
            'id', 'product_id', 'product_name', 'quantity_ordered',
            'unit_price', 'line_amount', 'quantity_invoiced'
        ]


class SalesOrderSerializer(serializers.ModelSerializer):
    """Sales order with lines."""
    lines = SalesOrderLineSerializer(many=True, read_only=True)
    customer_name = serializers.CharField(source='customer.name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = SalesOrder
        fields = [
            'id', 'so_number', 'so_date', 'customer_id', 'customer_name',
            'status', 'status_display', 'subtotal', 'tax_amount', 'total_amount',
            'lines', 'notes', 'created_at'
        ]


class QuotationSerializer(serializers.ModelSerializer):
    """Sales quotation."""
    customer_name = serializers.CharField(source='customer.name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = Quotation
        fields = [
            'id', 'quotation_number', 'quotation_date', 'valid_until_date',
            'customer_id', 'customer_name', 'status', 'status_display',
            'subtotal', 'discount_amount', 'tax_amount', 'total_amount'
        ]


# ==================== Procurement ====================

class SupplierCategorySerializer(serializers.ModelSerializer):
    """Supplier category."""
    class Meta:
        model = SupplierCategory
        fields = ['id', 'code', 'name', 'description']


class SupplierSerializer(serializers.ModelSerializer):
    """Supplier/vendor master."""
    company_name = serializers.CharField(source='company.name', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    
    class Meta:
        model = Supplier
        fields = [
            'id', 'supplier_code', 'name', 'legal_name', 'tax_identifier',
            'category_id', 'category_name', 'company_id', 'company_name',
            'email', 'phone', 'website', 'payment_terms_days', 'rating_score', 'is_active'
        ]


class PurchaseOrderLineSerializer(serializers.ModelSerializer):
    """PO line item."""
    product_name = serializers.CharField(source='product.name', read_only=True)
    
    class Meta:
        model = PurchaseOrderLine
        fields = [
            'id', 'product_id', 'product_name', 'ordered_quantity',
            'unit_price', 'line_amount', 'received_quantity', 'invoiced_quantity'
        ]


class PurchaseOrderSerializer(serializers.ModelSerializer):
    """Purchase order with lines."""
    lines = PurchaseOrderLineSerializer(many=True, read_only=True)
    supplier_name = serializers.CharField(source='supplier.name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = PurchaseOrder
        fields = [
            'id', 'po_number', 'po_date', 'supplier_id', 'supplier_name',
            'status', 'status_display', 'expected_delivery_date',
            'total_amount', 'lines', 'payment_terms_days', 'created_at'
        ]


# ==================== Employees ====================

class EmployeeSerializer(serializers.ModelSerializer):
    """Employee master data."""
    company_name = serializers.CharField(source='company.name', read_only=True)
    department_name = serializers.CharField(source='department.name', read_only=True)
    job_position_name = serializers.CharField(source='job_position.name', read_only=True)
    full_name = serializers.SerializerMethodField()
    
    class Meta:
        model = Employee
        fields = [
            'id', 'employee_id', 'first_name', 'last_name', 'full_name',
            'work_email', 'work_phone', 'company_id', 'company_name',
            'department_id', 'department_name', 'job_position_id', 'job_position_name',
            'employment_type', 'employment_status', 'date_joined', 'is_active'
        ]
    
    def get_full_name(self, obj):
        return f"{obj.first_name} {obj.last_name}"


class UserSerializer(serializers.ModelSerializer):
    """User account."""
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'is_active']


# ==================== Projects ====================

class ProjectSerializer(serializers.ModelSerializer):
    """Project master."""
    class Meta:
        model = Project
        fields = ['id', 'code', 'name', 'description', 'status', 'start_date', 'end_date']


class TaskSerializer(serializers.ModelSerializer):
    """Project task."""
    project_name = serializers.CharField(source='project.name', read_only=True)
    
    class Meta:
        model = Task
        fields = [
            'id', 'code', 'name', 'project_id', 'project_name',
            'status', 'due_date', 'assigned_to_id'
        ]


# ==================== Reports ====================

class TrialBalanceReportSerializer(serializers.Serializer):
    """Trial balance report line."""
    account_code = serializers.CharField()
    account_name = serializers.CharField()
    account_type = serializers.CharField()
    debit_total = serializers.DecimalField(max_digits=16, decimal_places=2)
    credit_total = serializers.DecimalField(max_digits=16, decimal_places=2)
    net_balance = serializers.DecimalField(max_digits=16, decimal_places=2)


class InventoryValuationReportSerializer(serializers.Serializer):
    """Inventory valuation report line."""
    product_sku = serializers.CharField()
    product_name = serializers.CharField()
    warehouse_code = serializers.CharField()
    quantity_on_hand = serializers.DecimalField(max_digits=12, decimal_places=2)
    unit_cost = serializers.DecimalField(max_digits=12, decimal_places=2)
    total_value = serializers.DecimalField(max_digits=14, decimal_places=2)

class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = '__all__'

class WarehouseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Warehouse
        fields = '__all__'

class StockLevelSerializer(serializers.ModelSerializer):
    product_sku = serializers.CharField(source='product.sku', read_only=True)
    product_name = serializers.CharField(source='product.name', read_only=True)
    warehouse_code = serializers.CharField(source='warehouse.code', read_only=True)
    class Meta:
        model = StockLevel
        fields = '__all__'

class SupplierSerializer(serializers.ModelSerializer):
    class Meta:
        model = Supplier
        fields = '__all__'

class PurchaseOrderSerializer(serializers.ModelSerializer):
    supplier_name = serializers.CharField(source='supplier.name', read_only=True)
    class Meta:
        model = PurchaseOrder
        fields = '__all__'

class SalesOrderSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source='customer.name', read_only=True)
    class Meta:
        model = SalesOrder
        fields = '__all__'

class CustomerInvoiceSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source='customer.name', read_only=True)
    balance_due = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    class Meta:
        model = CustomerInvoice
        fields = '__all__'

class AccountSerializer(serializers.ModelSerializer):
    net_balance = serializers.DecimalField(max_digits=16, decimal_places=2, read_only=True)
    class Meta:
        model = Account
        fields = '__all__'

class JournalEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = JournalEntry
        fields = '__all__'

class ProjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = '__all__'

class TaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = '__all__'

class AssetSerializer(serializers.ModelSerializer):
    class Meta:
        model = Asset
        fields = '__all__'

class ExpenseClaimSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExpenseClaim
        fields = '__all__'

class SupportTicketSerializer(serializers.ModelSerializer):
    class Meta:
        model = SupportTicket
        fields = '__all__'
