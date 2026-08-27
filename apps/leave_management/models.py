from decimal import Decimal
from django.db import models
from django.conf import settings
from django.utils import timezone
from apps.core.models import TimeStampedModel
from apps.organization.models import Company
from apps.employees.models import Employee

class LeaveType(TimeStampedModel):
    """
    Classification of leave (e.g. Annual Vacation, Sick Leave, Maternity, Paternity, Bereavement, Unpaid).
    """
    code = models.CharField(max_length=32, unique=True, db_index=True)
    name = models.CharField(max_length=128)
    description = models.TextField(blank=True, default='')
    is_paid = models.BooleanField(default=True, help_text="Paid leave vs Leave Without Pay")
    max_days_per_year = models.DecimalField(max_digits=5, decimal_places=1, default=Decimal('15.0'))
    carry_forward_limit = models.DecimalField(max_digits=5, decimal_places=1, default=Decimal('5.0'))
    requires_approval = models.BooleanField(default=True)
    requires_attachment = models.BooleanField(default=False, help_text="e.g. Doctor note for sick leave")
    color_code = models.CharField(max_length=16, default='#3b82f6', help_text="Hex color for calendar rendering")
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Leave Type"
        verbose_name_plural = "Leave Types"
        ordering = ['name']

    def __str__(self):
        paid_label = "Paid" if self.is_paid else "Unpaid"
        return f"{self.name} ({paid_label} - {self.max_days_per_year} days/yr)"

class LeaveAllocation(TimeStampedModel):
    """
    Annual leave entitlement and balance tracker for an employee.
    """
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='leave_allocations')
    leave_type = models.ForeignKey(LeaveType, on_delete=models.CASCADE, related_name='allocations')
    year = models.PositiveSmallIntegerField(default=2026)
    
    total_allocated_days = models.DecimalField(max_digits=5, decimal_places=1, default=Decimal('0.0'))
    carried_forward_days = models.DecimalField(max_digits=5, decimal_places=1, default=Decimal('0.0'))
    used_days = models.DecimalField(max_digits=5, decimal_places=1, default=Decimal('0.0'))
    pending_days = models.DecimalField(max_digits=5, decimal_places=1, default=Decimal('0.0'))

    class Meta:
        verbose_name = "Leave Allocation"
        verbose_name_plural = "Leave Allocations"
        unique_together = ('employee', 'leave_type', 'year')
        ordering = ['-year', 'employee__employee_id', 'leave_type__name']

    def __str__(self):
        return f"{self.employee.employee_id} - {self.leave_type.name} ({self.year}): Remaining {self.remaining_days} days"

    @property
    def total_available_days(self) -> Decimal:
        return self.total_allocated_days + self.carried_forward_days

    @property
    def remaining_days(self) -> Decimal:
        return self.total_available_days - self.used_days - self.pending_days

class LeaveRequestStatus(models.TextChoices):
    PENDING = 'pending', 'Pending Approval'
    APPROVED = 'approved', 'Approved'
    REJECTED = 'rejected', 'Rejected'
    CANCELLED = 'cancelled', 'Cancelled'

class HalfDayChoice(models.TextChoices):
    NONE = 'none', 'Full Day'
    FIRST_HALF = 'first_half', 'First Half (Morning)'
    SECOND_HALF = 'second_half', 'Second Half (Afternoon)'

class LeaveRequest(TimeStampedModel):
    """
    Formal leave application submitted by an employee with manager approval workflow.
    """
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='leave_requests')
    leave_type = models.ForeignKey(LeaveType, on_delete=models.PROTECT, related_name='requests')
    
    start_date = models.DateField(db_index=True)
    end_date = models.DateField(db_index=True)
    half_day_option = models.CharField(max_length=16, choices=HalfDayChoice.choices, default=HalfDayChoice.NONE)
    total_days = models.DecimalField(max_digits=4, decimal_places=1, default=Decimal('1.0'))
    
    reason = models.TextField()
    attachment = models.FileField(upload_to='leave_attachments/%Y/%m/', null=True, blank=True)
    
    status = models.CharField(max_length=32, choices=LeaveRequestStatus.choices, default=LeaveRequestStatus.PENDING, db_index=True)
    
    approver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_leave_requests'
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = "Leave Request"
        verbose_name_plural = "Leave Requests"
        ordering = ['-start_date', '-created_at']
        indexes = [
            models.Index(fields=['status', 'start_date']),
            models.Index(fields=['employee', 'status']),
        ]

    def __str__(self):
        return f"{self.employee.get_full_name()} - {self.leave_type.name} ({self.start_date} to {self.end_date}): {self.get_status_display()}"

class HolidayCalendar(TimeStampedModel):
    """
    Company public holiday calendar entries.
    """
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='holidays')
    name = models.CharField(max_length=128)
    holiday_date = models.DateField(db_index=True)
    is_recurring_yearly = models.BooleanField(default=False)
    description = models.CharField(max_length=255, blank=True, default='')

    class Meta:
        verbose_name = "Holiday Calendar Entry"
        verbose_name_plural = "Holiday Calendar Entries"
        unique_together = ('company', 'holiday_date')
        ordering = ['holiday_date']

    def __str__(self):
        return f"{self.name} ({self.holiday_date})"
