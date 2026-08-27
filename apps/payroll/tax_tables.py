"""
Nexus ERP - Progressive Statutory Tax & Benefit Calculation Engine
Implements progressive income tax brackets, federal/state withholdings,
FICA (Social Security & Medicare), and employer contributions.
"""

from decimal import Decimal
from typing import NamedTuple

class TaxBracket(NamedTuple):
    lower_limit: Decimal
    upper_limit: Decimal | None
    rate: Decimal
    base_tax: Decimal

class ProgressiveTaxEngine:
    """
    Tiered progressive income tax bracket calculation engine.
    Supports federal brackets, standard deductions, and personal allowances.
    """

    # 2026 Standard US Federal Progressive Income Tax Brackets (Monthly Prorated)
    FEDERAL_MONTHLY_BRACKETS = [
        TaxBracket(Decimal('0.00'), Decimal('966.67'), Decimal('0.10'), Decimal('0.00')),
        TaxBracket(Decimal('966.67'), Decimal('3931.25'), Decimal('0.12'), Decimal('96.67')),
        TaxBracket(Decimal('3931.25'), Decimal('8393.75'), Decimal('0.22'), Decimal('452.42')),
        TaxBracket(Decimal('8393.75'), Decimal('16012.50'), Decimal('0.24'), Decimal('1434.17')),
        TaxBracket(Decimal('16012.50'), Decimal('20337.50'), Decimal('0.32'), Decimal('3262.67')),
        TaxBracket(Decimal('20337.50'), Decimal('50845.83'), Decimal('0.35'), Decimal('4646.67')),
        TaxBracket(Decimal('50845.83'), None, Decimal('0.37'), Decimal('15324.59')),
    ]

    # Statutory FICA Rates
    SOCIAL_SECURITY_RATE = Decimal('0.062')       # 6.2% Employee
    SOCIAL_SECURITY_WAGE_CAP = Decimal('14050.00') # Monthly Wage Base Limit
    MEDICARE_RATE = Decimal('0.0145')             # 1.45% Employee
    ADDITIONAL_MEDICARE_THRESHOLD = Decimal('16666.67') # $200k Annual / 12
    ADDITIONAL_MEDICARE_RATE = Decimal('0.009')   # 0.9% Additional for high earners

    @classmethod
    def calculate_monthly_income_tax(cls, taxable_gross: Decimal, allowances: int = 0) -> Decimal:
        """
        Calculates progressive monthly income tax withholding based on marginal tax brackets.
        """
        if taxable_gross <= Decimal('0.00'):
            return Decimal('0.00')

        # Personal allowance reduction ($350/allowance monthly deduction)
        allowance_deduction = Decimal(str(allowances)) * Decimal('350.00')
        net_taxable = max(Decimal('0.00'), taxable_gross - allowance_deduction)

        if net_taxable <= Decimal('0.00'):
            return Decimal('0.00')

        tax_amount = Decimal('0.00')

        for bracket in cls.FEDERAL_MONTHLY_BRACKETS:
            if bracket.upper_limit is None:
                # Top bracket
                if net_taxable > bracket.lower_limit:
                    marginal = net_taxable - bracket.lower_limit
                    tax_amount = bracket.base_tax + (marginal * bracket.rate)
                break
            elif bracket.lower_limit <= net_taxable <= bracket.upper_limit:
                marginal = net_taxable - bracket.lower_limit
                tax_amount = bracket.base_tax + (marginal * bracket.rate)
                break

        return tax_amount.quantize(Decimal('0.01'))

    @classmethod
    def calculate_fica_withholdings(cls, gross_earnings: Decimal) -> tuple[Decimal, Decimal]:
        """
        Calculates Social Security and Medicare statutory employee deductions.
        Returns: (social_security_tax, medicare_tax)
        """
        if gross_earnings <= Decimal('0.00'):
            return Decimal('0.00'), Decimal('0.00')

        # Social Security
        ss_taxable = min(gross_earnings, cls.SOCIAL_SECURITY_WAGE_CAP)
        ss_tax = (ss_taxable * cls.SOCIAL_SECURITY_RATE).quantize(Decimal('0.01'))

        # Medicare
        medicare_tax = (gross_earnings * cls.MEDICARE_RATE).quantize(Decimal('0.01'))
        if gross_earnings > cls.ADDITIONAL_MEDICARE_THRESHOLD:
            excess = gross_earnings - cls.ADDITIONAL_MEDICARE_THRESHOLD
            additional = (excess * cls.ADDITIONAL_MEDICARE_RATE).quantize(Decimal('0.01'))
            medicare_tax += additional

        return ss_tax, medicare_tax

    @classmethod
    def calculate_full_payroll_breakdown(cls, basic_salary: Decimal, allowances: Decimal, bonuses: Decimal, deductions: Decimal, allowances_count: int = 1) -> dict:
        """
        Computes complete comprehensive itemized payroll deduction breakdown.
        """
        gross = (basic_salary + allowances + bonuses).quantize(Decimal('0.01'))
        income_tax = cls.calculate_monthly_income_tax(gross, allowances_count)
        ss_tax, med_tax = cls.calculate_fica_withholdings(gross)
        total_statutory = income_tax + ss_tax + med_tax
        total_deductions = (total_statutory + deductions).quantize(Decimal('0.01'))
        net_pay = max(Decimal('0.00'), gross - total_deductions)

        return {
            'basic_salary': basic_salary,
            'allowances': allowances,
            'bonuses': bonuses,
            'gross_earnings': gross,
            'income_tax': income_tax,
            'social_security_tax': ss_tax,
            'medicare_tax': med_tax,
            'total_statutory_taxes': total_statutory,
            'other_deductions': deductions,
            'total_deductions': total_deductions,
            'net_disbursement': net_pay
        }
