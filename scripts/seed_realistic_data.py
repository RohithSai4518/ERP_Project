"""
ERP System Seed Data Generator
Generates realistic interconnected test data across all modules.
Run with: python manage.py shell < scripts/seed_erp_data.py
"""

import os
import sys
import django
from decimal import Decimal
from datetime import datetime, timedelta

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'nexus_erp.settings')
django.setup()

from django.utils import timezone
from django.contrib.auth import get_user_model

from apps.organization.models import (
    Company, Department, Branch, Currency, FiscalYear, 
    AccountingPeriod, JobPosition, BusinessLocation
)
from apps.accounts.models import User, Role, UserRole
from apps.employees.models import Employee, EmploymentType, EmploymentStatus, Gender
from apps.products.models import Product, ProductCategory
from apps.inventory.models import Warehouse, WarehouseLocation, BatchNumber
from apps.crm.models import Customer, Lead, Opportunity
from apps.procurement.models import Supplier, SupplierCategory
from apps.sales.models import SalesOrder, SalesOrderLine, Quotation, QuotationLine
from apps.accounting.models import Account, AccountType, AccountSubtype
from apps.payroll.models import SalaryComponent, SalaryStructure, SalaryStructureItem, PayrollPeriod
from apps.core.services import NumberingSequenceService
from apps.core.models import SequenceGenerator

# Constants
CURRENT_YEAR = 2026
NUM_EMPLOYEES = 50
NUM_PRODUCTS = 100
NUM_CUSTOMERS = 30
NUM_SUPPLIERS = 20
NUM_SALES_ORDERS = 75
NUM_PURCHASE_ORDERS = 60


def print_status(message):
    """Print status message with timestamp."""
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {message}")


def create_company():
    """Create main company."""
    print_status("Creating company...")
    company, created = Company.objects.get_or_create(
        tax_identifier="12-3456789",
        defaults={
            'name': 'Nexus Manufacturing Corp',
            'legal_name': 'Nexus Manufacturing Corporation',
            'address': '123 Enterprise Blvd',
            'city': 'San Francisco',
            'state': 'CA',
            'country': 'United States',
            'postal_code': '94107',
            'email': 'info@nexuserp.com',
            'phone': '(415) 555-1234',
            'website': 'www.nexuserp.com',
            'is_active': True
        }
    )
    return company


def create_departments(company):
    """Create organizational departments."""
    print_status("Creating departments...")
    departments_data = [
        ('EXEC', 'Executive Management'),
        ('SALES', 'Sales'),
        ('MKTG', 'Marketing'),
        ('HR', 'Human Resources'),
        ('FIN', 'Finance & Accounting'),
        ('OPS', 'Operations'),
        ('PROC', 'Procurement'),
        ('IT', 'Information Technology'),
        ('QA', 'Quality Assurance'),
        ('PROD', 'Production'),
    ]
    
    departments = []
    for code, name in departments_data:
        dept, _ = Department.objects.get_or_create(
            company=company,
            code=code,
            defaults={'name': name, 'description': f'{name} Department'}
        )
        departments.append(dept)
    
    return departments


def create_branches(company):
    """Create business branches/locations."""
    print_status("Creating branches...")
    branches_data = [
        ('SF', 'San Francisco HQ'),
        ('NY', 'New York Office'),
        ('LA', 'Los Angeles Warehouse'),
    ]
    
    branches = []
    for code, name in branches_data:
        branch, _ = Branch.objects.get_or_create(
            company=company,
            code=code,
            defaults={'name': name, 'is_active': True}
        )
        branches.append(branch)
    
    return branches


def create_users_and_roles():
    """Create system users and roles."""
    print_status("Creating users and roles...")
    User = get_user_model()
    
    users_data = [
        ('admin', 'admin@nexuserp.com', 'Admin User'),
        ('cfo', 'cfo@nexuserp.com', 'Chief Financial Officer'),
        ('controller', 'controller@nexuserp.com', 'Controller'),
        ('sales_mgr', 'sales@nexuserp.com', 'Sales Manager'),
        ('proc_mgr', 'procurement@nexuserp.com', 'Procurement Manager'),
        ('hr_mgr', 'hr@nexuserp.com', 'HR Manager'),
    ]
    
    users = []
    for username, email, name in users_data:
        try:
            user = User.objects.create_user(
                username=username,
                email=email,
                password='password123',
                first_name=name.split()[0],
                last_name=' '.join(name.split()[1:]) if len(name.split()) > 1 else 'User'
            )
        except:
            user = User.objects.get(username=username)
        
        users.append(user)
    
    return users


