from django.contrib import admin
from .models import CustomerCategory, Customer, CustomerContact, CustomerAddress, LeadSource, Lead, PipelineStage, Opportunity, ActivityLog

class CustomerContactInline(admin.TabularInline):
    model = CustomerContact
    extra = 0

class CustomerAddressInline(admin.TabularInline):
    model = CustomerAddress
    extra = 0

@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('customer_code', 'name', 'category', 'email', 'phone', 'assigned_sales_rep', 'status')
    list_filter = ('category', 'status', 'company')
    search_fields = ('customer_code', 'name', 'email', 'phone')
    inlines = [CustomerContactInline, CustomerAddressInline]

@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = ('lead_code', 'title', 'company_name', 'contact_name', 'source', 'status', 'assigned_to', 'estimated_value')
    list_filter = ('status', 'source')
    search_fields = ('lead_code', 'title', 'company_name', 'contact_name', 'email')

@admin.register(Opportunity)
class OpportunityAdmin(admin.ModelAdmin):
    list_display = ('opportunity_code', 'title', 'customer', 'stage', 'deal_amount', 'expected_closing_date', 'assigned_to')
    list_filter = ('stage', 'assigned_to')
    search_fields = ('opportunity_code', 'title', 'customer__name')

@admin.register(CustomerCategory)
class CustomerCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'default_discount_percent', 'default_credit_limit')

@admin.register(LeadSource)
class LeadSourceAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'is_active')

@admin.register(PipelineStage)
class PipelineStageAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'order_sequence', 'win_probability_percent', 'is_won', 'is_lost', 'is_active')
