"""
Unit Tests for Multi-Entity Tax Jurisdiction Engine:
Validates US sales tax nexus, EU VAT reverse-charge, India GST CGST+SGST/IGST
split, and export zero-rating across all jurisdiction types.
"""

from decimal import Decimal
from django.test import TestCase
from apps.accounting.tax_jurisdiction_engine import (
    TaxJurisdictionRouter, USSalesTaxEngine, EUVATEngine, IndiaGSTEngine,
    TaxableEntityType
)

ZERO = Decimal('0.00')


class USSalesTaxTestCase(TestCase):
    def test_ny_state_plus_nyc_local(self):
        # NY State (4%) + NYC (4.5%) = 8.5% total
        result = USSalesTaxEngine.compute_tax(
            sku='SKU-NY-001', line_amount=Decimal('1000.00'),
            destination_state='NY', destination_locality='NYC',
            entity_type=TaxableEntityType.B2C_CONSUMER
        )
        self.assertFalse(result.is_exempt)
        self.assertEqual(len(result.tax_lines), 2)
        self.assertGreater(result.total_tax_amount, ZERO)
        self.assertEqual(result.total_with_tax, result.line_amount + result.total_tax_amount)

    def test_oregon_no_sales_tax(self):
        # Oregon has 0% sales tax
        result = USSalesTaxEngine.compute_tax(
            sku='SKU-OR-001', line_amount=Decimal('5000.00'),
            destination_state='OR', entity_type=TaxableEntityType.B2C_CONSUMER
        )
        self.assertTrue(result.is_exempt)
        self.assertEqual(result.total_tax_amount, ZERO)

    def test_b2b_resale_certificate_exempt(self):
        result = USSalesTaxEngine.compute_tax(
            sku='SKU-B2B-001', line_amount=Decimal('10000.00'),
            destination_state='CA', entity_type=TaxableEntityType.B2B_REGISTERED,
            resale_certificate_number='CA-RESALE-123456'
        )
        self.assertTrue(result.is_exempt)
        self.assertEqual(result.total_tax_amount, ZERO)
        self.assertIn('Resale Certificate', result.exemption_reason)

    def test_government_exempt(self):
        result = USSalesTaxEngine.compute_tax(
            sku='SKU-GOV-001', line_amount=Decimal('50000.00'),
            destination_state='TX', entity_type=TaxableEntityType.GOVERNMENT
        )
        self.assertTrue(result.is_exempt)


class EUVATTestCase(TestCase):
    def test_b2c_germany_vat_19pct(self):
        result = EUVATEngine.compute_vat(
            sku='SKU-DE-001', line_amount=Decimal('1000.00'),
            seller_country_code='US', buyer_country_code='DE',
            entity_type=TaxableEntityType.B2C_CONSUMER
        )
        self.assertFalse(result.is_exempt)
        self.assertEqual(result.total_tax_amount, Decimal('190.00'))  # 19% VAT
        self.assertEqual(result.total_with_tax, Decimal('1190.00'))

    def test_b2b_reverse_charge_zero_rate(self):
        result = EUVATEngine.compute_vat(
            sku='SKU-RC-001', line_amount=Decimal('25000.00'),
            seller_country_code='US', buyer_country_code='DE',
            entity_type=TaxableEntityType.B2B_REGISTERED,
            buyer_vat_number='DE123456789'
        )
        self.assertTrue(result.is_exempt)
        self.assertEqual(result.total_tax_amount, ZERO)
        self.assertIn('Reverse Charge', result.exemption_reason)

    def test_non_eu_export_zero_rated(self):
        result = EUVATEngine.compute_vat(
            sku='SKU-EX-001', line_amount=Decimal('5000.00'),
            seller_country_code='DE', buyer_country_code='US',
            entity_type=TaxableEntityType.B2C_CONSUMER
        )
        self.assertTrue(result.is_exempt)
        self.assertEqual(result.total_tax_amount, ZERO)


class IndiaGSTTestCase(TestCase):
    def test_intra_state_cgst_sgst_split(self):
        # 18% GST = 9% CGST + 9% SGST on intra-state supply
        result = IndiaGSTEngine.compute_gst(
            sku='SKU-IN-001', line_amount=Decimal('10000.00'),
            seller_state_code='MH', buyer_state_code='MH',  # Both Maharashtra = intra-state
            gst_rate_slab='STANDARD_18', entity_type=TaxableEntityType.B2C_CONSUMER
        )
        self.assertFalse(result.is_exempt)
        self.assertEqual(len(result.tax_lines), 2)  # CGST + SGST
        cgst = next(t for t in result.tax_lines if t.tax_component == 'CGST')
        sgst = next(t for t in result.tax_lines if t.tax_component == 'SGST')
        self.assertEqual(cgst.tax_amount, Decimal('900.00'))  # 9% on 10,000
        self.assertEqual(sgst.tax_amount, Decimal('900.00'))
        self.assertEqual(result.total_tax_amount, Decimal('1800.00'))

    def test_inter_state_igst_full_rate(self):
        # 18% IGST on inter-state supply
        result = IndiaGSTEngine.compute_gst(
            sku='SKU-IN-002', line_amount=Decimal('10000.00'),
            seller_state_code='MH', buyer_state_code='DL',  # Maharashtra → Delhi = inter-state
            gst_rate_slab='STANDARD_18', entity_type=TaxableEntityType.B2B_REGISTERED
        )
        self.assertFalse(result.is_exempt)
        self.assertEqual(len(result.tax_lines), 1)  # Only IGST
        self.assertEqual(result.tax_lines[0].tax_component, 'IGST')
        self.assertEqual(result.total_tax_amount, Decimal('1800.00'))

    def test_export_zero_rated(self):
        result = IndiaGSTEngine.compute_gst(
            sku='SKU-IN-EXPO', line_amount=Decimal('50000.00'),
            seller_state_code='MH', buyer_state_code='US',
            is_export=True
        )
        self.assertTrue(result.is_exempt)
        self.assertEqual(result.total_tax_amount, ZERO)


class TaxRouterTestCase(TestCase):
    def test_router_us_dispatch(self):
        result = TaxJurisdictionRouter.determine_tax(
            sku='SKU-RT-US', line_amount=Decimal('2000.00'),
            seller_country='US', buyer_country='US',
            buyer_state_or_region='CA'
        )
        self.assertFalse(result.is_exempt)

    def test_router_eu_dispatch(self):
        result = TaxJurisdictionRouter.determine_tax(
            sku='SKU-RT-EU', line_amount=Decimal('3000.00'),
            seller_country='US', buyer_country='FR'
        )
        self.assertFalse(result.is_exempt)

    def test_router_unknown_country_exempt(self):
        result = TaxJurisdictionRouter.determine_tax(
            sku='SKU-RT-UNK', line_amount=Decimal('1000.00'),
            seller_country='ZZ', buyer_country='XX'
        )
        self.assertTrue(result.is_exempt)
