"""
Customer Segmentation and Analytics Module
Advanced customer segmentation with RFM analysis, behavioral segmentation, and predictive analytics
"""

from decimal import Decimal
from datetime import datetime, date, timedelta
from typing import Dict, List, Optional, Tuple
from django.db import models
from django.db.models import Sum, Q, F, Case, When, Value, DecimalField, Count, Avg, Max, Min
from django.db.models.functions import Coalesce, TruncDate, TruncMonth
from django.utils import timezone
from .models import Customer, CustomerInteraction, SalesOrder, SupportTicket


class RFMAnalyzer:
    """
    Recency, Frequency, Monetary analysis for customer segmentation
    """
    
    def __init__(self, company_id: int):
        self.company_id = company_id
        self.analysis_date = timezone.now().date()
        
    def calculate_rfm_scores(self) -> Dict[str, Dict]:
        """
        Calculate RFM scores for all customers
        Returns customer_id -> {recency_score, frequency_score, monetary_score, total_score}
        """
        customers = Customer.objects.filter(company_id=self.company_id, is_active=True)
        
        rfm_scores = {}
        
        for customer in customers:
            recency_score = self._calculate_recency_score(customer)
            frequency_score = self._calculate_frequency_score(customer)
            monetary_score = self._calculate_monetary_score(customer)
            
            total_score = recency_score + frequency_score + monetary_score
            
            rfm_scores[customer.id] = {
                'customer_id': customer.id,
                'customer_name': customer.name,
                'recency_score': recency_score,
                'frequency_score': frequency_score,
                'monetary_score': monetary_score,
                'total_score': total_score,
                'segment': self._determine_rfm_segment(recency_score, frequency_score, monetary_score)
            }
        
        return rfm_scores
    
    def _calculate_recency_score(self, customer: Customer) -> int:
        """Calculate recency score (1-5, higher is better)"""
        last_interaction = CustomerInteraction.objects.filter(
            customer=customer,
            interaction_date__lte=self.analysis_date
        ).order_by('-interaction_date').first()
        
        if not last_interaction:
            return 1  # No recent interaction
        
        days_since_interaction = (self.analysis_date - last_interaction.interaction_date).days
        
        if days_since_interaction <= 30:
            return 5
        elif days_since_interaction <= 60:
            return 4
        elif days_since_interaction <= 90:
            return 3
        elif days_since_interaction <= 180:
            return 2
        else:
            return 1
    
    def _calculate_frequency_score(self, customer: Customer) -> int:
        """Calculate frequency score (1-5, higher is better)"""
        # Count interactions in the last 12 months
        one_year_ago = self.analysis_date - timedelta(days=365)
        
        interaction_count = CustomerInteraction.objects.filter(
            customer=customer,
            interaction_date__gte=one_year_ago
        ).count()
        
        if interaction_count >= 20:
            return 5
        elif interaction_count >= 15:
            return 4
        elif interaction_count >= 10:
            return 3
        elif interaction_count >= 5:
            return 2
        else:
            return 1
    
    def _calculate_monetary_score(self, customer: Customer) -> int:
        """Calculate monetary score (1-5, higher is better)"""
        # Sum of order values in the last 12 months
        one_year_ago = self.analysis_date - timedelta(days=365)
        
        total_spent = SalesOrder.objects.filter(
            customer=customer,
            order_date__gte=one_year_ago,
            status='completed'
        ).aggregate(
            total=Coalesce(Sum('total_amount'), Decimal('0.00'))
        )['total'] or Decimal('0.00')
        
        if total_spent >= Decimal('10000'):
            return 5
        elif total_spent >= Decimal('5000'):
            return 4
        elif total_spent >= Decimal('2500'):
            return 3
        elif total_spent >= Decimal('1000'):
            return 2
        else:
            return 1
    
    def _determine_rfm_segment(self, recency: int, frequency: int, monetary: int) -> str:
        """Determine customer segment based on RFM scores"""
        total = recency + frequency + monetary
        
        if total >= 13:
            return 'Champions'
        elif total >= 10:
            return 'Loyal Customers'
        elif total >= 8:
            return 'Potential Loyalists'
        elif total >= 6:
            return 'Need Attention'
        elif total >= 4:
            return 'About to Sleep'
        else:
            return 'Lost'
    
    def get_segment_summary(self) -> Dict[str, Dict]:
        """Get summary statistics for each segment"""
        rfm_scores = self.calculate_rfm_scores()
        
        segment_summary = {}
        
        for customer_id, scores in rfm_scores.items():
            segment = scores['segment']
            
            if segment not in segment_summary:
                segment_summary[segment] = {
                    'count': 0,
                    'customers': [],
                    'avg_recency': Decimal('0.00'),
                    'avg_frequency': Decimal('0.00'),
                    'avg_monetary': Decimal('0.00'),
                    'total_value': Decimal('0.00')
                }
            
            segment_summary[segment]['count'] += 1
            segment_summary[segment]['customers'].append(customer_id)
            segment_summary[segment]['avg_recency'] += Decimal(str(scores['recency_score']))
            segment_summary[segment]['avg_frequency'] += Decimal(str(scores['frequency_score']))
            segment_summary[segment]['avg_monetary'] += Decimal(str(scores['monetary_score']))
        
        # Calculate averages
        for segment, data in segment_summary.items():
            count = data['count']
            if count > 0:
                data['avg_recency'] /= count
                data['avg_frequency'] /= count
                data['avg_monetary'] /= count
        
        return segment_summary


