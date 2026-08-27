"""
Unit Tests for apps.accounting.tax_compliance:
Tests Item Tax calculations (Inclusive & Exclusive) and Periodic VAT/Sales Tax Return generation.
"""

from decimal import Decimal
from django.test import TestCase
from apps.organization.models import Company, TaxRate, Currency
from apps.accounting.tax_compliance import TaxComplianceEngine

class MockInvoice:
    def __init__(self, subtotal, tax_amount):
        self.subtotal = Decimal(str(subtotal))
        self.tax_amount = Decimal(str(tax_amount))

class TaxComplianceTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", tax_identifier="US-998877", base_currency=self.usd)
        self.tax_8pct = TaxRate.objects.create(name="NY 8%", code="NY-08", rate_percent=Decimal('8.00'), is_sales_tax=True)

    def test_exclusive_item_tax(self):
        tax, gross = TaxComplianceEngine.calculate_item_tax(Decimal('100.00'), self.tax_8pct, is_inclusive=False)
        self.assertEqual(tax, Decimal('8.00'))
        self.assertEqual(gross, Decimal('108.00'))

    def test_inclusive_item_tax(self):
        # Gross = $108.00 at 8% -> Net = $100.00, Tax = $8.00
        tax, gross = TaxComplianceEngine.calculate_item_tax(Decimal('108.00'), self.tax_8pct, is_inclusive=True)
        self.assertEqual(tax, Decimal('8.00'))
        self.assertEqual(gross, Decimal('108.00'))

    def test_periodic_tax_return_summary(self):
        sales = [MockInvoice(1000.00, 80.00), MockInvoice(500.00, 40.00)]
        purchases = [MockInvoice(600.00, 48.00)]

        summary = TaxComplianceEngine.generate_periodic_tax_return(self.company, sales, purchases)
        # Output tax = $120, Input tax = $48 -> Net payable = $72.00
        self.assertEqual(summary['total_output_tax_collected'], Decimal('120.00'))
        self.assertEqual(summary['total_input_tax_deductible'], Decimal('48.00'))
        self.assertEqual(summary['net_statutory_tax_payable'], Decimal('72.00'))
        self.assertFalse(summary['is_refund_due'])
