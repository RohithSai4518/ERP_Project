"""
Nexus ERP - Fixed Asset Impairment Testing & Disposal Valuation Engine
Calculates carrying value impairment losses, fair value write-downs,
and net capital gain/loss on physical asset retirements.
"""

from decimal import Decimal
from .models import Asset

class AssetImpairmentEngine:
    """
    IAS 36 compliant asset impairment testing and disposal accounting engine.
    """

    @classmethod
    def test_asset_impairment(cls, asset: Asset, recoverable_fair_value: Decimal) -> dict:
        """
        Tests whether an asset's carrying book value exceeds its recoverable fair market value.
        Impairment Loss = Carrying Value - Recoverable Value (if Carrying Value > Recoverable Value)
        """
        carrying_value = asset.current_book_value

        if recoverable_fair_value < carrying_value:
            impairment_loss = (carrying_value - recoverable_fair_value).quantize(Decimal('0.01'))
            is_impaired = True
            recommended_new_book_value = recoverable_fair_value
        else:
            impairment_loss = Decimal('0.00')
            is_impaired = False
            recommended_new_book_value = carrying_value

        return {
            'asset_code': asset.asset_code,
            'asset_name': asset.name,
            'original_cost': asset.purchase_cost,
            'carrying_book_value': carrying_value,
            'recoverable_fair_value': recoverable_fair_value,
            'is_impaired': is_impaired,
            'impairment_loss_amount': impairment_loss,
            'adjusted_book_value': recommended_new_book_value
        }

    @classmethod
    def calculate_disposal_gain_or_loss(cls, asset: Asset, sale_proceeds: Decimal) -> dict:
        """
        Computes capital gain or loss upon asset retirement or sale to third party:
        Gain / (Loss) = Net Proceeds - Carrying Book Value
        """
        carrying_val = asset.current_book_value
        net_delta = (sale_proceeds - carrying_val).quantize(Decimal('0.01'))

        is_gain = (net_delta > Decimal('0.00'))
        status = 'CAPITAL_GAIN' if is_gain else ('CAPITAL_LOSS' if net_delta < Decimal('0.00') else 'BREAK_EVEN')

        return {
            'asset_code': asset.asset_code,
            'carrying_value': carrying_val,
            'sale_proceeds': sale_proceeds,
            'gain_loss_amount': abs(net_delta),
            'status': status,
            'is_gain': is_gain
        }
