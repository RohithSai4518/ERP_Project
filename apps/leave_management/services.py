from decimal import Decimal
from datetime import date, timedelta
from django.db import transaction
from django.utils import timezone
from apps.employees.models import Employee, EmploymentStatus
from apps.attendance.models import DailyAttendance, AttendanceStatus
from apps.notifications.services import NotificationService
from .models import LeaveType, LeaveAllocation, LeaveRequest, LeaveRequestStatus, HolidayCalendar, HalfDayChoice

class LeaveService:
    """
    Business logic for leave quota allocation, balance checks, request validation, and approvals.
    """

    @classmethod
    @transaction.atomic
    def initialize_annual_allocations(cls, year: int = None):
        """
        Creates annual leave allocations for all active employees based on active leave types.
        """
        target_year = year or timezone.now().year
        active_employees = Employee.objects.filter(status__in=[EmploymentStatus.ACTIVE, EmploymentStatus.PROBATION])
        active_leave_types = LeaveType.objects.filter(is_active=True)

        for emp in active_employees:
            for lt in active_leave_types:
                LeaveAllocation.objects.get_or_create(
                    employee=emp,
                    leave_type=lt,
                    year=target_year,
                    defaults={
                        'total_allocated_days': lt.max_days_per_year,
                        'carried_forward_days': Decimal('0.0'),
                        'used_days': Decimal('0.0'),
                        'pending_days': Decimal('0.0'),
                    }
                )

    @classmethod
    def calculate_requested_days(cls, employee: Employee, start_date: date, end_date: date, half_day: str = HalfDayChoice.NONE) -> Decimal:
        """
        Calculates working days between start_date and end_date excluding weekends and public holidays.
        """
        if half_day in (HalfDayChoice.FIRST_HALF, HalfDayChoice.SECOND_HALF):
            return Decimal('0.5')

        holidays = set(HolidayCalendar.objects.filter(
            company=employee.company,
            holiday_date__gte=start_date,
            holiday_date__lte=end_date
        ).values_list('holiday_date', flat=True))

        total_days = Decimal('0.0')
        curr = start_date
        while curr <= end_date:
            # Exclude Saturday (5) and Sunday (6)
            if curr.weekday() < 5 and curr not in holidays:
                total_days += Decimal('1.0')
            curr += timedelta(days=1)

        return total_days

    @classmethod
    @transaction.atomic
    def submit_leave_request(cls, employee: Employee, leave_type: LeaveType, start_date: date, end_date: date, reason: str, half_day: str = HalfDayChoice.NONE, attachment=None) -> tuple[LeaveRequest, str]:
        """
        Validates leave balance and submits a new leave request.
        """
        year = start_date.year
        days_requested = cls.calculate_requested_days(employee, start_date, end_date, half_day)

        if days_requested <= Decimal('0.0'):
            return None, "Selected date range contains no working days (all weekend or holidays)."

        # Fetch or create allocation
        allocation, _ = LeaveAllocation.objects.get_or_create(
            employee=employee,
            leave_type=leave_type,
            year=year,
            defaults={'total_allocated_days': leave_type.max_days_per_year}
        )

        if leave_type.is_paid and allocation.remaining_days < days_requested:
            return None, f"Insufficient leave balance. Remaining: {allocation.remaining_days} days, Requested: {days_requested} days."

        # Check overlapping approved or pending requests
        overlap = LeaveRequest.objects.filter(
            employee=employee,
            status__in=[LeaveRequestStatus.PENDING, LeaveRequestStatus.APPROVED],
            start_date__lte=end_date,
            end_date__gte=start_date
        ).exists()

        if overlap:
            return None, "You already have a pending or approved leave request during these dates."

        # Create request
        req = LeaveRequest.objects.create(
            employee=employee,
            leave_type=leave_type,
            start_date=start_date,
            end_date=end_date,
            half_day_option=half_day,
            total_days=days_requested,
            reason=reason,
            attachment=attachment,
            status=LeaveRequestStatus.PENDING
        )

        # Update pending days
        allocation.pending_days += days_requested
        allocation.save(update_fields=['pending_days', 'updated_at'])

        # Notify reporting manager
        if employee.reporting_manager and employee.reporting_manager.user:
            NotificationService.send_notification(
                recipient=employee.reporting_manager.user,
                title="New Leave Request",
                message=f"{employee.get_full_name()} applied for {days_requested} day(s) of {leave_type.name} from {start_date} to {end_date}.",
                category='approval',
                link_url=f"/leave/{req.pk}/"
            )

        return req, None

    @classmethod
    @transaction.atomic
    def approve_leave_request(cls, leave_request: LeaveRequest, approver) -> LeaveRequest:
        """
        Approves a leave request, updates balances, and populates attendance records.
        """
        if leave_request.status != LeaveRequestStatus.PENDING:
            return leave_request

        leave_request.status = LeaveRequestStatus.APPROVED
        leave_request.approver = approver
        leave_request.approved_at = timezone.now()
        leave_request.save(update_fields=['status', 'approver', 'approved_at', 'updated_at'])

        # Update allocation
        allocation = LeaveAllocation.objects.filter(
            employee=leave_request.employee,
            leave_type=leave_request.leave_type,
            year=leave_request.start_date.year
        ).first()

        if allocation:
            allocation.pending_days = max(Decimal('0.0'), allocation.pending_days - leave_request.total_days)
            allocation.used_days += leave_request.total_days
            allocation.save(update_fields=['pending_days', 'used_days', 'updated_at'])

        # Mark daily attendance records
        curr = leave_request.start_date
        while curr <= leave_request.end_date:
            if curr.weekday() < 5:  # Mon-Fri
                DailyAttendance.objects.update_or_create(
                    employee=leave_request.employee,
                    date=curr,
                    defaults={
                        'status': AttendanceStatus.ON_LEAVE,
                        'notes': f"Approved Leave: {leave_request.leave_type.name}",
                        'is_approved': True
                    }
                )
            curr += timedelta(days=1)

        # Notify employee
        if leave_request.employee.user:
            NotificationService.send_notification(
                recipient=leave_request.employee.user,
                title="Leave Request Approved",
                message=f"Your {leave_request.leave_type.name} request for {leave_request.start_date} to {leave_request.end_date} has been approved.",
                category='system',
                link_url=f"/leave/{leave_request.pk}/"
            )

        return leave_request

    @classmethod
    @transaction.atomic
    def reject_leave_request(cls, leave_request: LeaveRequest, approver, reason: str = '') -> LeaveRequest:
        """
        Rejects a leave request and releases reserved pending quota.
        """
        if leave_request.status != LeaveRequestStatus.PENDING:
            return leave_request

        leave_request.status = LeaveRequestStatus.REJECTED
        leave_request.approver = approver
        leave_request.rejection_reason = reason
        leave_request.approved_at = timezone.now()
        leave_request.save(update_fields=['status', 'approver', 'rejection_reason', 'approved_at', 'updated_at'])

        # Release pending quota
        allocation = LeaveAllocation.objects.filter(
            employee=leave_request.employee,
            leave_type=leave_request.leave_type,
            year=leave_request.start_date.year
        ).first()

        if allocation:
            allocation.pending_days = max(Decimal('0.0'), allocation.pending_days - leave_request.total_days)
            allocation.save(update_fields=['pending_days', 'updated_at'])

        # Notify employee
        if leave_request.employee.user:
            NotificationService.send_notification(
                recipient=leave_request.employee.user,
                title="Leave Request Rejected",
                message=f"Your {leave_request.leave_type.name} request was rejected. Reason: {reason or 'No reason provided.'}",
                category='system',
                link_url=f"/leave/{leave_request.pk}/"
            )

        return leave_request
