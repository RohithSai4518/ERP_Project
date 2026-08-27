"""
Advanced Financial Analytics Module for Nexus ERP
Provides sophisticated financial analysis, forecasting, and reporting capabilities
"""

import decimal
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from django.db.models import Sum, Avg, Count, Q, F, ExpressionWrapper, FloatField
from django.db.models.functions import Coalesce, TruncDay, TruncMonth, TruncYear
from django.utils import timezone
from decimal import Decimal


class FinancialAnalyticsEngine:
    """
    Advanced financial analytics engine for comprehensive business intelligence
    """
    
    def __init__(self, company_id: int):
        self.company_id = company_id
        self.today = timezone.now().date()
        
    def calculate_revenue_growth_rate(self, periods: int = 12) -> Dict[str, decimal.Decimal]:
        """
        Calculate revenue growth rate over specified periods
        Returns growth metrics including CAGR, period-over-period growth
        """
        from apps.accounting.models import JournalEntry, Account
        
        revenue_accounts = Account.objects.filter(
            company_id=self.company_id,
            account_type__in=['REVENUE', 'INCOME']
        )
        
        monthly_revenue = []
        for i in range(periods):
            month_start = self.today - timedelta(days=30 * (periods - i))
            month_end = month_start + timedelta(days=30)
            
            revenue = JournalEntry.objects.filter(
                company_id=self.company_id,
                date__gte=month_start,
                date__lt=month_end,
                line_items__account__in=revenue_accounts
            ).aggregate(
                total=Coalesce(Sum('line_items__credit'), Decimal('0.00'))
            )['total']
            
            monthly_revenue.append({
                'period': month_start.strftime('%Y-%m'),
                'revenue': revenue
            })
        
        # Calculate growth rates
        growth_rates = []
        for i in range(1, len(monthly_revenue)):
            if monthly_revenue[i-1]['revenue'] > 0:
                growth_rate = (
                    (monthly_revenue[i]['revenue'] - monthly_revenue[i-1]['revenue']) / 
                    monthly_revenue[i-1]['revenue'] * 100
                )
                growth_rates.append(growth_rate)
        
        avg_growth = sum(growth_rates) / len(growth_rates) if growth_rates else Decimal('0.00')
        
        # Calculate CAGR
        if len(monthly_revenue) >= 2 and monthly_revenue[0]['revenue'] > 0:
            cagr = (
                (monthly_revenue[-1]['revenue'] / monthly_revenue[0]['revenue']) ** 
                (Decimal('1') / Decimal(len(monthly_revenue) - 1)) - 1
            ) * 100
        else:
            cagr = Decimal('0.00')
        
        return {
            'monthly_revenue': monthly_revenue,
            'average_growth_rate': avg_growth,
            'cagr': cagr,
            'total_periods': len(monthly_revenue)
        }
    
    def analyze_profitability_metrics(self) -> Dict[str, decimal.Decimal]:
        """
        Calculate comprehensive profitability metrics
        """
        from apps.accounting.models import JournalEntry, Account
        
        # Get account categories
        revenue_accounts = Account.objects.filter(
            company_id=self.company_id,
            account_type__in=['REVENUE', 'INCOME']
        )
        
        expense_accounts = Account.objects.filter(
            company_id=self.company_id,
            account_type__in=['EXPENSE', 'COST_OF_GOODS_SOLD']
        )
        
        # Calculate current period totals
        period_start = self.today - timedelta(days=30)
        
        total_revenue = JournalEntry.objects.filter(
            company_id=self.company_id,
            date__gte=period_start,
            line_items__account__in=revenue_accounts
        ).aggregate(
            total=Coalesce(Sum('line_items__credit'), Decimal('0.00'))
        )['total']
        
        total_expenses = JournalEntry.objects.filter(
            company_id=self.company_id,
            date__gte=period_start,
            line_items__account__in=expense_accounts
        ).aggregate(
            total=Coalesce(Sum('line_items__debit'), Decimal('0.00'))
        )['total']
        
        gross_profit = total_revenue - total_expenses
        gross_margin = (gross_profit / total_revenue * 100) if total_revenue > 0 else Decimal('0.00')
        
        # Calculate operating expenses (excluding COGS)
        operating_expense_accounts = Account.objects.filter(
            company_id=self.company_id,
            account_type='EXPENSE'
        ).exclude(
            account_code__startswith='5'  # Assuming COGS starts with 5
        )
        
        operating_expenses = JournalEntry.objects.filter(
            company_id=self.company_id,
            date__gte=period_start,
            line_items__account__in=operating_expense_accounts
        ).aggregate(
            total=Coalesce(Sum('line_items__debit'), Decimal('0.00'))
        )['total']
        
        operating_profit = gross_profit - operating_expenses
        operating_margin = (operating_profit / total_revenue * 100) if total_revenue > 0 else Decimal('0.00')
        
        return {
            'total_revenue': total_revenue,
            'total_expenses': total_expenses,
            'gross_profit': gross_profit,
            'gross_margin': gross_margin,
            'operating_expenses': operating_expenses,
            'operating_profit': operating_profit,
            'operating_margin': operating_margin,
            'period_start': period_start,
            'period_end': self.today
        }
    
    def calculate_liquidity_ratios(self) -> Dict[str, decimal.Decimal]:
        """
        Calculate key liquidity ratios for financial health assessment
        """
        from apps.accounting.models import Account, JournalEntry
        
        # Current assets (cash, receivables, inventory)
        current_asset_accounts = Account.objects.filter(
            company_id=self.company_id,
            account_type='ASSET',
            current_asset=True
        )
        
        # Current liabilities (payables, short-term debt)
        current_liability_accounts = Account.objects.filter(
            company_id=self.company_id,
            account_type='LIABILITY',
            current_liability=True
        )
        
        # Calculate balances
        current_assets = self._get_account_balance(current_asset_accounts)
        current_liabilities = self._get_account_balance(current_liability_accounts)
        
        # Quick assets (excluding inventory)
        quick_asset_accounts = current_asset_accounts.exclude(
            account_code__startswith='14'  # Assuming inventory codes start with 14
        )
        quick_assets = self._get_account_balance(quick_asset_accounts)
        
        # Calculate ratios
        current_ratio = (current_assets / current_liabilities) if current_liabilities > 0 else Decimal('0.00')
        quick_ratio = (quick_assets / current_liabilities) if current_liabilities > 0 else Decimal('0.00')
        
        return {
            'current_assets': current_assets,
            'current_liabilities': current_liabilities,
            'quick_assets': quick_assets,
            'current_ratio': current_ratio,
            'quick_ratio': quick_ratio,
            'calculation_date': self.today
        }
    
    def forecast_cash_flow(self, forecast_periods: int = 90) -> List[Dict[str, any]]:
        """
        Forecast cash flow based on historical patterns
        """
        from apps.accounting.models import JournalEntry, Account
        from apps.sales.models import Invoice
        from apps.procurement.models import PurchaseOrder
        
        forecast_data = []
        
        # Historical patterns (last 90 days)
        historical_start = self.today - timedelta(days=90)
        
        # Average daily receipts
        cash_accounts = Account.objects.filter(
            company_id=self.company_id,
            account_type='ASSET',
            account_code__startswith='10'  # Cash accounts
        )
        
        daily_receipts = JournalEntry.objects.filter(
            company_id=self.company_id,
            date__gte=historical_start,
            line_items__account__in=cash_accounts,
            line_items__credit__gt=0
        ).aggregate(
            avg_daily=Coalesce(Avg('line_items__credit'), Decimal('0.00'))
        )['avg_daily']
        
        # Average daily payments
        daily_payments = JournalEntry.objects.filter(
            company_id=self.company_id,
            date__gte=historical_start,
            line_items__account__in=cash_accounts,
            line_items__debit__gt=0
        ).aggregate(
            avg_daily=Coalesce(Avg('line_items__debit'), Decimal('0.00'))
        )['avg_daily']
        
        # Outstanding receivables
        outstanding_receivables = Invoice.objects.filter(
            company_id=self.company_id,
            status='SENT',
            due_date__gt=self.today
        ).aggregate(
            total=Coalesce(Sum('total_amount'), Decimal('0.00'))
        )['total']
        
        # Outstanding payables
        outstanding_payables = PurchaseOrder.objects.filter(
            company_id=self.company_id,
            status='APPROVED',
            due_date__gt=self.today
        ).aggregate(
            total=Coalesce(Sum('total_amount'), Decimal('0.00'))
        )['total']
        
        # Generate forecast
        projected_balance = self._get_account_balance(cash_accounts)
        
        for day in range(forecast_periods):
            forecast_date = self.today + timedelta(days=day + 1)
            
            # Apply seasonal adjustments (simplified)
            weekday_factor = 1.0 if forecast_date.weekday() < 5 else 0.3  # Lower on weekends
            
            daily_inflow = daily_receipts * Decimal(str(weekday_factor))
            daily_outflow = daily_payments * Decimal(str(weekday_factor))
            
            # Account for scheduled payments/receipts
            if day % 30 == 0:  # Monthly settlements
                daily_inflow += outstanding_receivables / Decimal('3')
                daily_outflow += outstanding_payables / Decimal('3')
            
            projected_balance += daily_inflow - daily_outflow
            
            forecast_data.append({
                'date': forecast_date,
                'projected_inflow': daily_inflow,
                'projected_outflow': daily_outflow,
                'projected_balance': projected_balance,
                'weekday_factor': weekday_factor
            })
        
        return forecast_data
    
    def analyze_working_capital_trends(self) -> Dict[str, any]:
        """
        Analyze working capital trends and efficiency
        """
        from apps.accounting.models import Account
        from apps.inventory.models import InventoryItem
        from apps.sales.models import Invoice
        from apps.procurement.models import PurchaseOrder
        
        # Current working capital components
        current_assets = self._get_current_assets()
        current_liabilities = self._get_current_liabilities()
        
        working_capital = current_assets - current_liabilities
        working_capital_ratio = (working_capital / current_liabilities) if current_liabilities > 0 else Decimal('0.00')
        
        # Inventory analysis
        total_inventory_value = InventoryItem.objects.filter(
            company_id=self.company_id
        ).aggregate(
            total_value=Coalesce(Sum(F('quantity') * F('unit_cost')), Decimal('0.00'))
        )['total_value']
        
        # Receivables analysis
        average_collection_period = self._calculate_average_collection_period()
        
        # Payables analysis
        average_payment_period = self._calculate_average_payment_period()
        
        # Cash conversion cycle
        cash_conversion_cycle = (
            self._calculate_days_sales_outstanding() + 
            self._calculate_days_inventory_outstanding() - 
            average_payment_period
        )
        
        return {
            'current_assets': current_assets,
            'current_liabilities': current_liabilities,
            'working_capital': working_capital,
            'working_capital_ratio': working_capital_ratio,
            'total_inventory_value': total_inventory_value,
            'average_collection_period': average_collection_period,
            'average_payment_period': average_payment_period,
            'cash_conversion_cycle': cash_conversion_cycle,
            'analysis_date': self.today
        }
    
    def generate_financial_health_score(self) -> Dict[str, any]:
        """
        Generate comprehensive financial health score
        """
        scores = {}
        
        # Liquidity score (0-100)
        liquidity_ratios = self.calculate_liquidity_ratios()
        liquidity_score = min(100, max(0, (
            (liquidity_ratios['current_ratio'] - 1.0) * 50 +  # Current ratio weighting
            (liquidity_ratios['quick_ratio'] - 0.5) * 50     # Quick ratio weighting
        )))
        scores['liquidity_score'] = liquidity_score
        
        # Profitability score (0-100)
        profitability = self.analyze_profitability_metrics()
        profitability_score = min(100, max(0, (
            (profitability['gross_margin'] - 20) * 2 +  # Gross margin weighting
            (profitability['operating_margin'] - 10) * 3  # Operating margin weighting
        )))
        scores['profitability_score'] = profitability_score
        
        # Efficiency score (0-100)
        working_capital = self.analyze_working_capital_trends()
        efficiency_score = min(100, max(0, (
            (30 - working_capital['cash_conversion_cycle']) * 2  # CCC weighting
        )))
        scores['efficiency_score'] = efficiency_score
        
        # Growth score (0-100)
        growth = self.calculate_revenue_growth_rate()
        growth_score = min(100, max(0, (
            growth['average_growth_rate'] * 5  # Growth rate weighting
        )))
        scores['growth_score'] = growth_score
        
        # Overall health score
        overall_score = (
            liquidity_score * 0.3 +
            profitability_score * 0.3 +
            efficiency_score * 0.2 +
            growth_score * 0.2
        )
        
        # Health rating
        if overall_score >= 80:
            health_rating = 'EXCELLENT'
        elif overall_score >= 60:
            health_rating = 'GOOD'
        elif overall_score >= 40:
            health_rating = 'FAIR'
        else:
            health_rating = 'POOR'
        
        return {
            'overall_score': overall_score,
            'health_rating': health_rating,
            'component_scores': scores,
            'recommendations': self._generate_health_recommendations(scores),
            'assessment_date': self.today
        }
    
    def _get_account_balance(self, accounts) -> Decimal:
        """Helper method to get account balance"""
        from apps.accounting.models import JournalEntry
        
        return JournalEntry.objects.filter(
            company_id=self.company_id,
            line_items__account__in=accounts
        ).aggregate(
            balance=Coalesce(
                Sum(F('line_items__debit') - F('line_items__credit')), 
                Decimal('0.00')
            )
        )['balance']
    
    def _get_current_assets(self) -> Decimal:
        """Get total current assets"""
        from apps.accounting.models import Account
        
        current_assets = Account.objects.filter(
            company_id=self.company_id,
            account_type='ASSET',
            current_asset=True
        )
        return self._get_account_balance(current_assets)
    
    def _get_current_liabilities(self) -> Decimal:
        """Get total current liabilities"""
        from apps.accounting.models import Account
        
        current_liabilities = Account.objects.filter(
            company_id=self.company_id,
            account_type='LIABILITY',
            current_liability=True
        )
        return self._get_account_balance(current_liabilities)
    
    def _calculate_average_collection_period(self) -> int:
        """Calculate average collection period in days"""
        from apps.sales.models import Invoice
        
        recent_invoices = Invoice.objects.filter(
            company_id=self.company_id,
            status='PAID',
            paid_date__gte=self.today - timedelta(days=90)
        )
        
        if not recent_invoices.exists():
            return 0
        
        total_days = sum(
            (invoice.paid_date - invoice.invoice_date).days 
            for invoice in recent_invoices
        )
        
        return total_days // recent_invoices.count()
    
    def _calculate_average_payment_period(self) -> int:
        """Calculate average payment period in days"""
        from apps.procurement.models import PurchaseOrder
        
        recent_pos = PurchaseOrder.objects.filter(
            company_id=self.company_id,
            status='COMPLETED',
            completed_date__gte=self.today - timedelta(days=90)
        )
        
        if not recent_pos.exists():
            return 0
        
        total_days = sum(
            (po.completed_date - po.order_date).days 
            for po in recent_pos
        )
        
        return total_days // recent_pos.count()
    
    def _calculate_days_sales_outstanding(self) -> int:
        """Calculate days sales outstanding"""
        from apps.sales.models import Invoice
        from apps.accounting.models import JournalEntry, Account
        
        revenue_accounts = Account.objects.filter(
            company_id=self.company_id,
            account_type='REVENUE'
        )
        
        daily_revenue = JournalEntry.objects.filter(
            company_id=self.company_id,
            date__gte=self.today - timedelta(days=90),
            line_items__account__in=revenue_accounts
        ).aggregate(
            avg_daily=Coalesce(Avg('line_items__credit'), Decimal('0.00'))
        )['avg_daily']
        
        outstanding_receivables = Invoice.objects.filter(
            company_id=self.company_id,
            status='SENT'
        ).aggregate(
            total=Coalesce(Sum('total_amount'), Decimal('0.00'))
        )['total']
        
        if daily_revenue > 0:
            return int(outstanding_receivables / daily_revenue)
        return 0
    
    def _calculate_days_inventory_outstanding(self) -> int:
        """Calculate days inventory outstanding"""
        from apps.inventory.models import InventoryItem
        from apps.procurement.models import PurchaseOrder
        
        total_inventory = InventoryItem.objects.filter(
            company_id=self.company_id
        ).aggregate(
            total_value=Coalesce(Sum(F('quantity') * F('unit_cost')), Decimal('0.00'))
        )['total_value']
        
        # Calculate cost of goods sold (simplified)
        recent_cogs = PurchaseOrder.objects.filter(
            company_id=self.company_id,
            status='COMPLETED',
            completed_date__gte=self.today - timedelta(days=90)
        ).aggregate(
            total_cogs=Coalesce(Sum('total_amount'), Decimal('0.00'))
        )['total_cogs']
        
        daily_cogs = recent_cogs / 90 if recent_cogs > 0 else Decimal('0.00')
        
        if daily_cogs > 0:
            return int(total_inventory / daily_cogs)
        return 0
    
    def _generate_health_recommendations(self, scores: Dict[str, decimal.Decimal]) -> List[str]:
        """Generate recommendations based on component scores"""
        recommendations = []
        
        if scores['liquidity_score'] < 50:
            recommendations.append(
                "Improve liquidity by accelerating receivables collection and negotiating better payment terms with suppliers."
            )
        
        if scores['profitability_score'] < 50:
            recommendations.append(
                "Enhance profitability by reviewing cost structure, pricing strategy, and operational efficiency."
            )
        
        if scores['efficiency_score'] < 50:
            recommendations.append(
                "Optimize working capital by reducing inventory levels and improving cash conversion cycle."
            )
        
        if scores['growth_score'] < 50:
            recommendations.append(
                "Focus on growth initiatives, market expansion, and customer acquisition strategies."
            )
        
        if not recommendations:
            recommendations.append("Financial health is strong. Continue current strategies and monitor key metrics.")
        
        return recommendations


