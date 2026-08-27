"""
Advanced Inventory Management Module for Nexus ERP
Provides sophisticated inventory optimization, demand forecasting, and warehouse management
"""

import decimal
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from django.db.models import Sum, Avg, Count, Q, F, ExpressionWrapper, FloatField, Max, Min
from django.db.models.functions import Coalesce, TruncDay, TruncMonth, TruncYear
from django.utils import timezone
from decimal import Decimal
import math


class InventoryOptimizationEngine:
    """
    Advanced inventory optimization engine for efficient stock management
    """
    
    def __init__(self, company_id: int):
        self.company_id = company_id
        self.today = timezone.now().date()
        
    def calculate_optimal_reorder_point(self, product_id: int) -> Dict[str, any]:
        """
        Calculate optimal reorder point using advanced safety stock calculations
        """
        from apps.inventory.models import InventoryItem, Warehouse
        from apps.procurement.models import PurchaseOrder
        
        product = InventoryItem.objects.get(id=product_id, company_id=self.company_id)
        
        # Calculate daily demand (last 90 days)
        demand_start = self.today - timedelta(days=90)
        daily_demand = self._calculate_daily_demand(product_id, demand_start)
        
        # Calculate lead time (average from recent purchase orders)
        recent_pos = PurchaseOrder.objects.filter(
            company_id=self.company_id,
            items__product_id=product_id,
            status='COMPLETED',
            completed_date__gte=demand_start
        )
        
        if recent_pos.exists():
            lead_times = [
                (po.completed_date - po.order_date).days 
                for po in recent_pos
            ]
            average_lead_time = sum(lead_times) / len(lead_times)
            lead_time_std_dev = self._calculate_std_dev(lead_times)
        else:
            average_lead_time = 30  # Default 30 days
            lead_time_std_dev = 7
        
        # Calculate demand variability
        demand_std_dev = self._calculate_demand_std_dev(product_id, demand_start)
        
        # Calculate safety stock with service level consideration
        service_level = 0.95  # 95% service level
        z_score = 1.645  # Z-score for 95% service level
        
        safety_stock = z_score * math.sqrt(
            (average_lead_time * (demand_std_dev ** 2)) + 
            ((daily_demand ** 2) * (lead_time_std_dev ** 2))
        )
        
        # Calculate reorder point
        reorder_point = (daily_demand * average_lead_time) + safety_stock
        
        # Calculate economic order quantity (EOQ)
        annual_demand = daily_demand * 365
        holding_cost_rate = 0.25  # 25% annual holding cost
        ordering_cost = 50  # Fixed ordering cost
        
        if annual_demand > 0 and holding_cost_rate > 0:
            eoq = math.sqrt((2 * annual_demand * ordering_cost) / (product.unit_cost * holding_cost_rate))
        else:
            eoq = 100  # Default EOQ
        
        return {
            'product_id': product_id,
            'product_name': product.name,
            'current_quantity': product.quantity,
            'daily_demand': daily_demand,
            'average_lead_time': average_lead_time,
            'lead_time_std_dev': lead_time_std_dev,
            'demand_std_dev': demand_std_dev,
            'safety_stock': round(safety_stock, 2),
            'reorder_point': round(reorder_point, 2),
            'economic_order_quantity': round(eoq, 2),
            'service_level': service_level,
            'should_reorder': product.quantity <= reorder_point,
            'calculation_date': self.today
        }
    
    def analyze_inventory_turnover(self, warehouse_id: Optional[int] = None) -> Dict[str, any]:
        """
        Analyze inventory turnover ratios and efficiency
        """
        from apps.inventory.models import InventoryItem, Warehouse
        from apps.accounting.models import Account, JournalEntry
        
        # Get relevant inventory
        if warehouse_id:
            inventory_items = InventoryItem.objects.filter(
                company_id=self.company_id,
                warehouse_id=warehouse_id
            )
        else:
            inventory_items = InventoryItem.objects.filter(
                company_id=self.company_id
            )
        
        # Calculate average inventory value
        total_inventory_value = inventory_items.aggregate(
            total_value=Coalesce(Sum(F('quantity') * F('unit_cost')), Decimal('0.00'))
        )['total_value']
        
        # Calculate cost of goods sold (last 12 months)
        cogs_start = self.today - timedelta(days=365)
        cogs_accounts = Account.objects.filter(
            company_id=self.company_id,
            account_type='EXPENSE',
            account_code__startswith='5'  # COGS accounts
        )
        
        annual_cogs = JournalEntry.objects.filter(
            company_id=self.company_id,
            date__gte=cogs_start,
            line_items__account__in=cogs_accounts
        ).aggregate(
            total_cogs=Coalesce(Sum('line_items__debit'), Decimal('0.00'))
        )['total_cogs']
        
        # Calculate turnover ratios
        inventory_turnover = (annual_cogs / total_inventory_value) if total_inventory_value > 0 else Decimal('0.00')
        days_sales_of_inventory = (365 / inventory_turnover) if inventory_turnover > 0 else Decimal('0.00')
        
        # Calculate category-specific turnover
        category_turnover = {}
        for category in inventory_items.values_list('category', flat=True).distinct():
            category_items = inventory_items.filter(category=category)
            category_value = category_items.aggregate(
                total=Coalesce(Sum(F('quantity') * F('unit_cost')), Decimal('0.00'))
            )['total']
            
            category_cogs = JournalEntry.objects.filter(
                company_id=self.company_id,
                date__gte=cogs_start,
                line_items__account__in=cogs_accounts,
                line_items__description__icontains=category
            ).aggregate(
                total=Coalesce(Sum('line_items__debit'), Decimal('0.00'))
            )['total']
            
            category_turnover[category] = {
                'inventory_value': category_value,
                'annual_cogs': category_cogs,
                'turnover_ratio': (category_cogs / category_value) if category_value > 0 else Decimal('0.00'),
                'days_inventory': (365 / (category_cogs / category_value)) if category_value > 0 and category_cogs > 0 else Decimal('0.00')
            }
        
        return {
            'total_inventory_value': total_inventory_value,
            'annual_cogs': annual_cogs,
            'inventory_turnover': inventory_turnover,
            'days_sales_of_inventory': days_sales_of_inventory,
            'category_turnover': category_turnover,
            'analysis_period_start': cogs_start,
            'analysis_period_end': self.today
        }
    
    def identify_slow_moving_inventory(self, days_threshold: int = 90) -> List[Dict[str, any]]:
        """
        Identify slow-moving and obsolete inventory
        """
        from apps.inventory.models import InventoryItem, StockMovement
        from apps.sales.models import SalesOrderItem
        
        slow_moving_items = []
        
        items = InventoryItem.objects.filter(company_id=self.company_id)
        
        for item in items:
            # Calculate last sale date
            last_sale = SalesOrderItem.objects.filter(
                product_id=item.id,
                sales_order__status='COMPLETED',
                sales_order__completed_date__isnull=False
            ).aggregate(
                last_sale=Max('sales_order__completed_date')
            )['last_sale']
            
            # Calculate last stock movement
            last_movement = StockMovement.objects.filter(
                inventory_item=item,
                movement_date__isnull=False
            ).aggregate(
                last_movement=Max('movement_date')
            )['last_movement']
            
            # Determine days since last activity
            days_since_activity = 0
            if last_sale:
                days_since_activity = (self.today - last_sale).days
            elif last_movement:
                days_since_activity = (self.today - last_movement).days
            else:
                days_since_activity = 365  # Never sold or moved
            
            # Calculate carrying cost
            annual_carrying_cost = (item.quantity * item.unit_cost * 0.25)  # 25% annual rate
            
            if days_since_activity >= days_threshold:
                slow_moving_items.append({
                    'product_id': item.id,
                    'product_name': item.name,
                    'sku': item.sku,
                    'current_quantity': item.quantity,
                    'unit_cost': item.unit_cost,
                    'total_value': item.quantity * item.unit_cost,
                    'days_since_last_activity': days_since_activity,
                    'last_sale_date': last_sale,
                    'last_movement_date': last_movement,
                    'annual_carrying_cost': annual_carrying_cost,
                    'category': item.category,
                    'warehouse': item.warehouse.name if item.warehouse else None
                })
        
        # Sort by carrying cost (highest first)
        slow_moving_items.sort(key=lambda x: x['annual_carrying_cost'], reverse=True)
        
        return slow_moving_items
    
    def optimize_warehouse_layout(self, warehouse_id: int) -> Dict[str, any]:
        """
        Generate warehouse layout optimization recommendations
        """
        from apps.inventory.models import InventoryItem, Warehouse, StockMovement
        from apps.sales.models import SalesOrderItem
        
        warehouse = Warehouse.objects.get(id=warehouse_id, company_id=self.company_id)
        
        # Analyze product velocity (fast, medium, slow movers)
        items = InventoryItem.objects.filter(warehouse_id=warehouse_id)
        
        velocity_analysis = []
        for item in items:
            # Calculate pick frequency (last 90 days)
            recent_picks = SalesOrderItem.objects.filter(
                product_id=item.id,
                sales_order__status='COMPLETED',
                sales_order__completed_date__gte=self.today - timedelta(days=90)
            ).count()
            
            # Calculate movement frequency
            recent_movements = StockMovement.objects.filter(
                inventory_item=item,
                movement_date__gte=self.today - timedelta(days=90)
            ).count()
            
            total_activity = recent_picks + recent_movements
            
            velocity_analysis.append({
                'item': item,
                'pick_frequency': recent_picks,
                'movement_frequency': recent_movements,
                'total_activity': total_activity
            })
        
        # Categorize by velocity
        velocity_analysis.sort(key=lambda x: x['total_activity'], reverse=True)
        
        fast_movers = [x for x in velocity_analysis if x['total_activity'] >= 50]
        medium_movers = [x for x in velocity_analysis if 10 <= x['total_activity'] < 50]
        slow_movers = [x for x in velocity_analysis if x['total_activity'] < 10]
        
        # Generate layout recommendations
        recommendations = {
            'fast_movers': {
                'count': len(fast_movers),
                'items': [x['item'].id for x in fast_movers],
                'recommendation': 'Place near shipping docks for quick access',
                'zone': 'A-Priority Zone'
            },
            'medium_movers': {
                'count': len(medium_movers),
                'items': [x['item'].id for x in medium_movers],
                'recommendation': 'Place in middle zones for balanced access',
                'zone': 'B-Priority Zone'
            },
            'slow_movers': {
                'count': len(slow_movers),
                'items': [x['item'].id for x in slow_movers],
                'recommendation': 'Place in back areas or upper shelves',
                'zone': 'C-Priority Zone'
            }
        }
        
        # Calculate potential efficiency gains
        current_travel_distance = self._estimate_current_travel_distance(warehouse_id)
        optimized_travel_distance = self._estimate_optimized_travel_distance(warehouse_id, recommendations)
        
        efficiency_gain = ((current_travel_distance - optimized_travel_distance) / current_travel_distance * 100) if current_travel_distance > 0 else 0
        
        return {
            'warehouse_id': warehouse_id,
            'warehouse_name': warehouse.name,
            'velocity_analysis': {
                'fast_movers_count': len(fast_movers),
                'medium_movers_count': len(medium_movers),
                'slow_movers_count': len(slow_movers)
            },
            'layout_recommendations': recommendations,
            'efficiency_analysis': {
                'current_travel_distance': current_travel_distance,
                'optimized_travel_distance': optimized_travel_distance,
                'efficiency_gain_percent': round(efficiency_gain, 2)
            },
            'analysis_date': self.today
        }
    
    def calculate_abc_analysis(self) -> Dict[str, any]:
        """
        Perform ABC analysis based on annual usage value
        """
        from apps.inventory.models import InventoryItem
        from apps.sales.models import SalesOrderItem
        
        items = InventoryItem.objects.filter(company_id=self.company_id)
        
        # Calculate annual usage value for each item
        annual_usage = []
        for item in items:
            # Calculate annual quantity sold
            annual_start = self.today - timedelta(days=365)
            annual_quantity = SalesOrderItem.objects.filter(
                product_id=item.id,
                sales_order__status='COMPLETED',
                sales_order__completed_date__gte=annual_start
            ).aggregate(
                total_qty=Coalesce(Sum('quantity'), Decimal('0.00'))
            )['total_qty']
            
            annual_value = annual_quantity * item.unit_cost
            annual_usage.append({
                'item': item,
                'annual_quantity': annual_quantity,
                'annual_value': annual_value
            })
        
        # Sort by annual value (descending)
        annual_usage.sort(key=lambda x: x['annual_value'], reverse=True)
        
        # Calculate total annual value
        total_annual_value = sum(x['annual_value'] for x in annual_usage)
        
        # Categorize into A, B, C classes
        cumulative_value = 0
        abc_classification = {
            'A': {'items': [], 'value': Decimal('0.00'), 'percentage': 0},
            'B': {'items': [], 'value': Decimal('0.00'), 'percentage': 0},
            'C': {'items': [], 'value': Decimal('0.00'), 'percentage': 0}
        }
        
        for usage_data in annual_usage:
            cumulative_value += usage_data['annual_value']
            percentage = (cumulative_value / total_annual_value * 100) if total_annual_value > 0 else 0
            
            if percentage <= 70:
                category = 'A'
            elif percentage <= 90:
                category = 'B'
            else:
                category = 'C'
            
            abc_classification[category]['items'].append(usage_data['item'].id)
            abc_classification[category]['value'] += usage_data['annual_value']
        
        # Calculate percentages
        for category in ['A', 'B', 'C']:
            abc_classification[category]['percentage'] = (
                abc_classification[category]['value'] / total_annual_value * 100
            ) if total_annual_value > 0 else 0
        
        return {
            'total_items': len(annual_usage),
            'total_annual_value': total_annual_value,
            'abc_classification': abc_classification,
            'recommendations': {
                'A': 'Tight control, frequent review, accurate forecasting',
                'B': 'Moderate control, periodic review',
                'C': 'Minimal control, bulk purchasing, simple records'
            },
            'analysis_date': self.today
        }
    
    def forecast_inventory_demand(self, product_id: int, forecast_periods: int = 90) -> List[Dict[str, any]]:
        """
        Forecast inventory demand using time series analysis
        """
        from apps.inventory.models import InventoryItem
        from apps.sales.models import SalesOrderItem
        
        product = InventoryItem.objects.get(id=product_id, company_id=self.company_id)
        
        # Gather historical data (last 365 days)
        historical_start = self.today - timedelta(days=365)
        
        daily_demand = []
        current_date = historical_start
        
        while current_date < self.today:
            daily_quantity = SalesOrderItem.objects.filter(
                product_id=product_id,
                sales_order__status='COMPLETED',
                sales_order__completed_date=current_date
            ).aggregate(
                total_qty=Coalesce(Sum('quantity'), Decimal('0.00'))
            )['total_qty']
            
            daily_demand.append({
                'date': current_date,
                'demand': daily_quantity
            })
            
            current_date += timedelta(days=1)
        
        # Calculate moving averages
        moving_avg_7 = self._calculate_moving_average([d['demand'] for d in daily_demand], 7)
        moving_avg_30 = self._calculate_moving_average([d['demand'] for d in daily_demand], 30)
        
        # Calculate trend
        if len(moving_avg_30) > 1:
            recent_avg = moving_avg_30[-1]
            previous_avg = moving_avg_30[-2]
            trend = recent_avg - previous_avg
        else:
            trend = Decimal('0.00')
        
        # Generate forecast
        forecast = []
        base_demand = moving_avg_7[-1] if moving_avg_7 else Decimal('0.00')
        
        for day in range(1, forecast_periods + 1):
            forecast_date = self.today + timedelta(days=day)
            
            # Apply trend and seasonality (simplified)
            seasonal_factor = self._get_seasonal_factor(forecast_date)
            forecasted_demand = base_demand + (trend * day) * seasonal_factor
            
            # Ensure non-negative
            forecasted_demand = max(forecasted_demand, Decimal('0.00'))
            
            forecast.append({
                'date': forecast_date,
                'forecasted_demand': forecasted_demand,
                'seasonal_factor': seasonal_factor,
                'confidence_interval_lower': forecasted_demand * Decimal('0.8'),
                'confidence_interval_upper': forecasted_demand * Decimal('1.2')
            })
        
        return {
            'product_id': product_id,
            'product_name': product.name,
            'historical_data_period': (historical_start, self.today),
            'current_average_demand': base_demand,
            'trend': trend,
            'forecast': forecast,
            'forecast_periods': forecast_periods
        }
    
    def _calculate_daily_demand(self, product_id: int, start_date: datetime.date) -> Decimal:
        """Calculate average daily demand for a product"""
        from apps.sales.models import SalesOrderItem
        
        total_demand = SalesOrderItem.objects.filter(
            product_id=product_id,
            sales_order__status='COMPLETED',
            sales_order__completed_date__gte=start_date
        ).aggregate(
            total_qty=Coalesce(Sum('quantity'), Decimal('0.00'))
        )['total_qty']
        
        days = (self.today - start_date).days
        return total_demand / days if days > 0 else Decimal('0.00')
    
    def _calculate_std_dev(self, values: List[float]) -> float:
        """Calculate standard deviation"""
        if len(values) < 2:
            return 0.0
        
        mean = sum(values) / len(values)
        variance = sum((x - mean) ** 2 for x in values) / (len(values) - 1)
        return math.sqrt(variance)
    
    def _calculate_demand_std_dev(self, product_id: int, start_date: datetime.date) -> float:
        """Calculate demand standard deviation"""
        from apps.sales.models import SalesOrderItem
        
        daily_demands = []
        current_date = start_date
        
        while current_date < self.today:
            daily_quantity = SalesOrderItem.objects.filter(
                product_id=product_id,
                sales_order__status='COMPLETED',
                sales_order__completed_date=current_date
            ).aggregate(
                total_qty=Coalesce(Sum('quantity'), Decimal('0.00'))
            )['total_qty']
            
            daily_demands.append(float(daily_quantity))
            current_date += timedelta(days=1)
        
        return self._calculate_std_dev(daily_demands)
    
    def _calculate_moving_average(self, data: List[Decimal], window: int) -> List[Decimal]:
        """Calculate moving average"""
        moving_avg = []
        for i in range(len(data)):
            if i < window - 1:
                moving_avg.append(Decimal('0.00'))
            else:
                window_data = data[i - window + 1:i + 1]
                moving_avg.append(sum(window_data) / len(window_data))
        return moving_avg
    
    def _get_seasonal_factor(self, date: datetime.date) -> Decimal:
        """Calculate seasonal factor (simplified)"""
        # Basic seasonality based on month
        month = date.month
        
        # Retail seasonality pattern (example)
        seasonal_factors = {
            1: 0.8,   # January - post-holiday slowdown
            2: 0.9,   # February
            3: 1.0,   # March
            4: 1.1,   # April - spring pickup
            5: 1.2,   # May
            6: 1.1,   # June
            7: 1.0,   # July
            8: 1.0,   # August
            9: 1.1,   # September - back to school
            10: 1.2,  # October
            11: 1.4,  # November - pre-holiday
            12: 1.5   # December - holiday season
        }
        
        return Decimal(str(seasonal_factors.get(month, 1.0)))
    
    def _estimate_current_travel_distance(self, warehouse_id: int) -> float:
        """Estimate current travel distance in warehouse (simplified)"""
        # This would typically use actual warehouse layout data
        # For now, return a placeholder value
        return 1000.0  # meters
    
    def _estimate_optimized_travel_distance(self, warehouse_id: int, recommendations: Dict) -> float:
        """Estimate optimized travel distance (simplified)"""
        # This would typically use actual warehouse layout data
        # For now, return a placeholder value with improvement
        return 750.0  # meters (25% improvement)


