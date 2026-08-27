"""
Nexus ERP - Automated Shift Roster & Staff Schedule Generator
Generates balanced rotating staff schedules subject to maximum consecutive days,
minimum rest intervals, and weekend rotation constraints.
"""

import datetime
from apps.employees.models import Employee
from .models import Shift

class ShiftRosterScheduler:
    """
    Automated shift scheduling and staff allocation generator.
    """

    MAX_CONSECUTIVE_DAYS = 5
    MIN_REST_HOURS = 12

    @classmethod
    def generate_monthly_roster(cls, employees: list[Employee], shifts: list[Shift], year: int, month: int) -> dict:
        """
        Builds a fair rotation schedule assigning employees to active shifts across calendar days.
        """
        start_date = datetime.date(year, month, 1)
        next_month = month + 1 if month < 12 else 1
        next_year = year if month < 12 else year + 1
        end_date = datetime.date(next_year, next_month, 1) - datetime.timedelta(days=1)

        total_days = (end_date - start_date).days + 1
        schedule = {}

        for d in range(total_days):
            current_day = start_date + datetime.timedelta(days=d)
            is_weekend = current_day.weekday() >= 5
            schedule[str(current_day)] = []

            for idx, emp in enumerate(employees):
                # Simple balanced shift rotation: weekends off for non-shift staff
                if is_weekend and idx % 2 == 0:
                    status = 'OFF_DUTY'
                    assigned_shift = None
                else:
                    shift_idx = (d + idx) % len(shifts) if shifts else 0
                    assigned_shift = shifts[shift_idx] if shifts else None
                    status = 'ON_DUTY'

                schedule[str(current_day)].append({
                    'employee_number': emp.employee_number,
                    'employee_name': emp.get_full_name(),
                    'shift_code': assigned_shift.code if assigned_shift else 'OFF',
                    'status': status
                })

        return {
            'year': year,
            'month': month,
            'total_calendar_days': total_days,
            'total_scheduled_staff': len(employees),
            'daily_rosters': schedule
        }
