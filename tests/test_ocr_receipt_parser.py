"""
Unit Tests for apps.expenses.ocr_receipt_parser:
Tests Raw OCR Transcript Parsing, Merchant Extraction, and Tax/Total regex matching.
"""

from decimal import Decimal
from django.test import TestCase
from apps.expenses.ocr_receipt_parser import ReceiptTextParser

class OCRReceiptParserTestCase(TestCase):
    def test_parse_sample_receipt_transcript(self):
        sample_receipt = """
        STARBUCKS COFFEE #10492
        100 5th Ave, New York, NY
        Date: 2026-08-14 08:32 AM

        1x Caffe Latte        $5.50
        1x Blueberry Muffin   $4.00

        SUBTOTAL              $9.50
        SALES TAX             $0.84
        TOTAL                $10.34
        Paid via Visa ****1234
        """

        res = ReceiptTextParser.parse_receipt_text(sample_receipt)
        self.assertEqual(res.merchant_name, "STARBUCKS COFFEE #10492")
        self.assertEqual(res.transaction_date, "2026-08-14")
        self.assertEqual(res.total_amount, Decimal('10.34'))
        self.assertEqual(res.tax_amount, Decimal('0.84'))
