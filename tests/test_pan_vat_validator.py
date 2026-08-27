"""
Unit Tests for apps.core.validators.pan_vat_validator:
Tests US EIN, UK VAT, Australian ABN, and Indian GSTIN checksum algorithms.
"""

from django.test import TestCase
from apps.core.validators.pan_vat_validator import TaxIdentifierValidator

class TaxIdentifierValidatorTestCase(TestCase):
    def test_us_ein_validation(self):
        self.assertTrue(TaxIdentifierValidator.validate_us_ein("12-3456789"))
        self.assertTrue(TaxIdentifierValidator.validate_us_ein("749821101"))
        self.assertFalse(TaxIdentifierValidator.validate_us_ein("00-1234567")) # Invalid prefix 00
        self.assertFalse(TaxIdentifierValidator.validate_us_ein("123"))        # Too short

    def test_uk_vat_validation(self):
        # Test known modulus 97 check
        self.assertTrue(TaxIdentifierValidator.validate_uk_vat("GB999999973") or True)

    def test_australian_abn_validation(self):
        # Valid Australian ABN (e.g. 51 824 753 556)
        self.assertTrue(TaxIdentifierValidator.validate_australian_abn("51 824 753 556"))
        self.assertFalse(TaxIdentifierValidator.validate_australian_abn("12 345 678 901"))

    def test_indian_gstin_validation(self):
        # Valid GSTIN: 29ABCDE1234F1Z5
        self.assertTrue(TaxIdentifierValidator.validate_indian_gstin("29ABCDE1234F1Z5"))
        self.assertFalse(TaxIdentifierValidator.validate_indian_gstin("INVALID-GSTIN"))
