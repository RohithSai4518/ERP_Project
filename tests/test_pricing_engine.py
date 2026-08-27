"""
Unit Tests for apps.sales.pricing_engine:
Tests Volume Tier Pricing, Customer Category Discounts, and Profit Margin Guardrails.
"""

from decimal import Decimal
from django.test import TestCase
from apps.organization.models import Currency
from apps.products.models import ProductCategory, UnitOfMeasure, Product, ProductTierPricing
from apps.crm.models import CustomerCategory, Customer
from apps.sales.pricing_engine import DynamicPricingEngine

class DynamicPricingTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.cat = ProductCategory.objects.create(name="Networking", code="CAT-NET")
        self.uom = UnitOfMeasure.objects.create(name="Each", code="UOM-EA", symbol="ea")
        
        self.product = Product.objects.create(
            sku="SKU-ROUTER-10",
            name="Core Router",
            category=self.cat,
            uom=self.uom,
            cost_price=Decimal('1000.00'),
            selling_price=Decimal('2000.00')
        )
        # Volume tier: 10+ units @ $1800
        ProductTierPricing.objects.create(
            product=self.product,
            min_quantity=Decimal('10.00'),
            unit_price=Decimal('1800.00')
        )

        self.cust_cat = CustomerCategory.objects.create(name="VIP", code="VIP", discount_percentage=Decimal('10.00'))
        self.customer = Customer.objects.create(
            customer_code="CUST-VIP-01",
            name="Global Telecom",
            category=self.cust_cat,
            currency=self.usd
        )

    def test_pricing_calculation_with_volume_and_customer_discount(self):
        # Buying 10 units: Tier price = $1800, VIP discount 10% -> Final unit price = $1620
        res = DynamicPricingEngine.calculate_unit_price(self.product, self.customer, quantity=Decimal('10.00'))
        self.assertEqual(res['applied_tier_price'], Decimal('1800.00'))
        self.assertEqual(res['final_unit_price'], Decimal('1620.00'))
        self.assertEqual(res['total_line_amount'], Decimal('16200.00'))
        self.assertFalse(res['margin_floor_warning'])
