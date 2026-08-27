from django.db import models
from django.conf import settings
from django.utils import timezone
from apps.core.models import TimeStampedModel

class ReportDefinition(TimeStampedModel):
    """
    Catalog of enterprise operational and financial reports.
    """
    code = models.CharField(max_length=64, unique=True, db_index=True)
    name = models.CharField(max_length=128)
    module_code = models.CharField(max_length=32, help_text="e.g. sales, accounting, inventory, hr, procurement")
    description = models.TextField(blank=True, default='')
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Report Definition"
        verbose_name_plural = "Report Definitions"
        ordering = ['module_code', 'name']

    def __str__(self):
        return f"{self.name} [{self.code}]"

class ReportExecutionLog(TimeStampedModel):
    """
    Audit log of report generations and exports.
    """
    report = models.ForeignKey(ReportDefinition, on_delete=models.CASCADE, related_name='execution_logs')
    executed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    export_format = models.CharField(max_length=16, default='html')
    parameters_summary = models.CharField(max_length=255, blank=True, default='')

    class Meta:
        verbose_name = "Report Execution Log"
        verbose_name_plural = "Report Execution Logs"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.report.name} by {self.executed_by.username if self.executed_by else 'System'} ({self.created_at})"
