from django.db import models
from django.conf import settings
from django.utils import timezone
from apps.core.models import TimeStampedModel

class NotificationCategory(models.TextChoices):
    INFO = 'info', 'Information'
    SUCCESS = 'success', 'Success'
    WARNING = 'warning', 'Warning / Alert'
    ERROR = 'error', 'Error / Critical'
    APPROVAL = 'approval', 'Approval Required'
    TASK = 'task', 'Task Assignment'
    SYSTEM = 'system', 'System Notice'

class Notification(TimeStampedModel):
    """
    In-app notification message delivered to a specific user.
    """
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='sent_notifications')
    
    title = models.CharField(max_length=200)
    message = models.TextField()
    category = models.CharField(max_length=16, choices=NotificationCategory.choices, default=NotificationCategory.INFO, db_index=True)
    link_url = models.CharField(max_length=255, blank=True, default='', help_text="Target URL when clicking the notification")
    
    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Notification"
        verbose_name_plural = "Notifications"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['recipient', 'is_read']),
        ]

    def __str__(self):
        return f"To {self.recipient.username}: {self.title} [{self.get_category_display()}]"

    def mark_read(self):
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=['is_read', 'read_at', 'updated_at'])

class NotificationPreference(TimeStampedModel):
    """
    User-configurable delivery preferences across channels and alert categories.
    """
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notification_preferences')
    email_alerts = models.BooleanField(default=True)
    in_app_alerts = models.BooleanField(default=True)
    notify_approvals = models.BooleanField(default=True)
    notify_tasks = models.BooleanField(default=True)
    notify_stock_alerts = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Notification Preference"
        verbose_name_plural = "Notification Preferences"

    def __str__(self):
        return f"Preferences for {self.user.username}"
