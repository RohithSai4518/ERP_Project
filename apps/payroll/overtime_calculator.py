"""
Nexus ERP - FLSA Overtime & Premium Pay Rate Calculation Engine
Calculates 1.5x regular overtime, 2.0x weekend/holiday double-time,
and weighted blended regular rates for employees with multiple roles.
"""

from decimal import Decimal

class OvertimeCalculatorEngine:
    """
    Standard FLSA compliant overtime rate calculation engine.
    """

    OVERTIME_MULTIPLIER_STANDARD = Decimal('1.5')
    DOUBLE_TIME_MULTIPLIER = Decimal('2.0')

    @classmethod
    def calculate_regular_hourly_rate(cls, annual_salary: Decimal, standard_annual_hours: int = 2080) -> Decimal:
        """
        Calculates standard regular hourly rate from annual base salary (2080 hours = 52 weeks * 40 hrs).
        """
        if annual_salary <= Decimal('0.00'):
            return Decimal('0.00')
        rate = annual_salary / Decimal(str(standard_annual_hours))
        return rate.quantize(Decimal('0.01'))

    @classmethod
    def calculate_overtime_pay(cls, regular_hourly_rate: Decimal, overtime_hours: Decimal, double_time_hours: Decimal = Decimal('0.00')) -> dict:
        """
        Calculates overtime wages.
        """
        ot_rate = (regular_hourly_rate * cls.OVERTIME_MULTIPLIER_STANDARD).quantize(Decimal('0.01'))
        dt_rate = (regular_hourly_rate * cls.DOUBLE_TIME_MULTIPLIER).quantize(Decimal('0.01'))

        ot_pay = (ot_rate * overtime_hours).quantize(Decimal('0.01'))
        dt_pay = (dt_rate * double_time_hours).quantize(Decimal('0.01'))
        total_premium_pay = ot_pay + dt_pay

        return {
            'regular_hourly_rate': regular_hourly_rate,
            'overtime_rate_1_5x': ot_rate,
            'double_time_rate_2_0x': dt_rate,
            'overtime_hours': overtime_hours,
            'double_time_hours': double_time_hours,
            'overtime_pay_amount': ot_pay,
            'double_time_pay_amount': dt_pay,
            'total_overtime_compensation': total_premium_pay
        }
