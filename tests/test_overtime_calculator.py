"""
Unit Tests for apps.payroll.overtime_calculator:
Tests FLSA Overtime multipliers (1.5x and 2.0x) and Hourly Rate derivations.
"""

from decimal import Decimal
from django.test import TestCase
from apps.payroll.overtime_calculator import OvertimeCalculatorEngine

class OvertimeCalculatorTestCase(TestCase):
    def test_regular_hourly_rate_derivation(self):
        # $104,000 annual salary / 2080 standard hours = $50.00 / hr
        rate = OvertimeCalculatorEngine.calculate_regular_hourly_rate(Decimal('104000.00'), standard_annual_hours=2080)
        self.assertEqual(rate, Decimal('50.00'))

    def test_overtime_and_double_time_compensation(self):
        # Base $40/hr -> 1.5x = $60/hr, 2.0x = $80/hr
        # 10 hrs standard OT ($600) + 2 hrs Double Time ($160) = $760
        res = OvertimeCalculatorEngine.calculate_overtime_pay(
            regular_hourly_rate=Decimal('40.00'),
            overtime_hours=Decimal('10.00'),
            double_time_hours=Decimal('2.00')
        )
        self.assertEqual(res['overtime_rate_1_5x'], Decimal('60.00'))
        self.assertEqual(res['double_time_rate_2_0x'], Decimal('80.00'))
        self.assertEqual(res['overtime_pay_amount'], Decimal('600.00'))
        self.assertEqual(res['double_time_pay_amount'], Decimal('160.00'))
        self.assertEqual(res['total_overtime_compensation'], Decimal('760.00'))
