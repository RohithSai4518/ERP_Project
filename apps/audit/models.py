from django.db import models
from django.conf import settings
from django.utils import timezone

class AuditAction(models.TextChoices):
    CREATE = 'CREATE', 'Created'
    UPDATE = 'UPDATE', 'Updated'
    DELETE = 'DELETE', 'Deleted'
    LOGIN = 'LOGIN', 'Logged In'
    LOGOUT = 'LOGOUT', 'Logged Out'
    APPROVE = 'APPROVE', 'Approved'
    REJECT = 'REJECT', 'Rejected'
    PAYMENT = 'PAYMENT', 'Payment Recorded'
    STOCK_MOVE = 'STOCK_MOVE', 'Stock Movement'
    POST_JOURNAL = 'POST_JOURNAL', 'Posted to Ledger'
    VOID = 'VOID', 'Voided / Cancelled'
    EXPORT = 'EXPORT', 'Data Exported'
    CONFIG_CHANGE = 'CONFIG_CHANGE', 'Configuration Changed'

class AuditLog(models.Model):
    """
    Centralized, immutable enterprise audit log.
    Tracks every critical business event, database modification, approval, and transaction.
    """
    @property
    def actor(self):
        return self.user

    @actor.setter
    def actor(self, val):
        self.user = val
    def __init__(self, *args, **kwargs):
        if not args:
            if 'actor' in kwargs:
                kwargs['user'] = kwargs.pop('actor')
            if 'target_model' in kwargs:
                kwargs['model_name'] = kwargs.pop('target_model')
            if 'target_object_id' in kwargs:
                kwargs['object_id'] = str(kwargs.pop('target_object_id'))
        super().__init__(*args, **kwargs)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_logs',
        help_text="User who performed this action (null if automated system job)"
    )
    actor_name = models.CharField(max_length=150, blank=True, default='System')
    action = models.CharField(max_length=32, choices=AuditAction.choices, db_index=True)
    module = models.CharField(max_length=64, db_index=True, help_text="ERP module (e.g. sales, accounting, payroll)")
    model_name = models.CharField(max_length=64, db_index=True, blank=True, default='')
    object_id = models.CharField(max_length=64, blank=True, default='')
    object_repr = models.CharField(max_length=255, blank=True, default='')
    
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=512, blank=True, default='')
    
    # Detailed change tracking
    changes = models.JSONField(default=dict, blank=True, help_text="JSON mapping of altered fields with old and new values")
    description = models.TextField(blank=True, default='')
    timestamp = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        verbose_name = "Audit Log"
        verbose_name_plural = "Audit Logs"
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['module', 'action']),
            models.Index(fields=['model_name', 'object_id']),
            models.Index(fields=['timestamp', 'action']),
        ]

    def __str__(self):
        return f"[{self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}] {self.actor_name} -> {self.get_action_display()} on {self.model_name} ({self.object_repr})"
