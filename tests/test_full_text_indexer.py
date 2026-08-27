"""
Unit Tests for apps.core.search.full_text_indexer:
Tests Cross-Module Global Search, Entity Matching, and Ranking.
"""

from decimal import Decimal
from django.test import TestCase
from apps.organization.models import Currency
from apps.products.models import ProductCategory, UnitOfMeasure, Product
from apps.crm.models import CustomerCategory, Customer
from apps.core.search.full_text_indexer import GlobalSearchIndexer

class GlobalSearchTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.cat = ProductCategory.objects.create(name="Networking", code="CAT-NET")
        self.uom = UnitOfMeasure.objects.create(name="Each", code="UOM-EA", symbol="ea")

        self.p1 = Product.objects.create(sku="SKU-OMNISWITCH-48", name="Omni Gigabit Switch", category=self.cat, uom=self.uom, cost_price=Decimal('500.00'), selling_price=Decimal('900.00'))
        self.cust_cat = CustomerCategory.objects.create(name="Enterprise", code="ENT")
        self.c1 = Customer.objects.create(customer_code="CUST-OMNI-01", name="Omni Global Logistics", category=self.cust_cat, currency=self.usd)

    def test_omnisearch_returns_matched_entities(self):
        # Search for "omni" -> should return both the customer and the product
        results = GlobalSearchIndexer.execute_omnisearch("omni", top_k=5)
        self.assertGreaterEqual(len(results), 2)
        entity_types = {r['entity_type'] for r in results}
        self.assertIn('Product', entity_types)
        self.assertIn('Customer', entity_types)
