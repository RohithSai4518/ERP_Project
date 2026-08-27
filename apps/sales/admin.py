from django.contrib import admin
from .models import (
    Quotation, QuotationItem,
    SalesOrder, SalesOrderItem,
    CustomerInvoice, CustomerInvoiceItem,
    PaymentReceived
)

class QuotationItemInline(admin.TabularInline):
    model = QuotationItem
    extra = 0

@admin.register(Quotation)
class QuotationAdmin(admin.ModelAdmin):
    list_display = ('quotation_number', 'customer', 'quotation_date', 'total_amount', 'status')
    list_filter = ('status', 'quotation_date')
    search_fields = ('quotation_number', 'customer__name')
    inlines = [QuotationItemInline]

class SalesOrderItemInline(admin.TabularInline):
    model = SalesOrderItem
    extra = 0

@admin.register(SalesOrder)
class SalesOrderAdmin(admin.ModelAdmin):
    list_display = ('so_number', 'customer', 'warehouse', 'order_date', 'total_amount', 'status')
    list_filter = ('status', 'warehouse')
    search_fields = ('so_number', 'customer__name')
    inlines = [SalesOrderItemInline]

class CustomerInvoiceItemInline(admin.TabularInline):
    model = CustomerInvoiceItem
    extra = 0

class PaymentReceivedInline(admin.TabularInline):
    model = PaymentReceived
    extra = 0
    readonly_fields = ('payment_number', 'amount', 'payment_date', 'payment_method')

@admin.register(CustomerInvoice)
class CustomerInvoiceAdmin(admin.ModelAdmin):
    list_display = ('invoice_number', 'customer', 'invoice_date', 'due_date', 'total_amount', 'paid_amount', 'status')
    list_filter = ('status', 'invoice_date')
    search_fields = ('invoice_number', 'customer__name')
    inlines = [CustomerInvoiceItemInline, PaymentReceivedInline]

@admin.register(PaymentReceived)
class PaymentReceivedAdmin(admin.ModelAdmin):
    list_display = ('payment_number', 'invoice', 'customer', 'amount', 'payment_date', 'payment_method')
    list_filter = ('payment_method', 'payment_date')
    search_fields = ('payment_number', 'customer__name', 'invoice__invoice_number')
