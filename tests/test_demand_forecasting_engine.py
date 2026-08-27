"""
Unit Tests for Demand Forecasting & Safety Stock Engine:
Validates SMA, WMA, exponential smoothing forecasts, MAPE accuracy,
Holt's double exponential trending, EOQ calculations, and safety stock Z-scores.
"""

import math
from decimal import Decimal
from django.test import TestCase
from apps.inventory.demand_forecasting import (
    HistoricalDemandPoint, SimpleMovingAverageEngine, WeightedMovingAverageEngine,
    ExponentialSmoothingEngine, HoltDoubleExponentialEngine,
    SafetyStockEngine, EOQEngine, DemandForecastOrchestrator
)

ZERO = Decimal('0.00')


def make_history(values):
    return [HistoricalDemandPoint(period_label=f'P{i+1}', quantity_sold=Decimal(str(v))) for i, v in enumerate(values)]


class DemandForecastSMATestCase(TestCase):
    def test_sma3_basic(self):
        history = make_history([100, 120, 110, 130, 140])
        forecast = SimpleMovingAverageEngine.forecast(history, periods=3)
        # Average of last 3: (110 + 130 + 140) / 3 = 126.67
        self.assertAlmostEqual(float(forecast), (110 + 130 + 140) / 3, places=1)

    def test_sma_empty_history(self):
        forecast = SimpleMovingAverageEngine.forecast([], periods=3)
        self.assertEqual(forecast, ZERO)

    def test_wma_default_weights(self):
        history = make_history([100, 120, 140])
        forecast = WeightedMovingAverageEngine.forecast(history)
        # Weights: 0.20 * 100 + 0.30 * 120 + 0.50 * 140 = 20 + 36 + 70 = 126
        self.assertEqual(forecast, Decimal('126.00'))


class DemandForecastSESTestCase(TestCase):
    def test_ses_series_length(self):
        history = make_history([100, 110, 105, 120, 115])
        series = ExponentialSmoothingEngine.forecast_series(history, alpha=Decimal('0.30'))
        # Length = historical periods + 1 forecast
        self.assertEqual(len(series), 6)

    def test_ses_mape_computation(self):
        history = make_history([100, 110, 105, 120, 115])
        fitted = ExponentialSmoothingEngine.forecast_series(history, alpha=Decimal('0.30'))
        mape = ExponentialSmoothingEngine.compute_mape(history, fitted[:-1])
        self.assertGreater(mape, ZERO)
        self.assertLess(mape, Decimal('50'))  # Reasonable error range


class DemandForecastHoltTestCase(TestCase):
    def test_holt_trending_demand(self):
        # Upward trending demand — forecast should be higher than last period
        history = make_history([100, 110, 120, 130, 140])
        forecasts = HoltDoubleExponentialEngine.forecast(history, horizon=3)
        self.assertEqual(len(forecasts), 3)
        # All forecasts should be > 140 (continuing upward trend)
        for f in forecasts:
            self.assertGreater(f, Decimal('140.00'))


class SafetyStockEngineTestCase(TestCase):
    def test_basic_safety_stock(self):
        # 6 months of demand ~100 units/month
        history = make_history([98, 102, 101, 99, 103, 100])
        result = SafetyStockEngine.calculate_safety_stock(
            sku='SKU-TEST-01', warehouse_code='WH-01',
            demand_history=history, lead_time_days=14, service_level_pct='95'
        )
        # Average daily demand ~100/30 = 3.33 units/day
        self.assertGreater(result.safety_stock_units, ZERO)
        self.assertGreater(result.reorder_point, result.safety_stock_units)
        self.assertGreater(result.max_stock_level, result.reorder_point)

    def test_reorder_point_formula(self):
        """Reorder Point = (Avg Daily × Lead Time) + Safety Stock."""
        history = make_history([120, 120, 120, 120, 120, 120])  # Perfectly stable demand
        result = SafetyStockEngine.calculate_safety_stock(
            sku='SKU-STABLE', warehouse_code='WH-01',
            demand_history=history, lead_time_days=7, service_level_pct='95'
        )
        # No variance → Safety Stock ≈ 0, ROP ≈ 4 (120/30 * 7 = 28)
        self.assertAlmostEqual(float(result.reorder_point), float(result.safety_stock_units) + 120/30*7, places=0)


class EOQEngineTestCase(TestCase):
    def test_classic_eoq_formula(self):
        """EOQ = √(2 × 1200 × 50 / 25) = √4800 = 69.28 → ceiling = 70."""
        result = EOQEngine.calculate_eoq(
            sku='SKU-EOQ-01',
            annual_demand=Decimal('1200'),
            order_cost_per_order=Decimal('50.00'),
            unit_cost=Decimal('100.00'),
            holding_cost_rate=Decimal('0.25')
        )
        # H = 100 * 0.25 = 25; EOQ = √(2 * 1200 * 50 / 25) = √4800 ≈ 69.28 → 70
        self.assertEqual(result.eoq_units, Decimal('70'))
        self.assertGreater(result.orders_per_year, ZERO)
        self.assertGreater(result.total_annual_cost, ZERO)

    def test_eoq_zero_demand_edge_case(self):
        result = EOQEngine.calculate_eoq(
            sku='SKU-ZERO', annual_demand=ZERO,
            order_cost_per_order=Decimal('50.00'),
            unit_cost=Decimal('100.00')
        )
        self.assertEqual(result.eoq_units, ZERO)


class DemandForecastOrchestratorTestCase(TestCase):
    def test_orchestrator_selects_best_method(self):
        history = make_history([90, 100, 110, 105, 115, 120, 125])
        result = DemandForecastOrchestrator.generate_best_forecast(
            sku='SKU-ORCH-01', warehouse_code='WH-01', demand_history=history
        )
        self.assertGreater(result.forecast_next_period, ZERO)
        self.assertNotEqual(result.method_used, '')
        self.assertEqual(len(result.forecast_3_periods), 3)
