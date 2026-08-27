from django.contrib import admin
from .models import AttendanceShift, DailyAttendance, AttendancePunch, MonthlyAttendanceSummary

class AttendancePunchInline(admin.TabularInline):
    model = AttendancePunch
    extra = 0
    readonly_fields = ('punch_time', 'punch_type', 'ip_address', 'device_id')

@admin.register(DailyAttendance)
class DailyAttendanceAdmin(admin.ModelAdmin):
    list_display = ('date', 'employee', 'shift', 'check_in_time', 'check_out_time', 'total_working_hours', 'status', 'late_minutes', 'overtime_hours')
    list_filter = ('date', 'status', 'shift', 'verification_mode')
    search_fields = ('employee__employee_id', 'employee__first_name', 'employee__last_name')
    inlines = [AttendancePunchInline]

@admin.register(AttendanceShift)
class AttendanceShiftAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'start_time', 'end_time', 'grace_period_minutes', 'is_active')

@admin.register(MonthlyAttendanceSummary)
class MonthlyAttendanceSummaryAdmin(admin.ModelAdmin):
    list_display = ('employee', 'year', 'month', 'total_working_days', 'days_present', 'days_absent', 'total_working_hours', 'total_overtime_hours', 'is_locked')
    list_filter = ('year', 'month', 'is_locked')
    search_fields = ('employee__employee_id', 'employee__first_name', 'employee__last_name')