class CustomerLifetimeValueCalculator:
    """
    Calculate Customer Lifetime Value (CLV) using various methodologies
    """
    
    def __init__(self, company_id: int):
        self.company_id = company_id
        
    def calculate_simple_clv(self, customer_id: int, years: int = 3) -> Decimal:
        """
        Calculate simple CLV: Average Annual Revenue × Years × Retention Rate
        """
        customer = Customer.objects.get(id=customer_id, company_id=self.company_id)
        
        # Calculate average annual revenue
        orders = SalesOrder.objects.filter(
            customer=customer,
            status='completed'
        )
        
        if not orders.exists():
            return Decimal('0.00')
        
        total_revenue = orders.aggregate(
            total=Coalesce(Sum('total_amount'), Decimal('0.00'))
        )['total'] or Decimal('0.00')
        
        # Calculate customer age in years
        first_order = orders.order_by('order_date').first()
        if not first_order:
            return Decimal('0.00')
        
        customer_age_days = (timezone.now().date() - first_order.order_date).days
        customer_age_years = max(customer_age_days / 365.25, 1)  # Avoid division by zero
        
        average_annual_revenue = total_revenue / Decimal(str(customer_age_years))
        
        # Estimate retention rate (simplified)
        retention_rate = self._estimate_retention_rate(customer)
        
        # Calculate CLV
        clv = average_annual_revenue * Decimal(str(years)) * retention_rate
        
        return clv.quantize(Decimal('0.01'))
    
    def calculate_advanced_clv(self, customer_id: int) -> Dict:
        """
        Calculate advanced CLV using purchase frequency, average order value, and retention
        """
        customer = Customer.objects.get(id=customer_id, company_id=self.company_id)
        
        # Purchase frequency (orders per month)
        orders = SalesOrder.objects.filter(
            customer=customer,
            status='completed'
        )
        
        if not orders.exists():
            return {
                'clv': Decimal('0.00'),
                'purchase_frequency': Decimal('0.00'),
                'average_order_value': Decimal('0.00'),
                'customer_lifespan_months': 0,
                'retention_rate': Decimal('0.00')
            }
        
        total_orders = orders.count()
        total_revenue = orders.aggregate(
            total=Coalesce(Sum('total_amount'), Decimal('0.00'))
        )['total'] or Decimal('0.00')
        
        # Time period analysis
        first_order = orders.order_by('order_date').first()
        last_order = orders.order_by('-order_date').first()
        
        if first_order and last_order:
            period_months = max((last_order.order_date - first_order.order_date).days / 30.44, 1)
            purchase_frequency = Decimal(str(total_orders)) / Decimal(str(period_months))
        else:
            purchase_frequency = Decimal('0.00')
        
        # Average order value
        average_order_value = total_revenue / Decimal(str(total_orders)) if total_orders > 0 else Decimal('0.00')
        
        # Customer lifespan estimation
        customer_lifespan_months = self._estimate_customer_lifespan(customer)
        
        # Retention rate
        retention_rate = self._estimate_retention_rate(customer)
        
        # Advanced CLV calculation
        clv = purchase_frequency * average_order_value * Decimal(str(customer_lifespan_months)) * retention_rate
        
        return {
            'clv': clv.quantize(Decimal('0.01')),
            'purchase_frequency': purchase_frequency.quantize(Decimal('0.01')),
            'average_order_value': average_order_value.quantize(Decimal('0.01')),
            'customer_lifespan_months': customer_lifespan_months,
            'retention_rate': retention_rate.quantize(Decimal('0.01'))
        }
    
    def _estimate_retention_rate(self, customer: Customer) -> Decimal:
        """Estimate customer retention rate based on historical data"""
        # Simplified retention rate calculation
        # In production, this would use cohort analysis
        
        orders = SalesOrder.objects.filter(
            customer=customer,
            status='completed'
        )
        
        if not orders.exists():
            return Decimal('0.50')  # Default retention rate
        
        # Calculate repeat purchase rate
        total_orders = orders.count()
        if total_orders <= 1:
            return Decimal('0.30')  # New customer, lower retention expectation
        
        # Higher order count suggests higher retention
        retention_rate = min(Decimal('0.30') + (Decimal('0.10') * Decimal(str(min(total_orders, 7)))), Decimal('0.90'))
        
        return retention_rate
    
    def _estimate_customer_lifespan(self, customer: Customer) -> int:
        """Estimate customer lifespan in months"""
        # Simplified lifespan estimation
        # In production, this would use survival analysis
        
        orders = SalesOrder.objects.filter(
            customer=customer,
            status='completed'
        )
        
        if not orders.exists():
            return 12  # Default 12 months
        
        first_order = orders.order_by('order_date').first()
        last_order = orders.order_by('-order_date').first()
        
        if first_order and last_order:
            current_lifespan_months = (last_order.order_date - first_order.order_date).days / 30.44
            
            # Project future lifespan based on current pattern
            if current_lifespan_months < 6:
                return 12
            elif current_lifespan_months < 12:
                return 24
            elif current_lifespan_months < 24:
                return 36
            else:
                return 48
        
        return 12


