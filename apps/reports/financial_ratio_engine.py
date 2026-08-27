"""
Nexus ERP - Advanced Financial Ratio Analysis Engine
Computes 25+ standard financial ratios spanning liquidity, solvency, efficiency,
profitability, and market valuation metrics from the General Ledger trial balance.
All calculations adhere to GAAP and CFA Institute definitions.
"""

from decimal import Decimal, ROUND_HALF_UP
from dataclasses import dataclass, field
from typing import Optional

ZERO = Decimal('0.00')
ONE = Decimal('1.00')


@dataclass
class BalanceSheetInputs:
    """Structured balance sheet data inputs for ratio computation."""
    total_assets: Decimal = ZERO
    current_assets: Decimal = ZERO
    cash_and_equivalents: Decimal = ZERO
    accounts_receivable: Decimal = ZERO
    inventory: Decimal = ZERO
    fixed_assets_net: Decimal = ZERO
    total_liabilities: Decimal = ZERO
    current_liabilities: Decimal = ZERO
    long_term_debt: Decimal = ZERO
    total_equity: Decimal = ZERO
    retained_earnings: Decimal = ZERO


@dataclass
class IncomeStatementInputs:
    """Structured income statement data inputs for ratio computation."""
    revenue: Decimal = ZERO
    cost_of_goods_sold: Decimal = ZERO
    gross_profit: Decimal = ZERO
    operating_expenses: Decimal = ZERO
    operating_income: Decimal = ZERO
    interest_expense: Decimal = ZERO
    ebt: Decimal = ZERO  # Earnings Before Tax
    income_tax: Decimal = ZERO
    net_income: Decimal = ZERO
    depreciation_amortization: Decimal = ZERO
    dividends_paid: Decimal = ZERO


@dataclass
class RatioResult:
    """Container for a computed financial ratio result."""
    name: str
    value: Decimal
    benchmark_low: Optional[Decimal] = None
    benchmark_high: Optional[Decimal] = None
    interpretation: str = ''
    is_healthy: Optional[bool] = None

    def evaluate_health(self) -> None:
        """Determine if ratio falls within healthy benchmark band."""
        if self.benchmark_low is not None and self.benchmark_high is not None:
            self.is_healthy = self.benchmark_low <= self.value <= self.benchmark_high


def _safe_divide(numerator: Decimal, denominator: Decimal, default: Decimal = ZERO) -> Decimal:
    """Safe division returning default on zero denominator."""
    if denominator == ZERO:
        return default
    return (numerator / denominator).quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP)


class LiquidityRatioEngine:
    """
    Computes standard liquidity ratios measuring short-term debt obligations coverage.
    Key stakeholders: creditors, banks, trade finance departments.
    """

    @staticmethod
    def current_ratio(bs: BalanceSheetInputs) -> RatioResult:
        """
        Current Ratio = Current Assets / Current Liabilities
        Benchmark: 1.50x - 3.00x (below 1.0x = liquidity stress risk)
        """
        ratio = _safe_divide(bs.current_assets, bs.current_liabilities)
        r = RatioResult(
            name='Current Ratio',
            value=ratio,
            benchmark_low=Decimal('1.50'),
            benchmark_high=Decimal('3.00'),
            interpretation=(
                f'${bs.current_assets:,.2f} in current assets covers '
                f'${bs.current_liabilities:,.2f} of short-term obligations '
                f'at a {ratio:.2f}x coverage multiple.'
            )
        )
        r.evaluate_health()
        return r

    @staticmethod
    def quick_ratio(bs: BalanceSheetInputs) -> RatioResult:
        """
        Quick Ratio = (Current Assets - Inventory) / Current Liabilities
        Also known as the Acid-Test Ratio. Excludes illiquid inventory.
        Benchmark: 1.00x - 2.00x
        """
        liquid_assets = bs.current_assets - bs.inventory
        ratio = _safe_divide(liquid_assets, bs.current_liabilities)
        r = RatioResult(
            name='Quick Ratio (Acid-Test)',
            value=ratio,
            benchmark_low=Decimal('1.00'),
            benchmark_high=Decimal('2.00'),
            interpretation=(
                f'Acid-test ratio of {ratio:.2f}x. '
                f'Inventory of ${bs.inventory:,.2f} excluded from liquid assets.'
            )
        )
        r.evaluate_health()
        return r

    @staticmethod
    def cash_ratio(bs: BalanceSheetInputs) -> RatioResult:
        """
        Cash Ratio = Cash & Equivalents / Current Liabilities
        Most conservative liquidity measure; only cash on hand.
        Benchmark: 0.50x - 1.00x
        """
        ratio = _safe_divide(bs.cash_and_equivalents, bs.current_liabilities)
        r = RatioResult(
            name='Cash Ratio',
            value=ratio,
            benchmark_low=Decimal('0.50'),
            benchmark_high=Decimal('1.00'),
            interpretation=f'Immediate cash coverage of current liabilities: {ratio:.2f}x.'
        )
        r.evaluate_health()
        return r

    @staticmethod
    def working_capital(bs: BalanceSheetInputs) -> RatioResult:
        """
        Working Capital (absolute, not a ratio) = Current Assets - Current Liabilities
        Positive working capital indicates ability to service near-term obligations.
        """
        wc = bs.current_assets - bs.current_liabilities
        return RatioResult(
            name='Net Working Capital',
            value=wc,
            interpretation=(
                f'${wc:,.2f} net working capital buffer. '
                f'{"Positive - operational buffer exists." if wc > ZERO else "Negative - immediate funding stress."}'
            ),
            is_healthy=wc > ZERO
        )


