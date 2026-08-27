"""
Nexus ERP - Pre-Tax & Post-Tax Benefits and 401(k) Employer Match Engine
Calculates employee health insurance contributions, Section 125 FSA/HSA deductions,
and tiered corporate 401(k) retirement matching formulas.
"""

from decimal import Decimal

class BenefitDeductionEngine:
    """
    Voluntary and statutory employee benefit deductions calculator.
    """

    @classmethod
    def calculate_401k_match(cls, monthly_gross: Decimal, employee_deferral_percent: Decimal, match_rate: Decimal = Decimal('0.50'), match_cap_percent: Decimal = Decimal('6.00')) -> dict:
        """
        Calculates employee 401(k) contribution and employer match:
        Standard Formula: 50% match on employee deferral up to 6% of gross salary.
        """
        if monthly_gross <= Decimal('0.00') or employee_deferral_percent <= Decimal('0.00'):
            return {
                'employee_contribution': Decimal('0.00'),
                'employer_match': Decimal('0.00'),
                'total_401k_remitted': Decimal('0.00')
            }

        # Employee Deferral
        emp_contrib = (monthly_gross * (employee_deferral_percent / Decimal('100.0'))).quantize(Decimal('0.01'))

        # Employer Matchable Deferral (capped at match_cap_percent)
        matchable_deferral_pct = min(employee_deferral_percent, match_cap_percent)
        matchable_amount = monthly_gross * (matchable_deferral_pct / Decimal('100.0'))
        employer_match = (matchable_amount * match_rate).quantize(Decimal('0.01'))

        return {
            'employee_deferral_percent': employee_deferral_percent,
            'employee_contribution': emp_contrib,
            'employer_match_amount': employer_match,
            'total_401k_remitted': emp_contrib + employer_match
        }

    @classmethod
    def calculate_section_125_pretax_savings(cls, monthly_pretax_deductions: Decimal, marginal_tax_rate: Decimal = Decimal('0.22'), fica_rate: Decimal = Decimal('0.0765')) -> dict:
        """
        Calculates employee tax savings resulting from pre-tax health/FSA deductions.
        """
        combined_tax_rate = marginal_tax_rate + fica_rate
        estimated_tax_savings = (monthly_pretax_deductions * combined_tax_rate).quantize(Decimal('0.01'))
        net_effective_cost = monthly_pretax_deductions - estimated_tax_savings

        return {
            'monthly_pretax_deductions': monthly_pretax_deductions,
            'combined_tax_rate_percent': (combined_tax_rate * Decimal('100.0')).quantize(Decimal('0.01')),
            'estimated_monthly_tax_savings': estimated_tax_savings,
            'net_effective_benefit_cost': net_effective_cost
        }