class BehavioralSegmentation:
    """
    Segment customers based on behavioral patterns
    """
    
    def __init__(self, company_id: int):
        self.company_id = company_id
        
    def segment_by_purchase_behavior(self) -> Dict[str, List[int]]:
        """Segment customers by purchase behavior patterns"""
        customers = Customer.objects.filter(company_id=self.company_id, is_active=True)
        
        segments = {
            'high_value_frequent': [],
            'high_value_infrequent': [],
            'low_value_frequent': [],
            'low_value_infrequent': [],
            'new_customers': [],
            'dormant_customers': []
        }
        
        for customer in customers:
            segment = self._determine_behavioral_segment(customer)
            segments[segment].append(customer.id)
        
        return segments
    
    def _determine_behavioral_segment(self, customer: Customer) -> str:
        """Determine behavioral segment for a customer"""
        orders = SalesOrder.objects.filter(
            customer=customer,
            status='completed'
        )
        
        if not orders.exists():
            return 'new_customers'
        
        # Calculate metrics
        total_orders = orders.count()
        total_spent = orders.aggregate(
            total=Coalesce(Sum('total_amount'), Decimal('0.00'))
        )['total'] or Decimal('0.00')
        
        last_order = orders.order_by('-order_date').first()
        days_since_last_order = (timezone.now().date() - last_order.order_date).days if last_order else 365
        
        # Determine segment
        is_high_value = total_spent >= Decimal('5000')
        is_frequent = total_orders >= 5
        is_dormant = days_since_last_order > 180
        
        if is_dormant:
            return 'dormant_customers'
        elif is_high_value and is_frequent:
            return 'high_value_frequent'
        elif is_high_value and not is_frequent:
            return 'high_value_infrequent'
        elif not is_high_value and is_frequent:
            return 'low_value_frequent'
        elif not is_high_value and not is_frequent:
            return 'low_value_infrequent'
        
        return 'new_customers'
    
    def segment_by_product_preferences(self) -> Dict[str, Dict]:
        """Segment customers by product category preferences"""
        customers = Customer.objects.filter(company_id=self.company_id, is_active=True)
        
        customer_preferences = {}
        
        for customer in customers:
            preferences = self._get_customer_product_preferences(customer)
            customer_preferences[customer.id] = preferences
        
        return customer_preferences
    
    def _get_customer_product_preferences(self, customer: Customer) -> Dict:
        """Get product category preferences for a customer"""
        # This would analyze order line items to determine category preferences
        # Simplified implementation
        
        orders = SalesOrder.objects.filter(
            customer=customer,
            status='completed'
        )
        
        if not orders.exists():
            return {
                'preferred_categories': [],
                'total_categories': 0,
                'diversification_score': Decimal('0.00')
            }
        
        # In production, this would analyze actual product categories
        # For now, return placeholder data
        return {
            'preferred_categories': ['Category A', 'Category B'],
            'total_categories': 2,
            'diversification_score': Decimal('0.50')
        }


