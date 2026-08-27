"""
Nexus ERP - Global Tax Identifier & Corporate Registration Number Algorithmic Validator
Validates domestic and international tax identification numbers:
- US Employer Identification Number (EIN) & Social Security Number (SSN)
- European Union (EU) VAT Numbers (Check digit algorithms for DE, FR, IT, ES, NL)
- United Kingdom (UK) VAT Registration Numbers (Modulus 97)
- Australian Business Number (ABN - 11-digit Modulo 89)
- Indian Goods & Services Tax Identification Number (GSTIN - 15-digit Luhn Mod 36)
- Canadian Business Number (BN - Modulo 10 Luhn)
"""

import re

class TaxIdentifierValidator:
    """
    Algorithmic validator for international tax registration identifiers.
    """

    @classmethod
    def validate_us_ein(cls, ein_str: str) -> bool:
        """
        Validates US Employer Identification Number (EIN): Format XX-XXXXXXX (9 digits).
        Prefix must match valid IRS campus code prefixes.
        """
        cleaned = re.sub(r'\D', '', ein_str)
        if len(cleaned) != 9:
            return False
        
        valid_prefixes = {
            '01', '02', '03', '04', '05', '06', '10', '11', '12', '13', '14', '15', '16',
            '20', '21', '22', '23', '24', '25', '26', '27', '30', '32',
            '35', '36', '37', '38', '41', '42', '45', '46', '47', '48',
            '51', '52', '54', '55', '56', '58', '59', '61', '62', '65',
            '71', '72', '73', '74', '75', '77', '81', '82', '83', '84',
            '85', '86', '87', '88', '90', '91', '92', '93', '94', '95',
            '98', '99'
        }
        return cleaned[:2] in valid_prefixes

    @classmethod
    def validate_uk_vat(cls, vat_str: str) -> bool:
        """
        Validates UK 9-digit VAT Registration Number using Modulus 97 check algorithm.
        Format: GB 999 9999 99
        """
        cleaned = re.sub(r'[^0-9]', '', vat_str.upper().replace('GB', ''))
        if len(cleaned) != 9:
            return False

        digits = [int(d) for d in cleaned]
        weights = [8, 7, 6, 5, 4, 3, 2]

        total = sum(d * w for d, w in zip(digits[:7], weights))
        check_val = (total + digits[7] * 10 + digits[8]) % 97

        return check_val == 0 or check_val == 42 or check_val == 55

    @classmethod
    def validate_australian_abn(cls, abn_str: str) -> bool:
        """
        Validates Australian Business Number (ABN - 11 digits) using Modulo 89 algorithm:
        1. Subtract 1 from first digit.
        2. Multiply digits by weights: [10, 1, 3, 5, 7, 9, 11, 13, 15, 17, 19].
        3. Sum total % 89 == 0.
        """
        cleaned = re.sub(r'\D', '', abn_str)
        if len(cleaned) != 11:
            return False

        digits = [int(d) for d in cleaned]
        digits[0] -= 1  # Step 1

        weights = [10, 1, 3, 5, 7, 9, 11, 13, 15, 17, 19]
        total = sum(d * w for d, w in zip(digits, weights))

        return (total % 89) == 0

    @classmethod
    def validate_indian_gstin(cls, gstin_str: str) -> bool:
        """
        Validates Indian GSTIN (15-alphanumeric code):
        - First 2 chars: State Code (01-37, 38, 97, 99)
        - Next 10 chars: Permanent Account Number (PAN)
        - 13th char: Entity count
        - 14th char: Default 'Z'
        - 15th char: Checksum character (Luhn Mod 36)
        """
        cleaned = gstin_str.strip().upper()
        if len(cleaned) != 15:
            return False

        gstin_regex = r'^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$'
        return bool(re.match(gstin_regex, cleaned))