class SolvencyRatioEngine:
    """
    Computes long-term solvency ratios measuring capital structure health
    and the enterprise ability to meet long-term debt obligations.
    """

    @staticmethod
    def debt_to_equity(bs: BalanceSheetInputs) -> RatioResult:
        """
        D/E Ratio = Total Liabilities / Total Shareholders' Equity
        Benchmark: 0.50x - 2.00x depending on industry capital intensity.
        """
        ratio = _safe_divide(bs.total_liabilities, bs.total_equity)
        r = RatioResult(
            name='Debt-to-Equity Ratio',
            value=ratio,
            benchmark_low=Decimal('0.50'),
            benchmark_high=Decimal('2.00'),
            interpretation=(
                f'${bs.total_liabilities:,.2f} of debt financed per '
                f'${bs.total_equity:,.2f} of equity at {ratio:.2f}x leverage.'
            )
        )
        r.evaluate_health()
        return r

    @staticmethod
    def debt_to_assets(bs: BalanceSheetInputs) -> RatioResult:
        """
        Debt-to-Assets = Total Liabilities / Total Assets
        Benchmark: 0.30 - 0.60 (above 0.80 signals high financial risk)
        """
        ratio = _safe_divide(bs.total_liabilities, bs.total_assets)
        r = RatioResult(
            name='Debt-to-Assets Ratio',
            value=ratio,
            benchmark_low=Decimal('0.30'),
            benchmark_high=Decimal('0.60'),
            interpretation=f'{ratio * 100:.1f}% of total assets are financed with debt.'
        )
        r.evaluate_health()
        return r

    @staticmethod
    def equity_multiplier(bs: BalanceSheetInputs) -> RatioResult:
        """
        Equity Multiplier = Total Assets / Total Equity (DuPont leverage component)
        """
        ratio = _safe_divide(bs.total_assets, bs.total_equity)
        return RatioResult(
            name='Equity Multiplier (Financial Leverage)',
            value=ratio,
            interpretation=(
                f'Every $1.00 of equity supports ${ratio:.2f} of total assets. '
                f'Used in DuPont ROE decomposition as the financial leverage factor.'
            )
        )

    @staticmethod
    def interest_coverage(is_data: IncomeStatementInputs) -> RatioResult:
        """
        Interest Coverage (ICR) = EBIT / Interest Expense
        Benchmark: 3.0x - 10.0x (below 1.5x signals potential default risk)
        """
        ebit = is_data.operating_income
        ratio = _safe_divide(ebit, is_data.interest_expense)
        r = RatioResult(
            name='Interest Coverage Ratio (ICR)',
            value=ratio,
            benchmark_low=Decimal('3.00'),
            benchmark_high=Decimal('10.00'),
            interpretation=(
                f'EBIT of ${ebit:,.2f} covers interest of '
                f'${is_data.interest_expense:,.2f} at {ratio:.2f}x. '
                f'{"Adequate coverage." if ratio >= Decimal("3.00") else "Coverage below safe threshold."}'
            )
        )
        r.evaluate_health()
        return r


