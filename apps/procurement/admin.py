from django.contrib import admin
from .models import (
    SupplierCategory, Supplier, SupplierContact,
    PurchaseRequisition, PurchaseRequisitionItem,
    PurchaseOrder, PurchaseOrderItem,
    GoodsReceiptNote, GoodsReceiptItem,
    SupplierInvoice, SupplierInvoiceItem
)

class SupplierContactInline(admin.TabularInline):
    model = SupplierContact
    extra = 0

@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ('supplier_code', 'name', 'category', 'email', 'phone', 'rating_score', 'is_active')
    list_filter = ('category', 'is_active', 'company')
    search_fields = ('supplier_code', 'name', 'email')
    inlines = [SupplierContactInline]

class PurchaseOrderItemInline(admin.TabularInline):
    model = PurchaseOrderItem
    extra = 0

@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ('po_number', 'supplier', 'destination_warehouse', 'order_date', 'total_amount', 'status')
    list_filter = ('status', 'destination_warehouse')
    search_fields = ('po_number', 'supplier__name')
    inlines = [PurchaseOrderItemInline]

class GoodsReceiptItemInline(admin.TabularInline):
    model = GoodsReceiptItem
    extra = 0

@admin.register(GoodsReceiptNote)
class GoodsReceiptNoteAdmin(admin.ModelAdmin):
    list_display = ('grn_number', 'purchase_order', 'supplier', 'warehouse', 'received_date')
    list_filter = ('warehouse', 'received_date')
    inlines = [GoodsReceiptItemInline]

class SupplierInvoiceItemInline(admin.TabularInline):
    model = SupplierInvoiceItem
    extra = 0

@admin.register(SupplierInvoice)
class SupplierInvoiceAdmin(admin.ModelAdmin):
    list_display = ('system_bill_number', 'invoice_number', 'supplier', 'invoice_date', 'due_date', 'total_amount', 'paid_amount', 'payment_status', 'status')
    list_filter = ('status', 'payment_status')
    search_fields = ('system_bill_number', 'invoice_number', 'supplier__name')
    inlines = [SupplierInvoiceItemInline]
