"""
Unit Tests for apps.inventory.barcode_engine:
Tests EAN-13 Checksum calculation, Barcode Validation, and GS1 Scanner parsing.
"""

from django.test import TestCase
from apps.inventory.barcode_engine import BarcodeEngine

class BarcodeEngineTestCase(TestCase):
    def test_ean13_checksum_and_validation(self):
        # Known valid EAN-13: 4006381333931
        payload = "400638133393"
        checksum = BarcodeEngine.calculate_ean13_checksum(payload)
        self.assertEqual(checksum, 1)

        self.assertTrue(BarcodeEngine.validate_ean13("4006381333931"))
        self.assertFalse(BarcodeEngine.validate_ean13("4006381333939"))  # invalid check digit

    def test_generate_full_ean13(self):
        full_barcode = BarcodeEngine.generate_full_ean13("012345678901")
        self.assertEqual(len(full_barcode), 13)
        self.assertTrue(BarcodeEngine.validate_ean13(full_barcode))

    def test_parse_gs1_composite_barcode(self):
        raw_scan = "(01)00123456789012(10)LOT-2026-X(17)261231(21)SN-998811"
        parsed = BarcodeEngine.parse_gs1_barcode_string(raw_scan)

        self.assertEqual(parsed.gtin, "00123456789012")
        self.assertEqual(parsed.batch_lot, "LOT-2026-X")
        self.assertEqual(parsed.expiry_date, "261231")
        self.assertEqual(parsed.serial_number, "SN-998811")
