"""
Nexus ERP - Financial Ratios & Enterprise Health Analytics
Computes advanced Liquidity, Profitability, Solvency, and Working Capital Efficiency ratios.
"""

from decimal import Decimal
from apps.organization.models import Company
from .models import Account, AccountType, AccountSubtype
from .services import DoubleEntryEngine

class FinancialRatiosEngine:
    """
    Precision financial analytics engine computing executive performance ratios
    based on GAAP / IFRS standards from the general ledger.
    """

    @classmethod
    def compute_all_ratios(cls, company: Company) -> dict:
        """
        Computes all financial ratios for a given company entity.
        """
        pnl = DoubleEntryEngine.get_income_statement(company)
        bs = DoubleEntryEngine.get_balance_sheet(company)

        # Totals
        total_revenue = pnl['total_revenue']
        gross_profit = pnl['gross_profit']
        total_opex = pnl['total_expenses']
        net_income = pnl['net_income']

        total_assets = bs['total_assets']
        total_liabilities = bs['total_liabilities']
        total_equity = bs['total_equity']

        # Extract specific account classifications
        accounts = Account.objects.filter(company=company, is_active=True)

        cash_and_equiv = sum((a.net_balance for a in accounts if a.subtype == AccountSubtype.CASH_BANK), Decimal('0.00'))
        ar_balance = sum((a.net_balance for a in accounts if a.subtype == AccountSubtype.ACCOUNTS_RECEIVABLE), Decimal('0.00'))
        inventory_val = sum((a.net_balance for a in accounts if a.subtype == AccountSubtype.INVENTORY), Decimal('0.00'))
        ap_balance = sum((a.net_balance for a in accounts if a.subtype == AccountSubtype.ACCOUNTS_PAYABLE), Decimal('0.00'))
        
        current_assets = cash_and_equiv + ar_balance + inventory_val
        current_liabilities = ap_balance

        # 1. LIQUIDITY RATIOS
        current_ratio = (current_assets / current_liabilities).quantize(Decimal('0.01')) if current_liabilities > 0 else Decimal('1.00')
        quick_ratio = ((cash_and_equiv + ar_balance) / current_liabilities).quantize(Decimal('0.01')) if current_liabilities > 0 else Decimal('1.00')
        cash_ratio = (cash_and_equiv / current_liabilities).quantize(Decimal('0.01')) if current_liabilities > 0 else Decimal('1.00')

        # 2. PROFITABILITY RATIOS
        gross_margin_pct = ((gross_profit / total_revenue) * Decimal('100.0')).quantize(Decimal('0.01')) if total_revenue > 0 else Decimal('0.00')
        operating_margin_pct = (((gross_profit - total_opex) / total_revenue) * Decimal('100.0')).quantize(Decimal('0.01')) if total_revenue > 0 else Decimal('0.00')
        net_profit_margin_pct = ((net_income / total_revenue) * Decimal('100.0')).quantize(Decimal('0.01')) if total_revenue > 0 else Decimal('0.00')
        roa_pct = ((net_income / total_assets) * Decimal('100.0')).quantize(Decimal('0.01')) if total_assets > 0 else Decimal('0.00')
        roe_pct = ((net_income / total_equity) * Decimal('100.0')).quantize(Decimal('0.01')) if total_equity > 0 else Decimal('0.00')

        # 3. SOLVENCY / LEVERAGE RATIOS
        debt_to_equity = (total_liabilities / total_equity).quantize(Decimal('0.01')) if total_equity > 0 else Decimal('0.00')
        debt_to_assets = (total_liabilities / total_assets).quantize(Decimal('0.01')) if total_assets > 0 else Decimal('0.00')

        # 4. WORKING CAPITAL & EFFICIENCY
        working_capital = current_assets - current_liabilities
        inventory_turnover = (pnl['total_cogs'] / inventory_val).quantize(Decimal('0.01')) if inventory_val > 0 else Decimal('0.00')
        dso_days = int((ar_balance / total_revenue) * Decimal('365.0')) if total_revenue > 0 else 0
        dpo_days = int((ap_balance / pnl['total_cogs']) * Decimal('365.0')) if pnl['total_cogs'] > 0 else 0
        dsi_days = int(Decimal('365.0') / inventory_turnover) if inventory_turnover > 0 else 0
        ccc_days = dso_days + dsi_days - dpo_days

        return {
            'liquidity': {
                'current_ratio': current_ratio,
                'quick_ratio': quick_ratio,
                'cash_ratio': cash_ratio,
                'working_capital': working_capital,
            },
            'profitability': {
                'gross_margin_percent': gross_margin_pct,
                'operating_margin_percent': operating_margin_pct,
                'net_profit_margin_percent': net_profit_margin_pct,
                'return_on_assets_percent': roa_pct,
                'return_on_equity_percent': roe_pct,
            },
            'solvency': {
                'debt_to_equity_ratio': debt_to_equity,
                'debt_to_assets_ratio': debt_to_assets,
            },
            'efficiency': {
                'inventory_turnover': inventory_turnover,
                'days_sales_outstanding': dso_days,
                'days_inventory_outstanding': dsi_days,
                'days_payable_outstanding': dpo_days,
                'cash_conversion_cycle_days': ccc_days,
            }
        }
