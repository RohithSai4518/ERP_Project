"""
Unit Tests for apps.procurement.vendor_rating:
Tests Supplier OTIF (On-Time In-Full) Scorecards and Quality Rating calculations.
"""

from decimal import Decimal
from django.test import TestCase
from apps.organization.models import Currency
from apps.procurement.models import SupplierCategory, Supplier
from apps.procurement.vendor_rating import VendorRatingEngine

class VendorRatingTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.cat = SupplierCategory.objects.create(name="OEM", code="SUP-OEM")
        self.supplier = Supplier.objects.create(
            supplier_code="VEND-SCORE-01",
            name="Apex Precision Components",
            category=self.cat,
            rating_score=Decimal('4.50'),
            currency=self.usd
        )

    def test_vendor_scorecard_calculation(self):
        card = VendorRatingEngine.calculate_supplier_scorecard(self.supplier)
        self.assertEqual(card['supplier_code'], "VEND-SCORE-01")
        self.assertIn('otif_percentage', card)
        self.assertIn('grade', card)
