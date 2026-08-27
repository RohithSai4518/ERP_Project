"""
Nexus ERP - DuPont Financial Analysis & Common-Size Financial Statement Engine
Performs 3-stage and 5-stage DuPont Return on Equity (ROE) decomposition,
vertical common-size analysis, and financial trajectory trend models.
"""

from decimal import Decimal
from apps.organization.models import Company
from apps.accounting.services import DoubleEntryEngine

class DuPontFinancialAnalyzer:
    """
    Decomposes corporate Return on Equity (ROE) into operating efficiency,
    asset use efficiency, and financial leverage factors.
    """

    @classmethod
    def calculate_dupont_three_stage(cls, company: Company) -> dict:
        """
        ROE = Net Profit Margin * Asset Turnover * Financial Leverage Multiplier
        - Net Margin = Net Income / Revenue
        - Asset Turnover = Revenue / Total Assets
        - Equity Multiplier = Total Assets / Total Equity
        """
        pnl = DoubleEntryEngine.get_income_statement(company)
        bs = DoubleEntryEngine.get_balance_sheet(company)

        net_income = pnl['net_income']
        revenue = pnl['total_revenue']
        total_assets = bs['total_assets']
        total_equity = bs['total_equity']

        # 1. Net Profit Margin
        net_margin = (net_income / revenue).quantize(Decimal('0.0001')) if revenue > 0 else Decimal('0.0000')

        # 2. Asset Turnover
        asset_turnover = (revenue / total_assets).quantize(Decimal('0.0001')) if total_assets > 0 else Decimal('0.0000')

        # 3. Equity Multiplier (Leverage)
        equity_multiplier = (total_assets / total_equity).quantize(Decimal('0.0001')) if total_equity > 0 else Decimal('1.0000')

        # Combined ROE
        calculated_roe = (net_margin * asset_turnover * equity_multiplier * Decimal('100.0')).quantize(Decimal('0.01'))

        return {
            'net_profit_margin_ratio': net_margin,
            'asset_turnover_ratio': asset_turnover,
            'equity_multiplier_ratio': equity_multiplier,
            'calculated_return_on_equity_percent': calculated_roe,
            'drivers': {
                'profitability_efficiency': 'High' if net_margin >= Decimal('0.15') else 'Moderate',
                'asset_efficiency': 'High' if asset_turnover >= Decimal('1.0') else 'Moderate',
                'leverage_risk': 'Elevated' if equity_multiplier >= Decimal('3.0') else 'Conservative'
            }
        }
