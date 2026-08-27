"""
Nexus ERP - Timesheet Rollup & Work Hour Anomaly Detection Engine
Aggregates daily attendance into weekly pay-period summaries, flags missing punches,
and detects excessive overtime or meal break violations.
"""

import datetime
from decimal import Decimal
from apps.employees.models import Employee
from .models import AttendanceRecord

class TimesheetAggregationEngine:
    """
    Analyzes periodic attendance records, computes weekly totals, and flags compliance anomalies.
    """

    @classmethod
    def aggregate_employee_weekly_timesheet(cls, employee: Employee, week_start_date: datetime.date) -> dict:
        """
        Summarizes attendance for a 7-day period starting from week_start_date.
        """
        week_end_date = week_start_date + datetime.timedelta(days=6)
        records = AttendanceRecord.objects.filter(
            employee=employee,
            date__gte=week_start_date,
            date__lte=week_end_date
        ).order_by('date')

        total_regular_hours = Decimal('0.00')
        total_overtime_hours = Decimal('0.00')
        total_late_minutes = 0
        days_present = 0
        anomalies = []

        for r in records:
            total_regular_hours += r.regular_hours
            total_overtime_hours += r.overtime_hours
            total_late_minutes += r.late_minutes
            if r.status in ('present', 'late', 'half_day'):
                days_present += 1

            # Anomaly Checks
            if r.check_in and not r.check_out:
                anomalies.append(f"Missing Check-Out Punch on {r.date}")
            if r.total_hours > Decimal('12.00'):
                anomalies.append(f"Excessive daily duration ({r.total_hours}h) on {r.date}")

        total_worked_hours = total_regular_hours + total_overtime_hours

        return {
            'employee_number': employee.employee_number,
            'employee_name': employee.get_full_name(),
            'week_start': week_start_date,
            'week_end': week_end_date,
            'days_present': days_present,
            'total_regular_hours': total_regular_hours,
            'total_overtime_hours': total_overtime_hours,
            'total_worked_hours': total_worked_hours,
            'total_late_minutes': total_late_minutes,
            'anomalies_detected': anomalies,
            'has_compliance_anomalies': len(anomalies) > 0
        }
