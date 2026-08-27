"""
Unit Tests for apps.assets.lifecycle_cost:
Tests Total Cost of Ownership (TCO) and Lifecycle Replacement Boundaries.
"""

import datetime
from decimal import Decimal
from django.test import TestCase
from apps.assets.models import AssetCategory, DepreciationMethod, Asset, AssetMaintenance
from apps.assets.lifecycle_cost import AssetLifecycleOptimizer

class LifecycleCostTestCase(TestCase):
    def setUp(self):
        self.cat = AssetCategory.objects.create(name="Forklifts", code="FL", useful_life_years=7, depreciation_method=DepreciationMethod.STRAIGHT_LINE)
        self.asset = Asset.objects.create(
            asset_code="AST-TCO-01",
            name="Warehouse Electric Forklift",
            category=self.cat,
            purchase_date=datetime.date(2020, 1, 1),
            purchase_cost=Decimal('30000.00'),
            salvage_value=Decimal('3000.00'),
            current_book_value=Decimal('10000.00'),
            status="in_storage"
        )
        # Log $16,000 in repairs (>50% of acquisition cost)
        AssetMaintenance.objects.create(
            asset=self.asset, service_date=datetime.date(2025, 6, 1), cost=Decimal('16000.00'),
            maintenance_type="corrective", description="Hydraulic overhaul"
        )

    def test_tco_calculation_and_replacement_recommendation(self):
        # TCO = 30k acq + 16k maint - 3k salvage = $43,000
        tco = AssetLifecycleOptimizer.calculate_tco(self.asset, estimated_operating_hours=10000)
        self.assertEqual(tco['total_cost_of_ownership'], Decimal('43000.00'))
        self.assertEqual(tco['cost_per_operating_hour'], Decimal('4.30'))
        self.assertTrue(tco['is_replacement_recommended'])
