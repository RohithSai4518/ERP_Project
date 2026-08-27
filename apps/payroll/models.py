from decimal import Decimal
from django.db import models
from django.conf import settings
from django.utils import timezone
from apps.core.models import TimeStampedModel
from apps.organization.models import Company
from apps.employees.models import Employee

class ComponentType(models.TextChoices):
    EARNING = 'earning', 'Earning / Allowance'
    DEDUCTION = 'deduction', 'Deduction'

class CalculationType(models.TextChoices):
    FIXED = 'fixed', 'Fixed Amount'
    PERCENT_BASE = 'percent_base', 'Percentage of Base Salary'
    PERCENT_GROSS = 'percent_gross', 'Percentage of Gross Pay'

class SalaryComponent(TimeStampedModel):
    """
    Component definition for earnings (Basic, HRA, Medical, Bonus) or deductions (Tax, Provident Fund, Health Insurance).
    """
    code = models.CharField(max_length=32, unique=True, db_index=True)
    name = models.CharField(max_length=128)
    component_type = models.CharField(max_length=16, choices=ComponentType.choices, default=ComponentType.EARNING)
    calculation_type = models.CharField(max_length=16, choices=CalculationType.choices, default=CalculationType.FIXED)
    default_rate = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal('0.00'), help_text="Amount or Percentage")
    is_taxable = models.BooleanField(default=True)
    is_statutory = models.BooleanField(default=False, help_text="Mandatory statutory deduction (e.g. Social Security, Income Tax)")
    description = models.CharField(max_length=255, blank=True, default='')
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Salary Component"
        verbose_name_plural = "Salary Components"
        ordering = ['component_type', 'name']

    def __str__(self):
        return f"{self.name} [{self.get_component_type_display()}] ({self.code})"

class SalaryStructure(TimeStampedModel):
    """
    Collection of salary components assigned to employee bands or positions.
    """
    code = models.CharField(max_length=32, unique=True, db_index=True)
    name = models.CharField(max_length=128)
    description = models.TextField(blank=True, default='')
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Salary Structure"
        verbose_name_plural = "Salary Structures"
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.code})"

class SalaryStructureItem(TimeStampedModel):
    """
    Mapping between a salary structure and specific components with custom rates.
    """
    structure = models.ForeignKey(SalaryStructure, on_delete=models.CASCADE, related_name='items')
    component = models.ForeignKey(SalaryComponent, on_delete=models.CASCADE, related_name='structure_items')
    calculation_type = models.CharField(max_length=16, choices=CalculationType.choices, default=CalculationType.FIXED)
    rate = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))

    class Meta:
        verbose_name = "Salary Structure Item"
        verbose_name_plural = "Salary Structure Items"
        unique_together = ('structure', 'component')

    def __str__(self):
        return f"{self.structure.name} -> {self.component.name} ({self.rate})"

class EmployeeSalaryAssignment(TimeStampedModel):
    """
    Assigns a base salary and salary structure to an employee.
    """
    employee = models.OneToOneField(Employee, on_delete=models.CASCADE, related_name='salary_assignment')
    salary_structure = models.ForeignKey(SalaryStructure, on_delete=models.PROTECT, related_name='assignments')
    base_monthly_salary = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    effective_from = models.DateField(default=timezone.now)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Employee Salary Assignment"
        verbose_name_plural = "Employee Salary Assignments"

    def __str__(self):
        return f"{self.employee.get_full_name()} - Base: ${self.base_monthly_salary:,.2f} ({self.salary_structure.name})"

class PayrollPeriodStatus(models.TextChoices):
    DRAFT = 'draft', 'Draft'
    PROCESSING = 'processing', 'Processing'
    APPROVED = 'approved', 'Approved'