class MultiWarehouseCoordinator:
    """
    Coordinate inventory across multiple warehouses
    """
    
    def __init__(self, company_id: int):
        self.company_id = company_id
        self.today = timezone.now().date()
    
    def balance_inventory_across_warehouses(self, product_id: int) -> Dict[str, any]:
        """
        Suggest inventory transfers to balance stock across warehouses
        """
        from apps.inventory.models import InventoryItem, Warehouse
        
        product = InventoryItem.objects.filter(id=product_id, company_id=self.company_id).first()
        if not product:
            return {'error': 'Product not found'}
        
        # Get all warehouses with this product
        warehouse_stocks = InventoryItem.objects.filter(
            company_id=self.company_id,
            sku=product.sku
        ).select_related('warehouse')
        
        if not warehouse_stocks.exists():
            return {'error': 'No stock found in any warehouse'}
        
        # Calculate total stock and average per warehouse
        total_stock = sum(item.quantity for item in warehouse_stocks)
        warehouse_count = warehouse_stocks.count()
        target_stock_per_warehouse = total_stock / warehouse_count
        
        # Generate transfer recommendations
        transfer_recommendations = []
        
        overstocked = []
        understocked = []
        
        for stock in warehouse_stocks:
            if stock.quantity > target_stock_per_warehouse * 1.2:  # 20% over target
                excess = stock.quantity - target_stock_per_warehouse
                overstocked.append({
                    'warehouse': stock.warehouse,
                    'current_stock': stock.quantity,
                    'excess': excess,
                    'target': target_stock_per_warehouse
                })
            elif stock.quantity < target_stock_per_warehouse * 0.8:  # 20% under target
                shortage = target_stock_per_warehouse - stock.quantity
                understocked.append({
                    'warehouse': stock.warehouse,
                    'current_stock': stock.quantity,
                    'shortage': shortage,
                    'target': target_stock_per_warehouse
                })
        
        # Match transfers
        for understock in understocked:
            for overstock in overstocked:
                if overstock['excess'] > 0 and understock['shortage'] > 0:
                    transfer_quantity = min(overstock['excess'], understock['shortage'])
                    
                    transfer_recommendations.append({
                        'from_warehouse': overstock['warehouse'].name,
                        'to_warehouse': understock['warehouse'].name,
                        'quantity': transfer_quantity,
                        'product_sku': product.sku,
                        'estimated_savings': self._calculate_transfer_savings(
                            overstock['warehouse'], 
                            understock['warehouse'],
                            transfer_quantity
                        )
                    })
                    
                    overstock['excess'] -= transfer_quantity
                    understock['shortage'] -= transfer_quantity
        
        return {
            'product_id': product_id,
            'product_sku': product.sku,
            'total_stock': total_stock,
            'warehouse_count': warehouse_count,
            'target_stock_per_warehouse': target_stock_per_warehouse,
            'transfer_recommendations': transfer_recommendations,
            'analysis_date': self.today
        }
    
    def optimize_network_distribution(self) -> Dict[str, any]:
        """
        Optimize inventory distribution across warehouse network
        """
        from apps.inventory.models import InventoryItem, Warehouse
        from apps.sales.models import SalesOrder
        
        warehouses = Warehouse.objects.filter(company_id=self.company_id)
        
        # Analyze demand by region
        regional_demand = {}
        for warehouse in warehouses:
            # Calculate demand served by this warehouse (simplified)
            recent_orders = SalesOrder.objects.filter(
                company_id=self.company_id,
                shipping_warehouse=warehouse,
                order_date__gte=self.today - timedelta(days=90)
            ).count()
            
            regional_demand[warehouse.id] = {
                'warehouse': warehouse.name,
                'demand_volume': recent_orders,
                'current_capacity': warehouse.capacity,
                'utilization': recent_orders / warehouse.capacity if warehouse.capacity > 0 else 0
            }
        
        # Identify overutilized and underutilized warehouses
        overutilized = [w for w in regional_demand.values() if w['utilization'] > 0.8]
        underutilized = [w for w in regional_demand.values() if w['utilization'] < 0.5]
        
        # Generate redistribution recommendations
        recommendations = []
        
        for over in overutilized:
            for under in underutilized:
                redistribution_volume = min(
                    over['demand_volume'] * 0.2,  # Redistribute 20% of volume
                    under['capacity'] * 0.3  # Up to 30% of underutilized capacity
                )
                
                if redistribution_volume > 0:
                    recommendations.append({
                        'from_warehouse': over['warehouse'],
                        'to_warehouse': under['warehouse'],
                        'redistribution_volume': redistribution_volume,
                        'current_utilization_from': over['utilization'],
                        'projected_utilization_from': (over['demand_volume'] - redistribution_volume) / over['capacity'],
                        'current_utilization_to': under['utilization'],
                        'projected_utilization_to': (under['demand_volume'] + redistribution_volume) / under['capacity']
                    })
        
        return {
            'regional_demand_analysis': regional_demand,
            'overutilized_warehouses': len(overutilized),
            'underutilized_warehouses': len(underutilized),
            'redistribution_recommendations': recommendations,
            'analysis_date': self.today
        }
    
    def _calculate_transfer_savings(self, from_warehouse, to_warehouse, quantity) -> Decimal:
        """Calculate potential savings from inventory transfer"""
        # Simplified calculation based on distance and handling costs
        # In production, this would use actual shipping costs and distances
        handling_cost = Decimal('5.00')  # Fixed handling cost per transfer
        distance_factor = Decimal('0.01')  # Cost per unit distance
        
        # Assume 100km distance for this example
        estimated_distance = 100
        
        savings = (quantity * Decimal('0.5')) - (handling_cost + (estimated_distance * distance_factor * quantity))
        return max(savings, Decimal('0.00'))