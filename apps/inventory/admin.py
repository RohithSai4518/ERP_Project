from django.contrib import admin
from .models import (
    Warehouse, WarehouseLocation, BatchNumber, SerialNumber,
    StockLevel, StockMovement, StockTransfer, StockTransferItem,
    StockAdjustment, StockAdjustmentItem, StockValuationLayer
)

class WarehouseLocationInline(admin.TabularInline):
    model = WarehouseLocation
    extra = 0

@admin.register(Warehouse)
class WarehouseAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'branch', 'manager', 'city', 'is_default', 'is_active')
    list_filter = ('company', 'is_active')
    search_fields = ('name', 'code')
    inlines = [WarehouseLocationInline]

@admin.register(StockLevel)
class StockLevelAdmin(admin.ModelAdmin):
    list_display = ('product', 'warehouse', 'location', 'quantity_on_hand', 'quantity_reserved', 'reorder_point')
    list_filter = ('warehouse',)
    search_fields = ('product__sku', 'product__name', 'warehouse__code')

@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ('movement_code', 'movement_type', 'product', 'quantity', 'unit_cost', 'total_cost', 'source_warehouse', 'destination_warehouse', 'created_at')
    list_filter = ('movement_type', 'source_warehouse', 'destination_warehouse')
    search_fields = ('movement_code', 'product__sku', 'reference_document')
    readonly_fields = ('movement_code', 'movement_type', 'product', 'quantity', 'unit_cost', 'total_cost', 'created_at')

class StockTransferItemInline(admin.TabularInline):
    model = StockTransferItem
    extra = 0

@admin.register(StockTransfer)
class StockTransferAdmin(admin.ModelAdmin):
    list_display = ('transfer_code', 'source_warehouse', 'destination_warehouse', 'status', 'transferred_at', 'received_at')
    list_filter = ('status',)
    inlines = [StockTransferItemInline]

class StockAdjustmentItemInline(admin.TabularInline):
    model = StockAdjustmentItem
    extra = 0

@admin.register(StockAdjustment)
class StockAdjustmentAdmin(admin.ModelAdmin):
    list_display = ('adjustment_code', 'warehouse', 'reason', 'status', 'adjusted_by', 'created_at')
    list_filter = ('status', 'reason')
    inlines = [StockAdjustmentItemInline]

@admin.register(StockValuationLayer)
class StockValuationLayerAdmin(admin.ModelAdmin):
    list_display = ('product', 'warehouse', 'receipt_date', 'quantity_remaining', 'unit_cost')
    list_filter = ('warehouse',)