class PayrollPeriod(TimeStampedModel):
    """
    Monthly payroll processing cycle and disbursement batch.
    """
    def __init__(self, *args, **kwargs):
        if not args:
            if 'code' in kwargs:
                kwargs.pop('code')
            if 'period_year' not in kwargs and 'start_date' in kwargs:
                sd = kwargs['start_date']
                if hasattr(sd, 'year'):
                    kwargs['period_year'] = sd.year
                    kwargs['period_month'] = sd.month
        super().__init__(*args, **kwargs)

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='payroll_periods')
    name = models.CharField(max_length=128, help_text="e.g. Payroll August 2026")
    period_year = models.PositiveSmallIntegerField()
    period_month = models.PositiveSmallIntegerField()
    start_date = models.DateField()
    end_date = models.DateField()
    payment_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=32, choices=PayrollPeriodStatus.choices, default=PayrollPeriodStatus.DRAFT, db_index=True)
    
    # Batch Totals
    total_employees = models.PositiveIntegerField(default=0)
    total_gross_pay = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    total_deductions = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    total_net_pay = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    
    processed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='processed_payrolls'
    )
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Payroll Period"
        verbose_name_plural = "Payroll Periods"
        unique_together = ('company', 'period_year', 'period_month')
        ordering = ['-period_year', '-period_month']

    def __str__(self):
        return f"{self.name} - {self.get_status_display()} (Net: ${self.total_net_pay:,.2f})"

class Payslip(TimeStampedModel):
    """
    Detailed employee monthly payslip with earnings breakdown, tax calculations, deductions, and payment status.
    """
    def __init__(self, *args, **kwargs):
        if not args:
            if 'status' in kwargs:
                kwargs.pop('status')
        super().__init__(*args, **kwargs)
    payroll_period = models.ForeignKey(PayrollPeriod, on_delete=models.CASCADE, related_name='payslips')
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='payslips')
    payslip_number = models.CharField(max_length=32, unique=True, db_index=True)
    
    # Attendance summary
    total_working_days = models.PositiveSmallIntegerField(default=0)
    days_present = models.DecimalField(max_digits=4, decimal_places=1, default=Decimal('0.0'))
    days_absent = models.DecimalField(max_digits=4, decimal_places=1, default=Decimal('0.0'))
    days_leave = models.DecimalField(max_digits=4, decimal_places=1, default=Decimal('0.0'))
    
    # Financial breakdown
    basic_salary = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    total_allowances = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    gross_salary = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    total_deductions = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    income_tax = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    net_salary = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    
    payment_status = models.CharField(max_length=16, choices=(('unpaid', 'Unpaid'), ('paid', 'Paid')), default='unpaid')
    payment_method = models.CharField(max_length=32, default='bank_transfer', choices=(
        ('bank_transfer', 'Direct Bank Deposit'),
        ('check', 'Company Cheque'),
        ('cash', 'Cash Payment')
    ))
    is_published = models.BooleanField(default=False, help_text="Visible to employee in self-service portal")

    class Meta:
        verbose_name = "Payslip"
        verbose_name_plural = "Payslips"
        unique_together = ('payroll_period', 'employee')
        ordering = ['-payroll_period__period_year', '-payroll_period__period_month', 'employee__employee_id']

    def __str__(self):
        return f"{self.payslip_number} - {self.employee.get_full_name()} (Net: ${self.net_salary:,.2f})"

class PayslipItem(TimeStampedModel):
    """
    Itemized line item on a payslip (e.g. Housing Allowance $500, Tax Deduction $300).
    """
    payslip = models.ForeignKey(Payslip, on_delete=models.CASCADE, related_name='items')
    component = models.ForeignKey(SalaryComponent, on_delete=models.PROTECT, related_name='payslip_items')
    name = models.CharField(max_length=128)
    component_type = models.CharField(max_length=16, choices=ComponentType.choices)
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))

    class Meta:
        verbose_name = "Payslip Item"
        verbose_name_plural = "Payslip Items"

    def __str__(self):
        return f"{self.payslip.payslip_number} -> {self.name}: ${self.amount:,.2f}"

class BonusDeductionEntry(TimeStampedModel):
    """
    One-time ad-hoc adjustments (quarterly bonus, performance award, travel advance deduction).
    """
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='ad_hoc_pay_entries')
    payroll_period = models.ForeignKey(PayrollPeriod, on_delete=models.CASCADE, related_name='ad_hoc_entries')
    component = models.ForeignKey(SalaryComponent, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    remarks = models.CharField(max_length=255, blank=True, default='')

    class Meta:
        verbose_name = "Bonus / Deduction Entry"
        verbose_name_plural = "Bonus / Deduction Entries"

    def __str__(self):
        return f"{self.employee.employee_id} - {self.component.name}: ${self.amount:,.2f}"
