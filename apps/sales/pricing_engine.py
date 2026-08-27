"""
Nexus ERP - Dynamic Pricing & Volume Discount Rule Engine
Calculates tiered quantity discounts, customer category concessions,
promotional discounts, and minimum profit margin guardrails.
"""

from decimal import Decimal
from apps.crm.models import Customer
from apps.products.models import Product, ProductTierPricing

class DynamicPricingEngine:
    """
    Calculates final negotiated sales prices based on customer account tier,
    volume quantities, and profit margin floor constraints.
    """

    MIN_PROFIT_MARGIN_PERCENT = Decimal('15.00')  # Hard stop margin floor

    @classmethod
    def calculate_unit_price(cls, product: Product, customer: Customer, quantity: Decimal) -> dict:
        """
        Calculates optimized unit selling price considering:
        1. Base Product Selling Price
        2. Customer Category Discount
        3. Volume Tier Breakpoints
        4. Minimum Margin Validation
        """
        base_price = product.selling_price
        cost_price = product.cost_price

        # Check volume tier pricing
        tier = ProductTierPricing.objects.filter(
            product=product,
            min_quantity__lte=quantity
        ).order_by('-min_quantity').first()

        active_price = tier.unit_price if tier else base_price

        # Apply customer category discount
        cat_discount_pct = customer.category.discount_percentage if (customer.category and customer.category.discount_percentage) else Decimal('0.00')
        if cat_discount_pct > Decimal('0.00'):
            discount_amount = (active_price * (cat_discount_pct / Decimal('100.0'))).quantize(Decimal('0.01'))
            final_unit_price = active_price - discount_amount
        else:
            final_unit_price = active_price

        # Margin Guardrail Verification
        profit_margin = final_unit_price - cost_price
        margin_pct = ((profit_margin / final_unit_price) * Decimal('100.0')).quantize(Decimal('0.01')) if final_unit_price > 0 else Decimal('0.00')

        margin_warning = False
        if margin_pct < cls.MIN_PROFIT_MARGIN_PERCENT:
            margin_warning = True

        total_line_amount = (final_unit_price * quantity).quantize(Decimal('0.01'))

        return {
            'sku': product.sku,
            'base_selling_price': base_price,
            'cost_price': cost_price,
            'applied_tier_price': active_price,
            'customer_discount_percent': cat_discount_pct,
            'final_unit_price': final_unit_price,
            'quantity': quantity,
            'total_line_amount': total_line_amount,
            'profit_margin_amount': profit_margin,
            'profit_margin_percent': margin_pct,
            'margin_floor_warning': margin_warning
        }
