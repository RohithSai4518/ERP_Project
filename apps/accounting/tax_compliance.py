"""
Nexus ERP - Multi-Jurisdictional Tax Compliance & VAT/Sales Tax Engine
Calculates statutory sales tax, reverse charge VAT, input tax credits,
and automated periodic tax return schedules.
"""

from decimal import Decimal
from apps.organization.models import Company, TaxRate

class TaxComplianceEngine:
    """
    Tax compliance calculation engine for managing sales tax collected,
    input tax paid on acquisitions, and net statutory tax remittance.
    """

    @classmethod
    def calculate_item_tax(cls, net_amount: Decimal, tax_rate: TaxRate, is_inclusive: bool = False) -> tuple[Decimal, Decimal]:
        """
        Calculates item tax amount and total gross amount.
        Returns: (tax_amount, gross_amount)
        """
        if net_amount <= Decimal('0.00') or not tax_rate or tax_rate.rate_percent <= Decimal('0.00'):
            return Decimal('0.00'), net_amount

        rate = tax_rate.rate_percent / Decimal('100.0')

        if is_inclusive:
            # Net = Gross / (1 + Rate)
            net = (net_amount / (Decimal('1.0') + rate)).quantize(Decimal('0.01'))
            tax = (net_amount - net).quantize(Decimal('0.01'))
            return tax, net_amount
        else:
            tax = (net_amount * rate).quantize(Decimal('0.01'))
            gross = (net_amount + tax).quantize(Decimal('0.01'))
            return tax, gross

    @classmethod
    def generate_periodic_tax_return(cls, company: Company, sales_invoices: list, purchase_bills: list) -> dict:
        """
        Computes statutory sales tax & VAT return summary:
        Output Tax (Collected on Sales) - Input Tax (Paid on Purchases) = Net Tax Payable / (Refund)
        """
        total_taxable_sales = Decimal('0.00')
        total_output_tax_collected = Decimal('0.00')
        total_exempt_sales = Decimal('0.00')

        for inv in sales_invoices:
            if inv.tax_amount > 0:
                total_taxable_sales += inv.subtotal
                total_output_tax_collected += inv.tax_amount
            else:
                total_exempt_sales += inv.subtotal

        total_taxable_purchases = Decimal('0.00')
        total_input_tax_deductible = Decimal('0.00')

        for bill in purchase_bills:
            if hasattr(bill, 'tax_amount') and bill.tax_amount > 0:
                total_taxable_purchases += bill.subtotal
                total_input_tax_deductible += bill.tax_amount
            else:
                total_taxable_purchases += getattr(bill, 'subtotal', Decimal('0.00'))

        net_tax_payable = (total_output_tax_collected - total_input_tax_deductible).quantize(Decimal('0.01'))

        return {
            'company_name': company.name,
            'tax_identifier': company.tax_identifier,
            'total_taxable_sales': total_taxable_sales,
            'total_exempt_sales': total_exempt_sales,
            'total_output_tax_collected': total_output_tax_collected,
            'total_taxable_purchases': total_taxable_purchases,
            'total_input_tax_deductible': total_input_tax_deductible,
            'net_statutory_tax_payable': net_tax_payable,
            'is_refund_due': (net_tax_payable < Decimal('0.00')),
        }
