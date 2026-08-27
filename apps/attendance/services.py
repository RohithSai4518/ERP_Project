from decimal import Decimal
import calendar
from datetime import datetime, date, time, timedelta
from django.db import transaction
from django.utils import timezone
from apps.employees.models import Employee
from .models import DailyAttendance, AttendanceShift, AttendancePunch, AttendanceStatus, MonthlyAttendanceSummary

class AttendanceService:
    """
    Business logic for attendance calculations, punch recording, and monthly payroll summaries.
    """

    @classmethod
    def get_default_shift(cls) -> AttendanceShift:
        shift = AttendanceShift.objects.filter(is_active=True).first()
        if not shift:
            shift = AttendanceShift.objects.create(
                code='GEN-9-6',
                name='General Day Shift (9 AM - 6 PM)',
                start_time=time(9, 0),
                end_time=time(18, 0),
                grace_period_minutes=15,
                half_day_threshold_hours=Decimal('4.00'),
                full_day_threshold_hours=Decimal('8.00')
            )
        return shift

    @classmethod
    @transaction.atomic
    def check_in(cls, employee: Employee, check_in_time: datetime = None, shift: AttendanceShift = None, ip_address: str = None, mode: str = 'web_portal') -> DailyAttendance:
        """
        Records a check-in punch and calculates late arrival.
        """
        now = check_in_time or timezone.now()
        att_date = now.date()
        shift = shift or cls.get_default_shift()

        attendance, created = DailyAttendance.objects.get_or_create(
            employee=employee,
            date=att_date,
            defaults={
                'shift': shift,
                'status': AttendanceStatus.PRESENT,
                'verification_mode': mode,
                'ip_address': ip_address,
            }
        )

        if not attendance.check_in_time:
            attendance.check_in_time = now
            attendance.shift = shift
            attendance.status = AttendanceStatus.PRESENT

            # Calculate late arrival
            scheduled_start = datetime.combine(att_date, shift.start_time)
            # Handle timezone awareness
            if timezone.is_aware(now):
                scheduled_start = timezone.make_aware(scheduled_start, timezone.get_current_timezone())

            grace_cutoff = scheduled_start + timedelta(minutes=shift.grace_period_minutes)
            if now > grace_cutoff:
                late_diff = now - scheduled_start
                attendance.late_minutes = max(0, int(late_diff.total_seconds() // 60))
            else:
                attendance.late_minutes = 0

            attendance.save()

        # Record raw punch
        AttendancePunch.objects.create(
            attendance=attendance,
            punch_time=now,
            punch_type='IN',
            ip_address=ip_address
        )

        return attendance

    @classmethod
    @transaction.atomic
    def check_out(cls, employee: Employee, check_out_time: datetime = None, ip_address: str = None) -> DailyAttendance:
        """
        Records check-out punch and finalizes working hours, early departures, and overtime.
        """
        now = check_out_time or timezone.now()
        att_date = now.date()

        attendance = DailyAttendance.objects.filter(employee=employee, date=att_date).first()
        if not attendance:
            # If no check-in exists, create attendance record with this checkout
            attendance = DailyAttendance.objects.create(
                employee=employee,
                date=att_date,
                shift=cls.get_default_shift(),
                check_in_time=now,
                check_out_time=now,
                status=AttendanceStatus.HALF_DAY,
                ip_address=ip_address
            )
        else:
            attendance.check_out_time = now

            # Calculate working hours
            if attendance.check_in_time:
                duration = now - attendance.check_in_time
                hours = Decimal(str(duration.total_seconds() / 3600.0)).quantize(Decimal('0.01'))
                attendance.total_working_hours = hours

                shift = attendance.shift or cls.get_default_shift()

                # Calculate early departure
                scheduled_end = datetime.combine(att_date, shift.end_time)
                if timezone.is_aware(now):
                    scheduled_end = timezone.make_aware(scheduled_end, timezone.get_current_timezone())

                if now < scheduled_end:
                    early_diff = scheduled_end - now
                    attendance.early_departure_minutes = max(0, int(early_diff.total_seconds() // 60))
                else:
                    attendance.early_departure_minutes = 0

                # Determine status and overtime
                if hours >= shift.full_day_threshold_hours:
                    attendance.status = AttendanceStatus.PRESENT
                    # Overtime: hours over 8 hours
                    if hours > Decimal('8.00'):
                        attendance.overtime_hours = (hours - Decimal('8.00')).quantize(Decimal('0.01'))
                    else:
                        attendance.overtime_hours = Decimal('0.00')
                elif hours >= shift.half_day_threshold_hours:
                    attendance.status = AttendanceStatus.HALF_DAY
                    attendance.overtime_hours = Decimal('0.00')
                else:
                    attendance.status = AttendanceStatus.ABSENT
                    attendance.overtime_hours = Decimal('0.00')

            attendance.save()

        # Record raw punch
        AttendancePunch.objects.create(
            attendance=attendance,
            punch_time=now,
            punch_type='OUT',
            ip_address=ip_address
        )

        return attendance

    @classmethod
    @transaction.atomic
    def generate_monthly_summary(cls, employee: Employee, year: int, month: int) -> MonthlyAttendanceSummary:
        """
        Calculates and updates monthly attendance metrics for payroll integration.
        """
        _, num_days = calendar.monthrange(year, month)
        start_date = date(year, month, 1)
        end_date = date(year, month, num_days)

        records = DailyAttendance.objects.filter(
            employee=employee,
            date__gte=start_date,
            date__lte=end_date
        )

        present_count = Decimal('0.0')
        absent_count = Decimal('0.0')
        half_day_count = 0
        leave_count = Decimal('0.0')
        holiday_count = 0
        weekend_count = 0
        total_hours = Decimal('0.00')
        total_overtime = Decimal('0.00')
        total_late = 0

        # Calculate standard working days (Mon-Fri)
        working_days = 0
        for day in range(1, num_days + 1):
            d = date(year, month, day)
            if d.weekday() < 5:  # Monday to Friday
                working_days += 1
            else:
                weekend_count += 1

        for rec in records:
            if rec.status == AttendanceStatus.PRESENT:
                present_count += Decimal('1.0')
            elif rec.status == AttendanceStatus.HALF_DAY:
                present_count += Decimal('0.5')
                half_day_count += 1
            elif rec.status == AttendanceStatus.ON_LEAVE:
                leave_count += Decimal('1.0')
            elif rec.status == AttendanceStatus.HOLIDAY:
                holiday_count += 1
            elif rec.status == AttendanceStatus.ABSENT:
                absent_count += Decimal('1.0')

            total_hours += rec.total_working_hours
            total_overtime += rec.overtime_hours
            total_late += rec.late_minutes

        summary, _ = MonthlyAttendanceSummary.objects.update_or_create(
            employee=employee,
            year=year,
            month=month,
            defaults={
                'total_working_days': working_days,
                'days_present': present_count,
                'days_absent': absent_count,
                'days_half_day': half_day_count,
                'days_leave': leave_count,
                'days_holiday': holiday_count,
                'days_weekend': weekend_count,
                'total_working_hours': total_hours,
                'total_overtime_hours': total_overtime,
                'total_late_minutes': total_late,
            }
        )
        return summary
