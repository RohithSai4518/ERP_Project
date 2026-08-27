from django.db import models
from django.conf import settings
from django.utils import timezone
from apps.core.models import TimeStampedModel, SoftDeleteModel
from apps.crm.models import Customer

class TicketCategory(TimeStampedModel):
    """
    Classification of support issues (e.g. Technical Bug, Billing Inquiry, Feature Request, Hardware Defect, General).
    """
    code = models.CharField(max_length=32, unique=True, db_index=True)
    name = models.CharField(max_length=128)
    default_sla_hours = models.PositiveIntegerField(default=24, help_text="Target SLA resolution window in hours")
    description = models.CharField(max_length=255, blank=True, default='')
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Ticket Category"
        verbose_name_plural = "Ticket Categories"
        ordering = ['name']

    def __str__(self):
        return f"{self.name} (SLA: {self.default_sla_hours}h)"

class TicketPriority(models.TextChoices):
    LOW = 'low', 'Low'
    MEDIUM = 'medium', 'Medium'
    HIGH = 'high', 'High'
    URGENT = 'urgent', 'Urgent / Critical'

class TicketStatus(models.TextChoices):
    OPEN = 'open', 'Open'
    IN_PROGRESS = 'in_progress', 'In Progress'
    WAITING_CUSTOMER = 'waiting_customer', 'Waiting on Customer'
    RESOLVED = 'resolved', 'Resolved'
    CLOSED = 'closed', 'Closed'

class SupportTicket(TimeStampedModel, SoftDeleteModel):
    """
    Customer or internal support inquiry with SLA deadline tracking.
    """
    ticket_number = models.CharField(max_length=32, unique=True, db_index=True)
    customer = models.ForeignKey(Customer, on_delete=models.SET_NULL, null=True, blank=True, related_name='support_tickets')
    contact_name = models.CharField(max_length=128)
    contact_email = models.EmailField()
    contact_phone = models.CharField(max_length=32, blank=True, default='')
    
    category = models.ForeignKey(TicketCategory, on_delete=models.PROTECT, related_name='tickets')
    subject = models.CharField(max_length=255, db_index=True)
    description = models.TextField()
    
    priority = models.CharField(max_length=16, choices=TicketPriority.choices, default=TicketPriority.MEDIUM, db_index=True)
    status = models.CharField(max_length=32, choices=TicketStatus.choices, default=TicketStatus.OPEN, db_index=True)
    
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_support_tickets'
    )
    
    sla_due_at = models.DateTimeField(db_index=True)
    is_sla_breached = models.BooleanField(default=False)
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolution_notes = models.TextField(blank=True, default='')
    satisfaction_rating = models.PositiveSmallIntegerField(null=True, blank=True, help_text="Rating from 1 to 5")

    class Meta:
        verbose_name = "Support Ticket"
        verbose_name_plural = "Support Tickets"
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.sla_due_at:
            from django.utils import timezone
            from datetime import timedelta
            self.sla_due_at = timezone.now() + timedelta(hours=24)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.ticket_number} - {self.subject} [{self.get_status_display()}]"

    @property
    def is_overdue(self) -> bool:
        if self.status in (TicketStatus.RESOLVED, TicketStatus.CLOSED):
            return False
        return self.sla_due_at < timezone.now()

class TicketComment(TimeStampedModel):
    """
    Message or internal agent note on a support ticket.
    """
    ticket = models.ForeignKey(SupportTicket, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    author_name = models.CharField(max_length=128, blank=True, default='Support Team')
    message = models.TextField()
    attachment = models.FileField(upload_to='support/attachments/%Y/%m/', null=True, blank=True)
    is_internal_note = models.BooleanField(default=False, help_text="Internal notes are invisible to customer")

    class Meta:
        verbose_name = "Ticket Comment"
        verbose_name_plural = "Ticket Comments"
        ordering = ['created_at']

    def __str__(self):
        note_type = "INTERNAL" if self.is_internal_note else "PUBLIC"
        return f"{self.ticket.ticket_number} [{note_type}] by {self.author_name}"