def create_accounting_period(company):
    """Create fiscal year and accounting periods."""
    print_status("Creating fiscal year and periods...")
    
    fiscal_year, _ = FiscalYear.objects.get_or_create(
        company=company,
        year=CURRENT_YEAR,
        defaults={
            'start_date': f'{CURRENT_YEAR}-01-01',
            'end_date': f'{CURRENT_YEAR}-12-31',
            'is_active': True
        }
    )
    
    # Create 12 monthly accounting periods
    for month in range(1, 13):
        start_day = 1
        if month == 12:
            end_day = 31
        else:
            end_day = 28  # Simplified
        
        AccountingPeriod.objects.get_or_create(
            fiscal_year=fiscal_year,
            period_month=month,
            defaults={
                'period_start_date': f'{CURRENT_YEAR}-{month:02d}-{start_day:02d}',
                'period_end_date': f'{CURRENT_YEAR}-{month:02d}-{end_day:02d}',
                'is_closed': False
            }
        )
    
    return fiscal_year


def create_chart_of_accounts(company):
    """Create chart of accounts."""
    print_status("Creating chart of accounts...")
    
    accounts_data = [
        # Assets
        ('1010', 'Cash and Bank', AccountType.ASSET, 'cash_bank'),
        ('1200', 'Accounts Receivable', AccountType.ASSET, 'ar'),
        ('1300', 'Inventory', AccountType.ASSET, 'inventory'),
        ('1500', 'Fixed Assets', AccountType.ASSET, 'fixed_asset'),
        ('1599', 'Accumulated Depreciation', AccountType.ASSET, 'accum_depr'),
        
        # Liabilities
        ('2100', 'Accounts Payable', AccountType.LIABILITY, 'ap'),
        ('2200', 'Sales Tax Payable', AccountType.LIABILITY, 'tax_payable'),
        ('2500', 'Payroll Accrual', AccountType.LIABILITY, 'current_liability'),
        
        # Equity
        ('3100', 'Owner Capital', AccountType.EQUITY, 'owner_equity'),
        ('3200', 'Retained Earnings', AccountType.EQUITY, 'retained_earnings'),
        
        # Revenue
        ('4010', 'Sales Revenue', AccountType.REVENUE, 'sales_revenue'),
        ('4100', 'Service Revenue', AccountType.REVENUE, 'service_revenue'),
        
        # Expenses
        ('5010', 'Cost of Goods Sold', AccountType.EXPENSE, 'cogs'),
        ('5100', 'Salaries and Wages', AccountType.EXPENSE, 'payroll_expense'),
        ('5200', 'Rent and Utilities', AccountType.EXPENSE, 'rent_utilities'),
        ('5300', 'Depreciation Expense', AccountType.EXPENSE, 'depr_expense'),
        ('5400', 'Marketing Expense', AccountType.EXPENSE, 'marketing'),
        ('5500', 'General & Admin', AccountType.EXPENSE, 'operating_expense'),
    ]
    
    accounts = []
    for code, name, acc_type, subtype in accounts_data:
        account, _ = Account.objects.get_or_create(
            company=company,
            code=code,
            defaults={
                'name': name,
                'account_type': acc_type,
                'subtype': subtype,
                'is_active': True
            }
        )
        accounts.append(account)
    
    return accounts


def create_products(num_products=NUM_PRODUCTS):
    """Create product master data."""
    print_status(f"Creating {num_products} products...")
    
    categories_data = [
        ('LAPTOP', 'Laptops & Computers'),
        ('PHONE', 'Mobile Phones'),
        ('TABLET', 'Tablets'),
        ('PERIPH', 'Peripherals'),
        ('SOFTWARE', 'Software'),
    ]
    
    categories = []
    for code, name in categories_data:
        cat, _ = ProductCategory.objects.get_or_create(
            code=code,
            defaults={'name': name}
        )
        categories.append(cat)
    
    products = []
    base_names = [
        'Laptop Pro', 'Laptop Air', 'Tablet Max', 'Phone Ultra', 'Monitor HD',
        'Keyboard', 'Mouse', 'Headphones', 'USB Hub', 'Dock',
    ]
    
    for i in range(num_products):
        base_name = base_names[i % len(base_names)]
        category = categories[i % len(categories)]
        sku = f"SKU-{CURRENT_YEAR}-{i:05d}"
        standard_cost = Decimal(str(50 + (i % 500)))
        
        product, _ = Product.objects.get_or_create(
            sku=sku,
            defaults={
                'name': f'{base_name} #{i+1}',
                'category': category,
                'standard_cost': standard_cost,
                'selling_price': standard_cost * Decimal('1.5'),
                'reorder_level': 20,
                'is_inventory_tracked': True,
                'is_active': True
            }
        )
        products.append(product)
    
    return products


