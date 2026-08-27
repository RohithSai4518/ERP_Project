"""
Unit Tests for apps.procurement.rfq_engine:
Tests Multi-Criteria Supplier Tender Bid evaluations, normalized scores, and winner recommendations.
"""

from decimal import Decimal
from django.test import TestCase
from apps.organization.models import Currency
from apps.products.models import ProductCategory, UnitOfMeasure, Product
from apps.procurement.models import SupplierCategory, Supplier
from apps.procurement.rfq_engine import RFQComparisonEngine, SupplierBid

class RFQEngineTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.cat = ProductCategory.objects.create(name="Cables", code="CAT-CAB")
        self.uom = UnitOfMeasure.objects.create(name="Each", code="UOM-EA", symbol="ea")
        self.product = Product.objects.create(sku="SKU-CAB-01", name="Fiber Cable", category=self.cat, uom=self.uom, cost_price=Decimal('20.00'), selling_price=Decimal('40.00'))

        self.scat = SupplierCategory.objects.create(name="Cables OEM", code="SUP-CAB")
        self.sup1 = Supplier.objects.create(supplier_code="VEND-A", name="Supplier A", category=self.scat, rating_score=Decimal('4.80'), currency=self.usd)
        self.sup2 = Supplier.objects.create(supplier_code="VEND-B", name="Supplier B", category=self.scat, rating_score=Decimal('3.50'), currency=self.usd)

    def test_rfq_bids_evaluation(self):
        # Bid 1: $18.00 / unit, 5 days lead time, 4.8 rating
        # Bid 2: $25.00 / unit, 14 days lead time, 3.5 rating
        bids = [
            SupplierBid(supplier=self.sup1, quoted_unit_price=Decimal('18.00'), lead_time_days=5, payment_terms_days=30),
            SupplierBid(supplier=self.sup2, quoted_unit_price=Decimal('25.00'), lead_time_days=14, payment_terms_days=30),
        ]

        res = RFQComparisonEngine.evaluate_rfq_bids(self.product, quantity=Decimal('100.00'), bids=bids)
        self.assertEqual(res['total_bids_evaluated'], 2)
        # Supplier A should be the clear winner
        self.assertEqual(res['recommended_winner']['supplier_code'], "VEND-A")
        self.assertGreater(
            res['recommended_winner']['composite_score'],
            res['bid_rankings'][1]['composite_score']
        )
