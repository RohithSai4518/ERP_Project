from decimal import Decimal
from django.db import models
from django.conf import settings
from django.utils import timezone
from apps.core.models import TimeStampedModel
from apps.employees.models import Employee

class AttendanceShift(TimeStampedModel):
    """
    Work shift schedule definition with timing boundaries, grace periods, and threshold rules.
    """
    code = models.CharField(max_length=32, unique=True, db_index=True)
    name = models.CharField(max_length=128)
    start_time = models.TimeField(help_text="Scheduled shift start time (e.g. 09:00:00)")
    end_time = models.TimeField(help_text="Scheduled shift end time (e.g. 18:00:00)")
    grace_period_minutes = models.PositiveSmallIntegerField(default=15, help_text="Permitted late arrival window in minutes")
    half_day_threshold_hours = models.DecimalField(max_digits=4, decimal_places=2, default=Decimal('4.00'))
    full_day_threshold_hours = models.DecimalField(max_digits=4, decimal_places=2, default=Decimal('8.00'))
    is_night_shift = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Attendance Shift"
        verbose_name_plural = "Attendance Shifts"
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.start_time.strftime('%H:%M')} - {self.end_time.strftime('%H:%M')})"

class AttendanceStatus(models.TextChoices):
    PRESENT = 'present', 'Present'
    ABSENT = 'absent', 'Absent'
    HALF_DAY = 'half_day', 'Half Day'
    ON_LEAVE = 'on_leave', 'On Approved Leave'
    HOLIDAY = 'holiday', 'Official Holiday'
    WEEKEND = 'weekend', 'Weekly Off / Weekend'

class DailyAttendance(TimeStampedModel):
    """
    Daily attendance log per employee recording clock-in/out timestamps, late arrival, early departure, and overtime.
    """
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='attendance_records')
    date = models.DateField(db_index=True, default=timezone.now)
    shift = models.ForeignKey(AttendanceShift, on_delete=models.SET_NULL, null=True, blank=True, related_name='attendances')
    
    check_in_time = models.DateTimeField(null=True, blank=True)
    check_out_time = models.DateTimeField(null=True, blank=True)
    
    total_working_hours = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    late_minutes = models.PositiveIntegerField(default=0)
    early_departure_minutes = models.PositiveIntegerField(default=0)
    overtime_hours = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    
    status = models.CharField(max_length=32, choices=AttendanceStatus.choices, default=AttendanceStatus.ABSENT, db_index=True)
    verification_mode = models.CharField(max_length=32, default='web_portal', choices=(
        ('web_portal', 'Web Portal Check-in'),
        ('kiosk', 'Frontdesk Kiosk'),
        ('biometric', 'Biometric / RFID Reader'),
        ('mobile', 'Mobile App GPS'),
        ('manual', 'HR Manual Entry')
    ))
    
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    notes = models.TextField(blank=True, default='')
    is_approved = models.BooleanField(default=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_attendances'
    )

    class Meta:
        verbose_name = "Daily Attendance"
        verbose_name_plural = "Daily Attendances"
        unique_together = ('employee', 'date')
        ordering = ['-date', 'employee__employee_id']
        indexes = [
            models.Index(fields=['date', 'status']),
            models.Index(fields=['employee', 'date']),
        ]

    def __str__(self):
        return f"{self.employee.employee_id} - {self.date}: {self.get_status_display()} ({self.total_working_hours} hrs)"

class AttendancePunch(TimeStampedModel):
    """
    Raw punch logs from clock-in / clock-out events.
    """
    attendance = models.ForeignKey(DailyAttendance, on_delete=models.CASCADE, related_name='punches')
    punch_time = models.DateTimeField(default=timezone.now)
    punch_type = models.CharField(max_length=8, choices=(('IN', 'Check In'), ('OUT', 'Check Out')))
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    device_id = models.CharField(max_length=64, blank=True, default='')

    class Meta:
        verbose_name = "Attendance Punch"
        verbose_name_plural = "Attendance Punches"
        ordering = ['punch_time']

    def __str__(self):
        return f"{self.attendance.employee.employee_id} [{self.punch_type}] at {self.punch_time.strftime('%H:%M:%S')}"

class MonthlyAttendanceSummary(TimeStampedModel):
    """
    Aggregated monthly attendance ledger record used for payroll computation.
    """
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='monthly_attendance_summaries')
    year = models.PositiveSmallIntegerField()
    month = models.PositiveSmallIntegerField()
    
    total_working_days = models.PositiveSmallIntegerField(default=0)
    days_present = models.DecimalField(max_digits=4, decimal_places=1, default=Decimal('0.0'))
    days_absent = models.DecimalField(max_digits=4, decimal_places=1, default=Decimal('0.0'))
    days_half_day = models.PositiveSmallIntegerField(default=0)
    days_leave = models.DecimalField(max_digits=4, decimal_places=1, default=Decimal('0.0'))
    days_holiday = models.PositiveSmallIntegerField(default=0)
    days_weekend = models.PositiveSmallIntegerField(default=0)
    
    total_working_hours = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('0.00'))
    total_overtime_hours = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('0.00'))
    total_late_minutes = models.PositiveIntegerField(default=0)
    is_locked = models.BooleanField(default=False, help_text="Locked once payroll has been processed")

    class Meta:
        verbose_name = "Monthly Attendance Summary"
        verbose_name_plural = "Monthly Attendance Summaries"
        unique_together = ('employee', 'year', 'month')
        ordering = ['-year', '-month', 'employee__employee_id']

    def __str__(self):
        return f"{self.employee.employee_id} - {self.year}/{self.month:02d}: Present {self.days_present}/{self.total_working_days}"
