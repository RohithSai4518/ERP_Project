"""
Unit Tests for Capital Asset Depreciation Schedules:
Validates Straight-Line monthly depreciation schedules, accumulated depreciation,
and salvage value carrying floors across asset lifecycles.
"""

import datetime
from decimal import Decimal
from django.test import TestCase
from apps.assets.models import AssetCategory, DepreciationMethod, Asset
from apps.assets.services import AssetService

class AssetDepreciationSchedulesTestCase(TestCase):
    def setUp(self):
        self.cat = AssetCategory.objects.create(
            name="Data Center Hardware", code="DC-HW", useful_life_years=5, depreciation_method=DepreciationMethod.STRAIGHT_LINE
        )
        self.asset = Asset.objects.create(
            asset_code="AST-DEP-01",
            name="Core SAN Storage Rack",
            category=self.cat,
            purchase_date=datetime.date(2023, 1, 1),
            purchase_cost=Decimal('60000.00'),
            salvage_value=Decimal('6000.00'),
            current_book_value=Decimal('60000.00'),
            status="assigned"
        )

    def test_straight_line_depreciation_schedule_computation(self):
        # Depreciable base = 60,000 - 6,000 = 54,000 over 5 years (60 months)
        # Monthly depreciation = 54,000 / 60 = $900.00 / month
        schedule = AssetService.generate_depreciation_schedule(self.asset)
        self.assertEqual(len(schedule), 5) # 5 years
        
        for yr_entry in schedule:
            self.assertEqual(yr_entry['annual_depreciation'], Decimal('10800.00')) # 12 * $900 = $10,800 / yr

        # Final ending book value at year 5 must equal salvage value ($6,000)
        self.assertEqual(schedule[-1]['ending_book_value'], Decimal('6000.00'))