class CustomerJourneyMapper:
    """
    Map and analyze customer journey touchpoints
    """
    
    def __init__(self, company_id: int):
        self.company_id = company_id
        
    def map_customer_journey(self, customer_id: int) -> Dict:
        """Map the complete journey for a specific customer"""
        customer = Customer.objects.get(id=customer_id, company_id=self.company_id)
        
        interactions = CustomerInteraction.objects.filter(
            customer=customer
        ).order_by('interaction_date')
        
        journey_stages = []
        
        for interaction in interactions:
            stage = {
                'date': interaction.interaction_date.isoformat(),
                'type': interaction.interaction_type,
                'channel': interaction.channel,
                'outcome': interaction.outcome,
                'notes': interaction.notes
            }
            journey_stages.append(stage)
        
        # Add orders to journey
        orders = SalesOrder.objects.filter(
            customer=customer
        ).order_by('order_date')
        
        for order in orders:
            stage = {
                'date': order.order_date.isoformat(),
                'type': 'purchase',
                'channel': 'order',
                'outcome': order.status,
                'amount': str(order.total_amount)
            }
            journey_stages.append(stage)
        
        # Sort by date
        journey_stages.sort(key=lambda x: x['date'])
        
        return {
            'customer_id': customer.id,
            'customer_name': customer.name,
            'journey_stages': journey_stages,
            'total_touchpoints': len(journey_stages),
            'first_interaction': journey_stages[0]['date'] if journey_stages else None,
            'last_interaction': journey_stages[-1]['date'] if journey_stages else None
        }
    
    def analyze_journey_patterns(self) -> Dict:
        """Analyze common journey patterns across all customers"""
        customers = Customer.objects.filter(company_id=self.company_id, is_active=True)
        
        pattern_analysis = {
            'average_touchpoints': 0,
            'common_channels': {},
            'conversion_funnel': {},
            'time_to_conversion': {}
        }
        
        total_touchpoints = 0
        channel_counts = {}
        
        for customer in customers:
            journey = self.map_customer_journey(customer.id)
            total_touchpoints += journey['total_touchpoints']
            
            # Count channels
            for stage in journey['journey_stages']:
                channel = stage['channel']
                channel_counts[channel] = channel_counts.get(channel, 0) + 1
        
        if customers.count() > 0:
            pattern_analysis['average_touchpoints'] = total_touchpoints / customers.count()
        
        pattern_analysis['common_channels'] = channel_counts
        
        return pattern_analysis


