"""
Nexus ERP - Annual Statutory Tax & Wage Reporting Engine (Form W-2 / Form 1099)
Aggregates annual employee earnings, cumulative progressive tax withholdings,
Social Security/Medicare wages, and produces year-end statutory wage summary reports.
"""

from decimal import Decimal
from apps.employees.models import Employee
from apps.payroll.models import Payslip

class AnnualTaxReportingEngine:
    """
    Annual wage consolidation engine for IRS Form W-2 / 1099 compliance.
    """

    @classmethod
    def generate_employee_w2_summary(cls, employee: Employee, tax_year: int) -> dict:
        """
        Consolidates all paid payslips for a given tax year to populate W-2 Box 1-6 totals.
        """
        payslips = Payslip.objects.filter(
            employee=employee,
            payroll_period__start_date__year=tax_year,
            status='paid'
        )

        total_gross_wages = Decimal('0.00')
        total_federal_tax = Decimal('0.00')
        total_social_security_tax = Decimal('0.00')
        total_medicare_tax = Decimal('0.00')

        for ps in payslips:
            total_gross_wages += ps.gross_salary
            total_federal_tax += ps.income_tax
            # Social security (6.2%) and Medicare (1.45%) share of deductions
            total_social_security_tax += (ps.gross_salary * Decimal('0.062')).quantize(Decimal('0.01'))
            total_medicare_tax += (ps.gross_salary * Decimal('0.0145')).quantize(Decimal('0.01'))

        # Box 1: Federal Wages, Box 2: Federal Tax Withheld
        # Box 3: Social Security Wages (capped at $168,600), Box 4: SS Tax Withheld
        # Box 5: Medicare Wages, Box 6: Medicare Tax Withheld
        ss_wage_cap = Decimal('168600.00')
        ss_taxable_wages = min(total_gross_wages, ss_wage_cap)
        ss_tax_withheld = (ss_taxable_wages * Decimal('0.062')).quantize(Decimal('0.01'))

        return {
            'tax_year': tax_year,
            'employee_ssn_masked': f"***-**-{employee.employee_number[-4:] if len(employee.employee_number) >= 4 else '0000'}",
            'employee_name': employee.get_full_name(),
            'employee_address': f"{employee.branch.city if employee.branch else 'New York'}, {employee.branch.country if employee.branch else 'USA'}",
            'box_1_wages_tips_compensation': total_gross_wages,
            'box_2_federal_income_tax_withheld': total_federal_tax,
            'box_3_social_security_wages': ss_taxable_wages,
            'box_4_social_security_tax_withheld': ss_tax_withheld,
            'box_5_medicare_wages_and_tips': total_gross_wages,
            'box_6_medicare_tax_withheld': total_medicare_tax,
            'payslips_count': payslips.count()
        }
