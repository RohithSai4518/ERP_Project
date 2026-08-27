"""
Unit Tests for apps.assets.impairment:
Tests Fixed Asset Impairment Testing and Capital Gain/Loss on Asset Disposals.
"""

import datetime
from decimal import Decimal
from django.test import TestCase
from apps.assets.models import AssetCategory, DepreciationMethod, Asset
from apps.assets.impairment import AssetImpairmentEngine

class AssetImpairmentTestCase(TestCase):
    def setUp(self):
        self.cat = AssetCategory.objects.create(
            name="Servers", code="SRV", useful_life_years=5, depreciation_method=DepreciationMethod.STRAIGHT_LINE
        )
        self.asset = Asset.objects.create(
            asset_code="AST-IMP-01",
            name="Datacenter Storage Blade",
            category=self.cat,
            purchase_date=datetime.date(2023, 1, 1),
            purchase_cost=Decimal('10000.00'),
            current_book_value=Decimal('6000.00'),
            status="in_storage"
        )

    def test_impairment_loss_calculation(self):
        # Recoverable fair market value dropped to $4,500 (< Carrying value $6,000)
        # Impairment loss = $1,500
        res = AssetImpairmentEngine.test_asset_impairment(self.asset, recoverable_fair_value=Decimal('4500.00'))
        self.assertTrue(res['is_impaired'])
        self.assertEqual(res['impairment_loss_amount'], Decimal('1500.00'))
        self.assertEqual(res['adjusted_book_value'], Decimal('4500.00'))

    def test_disposal_capital_gain(self):
        # Sold for $7,000 (> Carrying value $6,000) -> Gain = $1,000
        res = AssetImpairmentEngine.calculate_disposal_gain_or_loss(self.asset, sale_proceeds=Decimal('7000.00'))
        self.assertTrue(res['is_gain'])
        self.assertEqual(res['gain_loss_amount'], Decimal('1000.00'))
        self.assertEqual(res['status'], 'CAPITAL_GAIN')
