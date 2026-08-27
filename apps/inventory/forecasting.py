"""
Nexus ERP - Inventory Demand Forecasting & Reorder Optimization Engine
Implements Simple Moving Average, Exponential Smoothing, Economic Order Quantity (EOQ),
Safety Stock buffers, and Pareto ABC Inventory Classification.
"""

import math
from decimal import Decimal
from apps.products.models import Product
from .models import StockLevel, StockMovement, MovementType

class InventoryForecastingEngine:
    """
    Algorithmic inventory optimization engine predicting future stock demand,
    optimal purchase batch sizes, and safety buffer thresholds.
    """

    @classmethod
    def calculate_simple_moving_average(cls, demand_history: list[Decimal], window_size: int = 3) -> Decimal:
        """
        Calculates simple moving average demand over the last N periods.
        """
        if not demand_history:
            return Decimal('0.00')

        recent = demand_history[-window_size:] if len(demand_history) >= window_size else demand_history
        avg = sum(recent) / Decimal(str(len(recent)))
        return avg.quantize(Decimal('0.01'))

    @classmethod
    def calculate_exponential_smoothing(cls, demand_history: list[Decimal], alpha: Decimal = Decimal('0.3')) -> Decimal:
        """
        Single exponential smoothing forecast: F_t = alpha * A_{t-1} + (1 - alpha) * F_{t-1}
        """
        if not demand_history:
            return Decimal('0.00')

        forecast = demand_history[0]
        for actual in demand_history[1:]:
            forecast = (alpha * actual) + ((Decimal('1.0') - alpha) * forecast)

        return forecast.quantize(Decimal('0.01'))

    @classmethod
    def calculate_economic_order_quantity(cls, annual_demand: Decimal, ordering_cost: Decimal, holding_cost_per_unit_year: Decimal) -> Decimal:
        """
        Calculates Wilson Economic Order Quantity (EOQ):
        EOQ = sqrt((2 * D * S) / H)
        """
        if annual_demand <= 0 or ordering_cost <= 0 or holding_cost_per_unit_year <= 0:
            return Decimal('1.00')

        d = float(annual_demand)
        s = float(ordering_cost)
        h = float(holding_cost_per_unit_year)

        eoq = math.sqrt((2.0 * d * s) / h)
        return Decimal(str(round(eoq, 2)))

    @classmethod
    def calculate_reorder_point_with_safety_stock(cls, daily_demand: Decimal, lead_time_days: int, demand_std_dev: Decimal = Decimal('1.0'), service_level_z: Decimal = Decimal('1.65')) -> tuple[Decimal, Decimal]:
        """
        Calculates Safety Stock and Reorder Point (ROP) based on target service level (95% Z=1.65).
        Safety Stock = Z * sigma_d * sqrt(LeadTime)
        ROP = (DailyDemand * LeadTime) + SafetyStock
        """
        lead_time_float = float(lead_time_days)
        std_dev_float = float(demand_std_dev)
        z_float = float(service_level_z)

        safety_stock = z_float * std_dev_float * math.sqrt(lead_time_float)
        safety_stock_dec = Decimal(str(round(safety_stock, 2)))

        lead_time_demand = daily_demand * Decimal(str(lead_time_days))
        rop = lead_time_demand + safety_stock_dec

        return rop.quantize(Decimal('0.01')), safety_stock_dec

    @classmethod
    def perform_abc_inventory_analysis(cls) -> dict:
        """
        Performs Pareto ABC Inventory Classification:
        - Class A: Top 70-80% of total inventory value (approx 10-20% of SKUs)
        - Class B: Next 15-25% of total inventory value (approx 30% of SKUs)
        - Class C: Bottom 5% of total inventory value (approx 50% of SKUs)
        """
        stock_levels = StockLevel.objects.select_related('product').all()
        products_valuation = []

        total_value = Decimal('0.00')
        for sl in stock_levels:
            val = (sl.quantity_on_hand * sl.product.cost_price).quantize(Decimal('0.01'))
            total_value += val
            products_valuation.append({
                'sku': sl.product.sku,
                'name': sl.product.name,
                'valuation': val,
            })

        # Sort descending by valuation
        products_valuation.sort(key=lambda x: x['valuation'], reverse=True)

        accumulated = Decimal('0.00')
        class_a, class_b, class_c = [], [], []

        for item in products_valuation:
            accumulated += item['valuation']
            cum_share = (accumulated / total_value * Decimal('100.0')) if total_value > 0 else Decimal('100.0')

            if cum_share <= Decimal('80.0'):
                item['class'] = 'A'
                class_a.append(item)
            elif cum_share <= Decimal('95.0'):
                item['class'] = 'B'
                class_b.append(item)
            else:
                item['class'] = 'C'
                class_c.append(item)

        return {
            'total_portfolio_value': total_value,
            'class_a': class_a,
            'class_b': class_b,
            'class_c': class_c,
            'counts': {
                'A': len(class_a),
                'B': len(class_b),
                'C': len(class_c),
            }
        }
