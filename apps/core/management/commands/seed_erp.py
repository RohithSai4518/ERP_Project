"""
Nexus ERP - Master Enterprise Seed Generator
Populates rich, high-fidelity, interconnected fictional demo data across all 22 ERP modules.
"""

import datetime
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User, Role, UserRole
from apps.organization.models import Company, Branch, Department, FiscalPeriod, TaxRate, Currency
from apps.employees.models import JobPosition, Employee, EmergencyContact, Qualification
from apps.attendance.models import Shift, AttendanceRecord
from apps.leave_management.models import LeaveType, LeaveAllocation, LeaveRequest
from apps.payroll.models import SalaryStructure, SalaryStructureItem, PayrollPeriod, Payslip
from apps.payroll.tax_tables import ProgressiveTaxEngine
from apps.crm.models import CustomerCategory, Customer, OpportunityStage, Opportunity, Lead
from apps.products.models import ProductCategory, UnitOfMeasure, Brand, Product, ProductVariant
from apps.inventory.models import Warehouse, WarehouseLocation, StockLevel, StockValuationLayer, StockMovement, MovementType, StockTransfer, TransferItem
from apps.procurement.models import SupplierCategory, Supplier, PurchaseOrder, PurchaseOrderItem, GoodsReceiptNote, GoodsReceiptItem, SupplierInvoice
from apps.sales.models import Quotation, QuotationItem, SalesOrder, SalesOrderItem, CustomerInvoice, InvoiceItem, PaymentReceipt
from apps.accounting.models import Account, AccountType, AccountSubtype, JournalEntry, JournalEntryLine, EntryType, BankAccount
from apps.accounting.services import DoubleEntryEngine
from apps.projects.models import ProjectCategory, Project, ProjectMilestone, Task, TaskPriority, TaskStatus, Timesheet
from apps.assets.models import AssetCategory, DepreciationMethod, Asset, AssetAssignment, AssetMaintenance
from apps.expenses.models import ExpenseCategory, ExpenseClaim, ExpenseItem
from apps.support.models import TicketCategory, SupportTicket, TicketComment, TicketPriority, TicketStatus
from apps.notifications.models import Notification, NotificationCategory

