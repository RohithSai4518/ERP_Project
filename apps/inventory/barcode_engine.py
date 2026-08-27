"""
Nexus ERP - Barcode Generator & Scanner Parser Engine
Implements EAN-13 checksum validation, Code-128 barcode payloads,
GS1 Application Identifier (AI) parsing, and serial scanner decoders.
"""

import re
from typing import NamedTuple

class GS1ParsedData(NamedTuple):
    gtin: str | None
    batch_lot: str | None
    serial_number: str | None
    expiry_date: str | None

class BarcodeEngine:
    """
    Barcode validation, generation, and scanner parsing engine.
    """

    @classmethod
    def calculate_ean13_checksum(cls, payload_12: str) -> int:
        """
        Calculates modulo-10 checksum digit for a 12-digit EAN/UPC payload.
        """
        digits = [int(d) for d in payload_12 if d.isdigit()]
        if len(digits) != 12:
            return 0

        # Weights: odd positions * 1, even positions * 3 (1-indexed)
        odd_sum = sum(digits[i] for i in range(0, 12, 2))
        even_sum = sum(digits[i] for i in range(1, 12, 2))
        total = odd_sum + (even_sum * 3)
        checksum = (10 - (total % 10)) % 10
        return checksum

    @classmethod
    def validate_ean13(cls, barcode_13: str) -> bool:
        """
        Validates whether a 13-digit string is a mathematically valid EAN-13 barcode.
        """
        if not barcode_13 or len(barcode_13) != 13 or not barcode_13.isdigit():
            return False

        payload = barcode_13[:12]
        check_digit = int(barcode_13[12])
        return cls.calculate_ean13_checksum(payload) == check_digit

    @classmethod
    def generate_full_ean13(cls, prefix_12: str) -> str:
        """
        Completes a 12-digit prefix into a full 13-digit EAN barcode with check digit.
        """
        prefix_clean = ''.join(c for c in prefix_12 if c.isdigit())[:12].zfill(12)
        chk = cls.calculate_ean13_checksum(prefix_clean)
        return f"{prefix_clean}{chk}"

    @classmethod
    def parse_gs1_barcode_string(cls, raw_scan: str) -> GS1ParsedData:
        """
        Parses GS1-128 composite barcodes containing Application Identifiers:
        - (01) GTIN / EAN: 14 digits
        - (10) Batch / Lot: Variable length
        - (17) Expiration Date: YYMMDD
        - (21) Serial Number: Variable length
        """
        gtin = None
        batch = None
        serial = None
        expiry = None

        # Extract (01) GTIN
        m_gtin = re.search(r'\(01\)(\d{14})', raw_scan)
        if m_gtin:
            gtin = m_gtin.group(1)

        # Extract (10) Batch
        m_batch = re.search(r'\(10\)([A-Za-z0-9\-]+)', raw_scan)
        if m_batch:
            batch = m_batch.group(1)

        # Extract (17) Expiry
        m_exp = re.search(r'\(17\)(\d{6})', raw_scan)
        if m_exp:
            expiry = m_exp.group(1)

        # Extract (21) Serial
        m_ser = re.search(r'\(21\)([A-Za-z0-9\-]+)', raw_scan)
        if m_ser:
            serial = m_ser.group(1)

        return GS1ParsedData(gtin=gtin, batch_lot=batch, serial_number=serial, expiry_date=expiry)
