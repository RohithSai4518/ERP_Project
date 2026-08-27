from django.contrib import admin
from .models import Company, Branch, Department, Team, JobPosition, FiscalYear, AccountingPeriod, BusinessLocation, TaxConfiguration, CurrencyConfiguration, CompanySetting

@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'currency', 'email', 'phone', 'is_active', 'created_at')
    search_fields = ('name', 'code', 'tax_identifier')

@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'company', 'is_headquarters', 'city', 'manager', 'is_active')
    list_filter = ('company', 'is_headquarters', 'is_active')

class DepartmentInline(admin.TabularInline):
    model = Department
    extra = 0

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'company', 'branch', 'parent', 'manager', 'annual_budget', 'is_active')
    list_filter = ('company', 'is_active')
    search_fields = ('name', 'code')

@admin.register(JobPosition)
class JobPositionAdmin(admin.ModelAdmin):
    list_display = ('title', 'code', 'department', 'grade_level', 'min_base_salary', 'max_base_salary', 'is_active')
    list_filter = ('department', 'grade_level', 'is_active')

class AccountingPeriodInline(admin.TabularInline):
    model = AccountingPeriod
    extra = 0

@admin.register(FiscalYear)
class FiscalYearAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'company', 'start_date', 'end_date', 'is_current', 'is_closed')
    inlines = [AccountingPeriodInline]

@admin.register(TaxConfiguration)
class TaxConfigurationAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'company', 'rate_percent', 'is_compound', 'is_inclusive', 'is_active')
    list_filter = ('company', 'is_active')

@admin.register(CurrencyConfiguration)
class CurrencyConfigurationAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'symbol', 'exchange_rate_to_base', 'is_base_currency', 'is_active')
    list_filter = ('is_base_currency', 'is_active')