class ScenarioAnalysis:
    """
    What-if scenario analysis for financial planning
    """
    
    def __init__(self, company_id: int):
        self.company_id = company_id
        self.analytics = FinancialAnalyticsEngine(company_id)
    
    def revenue_scenario(self, growth_rate: decimal.Decimal, periods: int = 12) -> Dict[str, any]:
        """
        Project revenue under different growth scenarios
        """
        current_metrics = self.analytics.analyze_profitability_metrics()
        base_revenue = current_metrics['total_revenue']
        
        projections = []
        projected_revenue = base_revenue
        
        for period in range(1, periods + 1):
            projected_revenue *= (1 + growth_rate / 100)
            projections.append({
                'period': period,
                'projected_revenue': projected_revenue,
                'growth_rate': growth_rate
            })
        
        return {
            'base_revenue': base_revenue,
            'growth_rate': growth_rate,
            'projections': projections,
            'total_projected_revenue': projections[-1]['projected_revenue']
        }
    
    def cost_reduction_scenario(self, reduction_rate: decimal.Decimal, periods: int = 12) -> Dict[str, any]:
        """
        Project financials under cost reduction scenarios
        """
        current_metrics = self.analytics.analyze_profitability_metrics()
        base_expenses = current_metrics['total_expenses']
        
        projections = []
        projected_expenses = base_expenses
        
        for period in range(1, periods + 1):
            projected_expenses *= (1 - reduction_rate / 100)
            projections.append({
                'period': period,
                'projected_expenses': projected_expenses,
                'reduction_rate': reduction_rate
            })
        
        total_savings = base_expenses - projections[-1]['projected_expenses']
        
        return {
            'base_expenses': base_expenses,
            'reduction_rate': reduction_rate,
            'projections': projections,
            'total_savings': total_savings
        }
    
    def combined_scenario(self, revenue_growth: decimal.Decimal, 
                          cost_reduction: decimal.Decimal, 
                          periods: int = 12) -> Dict[str, any]:
        """
        Combined revenue growth and cost reduction scenario
        """
        revenue_proj = self.revenue_scenario(revenue_growth, periods)
        cost_proj = self.cost_reduction_scenario(cost_reduction, periods)
        
        combined_projections = []
        for i in range(periods):
            revenue = revenue_proj['projections'][i]['projected_revenue']
            expenses = cost_proj['projections'][i]['projected_expenses']
            profit = revenue - expenses
            
            combined_projections.append({
                'period': i + 1,
                'revenue': revenue,
                'expenses': expenses,
                'profit': profit,
                'profit_margin': (profit / revenue * 100) if revenue > 0 else Decimal('0.00')
            })
        
        return {
            'revenue_growth': revenue_growth,
            'cost_reduction': cost_reduction,
            'combined_projections': combined_projections,
            'final_profit': combined_projections[-1]['profit'],
            'final_margin': combined_projections[-1]['profit_margin']
        }