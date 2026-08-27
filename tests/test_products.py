"""
Unit Tests for apps.products:
Categories, Brands, Units of Measure (UOM), Products, Tier Pricing, and Barcodes.
"""

from decimal import Decimal
from django.test import TestCase
from apps.products.models import ProductCategory, UnitOfMeasure, Brand, Product, ProductVariant, ProductTierPricing

class ProductsTestCase(TestCase):
    def setUp(self):
        self.cat = ProductCategory.objects.create(name="Servers", code="CAT-SRV")
        self.uom = UnitOfMeasure.objects.create(name="Each", code="UOM-EA", symbol="ea")
        self.brand = Brand.objects.create(name="Supermicro")
        
        self.product = Product.objects.create(
            sku="SKU-SRV-01",
            name="Supermicro 4U Storage Server",
            category=self.cat,
            uom=self.uom,
            brand=self.brand,
            cost_price=Decimal('3500.00'),
            selling_price=Decimal('5800.00'),
            barcode="9876543210123",
            status="active"
        )

    def test_product_margin_calculation(self):
        margin = self.product.selling_price - self.product.cost_price
        self.assertEqual(margin, Decimal('2300.00'))
        margin_pct = ((margin / self.product.selling_price) * Decimal('100.0')).quantize(Decimal('0.01'))
        self.assertAlmostEqual(float(margin_pct), 39.66, places=1)

    def test_tier_pricing(self):
        tier = ProductTierPricing.objects.create(
            product=self.product,
            min_quantity=Decimal('5.00'),
            unit_price=Decimal('5200.00')
        )
        self.assertEqual(tier.min_quantity, Decimal('5.00'))
        self.assertEqual(tier.unit_price, Decimal('5200.00'))
