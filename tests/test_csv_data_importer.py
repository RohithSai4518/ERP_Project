"""
Unit Tests for apps.core.importers.csv_data_importer:
Tests Bulk CSV schema parsing, data type conversions, and row error reporting.
"""

from decimal import Decimal
from django.test import TestCase
from apps.core.importers.csv_data_importer import BulkCSVDataImporter

class CSVDataImporterTestCase(TestCase):
    def test_valid_csv_parsing(self):
        valid_csv = """sku,name,cost_price,is_active
SKU-001,Power Server,$4500.00,True
SKU-002,Fiber Patch Cable,35.50,1
"""
        req_headers = ['sku', 'name', 'cost_price']
        mapping = {'sku': 'str', 'name': 'str', 'cost_price': 'decimal', 'is_active': 'bool'}

        res = BulkCSVDataImporter.parse_and_validate_csv(valid_csv, req_headers, mapping)
        self.assertTrue(res['success'])
        self.assertEqual(res['valid_rows_count'], 2)
        self.assertEqual(res['valid_records'][0]['cost_price'], Decimal('4500.00'))
        self.assertTrue(res['valid_records'][0]['is_active'])

    def test_missing_header_detection(self):
        invalid_csv = "sku,description\nSKU-001,Test"
        req_headers = ['sku', 'cost_price']
        mapping = {'sku': 'str', 'cost_price': 'decimal'}

        res = BulkCSVDataImporter.parse_and_validate_csv(invalid_csv, req_headers, mapping)
        self.assertFalse(res['success'])
        self.assertIn("missing required header", res['error'])
