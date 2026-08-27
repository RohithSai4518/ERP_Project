from django.contrib import admin
from .models import ReportDefinition, ReportExecutionLog

@admin.register(ReportDefinition)
class ReportDefinitionAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'module_code', 'is_active')
    list_filter = ('module_code', 'is_active')

@admin.register(ReportExecutionLog)
class ReportExecutionLogAdmin(admin.ModelAdmin):
    list_display = ('report', 'executed_by', 'export_format', 'created_at')
    list_filter = ('export_format', 'created_at')
