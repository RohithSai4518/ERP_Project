"""
Nexus ERP - Optical Receipt Parser & Structured Text Extraction Engine
Extracts merchant names, transaction dates, tax totals, and line item amounts
from raw OCR receipt transcript strings using heuristic pattern matchers.
"""

import re
from decimal import Decimal
from typing import NamedTuple

class ExtractedReceiptData(NamedTuple):
    merchant_name: str | None
    transaction_date: str | None
    total_amount: Decimal | None
    tax_amount: Decimal | None
    currency_symbol: str

class ReceiptTextParser:
    """
    Parses unstructured OCR raw strings to extract expense claim fields.
    """

    @classmethod
    def parse_receipt_text(cls, raw_text: str) -> ExtractedReceiptData:
        """
        Extracts structured fields from raw receipt text.
        """
        lines = [line.strip() for line in raw_text.split('\n') if line.strip()]

        # 1. Extract Merchant (typically first non-empty line)
        merchant = lines[0] if lines else None

        # 2. Extract Date (YYYY-MM-DD, MM/DD/YYYY, DD-MM-YYYY)
        date_match = re.search(r'(\d{4}[-/]\d{2}[-/]\d{2}|\d{2}[-/]\d{2}[-/]\d{4})', raw_text)
        extracted_date = date_match.group(1) if date_match else None

        # 3. Extract Total Amount
        total_match = re.search(r'(?:\bTOTAL|AMOUNT DUE|BALANCE DUE|GRAND TOTAL)[\s:\$]*([0-9,]+\.\d{2})', raw_text, re.IGNORECASE)
        if total_match:
            total_str = total_match.group(1).replace(',', '')
            total_amt = Decimal(total_str)
        else:
            # Fallback to largest currency number found
            all_amounts = re.findall(r'\$?([0-9,]+\.\d{2})', raw_text)
            if all_amounts:
                cleaned = [Decimal(a.replace(',', '')) for a in all_amounts]
                total_amt = max(cleaned)
            else:
                total_amt = None

        # 4. Extract Tax Amount
        tax_match = re.search(r'(?:TAX|VAT|GST|SALES TAX)[\s:\$]*([0-9,]+\.\d{2})', raw_text, re.IGNORECASE)
        tax_amt = Decimal(tax_match.group(1).replace(',', '')) if tax_match else Decimal('0.00')

        return ExtractedReceiptData(
            merchant_name=merchant,
            transaction_date=extracted_date,
            total_amount=total_amt,
            tax_amount=tax_amt,
            currency_symbol='$'
        )