def create_warehouses(company, branches):
    """Create warehouse locations."""
    print_status("Creating warehouses...")
    
    warehouses = []
    for branch in branches:
        warehouse, _ = Warehouse.objects.get_or_create(
            company=company,
            code=f'WH-{branch.code}',
            defaults={
                'name': f'{branch.name} Warehouse',
                'branch': branch,
                'address': f'{branch.name} Address',
                'is_default': branch.code == 'SF',
                'is_active': True
            }
        )
        warehouses.append(warehouse)
    
    return warehouses


def create_employees(company, departments, num_employees=NUM_EMPLOYEES):
    """Create employee records."""
    print_status(f"Creating {num_employees} employees...")
    
    job_positions_data = [
        ('MGR', 'Manager'),
        ('SR_ENG', 'Senior Engineer'),
        ('ENG', 'Engineer'),
        ('ANALYST', 'Analyst'),
        ('CLERK', 'Clerk'),
        ('SALES_REP', 'Sales Representative'),
    ]
    
    job_positions = []
    for code, name in job_positions_data:
        pos, _ = JobPosition.objects.get_or_create(
            code=code,
            defaults={'name': name}
        )
        job_positions.append(pos)
    
    employees = []
    first_names = ['John', 'Jane', 'Michael', 'Sarah', 'David', 'Emily', 'Robert', 'Lisa']
    last_names = ['Smith', 'Johnson', 'Williams', 'Brown', 'Jones', 'Garcia', 'Miller', 'Davis']
    
    for i in range(num_employees):
        first_name = first_names[i % len(first_names)]
        last_name = last_names[i % len(last_names)]
        department = departments[i % len(departments)]
        job_position = job_positions[i % len(job_positions)]
        
        try:
            employee = Employee.objects.create(
                user=None,
                employee_id=f"EMP-{CURRENT_YEAR}-{i:05d}",
                first_name=first_name,
                last_name=last_name,
                work_email=f"emp{i}@nexuserp.com",
                work_phone=f"555-{i:04d}",
                company=company,
                department=department,
                job_position=job_position,
                employment_type=EmploymentType.FULL_TIME,
                employment_status=EmploymentStatus.ACTIVE if i < num_employees - 5 else EmploymentStatus.RESIGNED,
                date_of_birth='1985-01-15',
                national_id=f"SSN-{i:09d}",
            )
            employees.append(employee)
        except:
            pass  # Handle duplicates
    
    return employees


def create_salary_structures():
    """Create payroll salary structures."""
    print_status("Creating salary structures...")
    
    # Create salary components
    components_data = [
        ('BASIC', 'Basic Salary', 'earning', 'fixed', True, False),
        ('HRA', 'House Rent Allowance', 'earning', 'percent_base', True, False),
        ('CONV', 'Conveyance', 'earning', 'fixed', True, False),
        ('IT_ALLOW', 'IT Allowance', 'earning', 'fixed', True, False),
        ('BONUS', 'Performance Bonus', 'earning', 'percent_gross', True, False),
        ('INCOM_TAX', 'Income Tax', 'deduction', 'percent_gross', False, True),
        ('PF', 'Provident Fund', 'deduction', 'percent_base', False, True),
        ('ESI', 'ESI', 'deduction', 'percent_base', False, True),
    ]
    
    components = {}
    for code, name, comp_type, calc_type, taxable, statutory in components_data:
        comp, _ = SalaryComponent.objects.get_or_create(
            code=code,
            defaults={
                'name': name,
                'component_type': comp_type,
                'calculation_type': calc_type,
                'default_rate': Decimal('0.00'),
                'is_taxable': taxable,
                'is_statutory': statutory,
                'is_active': True
            }
        )
        components[code] = comp
    
    # Create salary structure
    structure, _ = SalaryStructure.objects.get_or_create(
        code='STANDARD',
        defaults={'name': 'Standard Salary Structure', 'is_active': True}
    )
    
    # Add components to structure
    structure_items_data = [
        ('BASIC', 'fixed', Decimal('50000.00')),
        ('HRA', 'percent_base', Decimal('20.00')),
        ('CONV', 'fixed', Decimal('1000.00')),
        ('INCOM_TAX', 'percent_gross', Decimal('15.00')),
        ('PF', 'percent_base', Decimal('12.00')),
    ]
    
    for comp_code, calc_type, rate in structure_items_data:
        SalaryStructureItem.objects.get_or_create(
            structure=structure,
            component=components[comp_code],
            defaults={'calculation_type': calc_type, 'rate': rate}
        )
    
    return structure