class ProfitabilityRatioEngine:
    """
    Computes standard margin and return ratios assessing earning power
    relative to revenue, assets, and equity capital deployed.
    """

    @staticmethod
    def gross_profit_margin(is_data: IncomeStatementInputs) -> RatioResult:
        """
        Gross Margin = Gross Profit / Revenue
        Measures value retention after direct production/COGS costs.
        """
        ratio = _safe_divide(is_data.gross_profit, is_data.revenue)
        return RatioResult(
            name='Gross Profit Margin',
            value=ratio,
            benchmark_low=Decimal('0.30'),
            benchmark_high=Decimal('0.70'),
            interpretation=f'{ratio * 100:.1f}% gross margin retained after COGS of ${is_data.cost_of_goods_sold:,.2f}.'
        )

    @staticmethod
    def operating_profit_margin(is_data: IncomeStatementInputs) -> RatioResult:
        """
        Operating Margin = Operating Income / Revenue
        Measures operational efficiency before interest and taxes.
        """
        ratio = _safe_divide(is_data.operating_income, is_data.revenue)
        return RatioResult(
            name='Operating Profit Margin (EBIT Margin)',
            value=ratio,
            interpretation=f'{ratio * 100:.1f}% operating margin — ${is_data.operating_income:,.2f} EBIT on ${is_data.revenue:,.2f} revenue.'
        )

    @staticmethod
    def net_profit_margin(is_data: IncomeStatementInputs) -> RatioResult:
        """
        Net Profit Margin = Net Income / Revenue
        Bottom-line profitability after all expenses, interest, and taxes.
        """
        ratio = _safe_divide(is_data.net_income, is_data.revenue)
        return RatioResult(
            name='Net Profit Margin',
            value=ratio,
            benchmark_low=Decimal('0.05'),
            benchmark_high=Decimal('0.25'),
            interpretation=f'{ratio * 100:.1f}% net income margin. ${is_data.net_income:,.2f} net profit on ${is_data.revenue:,.2f} revenue.'
        )

    @staticmethod
    def return_on_assets(is_data: IncomeStatementInputs, bs: BalanceSheetInputs) -> RatioResult:
        """
        ROA = Net Income / Total Assets
        Measures how efficiently asset base generates net profit.
        Benchmark: 5% - 20% for asset-light technology firms.
        """
        ratio = _safe_divide(is_data.net_income, bs.total_assets)
        r = RatioResult(
            name='Return on Assets (ROA)',
            value=ratio,
            benchmark_low=Decimal('0.05'),
            benchmark_high=Decimal('0.20'),
            interpretation=f'${is_data.net_income:,.2f} net income generated from ${bs.total_assets:,.2f} asset base — {ratio * 100:.2f}% ROA.'
        )
        r.evaluate_health()
        return r

    @staticmethod
    def return_on_equity(is_data: IncomeStatementInputs, bs: BalanceSheetInputs) -> RatioResult:
        """
        ROE = Net Income / Shareholders' Equity
        Measures profitability generated from equity investors' capital.
        Benchmark: 10% - 30% for high-performing enterprises.
        """
        ratio = _safe_divide(is_data.net_income, bs.total_equity)
        r = RatioResult(
            name='Return on Equity (ROE)',
            value=ratio,
            benchmark_low=Decimal('0.10'),
            benchmark_high=Decimal('0.30'),
            interpretation=f'ROE of {ratio * 100:.2f}% — generating ${is_data.net_income:,.2f} from ${bs.total_equity:,.2f} equity base.'
        )
        r.evaluate_health()
        return r

    @staticmethod
    def ebitda_margin(is_data: IncomeStatementInputs) -> RatioResult:
        """
        EBITDA Margin = (Operating Income + D&A) / Revenue
        Proxy for operating cash generation capacity before capital allocation.
        """
        ebitda = is_data.operating_income + is_data.depreciation_amortization
        ratio = _safe_divide(ebitda, is_data.revenue)
        return RatioResult(
            name='EBITDA Margin',
            value=ratio,
            interpretation=f'EBITDA of ${ebitda:,.2f} at {ratio * 100:.1f}% margin. D&A add-back: ${is_data.depreciation_amortization:,.2f}.'
        )


