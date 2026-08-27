"""
Unit Tests for apps.inventory.forecasting:
Tests Moving Average, Exponential Smoothing, Wilson EOQ, and Reorder Point calculation.
"""

from decimal import Decimal
from django.test import TestCase
from apps.inventory.forecasting import InventoryForecastingEngine

class InventoryForecastingTestCase(TestCase):
    def test_simple_moving_average(self):
        history = [Decimal('10.0'), Decimal('20.0'), Decimal('30.0'), Decimal('40.0')]
        # Window size 3: (20 + 30 + 40) / 3 = 30.0
        avg = InventoryForecastingEngine.calculate_simple_moving_average(history, window_size=3)
        self.assertEqual(avg, Decimal('30.00'))

    def test_exponential_smoothing(self):
        history = [Decimal('100.0'), Decimal('120.0')]
        # F1 = 100
        # F2 = 0.3 * 120 + 0.7 * 100 = 36 + 70 = 106.0
        forecast = InventoryForecastingEngine.calculate_exponential_smoothing(history, alpha=Decimal('0.3'))
        self.assertEqual(forecast, Decimal('106.00'))

    def test_economic_order_quantity_eoq(self):
        # D = 1000, S = $50, H = $4/unit/yr
        # EOQ = sqrt((2 * 1000 * 50) / 4) = sqrt(100,000 / 4) = sqrt(25,000) = 158.11
        eoq = InventoryForecastingEngine.calculate_economic_order_quantity(
            annual_demand=Decimal('1000.00'),
            ordering_cost=Decimal('50.00'),
            holding_cost_per_unit_year=Decimal('4.00')
        )
        self.assertEqual(eoq, Decimal('158.11'))

    def test_reorder_point_with_safety_stock(self):
        # Daily demand = 10, Lead time = 4 days -> Lead time demand = 40
        # Std dev = 2.0, Z = 1.65 -> Safety Stock = 1.65 * 2.0 * sqrt(4) = 6.6
        # ROP = 40 + 6.6 = 46.60
        rop, safety = InventoryForecastingEngine.calculate_reorder_point_with_safety_stock(
            daily_demand=Decimal('10.00'),
            lead_time_days=4,
            demand_std_dev=Decimal('2.0'),
            service_level_z=Decimal('1.65')
        )
        self.assertEqual(safety, Decimal('6.60'))
        self.assertEqual(rop, Decimal('46.60'))
