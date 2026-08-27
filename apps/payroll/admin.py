from django.contrib import admin
from .models import (
    SalaryComponent, SalaryStructure, SalaryStructureItem,
    EmployeeSalaryAssignment, PayrollPeriod, Payslip, PayslipItem, BonusDeductionEntry
)

class SalaryStructureItemInline(admin.TabularInline):
    model = SalaryStructureItem
    extra = 1

@admin.register(SalaryStructure)
class SalaryStructureAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'is_active')
    inlines = [SalaryStructureItemInline]

@admin.register(SalaryComponent)
class SalaryComponentAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'component_type', 'calculation_type', 'default_rate', 'is_taxable', 'is_statutory', 'is_active')
    list_filter = ('component_type', 'calculation_type', 'is_taxable', 'is_statutory', 'is_active')

@admin.register(EmployeeSalaryAssignment)
class EmployeeSalaryAssignmentAdmin(admin.ModelAdmin):
    list_display = ('employee', 'salary_structure', 'base_monthly_salary', 'effective_from', 'is_active')
    search_fields = ('employee__employee_id', 'employee__first_name', 'employee__last_name')

class PayslipItemInline(admin.TabularInline):
    model = PayslipItem
    extra = 0
    readonly_fields = ('component', 'name', 'component_type', 'amount')

@admin.register(Payslip)
class PayslipAdmin(admin.ModelAdmin):
    list_display = ('payslip_number', 'employee', 'payroll_period', 'basic_salary', 'gross_salary', 'total_deductions', 'net_salary', 'payment_status', 'is_published')
    list_filter = ('payroll_period__period_year', 'payroll_period__period_month', 'payment_status', 'is_published')
    search_fields = ('payslip_number', 'employee__employee_id', 'employee__first_name', 'employee__last_name')
    inlines = [PayslipItemInline]

@admin.register(PayrollPeriod)
class PayrollPeriodAdmin(admin.ModelAdmin):
    list_display = ('name', 'company', 'period_year', 'period_month', 'total_employees', 'total_net_pay', 'status', 'payment_date')
    list_filter = ('period_year', 'status', 'company')