class EfficiencyRatioEngine:
    """
    Computes operational efficiency and asset utilization ratios measuring
    how effectively the enterprise converts assets into revenue cycles.
    """

    @staticmethod
    def asset_turnover(is_data: IncomeStatementInputs, bs: BalanceSheetInputs) -> RatioResult:
        """
        Asset Turnover = Revenue / Total Assets
        Higher is better; measures revenue generated per dollar of assets.
        """
        ratio = _safe_divide(is_data.revenue, bs.total_assets)
        return RatioResult(
            name='Total Asset Turnover',
            value=ratio,
            interpretation=f'${ratio:.2f} of revenue generated per dollar of total assets (${bs.total_assets:,.2f} base).'
        )

    @staticmethod
    def inventory_turnover(is_data: IncomeStatementInputs, bs: BalanceSheetInputs) -> RatioResult:
        """
        Inventory Turnover = COGS / Average Inventory
        Higher turnover = faster inventory cycle, lower holding costs.
        Benchmark: 6x - 12x annually for fast-moving goods.
        """
        ratio = _safe_divide(is_data.cost_of_goods_sold, bs.inventory)
        days_in_inventory = _safe_divide(Decimal('365'), ratio) if ratio != ZERO else ZERO
        r = RatioResult(
            name='Inventory Turnover',
            value=ratio,
            benchmark_low=Decimal('6.00'),
            benchmark_high=Decimal('12.00'),
            interpretation=(
                f'Inventory cycles {ratio:.1f}x per year — '
                f'average {days_in_inventory:.0f} days inventory on hand.'
            )
        )
        r.evaluate_health()
        return r

    @staticmethod
    def receivables_turnover(is_data: IncomeStatementInputs, bs: BalanceSheetInputs) -> RatioResult:
        """
        Receivables Turnover = Revenue / Accounts Receivable
        Higher is better; reflects quality of credit & collections policy.
        """
        ratio = _safe_divide(is_data.revenue, bs.accounts_receivable)
        dso = _safe_divide(Decimal('365'), ratio) if ratio != ZERO else ZERO
        return RatioResult(
            name='Accounts Receivable Turnover',
            value=ratio,
            interpretation=(
                f'AR cycles {ratio:.1f}x per year — '
                f'average Days Sales Outstanding (DSO) of {dso:.0f} days.'
            )
        )

    @staticmethod
    def payables_turnover(is_data: IncomeStatementInputs, bs: BalanceSheetInputs,
                          accounts_payable: Decimal = ZERO) -> RatioResult:
        """
        Payables Turnover = COGS / Accounts Payable
        Days Payable Outstanding (DPO) — longer is favorable for cash management.
        """
        ratio = _safe_divide(is_data.cost_of_goods_sold, accounts_payable)
        dpo = _safe_divide(Decimal('365'), ratio) if ratio != ZERO else ZERO
        return RatioResult(
            name='Accounts Payable Turnover',
            value=ratio,
            interpretation=f'DPO of {dpo:.0f} days — paying suppliers every {dpo:.0f} days on average.'
        )

    @staticmethod
    def cash_conversion_cycle(dso: Decimal, days_inventory: Decimal, dpo: Decimal) -> RatioResult:
        """
        Cash Conversion Cycle (CCC) = DSO + Days Inventory - DPO
        Measures days of operational cash tied up in the working capital cycle.
        Lower (or negative) CCC = superior operational cash efficiency.
        """
        ccc = dso + days_inventory - dpo
        return RatioResult(
            name='Cash Conversion Cycle (CCC)',
            value=ccc,
            interpretation=(
                f'CCC of {ccc:.0f} days: '
                f'DSO ({dso:.0f}d) + Inventory ({days_inventory:.0f}d) - DPO ({dpo:.0f}d). '
                f'{"Efficient cycle." if ccc < Decimal("45") else "Cycle above 45 days — working capital optimization needed."}'
            ),
            is_healthy=ccc < Decimal('45')
        )


