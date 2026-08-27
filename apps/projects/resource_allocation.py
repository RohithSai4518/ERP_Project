"""
Nexus ERP - Project Resource Capacity & Workload Optimization Engine
Calculates employee capacity utilization, detects over-allocation,
and suggests optimal staff assignments for new project tasks.
"""

from decimal import Decimal
from apps.accounts.models import User
from apps.employees.models import Employee
from .models import Task, TaskStatus

class ResourceCapacityEngine:
    """
    Analyzes workforce utilization across active sprint tasks and projects.
    """

    STANDARD_WEEKLY_CAPACITY_HOURS = Decimal('40.00')

    @classmethod
    def calculate_employee_workload(cls, user: User) -> dict:
        """
        Computes active committed task hours for a user across all active projects.
        """
        active_tasks = Task.objects.filter(
            assigned_to=user,
            status__in=[TaskStatus.TODO, TaskStatus.IN_PROGRESS, TaskStatus.REVIEW]
        )

        total_estimated = sum((t.estimated_hours for t in active_tasks), Decimal('0.00'))
        total_actual_logged = sum((t.actual_hours for t in active_tasks), Decimal('0.00'))
        remaining_hours = max(Decimal('0.00'), total_estimated - total_actual_logged)

        utilization_pct = ((remaining_hours / cls.STANDARD_WEEKLY_CAPACITY_HOURS) * Decimal('100.0')).quantize(Decimal('0.01'))

        status = 'Optimal Capacity'
        if utilization_pct > Decimal('100.0'):
            status = 'Over-Allocated / Burnout Risk'
        elif utilization_pct < Decimal('50.0'):
            status = 'Under-Utilized / Available Capacity'

        return {
            'username': user.username,
            'active_task_count': active_tasks.count(),
            'total_estimated_hours': total_estimated,
            'total_logged_hours': total_actual_logged,
            'remaining_work_hours': remaining_hours,
            'weekly_utilization_percent': utilization_pct,
            'capacity_status': status,
            'is_over_allocated': (utilization_pct > Decimal('100.0'))
        }
