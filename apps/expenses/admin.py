from django.contrib import admin
from .models import ExpenseCategory, ExpenseClaim, ExpenseClaimItem

class ExpenseClaimItemInline(admin.TabularInline):
    model = ExpenseClaimItem
    extra = 0

@admin.register(ExpenseClaim)
class ExpenseClaimAdmin(admin.ModelAdmin):
    list_display = ('claim_code', 'employee', 'title', 'claim_date', 'total_amount', 'approved_amount', 'status', 'approver')
    list_filter = ('status', 'claim_date')
    search_fields = ('claim_code', 'title', 'employee__first_name', 'employee__last_name')
    inlines = [ExpenseClaimItemInline]

@admin.register(ExpenseCategory)
class ExpenseCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'max_limit_without_receipt', 'requires_receipt', 'is_active')
