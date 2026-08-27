"""
Unit Tests for apps.inventory.lot_expiry:
Tests Expiration date monitoring and FEFO (First-Expired, First-Out) stock allocation.
"""

import datetime
from decimal import Decimal
from django.test import TestCase
from apps.organization.models import Company, Branch, Currency
from apps.products.models import ProductCategory, UnitOfMeasure, Product
from apps.inventory.models import Warehouse, StockLevel, StockValuationLayer
from apps.inventory.lot_expiry import LotExpiryEngine

class LotExpiryTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)
        self.branch = Branch.objects.create(company=self.company, name="HQ", code="BR-01", city="NY", country="USA")
        self.wh = Warehouse.objects.create(company=self.company, branch=self.branch, name="Main Hub", code="WH-01")

        self.cat = ProductCategory.objects.create(name="Reagents", code="CAT-REA")
        self.uom = UnitOfMeasure.objects.create(name="Bottle", code="UOM-BTL", symbol="btl")
        self.product = Product.objects.create(
            sku="SKU-REA-01",
            name="Lab Reagent Solution",
            category=self.cat,
            uom=self.uom,
            cost_price=Decimal('50.00'),
            selling_price=Decimal('120.00'),
            status="active"
        )

        self.stock_level = StockLevel.objects.create(
            warehouse=self.wh,
            product=self.product,
            quantity_on_hand=Decimal('15.00')
        )

        today = datetime.date.today()
        # Layer 1 expires in 30 days (5 units)
        self.l1 = StockValuationLayer.objects.create(
            stock_level=self.stock_level,
            batch_number="LOT-EARLY",
            initial_quantity=Decimal('5.00'),
            remaining_quantity=Decimal('5.00'),
            unit_cost=Decimal('50.00'),
            expiration_date=today + datetime.timedelta(days=30)
        )
        # Layer 2 expires in 90 days (10 units)
        self.l2 = StockValuationLayer.objects.create(
            stock_level=self.stock_level,
            batch_number="LOT-LATER",
            initial_quantity=Decimal('10.00'),
            remaining_quantity=Decimal('10.00'),
            unit_cost=Decimal('50.00'),
            expiration_date=today + datetime.timedelta(days=90)
        )

    def test_get_expiring_lots_filter(self):
        expiring = LotExpiryEngine.get_expiring_lots(days_threshold=45)
        # Only LOT-EARLY should match (30 <= 45)
        self.assertEqual(len(expiring), 1)
        self.assertEqual(expiring[0]['batch_number'], "LOT-EARLY")

    def test_fefo_allocation_priority(self):
        # Request 7 units: should take 5 from LOT-EARLY and 2 from LOT-LATER
        allocated = LotExpiryEngine.allocate_fefo_lots(self.stock_level, requested_quantity=Decimal('7.00'))
        self.assertEqual(len(allocated), 2)
        self.assertEqual(allocated[0][0].batch_number, "LOT-EARLY")
        self.assertEqual(allocated[0][1], Decimal('5.00'))
        self.assertEqual(allocated[1][0].batch_number, "LOT-LATER")
        self.assertEqual(allocated[1][1], Decimal('2.00'))
