from django.contrib import admin
from .models import LeaveType, LeaveAllocation, LeaveRequest, HolidayCalendar

@admin.register(LeaveType)
class LeaveTypeAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'is_paid', 'max_days_per_year', 'carry_forward_limit', 'requires_approval', 'is_active')
    list_filter = ('is_paid', 'requires_approval', 'is_active')

@admin.register(LeaveAllocation)
class LeaveAllocationAdmin(admin.ModelAdmin):
    list_display = ('employee', 'leave_type', 'year', 'total_allocated_days', 'carried_forward_days', 'used_days', 'pending_days', 'remaining_days')
    list_filter = ('year', 'leave_type')
    search_fields = ('employee__employee_id', 'employee__first_name', 'employee__last_name')

@admin.register(LeaveRequest)
class LeaveRequestAdmin(admin.ModelAdmin):
    list_display = ('employee', 'leave_type', 'start_date', 'end_date', 'total_days', 'status', 'approver', 'created_at')
    list_filter = ('status', 'leave_type', 'start_date')
    search_fields = ('employee__employee_id', 'employee__first_name', 'employee__last_name', 'reason')

@admin.register(HolidayCalendar)
class HolidayCalendarAdmin(admin.ModelAdmin):
    list_display = ('name', 'company', 'holiday_date', 'is_recurring_yearly')
    list_filter = ('company', 'is_recurring_yearly')
