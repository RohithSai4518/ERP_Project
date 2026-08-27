from django.contrib import admin
from .models import AssetCategory, Asset, AssetAssignmentHistory, AssetMaintenanceLog, DepreciationSchedule

class AssetAssignmentHistoryInline(admin.TabularInline):
    model = AssetAssignmentHistory
    extra = 0
    readonly_fields = ('employee', 'assigned_date', 'returned_date', 'condition_on_assignment', 'condition_on_return')

class AssetMaintenanceLogInline(admin.TabularInline):
    model = AssetMaintenanceLog
    extra = 0

class DepreciationScheduleInline(admin.TabularInline):
    model = DepreciationSchedule
    extra = 0
    readonly_fields = ('year', 'start_value', 'depreciation_amount', 'accumulated_depreciation', 'end_value', 'is_posted')

@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display = ('asset_code', 'name', 'category', 'purchase_cost', 'current_book_value', 'status', 'assigned_to', 'purchase_date')
    list_filter = ('category', 'status', 'company')
    search_fields = ('asset_code', 'name', 'serial_number', 'model_number')
    inlines = [AssetAssignmentHistoryInline, AssetMaintenanceLogInline, DepreciationScheduleInline]

@admin.register(AssetCategory)
class AssetCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'depreciation_method', 'useful_life_years', 'salvage_value_percent', 'is_active')