class PredictiveAnalytics:
    """
    Predictive analytics for customer behavior
    """
    
    def __init__(self, company_id: int):
        self.company_id = company_id
        
    def predict_churn_risk(self, customer_id: int) -> Dict:
        """Predict churn risk for a specific customer"""
        customer = Customer.objects.get(id=customer_id, company_id=self.company_id)
        
        # Calculate churn risk factors
        recency_factor = self._calculate_recency_risk_factor(customer)
        frequency_factor = self._calculate_frequency_risk_factor(customer)
        monetary_factor = self._calculate_monetary_risk_factor(customer)
        satisfaction_factor = self._calculate_satisfaction_risk_factor(customer)
        
        # Calculate overall churn risk
        churn_risk = (recency_factor * 0.3 + 
                     frequency_factor * 0.2 + 
                     monetary_factor * 0.2 + 
                     satisfaction_factor * 0.3)
        
        return {
            'customer_id': customer.id,
            'churn_risk_score': churn_risk,
            'risk_level': self._determine_risk_level(churn_risk),
            'factors': {
                'recency': recency_factor,
                'frequency': frequency_factor,
                'monetary': monetary_factor,
                'satisfaction': satisfaction_factor
            },
            'recommendations': self._get_churn_prevention_recommendations(churn_risk)
        }
    
    def _calculate_recency_risk_factor(self, customer: Customer) -> float:
        """Calculate recency-based churn risk factor"""
        last_interaction = CustomerInteraction.objects.filter(
            customer=customer
        ).order_by('-interaction_date').first()
        
        if not last_interaction:
            return 1.0  # High risk
        
        days_since_interaction = (timezone.now().date() - last_interaction.interaction_date).days
        
        if days_since_interaction <= 30:
            return 0.1
        elif days_since_interaction <= 60:
            return 0.3
        elif days_since_interaction <= 90:
            return 0.5
        elif days_since_interaction <= 180:
            return 0.7
        else:
            return 1.0
    
    def _calculate_frequency_risk_factor(self, customer: Customer) -> float:
        """Calculate frequency-based churn risk factor"""
        # Count interactions in the last 90 days
        ninety_days_ago = timezone.now().date() - timedelta(days=90)
        
        interaction_count = CustomerInteraction.objects.filter(
            customer=customer,
            interaction_date__gte=ninety_days_ago
        ).count()
        
        if interaction_count >= 5:
            return 0.1
        elif interaction_count >= 3:
            return 0.3
        elif interaction_count >= 1:
            return 0.5
        else:
            return 1.0
    
    def _calculate_monetary_risk_factor(self, customer: Customer) -> float:
        """Calculate monetary-based churn risk factor"""
        # Calculate spending trend
        orders = SalesOrder.objects.filter(
            customer=customer,
            status='completed'
        ).order_by('order_date')
        
        if orders.count() < 2:
            return 0.5  # Not enough data
        
        # Compare recent spending to historical average
        recent_orders = orders.filter(order_date__gte=timezone.now().date() - timedelta(days=90))
        historical_orders = orders.filter(order_date__lt=timezone.now().date() - timedelta(days=90))
        
        recent_avg = recent_orders.aggregate(
            avg=Coalesce(Avg('total_amount'), Decimal('0.00'))
        )['avg'] or Decimal('0.00')
        
        historical_avg = historical_orders.aggregate(
            avg=Coalesce(Avg('total_amount'), Decimal('0.00'))
        )['avg'] or Decimal('0.00')
        
        if historical_avg > 0:
            spending_ratio = recent_avg / historical_avg
            if spending_ratio >= 1.0:
                return 0.1
            elif spending_ratio >= 0.8:
                return 0.3
            elif spending_ratio >= 0.5:
                return 0.5
            else:
                return 1.0
        
        return 0.5
    
    def _calculate_satisfaction_risk_factor(self, customer: Customer) -> float:
        """Calculate satisfaction-based churn risk factor"""
        # Analyze support tickets and interaction outcomes
        recent_tickets = SupportTicket.objects.filter(
            customer=customer,
            created_at__gte=timezone.now().date() - timedelta(days=90)
        )
        
        if recent_tickets.count() == 0:
            return 0.2  # No recent issues
        
        # Count unresolved or negative outcome tickets
        high_risk_tickets = recent_tickets.filter(
            Q(status='open') | Q(priority='high')
        ).count()
        
        if high_risk_tickets == 0:
            return 0.3
        elif high_risk_tickets <= 2:
            return 0.5
        else:
            return 1.0
    
    def _determine_risk_level(self, churn_risk: float) -> str:
        """Determine risk level based on churn risk score"""
        if churn_risk >= 0.7:
            return 'High'
        elif churn_risk >= 0.4:
            return 'Medium'
        else:
            return 'Low'
    
    def _get_churn_prevention_recommendations(self, churn_risk: float) -> List[str]:
        """Get recommendations for churn prevention"""
        recommendations = []
        
        if churn_risk >= 0.7:
            recommendations.extend([
                'Immediate outreach from account manager',
                'Special retention offer or discount',
                'Schedule satisfaction survey',
                'Review recent support interactions'
            ])
        elif churn_risk >= 0.4:
            recommendations.extend([
                'Send personalized engagement email',
                'Offer loyalty program benefits',
                'Check on recent satisfaction'
            ])
        else:
            recommendations.extend([
                'Continue regular engagement',
                'Monitor for changes in behavior'
            ])
        
        return recommendations
    
    def predict_next_purchase_date(self, customer_id: int) -> Dict:
        """Predict when a customer is likely to make their next purchase"""
        customer = Customer.objects.get(id=customer_id, company_id=self.company_id)
        
        orders = SalesOrder.objects.filter(
            customer=customer,
            status='completed'
        ).order_by('order_date')
        
        if orders.count() < 2:
            return {
                'predicted_date': None,
                'confidence': 'Low',
                'reason': 'Insufficient purchase history'
            }
        
        # Calculate average days between purchases
        order_dates = [order.order_date for order in orders]
        intervals = []
        
        for i in range(1, len(order_dates)):
            interval = (order_dates[i] - order_dates[i-1]).days
            intervals.append(interval)
        
        if not intervals:
            return {
                'predicted_date': None,
                'confidence': 'Low',
                'reason': 'Unable to calculate intervals'
            }
        
        avg_interval = sum(intervals) / len(intervals)
        
        # Predict next purchase date
        last_order_date = order_dates[-1]
        predicted_date = last_order_date + timedelta(days=int(avg_interval))
        
        # Calculate confidence based on consistency
        if len(intervals) >= 4:
            interval_variance = sum((x - avg_interval) ** 2 for x in intervals) / len(intervals)
            confidence = 'High' if interval_variance < avg_interval * 0.5 else 'Medium'
        else:
            confidence = 'Medium'
        
        return {
            'predicted_date': predicted_date.isoformat(),
            'confidence': confidence,
            'average_purchase_interval_days': int(avg_interval),
            'last_purchase_date': last_order_date.isoformat()
        }