def create_suppliers(company, num_suppliers=NUM_SUPPLIERS):
    """Create supplier master data."""
    print_status(f"Creating {num_suppliers} suppliers...")
    
    # Create supplier categories
    categories_data = [
        ('RAW', 'Raw Materials'),
        ('COMPONENT', 'Components'),
        ('SERVICE', 'Services'),
        ('IT', 'IT Services'),
    ]
    
    categories = []
    for code, name in categories_data:
        cat, _ = SupplierCategory.objects.get_or_create(
            code=code,
            defaults={'name': name}
        )
        categories.append(cat)
    
    suppliers = []
    supplier_names = [
        'Global Supplies Inc', 'Tech Parts Ltd', 'Manufacturing Co',
        'Industrial Suppliers', 'Component Distributors', 'Service Providers'
    ]
    
    for i in range(num_suppliers):
        supplier_name = supplier_names[i % len(supplier_names)]
        category = categories[i % len(categories)]
        
        try:
            supplier = Supplier.objects.create(
                company=company,
                supplier_code=f"SUP-{CURRENT_YEAR}-{i:05d}",
                name=f'{supplier_name} #{i+1}',
                legal_name=f'{supplier_name} Corporation #{i+1}',
                category=category,
                tax_identifier=f"TAX-{i:09d}",
                email=f"supplier{i}@example.com",
                payment_terms_days=30 + (i % 60),
                rating_score=Decimal('4.0') + Decimal(i % 10) / Decimal('10'),
                is_active=True
            )
            suppliers.append(supplier)
        except:
            pass  # Handle duplicates
    
    return suppliers


def create_customers(company, num_customers=NUM_CUSTOMERS):
    """Create customer master data."""
    print_status(f"Creating {num_customers} customers...")
    
    customers = []
    customer_names = [
        'ABC Corporation', 'XYZ Industries', 'Tech Solutions', 'Global Enterprises',
        'Innovation Ltd', 'Digital Ventures', 'Smart Systems', 'Future Tech'
    ]
    
    for i in range(num_customers):
        customer_name = customer_names[i % len(customer_names)]
        
        try:
            customer = Customer.objects.create(
                company=company,
                customer_code=f"CUST-{CURRENT_YEAR}-{i:05d}",
                name=f'{customer_name} #{i+1}',
                legal_name=f'{customer_name} Inc. #{i+1}',
                tax_identifier=f"CUST-TAX-{i:09d}",
                email=f"customer{i}@example.com",
                payment_terms_days=30,
                credit_limit=Decimal('100000.00'),
                is_active=True
            )
            customers.append(customer)
        except:
            pass  # Handle duplicates
    
    return customers


def create_document_sequences():
    """Create document numbering sequences."""
    print_status("Creating document sequences...")
    
    sequences_data = [
        ('sales_order', 'Sales Order', 'SO-'),
        ('purchase_order', 'Purchase Order', 'PO-'),
        ('quotation', 'Quotation', 'QUO-'),
        ('customer_invoice', 'Customer Invoice', 'INV-'),
        ('supplier_bill', 'Supplier Bill', 'BILL-'),
        ('sales_payment', 'Sales Payment', 'RCPT-'),
        ('supplier_payment', 'Supplier Payment', 'SPV-'),
        ('journal_entry', 'Journal Entry', 'JV-'),
        ('goods_receipt', 'Goods Receipt', 'GRN-'),
        ('payslip', 'Payslip', 'PAY-'),
    ]
    
    for seq_code, seq_name, prefix in sequences_data:
        SequenceGenerator.objects.get_or_create(
            code=seq_code,
            defaults={
                'name': seq_name,
                'prefix': prefix,
                'padding': 5,
                'next_number': 1,
                'include_year': True
            }
        )


def main():
    """Main seed data generation."""
    print_status("=" * 60)
    print_status("NEXUS ERP SEED DATA GENERATOR")
    print_status("=" * 60)
    
    try:
        # Create master entities
        company = create_company()
        departments = create_departments(company)
        branches = create_branches(company)
        users = create_users_and_roles()
        fiscal_year = create_accounting_period(company)
        chart_of_accounts = create_chart_of_accounts(company)
        
        # Create operational data
        products = create_products(NUM_PRODUCTS)
        warehouses = create_warehouses(company, branches)
        employees = create_employees(company, departments, NUM_EMPLOYEES)
        salary_structure = create_salary_structures()
        suppliers = create_suppliers(company, NUM_SUPPLIERS)
        customers = create_customers(company, NUM_CUSTOMERS)
        
        # Create sequences
        create_document_sequences()
        
        print_status("=" * 60)
        print_status(f"SEED DATA GENERATION COMPLETE!")
        print_status(f"Created:")
        print_status(f"  - Company: {company.name}")
        print_status(f"  - Departments: {len(departments)}")
        print_status(f"  - Branches: {len(branches)}")
        print_status(f"  - Employees: {len(employees)}")
        print_status(f"  - Products: {len(products)}")
        print_status(f"  - Suppliers: {len(suppliers)}")
        print_status(f"  - Customers: {len(customers)}")
        print_status(f"  - Chart of Accounts: {len(chart_of_accounts)} accounts")
        print_status("=" * 60)
        
    except Exception as e:
        print_status(f"ERROR: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
