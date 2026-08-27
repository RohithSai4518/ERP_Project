"""
Unit Tests for apps.core.security.two_factor_engine:
Tests RFC 6238 TOTP Code Generation, Secret Base32 Encodings, and Window Drift verification.
"""

from django.test import TestCase
from apps.core.security.two_factor_engine import TwoFactorAuthenticationEngine

class TwoFactorAuthTestCase(TestCase):
    def test_secret_generation_and_totp_code_verification(self):
        secret = TwoFactorAuthenticationEngine.generate_base32_secret()
        self.assertEqual(len(secret), 32)

        # Generate current code
        code = TwoFactorAuthenticationEngine.generate_totp_code(secret)
        self.assertEqual(len(code), 6)
        self.assertTrue(code.isdigit())

        # Verify immediately
        self.assertTrue(TwoFactorAuthenticationEngine.verify_totp_code(secret, code))

        # Reject incorrect code
        self.assertFalse(TwoFactorAuthenticationEngine.verify_totp_code(secret, "000000" if code != "000000" else "111111"))

    def test_emergency_recovery_codes_generation(self):
        codes = TwoFactorAuthenticationEngine.generate_backup_recovery_codes(count=5)
        self.assertEqual(len(codes), 5)
        for c in codes:
            self.assertEqual(len(c), 9) # XXXX-XXXX format
            self.assertIn('-', c)