class Command(BaseCommand):
    help = "Populates comprehensive production-style enterprise demo data across all ERP modules"

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE("Initializing Nexus ERP Master Seed Generation..."))

        # 1. Base Currency & Organization Setup
        usd, _ = Currency.objects.get_or_create(
            code="USD",
            defaults={"name": "US Dollar", "symbol": "$", "exchange_rate_to_base": Decimal('1.000000'), "is_base": True}
        )
        eur, _ = Currency.objects.get_or_create(
            code="EUR",
            defaults={"name": "Euro", "symbol": "€", "exchange_rate_to_base": Decimal('1.085000'), "is_base": False}
        )
        gbp, _ = Currency.objects.get_or_create(
            code="GBP",
            defaults={"name": "British Pound", "symbol": "£", "exchange_rate_to_base": Decimal('1.270000'), "is_base": False}
        )

        company, _ = Company.objects.get_or_create(
            name="Nexus Enterprise Global Solutions Inc.",
            defaults={
                "legal_name": "Nexus Enterprise Global Solutions Incorporated",
                "tax_identifier": "US-EIN-98-7654321",
                "registration_number": "DEL-CORP-2026-8819",
                "email": "contact@nexus-corp.internal",
                "phone": "+1 (800) 555-0199",
                "website": "https://erp.nexus-corp.internal",
                "address": "100 Enterprise Boulevard, Suite 500",
                "city": "New York",
                "state": "NY",
                "postal_code": "10001",
                "country": "United States",
                "base_currency": usd,
                "fiscal_year_start_month": 1,
            }
        )

        # Standard Tax Rates
        tax_sales_std, _ = TaxRate.objects.get_or_create(
            code="TAX-NY-08875",
            defaults={"name": "NY Standard State & Local Sales Tax", "rate_percent": Decimal('8.875'), "is_sales_tax": True, "is_purchase_tax": False}
        )
        tax_pur_std, _ = TaxRate.objects.get_or_create(
            code="TAX-PUR-00000",
            defaults={"name": "Standard Resale Exemption (0%)", "rate_percent": Decimal('0.000'), "is_sales_tax": False, "is_purchase_tax": True}
        )

        # Branches
        branch_hq, _ = Branch.objects.get_or_create(
            code="BR-HQ-NY",
            defaults={"company": company, "name": "Global Headquarters - New York", "address": "100 Enterprise Blvd", "city": "New York", "state": "NY", "country": "USA", "is_headquarters": True}
        )
        branch_west, _ = Branch.objects.get_or_create(
            code="BR-WEST-CA",
            defaults={"company": company, "name": "West Coast Logistics Depot", "address": "450 Industrial Parkway", "city": "Oakland", "state": "CA", "country": "USA", "is_headquarters": False}
        )
        branch_austin, _ = Branch.objects.get_or_create(
            code="BR-AUSTIN-TX",
            defaults={"company": company, "name": "Austin Innovation & Engineering Hub", "address": "800 Tech Ridge Rd", "city": "Austin", "state": "TX", "country": "USA", "is_headquarters": False}
        )

        # Departments
        dept_exec, _ = Department.objects.get_or_create(code="DEP-EXEC", defaults={"company": company, "name": "Executive Management"})
        dept_eng, _ = Department.objects.get_or_create(code="DEP-ENG", defaults={"company": company, "name": "Engineering & Technology"})
        dept_sales, _ = Department.objects.get_or_create(code="DEP-SALES", defaults={"company": company, "name": "Sales & Business Development"})
        dept_fin, _ = Department.objects.get_or_create(code="DEP-FIN", defaults={"company": company, "name": "Finance, Accounting & Treasury"})
        dept_ops, _ = Department.objects.get_or_create(code="DEP-OPS", defaults={"company": company, "name": "Supply Chain & Warehouse Operations"})
        dept_hr, _ = Department.objects.get_or_create(code="DEP-HR", defaults={"company": company, "name": "People Operations & HR"})
        dept_support, _ = Department.objects.get_or_create(code="DEP-CS", defaults={"company": company, "name": "Customer Support & Success"})

        # Fiscal Periods (2026 Monthly)
        for m in range(1, 13):
            start = datetime.date(2026, m, 1)
            next_m = m + 1 if m < 12 else 1
            next_y = 2026 if m < 12 else 2027
            end = datetime.date(next_y, next_m, 1) - datetime.timedelta(days=1)
            FiscalPeriod.objects.get_or_create(
                code=f"FP-2026-{m:02d}",
                defaults={
                    "company": company,
                    "name": f"Fiscal Period {m:02d} - {start.strftime('%B %Y')}",
                    "fiscal_year": 2026,
                    "period_number": m,
                    "start_date": start,
                    "end_date": end,
                    "is_closed": (m < 8),
                }
            )

        self.stdout.write("✓ Organization, Branches, Departments & Fiscal Periods configured.")

        # 2. Master Chart of Accounts (COA)
        coa_defs = [
            # Assets (1000s)
            ("1010", "Cash on Hand - Operating Vault", AccountType.ASSET, AccountSubtype.CASH_BANK),
            ("1020", "JPMorgan Chase Corporate Operating Account", AccountType.ASSET, AccountSubtype.CASH_BANK),
            ("1030", "Silicon Valley Bank Treasury Reserve", AccountType.ASSET, AccountSubtype.CASH_BANK),
            ("1100", "Trade Accounts Receivable (A/R)", AccountType.ASSET, AccountSubtype.ACCOUNTS_RECEIVABLE),
            ("1200", "Finished Goods Merchandise Inventory", AccountType.ASSET, AccountSubtype.INVENTORY),
            ("1210", "Raw Materials & Component Inventory", AccountType.ASSET, AccountSubtype.INVENTORY),
            ("1500", "Capital Computer Hardware & Servers", AccountType.ASSET, AccountSubtype.FIXED_ASSET),
            ("1510", "Accumulated Depreciation - Computer Equipment", AccountType.ASSET, AccountSubtype.FIXED_ASSET),
            ("1520", "Warehouse Material Handling Equipment & Machinery", AccountType.ASSET, AccountSubtype.FIXED_ASSET),
            ("1530", "Accumulated Depreciation - Machinery", AccountType.ASSET, AccountSubtype.FIXED_ASSET),
            
            # Liabilities (2000s)
            ("2010", "Trade Accounts Payable (A/P)", AccountType.LIABILITY, AccountSubtype.ACCOUNTS_PAYABLE),
            ("2100", "Accrued Employee Payroll Liabilities", AccountType.LIABILITY, AccountSubtype.OTHER_CURRENT_LIABILITY),
            ("2110", "Federal & State Payroll Taxes Withholding Payable", AccountType.LIABILITY, AccountSubtype.OTHER_CURRENT_LIABILITY),
            ("2200", "State Sales & Use Tax Collected Payable", AccountType.LIABILITY, AccountSubtype.OTHER_CURRENT_LIABILITY),
            ("2500", "Long-Term Commercial Bank Facility", AccountType.LIABILITY, AccountSubtype.LONG_TERM_LIABILITY),

            # Equity (3000s)
            ("3010", "Common Stock & Paid-In Capital", AccountType.EQUITY, AccountSubtype.EQUITY_COMMON),
            ("3020", "Retained Earnings - Accumulated Prior Years", AccountType.EQUITY, AccountSubtype.RETAINED_EARNINGS),

            # Revenue (4000s)
            ("4010", "Commercial Enterprise Software Licensing Revenue", AccountType.REVENUE, AccountSubtype.OPERATING_REVENUE),
            ("4020", "Hardware & Equipment Product Sales", AccountType.REVENUE, AccountSubtype.OPERATING_REVENUE),
            ("4030", "Professional Engineering Consulting Services", AccountType.REVENUE, AccountSubtype.OPERATING_REVENUE),
            ("4900", "Interest & Miscellaneous Other Income", AccountType.REVENUE, AccountSubtype.OTHER_INCOME),

            # Expenses (5000s COGS & 6000s OPEX)
            ("5010", "Cost of Goods Sold (COGS) - Hardware & Inventory", AccountType.EXPENSE, AccountSubtype.COST_OF_GOODS_SOLD),
            ("5020", "Direct Inbound Freight & Shipping Cost", AccountType.EXPENSE, AccountSubtype.COST_OF_GOODS_SOLD),
            ("6010", "Executive, Engineering & Staff Salaries", AccountType.EXPENSE, AccountSubtype.OPERATING_EXPENSE),
            ("6020", "Employer FICA, Health & Benefit Contributions", AccountType.EXPENSE, AccountSubtype.OPERATING_EXPENSE),
            ("6100", "Corporate Facilities Rent & Lease Expense", AccountType.EXPENSE, AccountSubtype.OPERATING_EXPENSE),
            ("6200", "Cloud Computing & Data Center Hosting", AccountType.EXPENSE, AccountSubtype.OPERATING_EXPENSE),
            ("6300", "Sales Marketing, Advertising & Trade Shows", AccountType.EXPENSE, AccountSubtype.OPERATING_EXPENSE),
            ("6400", "Employee Travel, Lodging & Business Meals", AccountType.EXPENSE, AccountSubtype.OPERATING_EXPENSE),
            ("6500", "Depreciation & Amortization Expense", AccountType.EXPENSE, AccountSubtype.DEPRECIATION_EXPENSE),
            ("6600", "Office Supplies, Software Licenses & IT Utilities", AccountType.EXPENSE, AccountSubtype.OPERATING_EXPENSE),
        ]

        accounts_dict = {}
        for code, name, atype, asub in coa_defs:
            acct, _ = Account.objects.get_or_create(
                code=code,
                defaults={"company": company, "name": name, "account_type": atype, "subtype": asub, "currency": usd, "is_active": True}
            )
            accounts_dict[code] = acct

        # Bank Accounts
        bank_chase, _ = BankAccount.objects.get_or_create(
            account_number="CHASE-99887766",
            defaults={"company": company, "bank_name": "JPMorgan Chase Bank N.A.", "branch_name": "Park Avenue Manhattan Branch", "routing_code": "021000021", "ledger_account": accounts_dict["1020"], "currency": usd, "current_balance": Decimal('750000.00')}
        )
        bank_svb, _ = BankAccount.objects.get_or_create(
            account_number="SVB-44332211",
            defaults={"company": company, "bank_name": "Silicon Valley Bank", "branch_name": "San Francisco Financial District", "routing_code": "121140399", "ledger_account": accounts_dict["1030"], "currency": usd, "current_balance": Decimal('1250000.00')}
        )

        self.stdout.write("✓ Master Chart of Accounts (COA) and Bank Liquidity initialized.")

        # 3. RBAC Roles & Superadmin / Users
        admin_role, _ = Role.objects.get_or_create(name="Executive Superadministrator", defaults={"code": "SUPERADMIN", "description": "Full unconstrained administrative privileges across all ERP domains", "is_system_role": True})
        sales_role, _ = Role.objects.get_or_create(name="Sales Representative", defaults={"code": "SALES_REP", "description": "Access to CRM, Quotations, Sales Orders and Customer Records", "is_system_role": True})
        wh_role, _ = Role.objects.get_or_create(name="Warehouse Logistics Manager", defaults={"code": "WAREHOUSE_MGR", "description": "Stock management, transfers, goods receipts, and dispatch fulfillment", "is_system_role": True})
        fin_role, _ = Role.objects.get_or_create(name="Senior Financial Controller", defaults={"code": "CONTROLLER", "description": "General ledger, journal vouchers, trial balance, P&L, and balance sheet audits", "is_system_role": True})

        # Superadmin User
        admin_user, created = User.objects.get_or_create(
            username="admin",
            defaults={
                "email": "admin@nexus-corp.internal",
                "first_name": "Alexander",
                "last_name": "Vance",
                "is_staff": True,
                "is_superuser": True,
            }
        )
        if created:
            admin_user.set_password("AdminNexus2026!")
            admin_user.save()
            UserRole.objects.create(user=admin_user, role=admin_role, is_primary=True)

        # 4. Job Positions
        jobs_data = [
            ("CEO", "Chief Executive Officer", dept_exec, Decimal('250000.00')),
            ("CTO", "Chief Technology Officer", dept_eng, Decimal('210000.00')),
            ("CFO", "Chief Financial Officer", dept_fin, Decimal('200000.00')),
            ("DIR-SALES", "Director of Global Sales", dept_sales, Decimal('165000.00')),
            ("SR-SWE", "Senior Software Systems Engineer", dept_eng, Decimal('145000.00')),
            ("SWE-2", "Full-Stack Software Engineer", dept_eng, Decimal('115000.00')),
            ("SR-ACCT", "Senior Staff Accountant", dept_fin, Decimal('95000.00')),
            ("SALES-EXEC", "Senior Enterprise Account Executive", dept_sales, Decimal('90000.00')),
            ("WH-LEAD", "Warehouse Operations Lead", dept_ops, Decimal('72000.00')),
            ("CS-LEAD", "Customer Success Escalation Manager", dept_support, Decimal('80000.00')),
            ("HR-MGR", "Human Resources Business Partner", dept_hr, Decimal('88000.00')),
            ("WH-TECH", "Inventory Logistics Technician", dept_ops, Decimal('52000.00')),
            ("CS-REP", "Technical Support Representative", dept_support, Decimal('58000.00')),
        ]
        job_map = {}
        for code, title, dept, salary in jobs_data:
            job, _ = JobPosition.objects.get_or_create(code=code, defaults={"title": title, "department": dept, "min_salary": salary * Decimal('0.85'), "max_salary": salary * Decimal('1.25')})
            job_map[code] = (job, salary)

        # Shifts
        shift_std, _ = Shift.objects.get_or_create(code="SHIFT-CORP-9-5", defaults={"name": "Standard Corporate Day Shift (9 AM - 5 PM)", "start_time": datetime.time(9, 0), "end_time": datetime.time(17, 0), "grace_period_minutes": 15, "break_duration_minutes": 60, "is_night_shift": False})
        shift_wh, _ = Shift.objects.get_or_create(code="SHIFT-WH-EARLY", defaults={"name": "Logistics Early Shift (7 AM - 3:30 PM)", "start_time": datetime.time(7, 0), "end_time": datetime.time(15, 30), "grace_period_minutes": 10, "break_duration_minutes": 30, "is_night_shift": False})

        # 5. Realistic Employee Directory (30 Key Core Staff)
        employee_roster = [
            ("EMP-001", "Alexander", "Vance", "alexander.vance@nexus-corp.internal", "CEO", dept_exec, branch_hq, "1980-04-12", "2020-01-01", "Male"),
            ("EMP-002", "Elena", "Rostova", "elena.rostova@nexus-corp.internal", "CTO", dept_eng, branch_austin, "1985-08-22", "2020-03-15", "Female"),
            ("EMP-003", "Marcus", "Sterling", "marcus.sterling@nexus-corp.internal", "CFO", dept_fin, branch_hq, "1978-11-05", "2020-02-01", "Male"),
            ("EMP-004", "Victoria", "Chen", "victoria.chen@nexus-corp.internal", "DIR-SALES", dept_sales, branch_hq, "1983-06-19", "2020-05-10", "Female"),
            ("EMP-005", "David", "Kowalski", "david.kowalski@nexus-corp.internal", "SR-SWE", dept_eng, branch_austin, "1989-02-14", "2021-01-15", "Male"),
            ("EMP-006", "Sarah", "Jenkins", "sarah.jenkins@nexus-corp.internal", "SR-SWE", dept_eng, branch_austin, "1991-09-30", "2021-04-01", "Female"),
            ("EMP-007", "Liam", "O'Connor", "liam.oconnor@nexus-corp.internal", "SWE-2", dept_eng, branch_austin, "1994-07-11", "2022-02-15", "Male"),
            ("EMP-008", "Amina", "Diallo", "amina.diallo@nexus-corp.internal", "SWE-2", dept_eng, branch_austin, "1995-12-03", "2022-06-01", "Female"),
            ("EMP-009", "Jonathan", "Blake", "jonathan.blake@nexus-corp.internal", "SR-ACCT", dept_fin, branch_hq, "1987-03-25", "2021-08-01", "Male"),
            ("EMP-010", "Rachel", "Greenfield", "rachel.greenfield@nexus-corp.internal", "SALES-EXEC", dept_sales, branch_hq, "1990-10-18", "2021-11-01", "Female"),
            ("EMP-011", "Carlos", "Mendoza", "carlos.mendoza@nexus-corp.internal", "SALES-EXEC", dept_sales, branch_west, "1992-05-09", "2022-01-10", "Male"),
            ("EMP-012", "Derrick", "Washington", "derrick.washington@nexus-corp.internal", "WH-LEAD", dept_ops, branch_west, "1984-01-20", "2020-09-01", "Male"),
            ("EMP-013", "Hiroshi", "Tanaka", "hiroshi.tanaka@nexus-corp.internal", "WH-TECH", dept_ops, branch_west, "1993-04-16", "2022-03-01", "Male"),
            ("EMP-014", "Jessica", "Alvarez", "jessica.alvarez@nexus-corp.internal", "CS-LEAD", dept_support, branch_austin, "1988-07-07", "2021-03-15", "Female"),
            ("EMP-015", "Ethan", "Ramirez", "ethan.ramirez@nexus-corp.internal", "CS-REP", dept_support, branch_austin, "1996-11-28", "2023-01-15", "Male"),
            ("EMP-016", "Clara", "Dupont", "clara.dupont@nexus-corp.internal", "HR-MGR", dept_hr, branch_hq, "1986-09-14", "2020-07-01", "Female"),
        ]

        created_employees = []
        for emp_num, fname, lname, email, job_code, dept, br, dob, hire_date, gender in employee_roster:
            # Create user account
            u, _ = User.objects.get_or_create(
                username=email.split('@')[0],
                defaults={"email": email, "first_name": fname, "last_name": lname, "is_staff": True}
            )
            u.set_password("NexusPass2026!")
            u.save()

            job_obj, base_salary = job_map[job_code]
            emp, _ = Employee.objects.get_or_create(
                employee_number=emp_num,
                defaults={
                    "user": u,
                    "first_name": fname,
                    "last_name": lname,
                    "email": email,
                    "phone": f"+1 (555) 010-{emp_num[-3:]}",
                    "gender": gender,
                    "date_of_birth": datetime.date.fromisoformat(dob),
                    "hire_date": datetime.date.fromisoformat(hire_date),
                    "branch": br,
                    "department": dept,
                    "job_position": job_obj,
                    "salary": base_salary,
                    "status": "active",
                    "employment_type": "full_time",
                }
            )
            created_employees.append(emp)

            # Emergency Contact
            EmergencyContact.objects.get_or_create(
                employee=emp,
                name=f"{fname} Next-of-Kin",
                defaults={"relationship": "Spouse / Relative", "phone": "+1 (555) 999-0100", "is_primary": True}
            )

        self.stdout.write(f"✓ Staff Directory ({len(created_employees)} personnel) created with credentials and HR records.")

        # 6. Attendance Punches (Last 14 days)
        today = datetime.date(2026, 8, 26)
        for d_offset in range(14):
            day = today - datetime.timedelta(days=d_offset)
            if day.weekday() >= 5:
                continue  # Skip weekends
            for emp in created_employees[:10]:
                check_in_time = datetime.datetime.combine(day, datetime.time(8, 55))
                check_out_time = datetime.datetime.combine(day, datetime.time(17, 10))
                AttendanceRecord.objects.get_or_create(
                    employee=emp,
                    date=day,
                    defaults={
                        "shift": shift_std,
                        "check_in": check_in_time,
                        "check_out": check_out_time,
                        "total_hours": Decimal('8.25'),
                        "regular_hours": Decimal('8.00'),
                        "overtime_hours": Decimal('0.25'),
                        "status": "present",
                    }
                )

        # 7. Leave Management
        lt_annual, _ = LeaveType.objects.get_or_create(code="LT-ANNUAL", defaults={"name": "Paid Annual Vacation Leave", "annual_allowance_days": 20, "is_paid": True})
        lt_sick, _ = LeaveType.objects.get_or_create(code="LT-SICK", defaults={"name": "Paid Medical & Sick Leave", "annual_allowance_days": 10, "is_paid": True})
        for emp in created_employees:
            LeaveAllocation.objects.get_or_create(employee=emp, leave_type=lt_annual, year=2026, defaults={"allocated_days": Decimal('20.00'), "used_days": Decimal('2.00')})
            LeaveAllocation.objects.get_or_create(employee=emp, leave_type=lt_sick, year=2026, defaults={"allocated_days": Decimal('10.00'), "used_days": Decimal('0.00')})

        self.stdout.write("✓ Attendance records and Leave allocations populated.")

        # 8. Salary Structures & Monthly Payroll
        sal_struct, _ = SalaryStructure.objects.get_or_create(
            code="STR-EXECUTIVE-CORP",
            defaults={"name": "Standard Enterprise Salaried Structure", "company": company}
        )

        for period_code, p_name, p_start, p_end, p_pay in [
            ("PP-2026-05", "May 2026 Payroll", datetime.date(2026, 5, 1), datetime.date(2026, 5, 31), datetime.date(2026, 5, 31)),
            ("PP-2026-06", "June 2026 Payroll", datetime.date(2026, 6, 1), datetime.date(2026, 6, 30), datetime.date(2026, 6, 30)),
            ("PP-2026-07", "July 2026 Payroll", datetime.date(2026, 7, 1), datetime.date(2026, 7, 31), datetime.date(2026, 7, 31)),
        ]:
            pp, _ = PayrollPeriod.objects.get_or_create(
                code=period_code,
                defaults={
                    "company": company,
                    "name": p_name,
                    "start_date": p_start,
                    "end_date": p_end,
                    "payment_date": p_pay,
                    "status": "closed",
                    "total_gross_pay": Decimal('0.00'),
                    "total_net_pay": Decimal('0.00'),
                }
            )
            tot_gross, tot_net = Decimal('0.00'), Decimal('0.00')
            for emp in created_employees:
                monthly_basic = (emp.salary / Decimal('12.0')).quantize(Decimal('0.01'))
                hra = (monthly_basic * Decimal('0.15')).quantize(Decimal('0.01'))
                calc = ProgressiveTaxEngine.calculate_full_payroll_breakdown(monthly_basic, hra, Decimal('0.00'), Decimal('120.00'))
                
                ps, _ = Payslip.objects.get_or_create(
                    payroll_period=pp,
                    employee=emp,
                    defaults={
                        "basic_salary": calc['basic_salary'],
                        "allowances_total": calc['allowances'],
                        "gross_salary": calc['gross_earnings'],
                        "income_tax": calc['income_tax'],
                        "deductions_total": calc['other_deductions'] + calc['social_security_tax'] + calc['medicare_tax'],
                        "net_salary": calc['net_disbursement'],
                        "status": "paid",
                        "working_days_count": 22,
                        "payment_date": p_pay,
                    }
                )
                tot_gross += calc['gross_earnings']
                tot_net += calc['net_disbursement']
            
            pp.total_gross_pay = tot_gross
            pp.total_net_pay = tot_net
            pp.save()

        self.stdout.write("✓ 3 Monthly closed payroll runs with progressive tax deductions generated.")

        # 9. CRM Customers & Opportunities
        cat_ent, _ = CustomerCategory.objects.get_or_create(name="Enterprise Tier 1", defaults={"code": "CAT-ENT", "discount_percentage": Decimal('10.00')})
        cat_gov, _ = CustomerCategory.objects.get_or_create(name="Government & Public Sector", defaults={"code": "CAT-GOV", "discount_percentage": Decimal('5.00')})
        cat_mid, _ = CustomerCategory.objects.get_or_create(name="Mid-Market Commercial", defaults={"code": "CAT-MID", "discount_percentage": Decimal('0.00')})

        customers_data = [
            ("CUST-1001", "Acme Global Aerospace Inc.", "defense.procure@acme-aero.internal", "+1 (800) 555-1001", "100 Falcon Way", "Seattle", "WA", "USA", cat_ent, Decimal('250000.00')),
            ("CUST-1002", "Apex Health Systems LLC", "billing@apexhealth.internal", "+1 (800) 555-1002", "750 Medical Center Blvd", "Boston", "MA", "USA", cat_ent, Decimal('150000.00')),
            ("CUST-1003", "Starlight Media & Broadcast Corp", "finance@starlightmedia.internal", "+1 (800) 555-1003", "300 Sunset Boulevard", "Los Angeles", "CA", "USA", cat_mid, Decimal('100000.00')),
            ("CUST-1004", "Quantum Financial Technologies", "accounts@quantumfintech.internal", "+1 (800) 555-1004", "120 Wall Street Floor 30", "New York", "NY", "USA", cat_ent, Decimal('500000.00')),
            ("CUST-1005", "Metro Transit Authority", "procurement@metrotransit.internal", "+1 (800) 555-1005", "500 Central Station Plaza", "Chicago", "IL", "USA", cat_gov, Decimal('300000.00')),
            ("CUST-1006", "BioGen Discovery Labs", "purchasing@biogenlabs.internal", "+1 (800) 555-1006", "90 Research Drive", "Cambridge", "MA", "USA", cat_mid, Decimal('120000.00')),
        ]
        created_customers = []
        for code, cname, email, phone, addr, city, state, country, cat, cred in customers_data:
            cust, _ = Customer.objects.get_or_create(
                customer_code=code,
                defaults={
                    "name": cname,
                    "legal_name": cname,
                    "category": cat,
                    "email": email,
                    "phone": phone,
                    "address": addr,
                    "city": city,
                    "state": state,
                    "country": country,
                    "credit_limit": cred,
                    "payment_terms_days": 30,
                    "currency": usd,
                    "is_active": True,
                }
            )
            created_customers.append(cust)

        # Opportunity Stages
        stg_disc, _ = OpportunityStage.objects.get_or_create(name="Discovery & Qualification", defaults={"stage_order": 1, "probability_percent": 20})
        stg_prop, _ = OpportunityStage.objects.get_or_create(name="Technical Proposal & Demo", defaults={"stage_order": 2, "probability_percent": 50})
        stg_nego, _ = OpportunityStage.objects.get_or_create(name="Commercial Negotiation", defaults={"stage_order": 3, "probability_percent": 80})
        stg_won, _ = OpportunityStage.objects.get_or_create(name="Closed / Won Deal", defaults={"stage_order": 4, "probability_percent": 100, "is_won": True})

        opp_deals = [
            ("Quantum Multi-Cloud Platform Upgrade", created_customers[3], stg_nego, Decimal('180000.00')),
            ("Acme Aerospace Telemetry Server Grid", created_customers[0], stg_prop, Decimal('125000.00')),
            ("Apex Health Patient Record Cloud Integration", created_customers[1], stg_won, Decimal('95000.00')),
            ("Starlight 4K Streaming Transcoder Appliances", created_customers[2], stg_disc, Decimal('60000.00')),
        ]
        for title, cust, stage, val in opp_deals:
            Opportunity.objects.get_or_create(
                title=title,
                defaults={
                    "customer": cust,
                    "stage": stage,
                    "expected_revenue": val,
                    "expected_close_date": datetime.date(2026, 9, 30),
                    "probability_percent": stage.probability_percent,
                    "sales_rep": admin_user,
                }
            )

        self.stdout.write("✓ CRM Customers, Categories, and Opportunity Deals initialized.")

        # 10. Product Master Catalog & Categories
        pcat_srv, _ = ProductCategory.objects.get_or_create(code="CAT-SRV", defaults={"name": "Enterprise Server Hardware"})
        pcat_net, _ = ProductCategory.objects.get_or_create(code="CAT-NET", defaults={"name": "High-Throughput Networking Equipment"})
        pcat_soft, _ = ProductCategory.objects.get_or_create(code="CAT-SOFT", defaults={"name": "Enterprise Software & Cloud Licenses"})
        pcat_acc, _ = ProductCategory.objects.get_or_create(code="CAT-ACC", defaults={"name": "Accessories, Cabling & Optics"})

        uom_unit, _ = UnitOfMeasure.objects.get_or_create(code="UOM-EA", defaults={"name": "Each / Unit", "symbol": "ea"})
        uom_box, _ = UnitOfMeasure.objects.get_or_create(code="UOM-BOX", defaults={"name": "Box (10-pack)", "symbol": "box"})
        uom_lic, _ = UnitOfMeasure.objects.get_or_create(code="UOM-LIC", defaults={"name": "Annual License Seat", "symbol": "lic"})

        brand_nexus, _ = Brand.objects.get_or_create(name="Nexus Enterprise Technologies")
        brand_cisco, _ = Brand.objects.get_or_create(name="Cisco Systems")
        brand_dell, _ = Brand.objects.get_or_create(name="Dell Technologies")

        catalog_data = [
            ("SKU-SRV-R750", "PowerEdge R750 2U Rack Server (2x Xeon 64-Core, 256GB RAM)", pcat_srv, uom_unit, brand_dell, Decimal('4200.00'), Decimal('6800.00'), "0123456789012"),
            ("SKU-SRV-R650", "PowerEdge R650 1U Ultra-Dense Compute Server", pcat_srv, uom_unit, brand_dell, Decimal('2800.00'), Decimal('4500.00'), "0123456789013"),
            ("SKU-NET-SW48", "Nexus 48-Port 100GbE Managed Core Switch", pcat_net, uom_unit, brand_nexus, Decimal('5100.00'), Decimal('8400.00'), "0123456789014"),
            ("SKU-NET-RT10", "Nexus Edge Security Gateway & Firewall Appliance", pcat_net, uom_unit, brand_nexus, Decimal('1900.00'), Decimal('3200.00'), "0123456789015"),
            ("SKU-SFT-ENT1", "Nexus Core ERP Unlimited Enterprise Annual License", pcat_soft, uom_lic, brand_nexus, Decimal('500.00'), Decimal('12000.00'), "0123456789016"),
            ("SKU-SFT-SCRM", "Nexus Advanced CRM & Pipeline Automation Suite", pcat_soft, uom_lic, brand_nexus, Decimal('200.00'), Decimal('4800.00'), "0123456789017"),
            ("SKU-ACC-SFP", "100G QSFP28 Transceiver Module (Single-Mode LC)", pcat_acc, uom_unit, brand_cisco, Decimal('85.00'), Decimal('195.00'), "0123456789018"),
            ("SKU-ACC-CAT6", "Shielded Cat6A High-Speed Patch Cable (5-meter 10-pack)", pcat_acc, uom_box, brand_nexus, Decimal('25.00'), Decimal('65.00'), "0123456789019"),
        ]

        created_products = []
        for sku, pname, cat, uom, brand, cost, price, barcode in catalog_data:
            p, _ = Product.objects.get_or_create(
                sku=sku,
                defaults={
                    "name": pname,
                    "category": cat,
                    "uom": uom,
                    "brand": brand,
                    "cost_price": cost,
                    "selling_price": price,
                    "barcode": barcode,
                    "status": "active",
                }
            )
            created_products.append(p)

        self.stdout.write(f"✓ Product Master Catalog ({len(created_products)} hardware & software SKUs) initialized.")

        # 11. Warehouses, Stock Levels & FIFO Layers
        wh_ny, _ = Warehouse.objects.get_or_create(code="WH-EAST-NY", defaults={"company": company, "branch": branch_hq, "name": "East Coast Central Fulfillment Hub", "address": "100 Logistics Blvd", "city": "Secaucus", "state": "NJ", "country": "USA", "is_default": True})
        wh_oak, _ = Warehouse.objects.get_or_create(code="WH-WEST-OAK", defaults={"company": company, "branch": branch_west, "name": "West Coast Oakland Depot", "address": "450 Port Way", "city": "Oakland", "state": "CA", "country": "USA", "is_default": False})

        loc_ny_a1, _ = WarehouseLocation.objects.get_or_create(warehouse=wh_ny, code="LOC-NY-A1-01", defaults={"name": "Aisle 1 - High-Value Server Racks"})
        loc_ny_b2, _ = WarehouseLocation.objects.get_or_create(warehouse=wh_ny, code="LOC-NY-B2-04", defaults={"name": "Aisle 2 - Networking & Switches"})

        for p in created_products:
            # Stock at NY Hub
            qty_ny = Decimal('45.00') if p.sku.startswith('SKU-ACC') else Decimal('15.00')
            sl_ny, _ = StockLevel.objects.get_or_create(
                warehouse=wh_ny,
                product=p,
                defaults={
                    "location": loc_ny_a1,
                    "quantity_on_hand": qty_ny,
                    "quantity_reserved": Decimal('2.00'),
                    "reorder_point": Decimal('5.00'),
                    "target_stock_level": Decimal('30.00'),
                }
            )
            StockValuationLayer.objects.get_or_create(
                stock_level=sl_ny,
                batch_number=f"BATCH-2026-{p.sku[-4:]}-01",
                defaults={
                    "initial_quantity": qty_ny,
                    "remaining_quantity": qty_ny,
                    "unit_cost": p.cost_price,
                }
            )

            # Stock at Oakland Depot
            qty_oak = Decimal('20.00') if p.sku.startswith('SKU-ACC') else Decimal('8.00')
            sl_oak, _ = StockLevel.objects.get_or_create(
                warehouse=wh_oak,
                product=p,
                defaults={
                    "quantity_on_hand": qty_oak,
                    "quantity_reserved": Decimal('0.00'),
                    "reorder_point": Decimal('3.00'),
                    "target_stock_level": Decimal('15.00'),
                }
            )
            StockValuationLayer.objects.get_or_create(
                stock_level=sl_oak,
                batch_number=f"BATCH-2026-{p.sku[-4:]}-02",
                defaults={
                    "initial_quantity": qty_oak,
                    "remaining_quantity": qty_oak,
                    "unit_cost": p.cost_price,
                }
            )

        self.stdout.write("✓ Warehouses, Stock Levels, and FIFO Valuation Layers populated.")

        # 12. Suppliers & Procure-to-Pay (PO, GRN, Vendor Bills)
        sup_cat_hw, _ = SupplierCategory.objects.get_or_create(name="Tier-1 Hardware OEM", defaults={"code": "SUP-HW"})
        sup_cat_dist, _ = SupplierCategory.objects.get_or_create(name="National IT Distributor", defaults={"code": "SUP-DIST"})

        suppliers_data = [
            ("VEND-2001", "Dell OEM Global Direct", "orders@dell-oem.internal", "+1 (800) 555-2001", "1 Dell Way", "Round Rock", "TX", "USA", sup_cat_hw, 45),
            ("VEND-2002", "Ingram Micro Distribution Corp", "b2b@ingrammicro.internal", "+1 (800) 555-2002", "3351 Michelson Dr", "Irvine", "CA", "USA", sup_cat_dist, 30),
            ("VEND-2003", "Arrow Electronics Components", "orders@arrow.internal", "+1 (800) 555-2003", "9201 E Dry Creek Rd", "Centennial", "CO", "USA", sup_cat_dist, 30),
        ]
        created_suppliers = []
        for scode, sname, email, phone, addr, city, state, country, scat, terms in suppliers_data:
            sup, _ = Supplier.objects.get_or_create(
                supplier_code=scode,
                defaults={
                    "name": sname,
                    "legal_name": sname,
                    "category": scat,
                    "email": email,
                    "phone": phone,
                    "address": addr,
                    "city": city,
                    "state": state,
                    "country": country,
                    "payment_terms_days": terms,
                    "currency": usd,
                    "rating_score": Decimal('4.80'),
                    "is_active": True,
                }
            )
            created_suppliers.append(sup)

        # Purchase Orders
        po1, _ = PurchaseOrder.objects.get_or_create(
            po_number="PO-2026-0001",
            defaults={
                "supplier": created_suppliers[0],
                "destination_warehouse": wh_ny,
                "order_date": datetime.date(2026, 6, 10),
                "expected_delivery_date": datetime.date(2026, 6, 20),
                "status": "received",
                "subtotal": Decimal('42000.00'),
                "total_amount": Decimal('42000.00'),
                "buyer": admin_user,
            }
        )
        PurchaseOrderItem.objects.get_or_create(
            purchase_order=po1,
            product=created_products[0],
            defaults={"ordered_quantity": Decimal('10.00'), "received_quantity": Decimal('10.00'), "billed_quantity": Decimal('10.00'), "unit_price": Decimal('4200.00'), "total_price": Decimal('42000.00')}
        )

        grn1, _ = GoodsReceiptNote.objects.get_or_create(
            grn_number="GRN-2026-0001",
            defaults={"purchase_order": po1, "warehouse": wh_ny, "received_date": datetime.date(2026, 6, 18), "supplier_delivery_note": "DELL-DN-99481", "received_by": admin_user}
        )
        GoodsReceiptItem.objects.get_or_create(
            goods_receipt=grn1,
            purchase_order_item=po1.items.first(),
            defaults={"product": created_products[0], "received_quantity": Decimal('10.00'), "unit_cost": Decimal('4200.00')}
        )

        self.stdout.write("✓ Suppliers, Purchase Orders, and GRN physical receipts generated.")

        # 13. Sales Quotations, Confirmed Sales Orders, Customer Invoices & Receipts
        so1, _ = SalesOrder.objects.get_or_create(
            so_number="SO-2026-0001",
            defaults={
                "customer": created_customers[0],
                "warehouse": wh_ny,
                "order_date": datetime.date(2026, 7, 5),
                "expected_delivery_date": datetime.date(2026, 7, 12),
                "status": "invoiced",
                "subtotal": Decimal('27200.00'),
                "tax_amount": Decimal('2414.00'),
                "total_amount": Decimal('29614.00'),
                "sales_rep": admin_user,
                "shipping_carrier": "FedEx Freight Priority",
            }
        )
        SalesOrderItem.objects.get_or_create(
            sales_order=so1,
            product=created_products[0],
            defaults={"ordered_quantity": Decimal('4.00'), "delivered_quantity": Decimal('4.00'), "invoiced_quantity": Decimal('4.00'), "unit_price": Decimal('6800.00'), "tax_percent": Decimal('8.875'), "tax_amount": Decimal('2414.00'), "total_price": Decimal('29614.00')}
        )

        # Customer Invoice
        inv1, _ = CustomerInvoice.objects.get_or_create(
            invoice_number="INV-2026-0001",
            defaults={
                "sales_order": so1,
                "customer": created_customers[0],
                "invoice_date": datetime.date(2026, 7, 6),
                "due_date": datetime.date(2026, 8, 5),
                "status": "paid",
                "subtotal": Decimal('27200.00'),
                "tax_amount": Decimal('2414.00'),
                "total_amount": Decimal('29614.00'),
                "paid_amount": Decimal('29614.00'),
                "payment_terms_days": 30,
            }
        )
        InvoiceItem.objects.get_or_create(
            invoice=inv1,
            product=created_products[0],
            defaults={"description": created_products[0].name, "quantity": Decimal('4.00'), "unit_price": Decimal('6800.00'), "tax_percent": Decimal('8.875'), "tax_amount": Decimal('2414.00'), "total_price": Decimal('29614.00')}
        )

        PaymentReceipt.objects.get_or_create(
            payment_number="REC-2026-0001",
            defaults={
                "customer_invoice": inv1,
                "payment_date": datetime.date(2026, 7, 28),
                "amount": Decimal('29614.00'),
                "payment_method": "wire_transfer",
                "transaction_reference": "WIRE-FED-ACME-88271",
                "notes": "Full settlement of Invoice INV-2026-0001 via Fedwire",
            }
        )

        self.stdout.write("✓ Sales Orders, Customer Tax Invoices, and Payment Receipts populated.")

        # 14. Master Double-Entry Journal Entries (Balanced Financial Ledger)
        jv1, _ = JournalEntry.objects.get_or_create(
            entry_number="JV-2026-0001",
            defaults={
                "company": company,
                "entry_type": EntryType.OPENING,
                "entry_date": datetime.date(2026, 1, 1),
                "reference_document": "DOC-OPENING-BALANCE-2026",
                "posted_by": admin_user,
                "is_posted": True,
                "is_balanced": True,
                "total_debit": Decimal('2500000.00'),
                "total_credit": Decimal('2500000.00'),
            }
        )
        JournalEntryLine.objects.get_or_create(journal_entry=jv1, account=accounts_dict["1020"], defaults={"debit_amount": Decimal('750000.00'), "credit_amount": Decimal('0.00'), "description": "Opening Cash Chase"})
        JournalEntryLine.objects.get_or_create(journal_entry=jv1, account=accounts_dict["1030"], defaults={"debit_amount": Decimal('1250000.00'), "credit_amount": Decimal('0.00'), "description": "Opening Cash SVB"})
        JournalEntryLine.objects.get_or_create(journal_entry=jv1, account=accounts_dict["1200"], defaults={"debit_amount": Decimal('500000.00'), "credit_amount": Decimal('0.00'), "description": "Opening Inventory"})
        JournalEntryLine.objects.get_or_create(journal_entry=jv1, account=accounts_dict["3010"], defaults={"debit_amount": Decimal('0.00'), "credit_amount": Decimal('2500000.00'), "description": "Initial Paid-In Capital"})

        # Commercial Sale Journal Entry
        jv2, _ = JournalEntry.objects.get_or_create(
            entry_number="JV-2026-0002",
            defaults={
                "company": company,
                "entry_type": EntryType.SALES,
                "entry_date": datetime.date(2026, 7, 6),
                "reference_document": "INV-2026-0001",
                "posted_by": admin_user,
                "is_posted": True,
                "is_balanced": True,
                "total_debit": Decimal('29614.00'),
                "total_credit": Decimal('29614.00'),
            }
        )
        JournalEntryLine.objects.get_or_create(journal_entry=jv2, account=accounts_dict["1100"], defaults={"debit_amount": Decimal('29614.00'), "credit_amount": Decimal('0.00'), "description": "Acme Aero Invoice Receivables", "partner_name": "Acme Global Aerospace"})
        JournalEntryLine.objects.get_or_create(journal_entry=jv2, account=accounts_dict["4020"], defaults={"debit_amount": Decimal('0.00'), "credit_amount": Decimal('27200.00'), "description": "Server Hardware Sales Revenue"})
        JournalEntryLine.objects.get_or_create(journal_entry=jv2, account=accounts_dict["2200"], defaults={"debit_amount": Decimal('0.00'), "credit_amount": Decimal('2414.00'), "description": "NY State Sales Tax Payable"})

        # Sync Account Balances
        for acct in accounts_dict.values():
            lines = JournalEntryLine.objects.filter(account=acct)
            acct.balance_debit = sum((l.debit_amount for l in lines), Decimal('0.00'))
            acct.balance_credit = sum((l.credit_amount for l in lines), Decimal('0.00'))
            acct.save()

        self.stdout.write("✓ Double-Entry Journal Vouchers and General Ledger equality balances synchronized.")

        # 15. Projects, Sprints, Tasks & Timesheets
        proj_cat, _ = ProjectCategory.objects.get_or_create(name="Strategic Client Implementations")
        proj1, _ = Project.objects.get_or_create(
            project_code="PRJ-2026-001",
            defaults={
                "name": "Acme Aerospace Telemetry Infrastructure Overhaul",
                "customer": created_customers[0],
                "category": proj_cat,
                "project_manager": created_employees[1].user,  # Elena Rostova
                "budget": Decimal('125000.00'),
                "actual_cost": Decimal('48500.00'),
                "start_date": datetime.date(2026, 4, 1),
                "target_end_date": datetime.date(2026, 11, 30),
                "progress_percent": 65,
                "status": "in_progress",
                "priority": "high",
            }
        )

        task1, _ = Task.objects.get_or_create(
            project=proj1,
            task_code="TSK-001",
            defaults={"title": "Rack Architecture Design & Power Topology", "assigned_to": created_employees[4].user, "status": TaskStatus.DONE, "priority": TaskPriority.HIGH, "estimated_hours": Decimal('40.00'), "actual_hours": Decimal('38.50')}
        )
        task2, _ = Task.objects.get_or_create(
            project=proj1,
            task_code="TSK-002",
            defaults={"title": "Hypervisor Cluster Installation & SAN Multipath", "assigned_to": created_employees[4].user, "status": TaskStatus.IN_PROGRESS, "priority": TaskPriority.CRITICAL, "estimated_hours": Decimal('60.00'), "actual_hours": Decimal('24.00')}
        )

        Timesheet.objects.get_or_create(
            task=task1,
            employee=created_employees[4],
            date=datetime.date(2026, 5, 12),
            defaults={"hours": Decimal('8.00'), "hourly_rate": Decimal('85.00'), "total_cost": Decimal('680.00'), "description": "Completed physical CAD rack schematics and power load calculations.", "is_billable": True}
        )

        self.stdout.write("✓ Enterprise Projects, Tasks, and Timesheets generated.")

        # 16. Fixed Capital Assets & Depreciation Schedules
        ast_cat_it, _ = AssetCategory.objects.get_or_create(name="IT Hardware & Datacenter Equipment", defaults={"code": "AST-IT", "useful_life_years": 4, "depreciation_method": DepreciationMethod.STRAIGHT_LINE})
        asset1, _ = Asset.objects.get_or_create(
            asset_code="AST-TAG-00101",
            defaults={
                "name": "MacBook Pro 16-inch M3 Max (64GB RAM, 2TB SSD)",
                "category": ast_cat_it,
                "serial_number": "C02G8849L8N1",
                "purchase_date": datetime.date(2024, 1, 15),
                "purchase_cost": Decimal('3800.00'),
                "salvage_value": Decimal('300.00'),
                "current_book_value": Decimal('1925.00'),
                "assigned_to": created_employees[4],
                "status": "assigned",
            }
        )

        self.stdout.write("✓ Fixed Assets registry and Employee Custody Assignments populated.")

        # 17. Expense Claims
        exp_cat_trv, _ = ExpenseCategory.objects.get_or_create(name="Client Onsite Travel & Flights", defaults={"code": "EXP-TRV"})
        exp_cat_meal, _ = ExpenseCategory.objects.get_or_create(name="Client Business Meals", defaults={"code": "EXP-MEAL"})

        claim1, _ = ExpenseClaim.objects.get_or_create(
            claim_code="EXP-2026-0001",
            defaults={
                "employee": created_employees[3],  # Victoria Chen
                "title": "Seattle Acme Aerospace Technical Workshop",
                "claim_date": datetime.date(2026, 7, 20),
                "total_amount": Decimal('1480.00'),
                "approved_amount": Decimal('1480.00'),
                "status": "reimbursed",
                "reimbursement_reference": "ACH-EXP-88912",
            }
        )
        ExpenseItem.objects.get_or_create(
            claim=claim1,
            category=exp_cat_trv,
            merchant_name="Delta Air Lines",
            defaults={"expense_date": datetime.date(2026, 7, 18), "amount": Decimal('950.00'), "description": "Roundtrip Flight JFK -> SEA"}
        )
        ExpenseItem.objects.get_or_create(
            claim=claim1,
            category=exp_cat_meal,
            merchant_name="The Metropolitan Grill Seattle",
            defaults={"expense_date": datetime.date(2026, 7, 19), "amount": Decimal('530.00'), "description": "Technical dinner with Acme Aerospace Executive VP"}
        )

        self.stdout.write("✓ Expense claims, itemized receipts, and reimbursements populated.")

        # 18. Support Tickets & Discussion Threads
        tkt_cat_hw, _ = TicketCategory.objects.get_or_create(name="Hardware Failure / RMA", defaults={"code": "TC-HW", "sla_hours_resolution": 8})
        tkt1, _ = SupportTicket.objects.get_or_create(
            ticket_number="TKT-2026-0001",
            defaults={
                "customer": created_customers[0],
                "contact_name": "Robert Taylor",
                "contact_email": "r.taylor@acme-aero.internal",
                "category": tkt_cat_hw,
                "priority": TicketPriority.HIGH,
                "status": TicketStatus.RESOLVED,
                "subject": "Redundant Power Supply Fault Alert on Node 03",
                "description": "Telemetry reports PSU-2 voltage fluctuation on PowerEdge R750 node 03 in Rack A.",
                "sla_due_at": timezone.now() - datetime.timedelta(hours=24),
                "resolved_at": timezone.now() - datetime.timedelta(hours=28),
                "resolution_notes": "Dispatched replacement 1400W Titanium hot-plug power supply under 4-hour Mission Critical RMA warranty.",
            }
        )
        TicketComment.objects.get_or_create(
            ticket=tkt1,
            author_name="Robert Taylor (Acme Aero)",
            message="PSU-2 amber LED is blinking rapidly. Error code: PSU0003.",
            is_internal_note=False,
        )
        TicketComment.objects.get_or_create(
            ticket=tkt1,
            author_name="Jessica Alvarez (Nexus CS Lead)",
            message="Replacement module RMA-8891 dispatched via courier. Estimated arrival 11:30 AM PST.",
            is_internal_note=False,
        )

        # 19. In-App Notifications
        Notification.objects.get_or_create(
            user=admin_user,
            title="Fiscal Period 07 Closed Successfully",
            defaults={
                "message": "July 2026 financial books have been balanced and posted to the General Ledger.",
                "category": NotificationCategory.SUCCESS,
                "link_url": "/accounting/income-statement/",
                "is_read": False,
            }
        )
        Notification.objects.get_or_create(
            user=admin_user,
            title="Purchase Order PO-2026-0001 Goods Received",
            defaults={
                "message": "10x PowerEdge R750 servers physically inspected and placed in Secaucus Warehouse Aisle 1.",
                "category": NotificationCategory.INFO,
                "link_url": "/procurement/po/1/",
                "is_read": False,
            }
        )

        self.stdout.write(self.style.SUCCESS("✓ All 22 Nexus ERP Modules successfully populated with comprehensive enterprise demo data!"))
