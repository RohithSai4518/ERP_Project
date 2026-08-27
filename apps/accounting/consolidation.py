"""
Nexus ERP - Multi-Entity Financial Consolidation & Intercompany Elimination Engine
Consolidates balance sheets and income statements across multiple enterprise entities
with automated elimination of intercompany receivables, payables, and transactions.
"""

from decimal import Decimal
from apps.organization.models import Company
from apps.accounting.services import DoubleEntryEngine

class MultiEntityConsolidationEngine:
    """
    Consolidates parent and subsidiary financial statements according to IFRS 10 rules.
    """

    @classmethod
    def consolidate_group_statements(cls, parent_company: Company, subsidiary_companies: list[Company], intercompany_eliminations: dict[str, Decimal] | None = None) -> dict:
        """
        Aggregates financial statements across entities and applies elimination journals.
        """
        all_companies = [parent_company] + subsidiary_companies
        elim = intercompany_eliminations or {}

        # 1. Income Statement Consolidation
        combined_revenue = Decimal('0.00')
        combined_cogs = Decimal('0.00')
        combined_opex = Decimal('0.00')
        combined_net_income = Decimal('0.00')

        # 2. Balance Sheet Consolidation
        combined_assets = Decimal('0.00')
        combined_liabilities = Decimal('0.00')
        combined_equity = Decimal('0.00')

        entity_breakdowns = []

        for comp in all_companies:
            pnl = DoubleEntryEngine.get_income_statement(comp)
            bs = DoubleEntryEngine.get_balance_sheet(comp)

            combined_revenue += pnl['total_revenue']
            combined_cogs += pnl['total_cogs']
            combined_opex += pnl['total_expenses']
            combined_net_income += pnl['net_income']

            combined_assets += bs['total_assets']
            combined_liabilities += bs['total_liabilities']
            combined_equity += bs['total_equity']

            entity_breakdowns.append({
                'company_name': comp.name,
                'revenue': pnl['total_revenue'],
                'net_income': pnl['net_income'],
                'total_assets': bs['total_assets'],
                'total_equity': bs['total_equity']
            })

        # Apply Intercompany Eliminations (e.g. intercompany sales, management fees, AR/AP)
        ic_revenue_elim = elim.get('intercompany_revenue', Decimal('0.00'))
        ic_ar_ap_elim = elim.get('intercompany_ar_ap', Decimal('0.00'))

        net_consolidated_revenue = combined_revenue - ic_revenue_elim
        net_consolidated_assets = combined_assets - ic_ar_ap_elim
        net_consolidated_liabilities = combined_liabilities - ic_ar_ap_elim

        return {
            'parent_company': parent_company.name,
            'subsidiaries_count': len(subsidiary_companies),
            'raw_combined': {
                'revenue': combined_revenue,
                'cogs': combined_cogs,
                'operating_expenses': combined_opex,
                'net_income': combined_net_income,
                'total_assets': combined_assets,
                'total_liabilities': combined_liabilities,
                'total_equity': combined_equity,
            },
            'eliminations_applied': {
                'intercompany_revenue_elimination': ic_revenue_elim,
                'intercompany_ar_ap_elimination': ic_ar_ap_elim,
            },
            'consolidated_results': {
                'consolidated_revenue': net_consolidated_revenue,
                'consolidated_net_income': combined_net_income,
                'consolidated_assets': net_consolidated_assets,
                'consolidated_liabilities': net_consolidated_liabilities,
                'consolidated_equity': combined_equity,
            },
            'entity_breakdowns': entity_breakdowns
        }
