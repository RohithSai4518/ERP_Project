from django.contrib import admin
from .models import AuditLog

@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('timestamp', 'actor_name', 'action', 'module', 'model_name', 'object_repr', 'ip_address')
    list_filter = ('action', 'module', 'timestamp')
    search_fields = ('actor_name', 'object_repr', 'description', 'model_name', 'ip_address')
    readonly_fields = ('user', 'actor_name', 'action', 'module', 'model_name', 'object_id', 'object_repr', 'ip_address', 'user_agent', 'changes', 'description', 'timestamp')

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