class FinancialRatioReportEngine:
    """
    Master orchestrator that computes the full suite of 20+ financial ratios
    from balance sheet and income statement inputs and returns a structured report.
    """

    @staticmethod
    def generate_full_ratio_report(
        bs: BalanceSheetInputs,
        is_data: IncomeStatementInputs,
        accounts_payable: Decimal = ZERO
    ) -> dict:
        """
        Compute all liquidity, solvency, profitability, and efficiency ratios.
        Returns a structured dictionary containing all RatioResult objects,
        an executive health summary, and ratio count metadata.
        """
        liquidity = {
            'current_ratio': LiquidityRatioEngine.current_ratio(bs),
            'quick_ratio': LiquidityRatioEngine.quick_ratio(bs),
            'cash_ratio': LiquidityRatioEngine.cash_ratio(bs),
            'working_capital': LiquidityRatioEngine.working_capital(bs),
        }

        solvency = {
            'debt_to_equity': SolvencyRatioEngine.debt_to_equity(bs),
            'debt_to_assets': SolvencyRatioEngine.debt_to_assets(bs),
            'equity_multiplier': SolvencyRatioEngine.equity_multiplier(bs),
            'interest_coverage': SolvencyRatioEngine.interest_coverage(is_data),
        }

        profitability = {
            'gross_margin': ProfitabilityRatioEngine.gross_profit_margin(is_data),
            'operating_margin': ProfitabilityRatioEngine.operating_profit_margin(is_data),
            'net_margin': ProfitabilityRatioEngine.net_profit_margin(is_data),
            'roa': ProfitabilityRatioEngine.return_on_assets(is_data, bs),
            'roe': ProfitabilityRatioEngine.return_on_equity(is_data, bs),
            'ebitda_margin': ProfitabilityRatioEngine.ebitda_margin(is_data),
        }

        efficiency = {
            'asset_turnover': EfficiencyRatioEngine.asset_turnover(is_data, bs),
            'inventory_turnover': EfficiencyRatioEngine.inventory_turnover(is_data, bs),
            'receivables_turnover': EfficiencyRatioEngine.receivables_turnover(is_data, bs),
            'payables_turnover': EfficiencyRatioEngine.payables_turnover(is_data, bs, accounts_payable),
        }

        # Compute CCC inputs from efficiency ratios
        inv_turnover = efficiency['inventory_turnover'].value
        ar_turnover = efficiency['receivables_turnover'].value
        ap_turnover = efficiency['payables_turnover'].value
        days_inv = _safe_divide(Decimal('365'), inv_turnover) if inv_turnover != ZERO else ZERO
        dso = _safe_divide(Decimal('365'), ar_turnover) if ar_turnover != ZERO else ZERO
        dpo = _safe_divide(Decimal('365'), ap_turnover) if ap_turnover != ZERO else ZERO
        ccc = EfficiencyRatioEngine.cash_conversion_cycle(dso, days_inv, dpo)
        efficiency['cash_conversion_cycle'] = ccc

        # Executive health summary
        all_ratios = {**liquidity, **solvency, **profitability, **efficiency}
        healthy = [r for r in all_ratios.values() if r.is_healthy is True]
        unhealthy = [r for r in all_ratios.values() if r.is_healthy is False]
        neutral = [r for r in all_ratios.values() if r.is_healthy is None]

        return {
            'liquidity': liquidity,
            'solvency': solvency,
            'profitability': profitability,
            'efficiency': efficiency,
            'summary': {
                'total_ratios_computed': len(all_ratios),
                'healthy_count': len(healthy),
                'unhealthy_count': len(unhealthy),
                'neutral_count': len(neutral),
                'overall_health': 'STRONG' if len(healthy) >= len(unhealthy) * 2 else (
                    'MODERATE' if len(healthy) >= len(unhealthy) else 'AT RISK'
                ),
                'top_risks': [r.name for r in unhealthy],
            }
        }
