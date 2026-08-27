"""
Nexus ERP - Pro-Rata Paid Time Off (PTO) Accrual Engine
Calculates monthly and bi-weekly leave day accruals, tenure bonus escalators,
and year-end carryover caps.
"""

from decimal import Decimal
from apps.employees.models import Employee
from .models import LeaveType, LeaveAllocation

class LeaveAccrualEngine:
    """
    Computes scheduled leave day accruals based on employee tenure and company leave policies.
    """

    @classmethod
    def calculate_monthly_accrual_rate(cls, annual_days: Decimal) -> Decimal:
        """
        Calculates monthly accrual = Annual Days / 12 months.
        """
        if annual_days <= Decimal('0.00'):
            return Decimal('0.00')
        return (annual_days / Decimal('12.0')).quantize(Decimal('0.01'))

    @classmethod
    def calculate_tenure_bonus_days(cls, employee: Employee) -> Decimal:
        """
        Awards 1 extra PTO day per 2 years of service up to a maximum of 5 bonus days.
        """
        years_of_service = Decimal(str(employee.years_of_service))
        bonus_days = (years_of_service / Decimal('2.0')).quantize(Decimal('1.0'), rounding='ROUND_FLOOR')
        return min(Decimal('5.0'), bonus_days)

    @classmethod
    def process_periodic_accrual(cls, allocation: LeaveAllocation) -> Decimal:
        """
        Credits monthly pro-rata accrual to an existing employee leave allocation.
        """
        base_annual = allocation.leave_type.annual_allowance_days
        tenure_bonus = cls.calculate_tenure_bonus_days(allocation.employee)
        total_entitled_annual = base_annual + tenure_bonus

        monthly_rate = cls.calculate_monthly_accrual_rate(total_entitled_annual)
        allocation.allocated_days += monthly_rate
        allocation.save()
        return monthly_rate
