from django.contrib import admin
from .models import TicketCategory, SupportTicket, TicketComment

class TicketCommentInline(admin.TabularInline):
    model = TicketComment
    extra = 0

@admin.register(SupportTicket)
class SupportTicketAdmin(admin.ModelAdmin):
    list_display = ('ticket_number', 'subject', 'category', 'priority', 'status', 'assigned_to', 'sla_due_at', 'is_sla_breached')
    list_filter = ('status', 'priority', 'category', 'is_sla_breached')
    search_fields = ('ticket_number', 'subject', 'contact_name', 'contact_email')
    inlines = [TicketCommentInline]

@admin.register(TicketCategory)
class TicketCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'default_sla_hours', 'is_active')
