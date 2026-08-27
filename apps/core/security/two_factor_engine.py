"""
Nexus ERP - RFC 6238 Time-Based One-Time Password (TOTP) & 2FA Engine
Implements zero-dependency standard HMAC-SHA1 TOTP multi-factor authentication,
Base32 secret encoding/decoding, and backup recovery code hashing.
"""

import hmac
import hashlib
import time
import struct
import base64
import secrets

class TwoFactorAuthenticationEngine:
    """
    Standard RFC 6238 TOTP authentication generator and verifier.
    Compatible with Google Authenticator, Microsoft Authenticator, 1Password, and YubiKey.
    """

    TIME_STEP_SECONDS = 30
    CODE_DIGITS = 6

    @classmethod
    def generate_base32_secret(cls, byte_length: int = 20) -> str:
        """
        Generates random cryptographic secret formatted as RFC 4648 Base32 string (32 characters).
        """
        raw_bytes = secrets.token_bytes(byte_length)
        return base64.b32encode(raw_bytes).decode('utf-8').rstrip('=')

    @classmethod
    def generate_totp_code(cls, base32_secret: str, timestamp: float | None = None) -> str:
        """
        Calculates 6-digit TOTP code for a given timestamp and secret.
        """
        if timestamp is None:
            timestamp = time.time()

        # Step 1: Compute time step interval counter
        time_counter = int(timestamp // cls.TIME_STEP_SECONDS)
        counter_bytes = struct.pack(">Q", time_counter)

        # Step 2: Decode Base32 secret key (pad with '=' if needed)
        padding = '=' * ((8 - len(base32_secret) % 8) % 8)
        key_bytes = base64.b32decode(base32_secret.upper() + padding)

        # Step 3: Compute HMAC-SHA1 digest
        hmac_digest = hmac.new(key_bytes, counter_bytes, hashlib.sha1).digest()

        # Step 4: Dynamic Truncation
        offset = hmac_digest[-1] & 0x0F
        truncated_bytes = hmac_digest[offset:offset + 4]
        code_int = struct.unpack(">I", truncated_bytes)[0] & 0x7FFFFFFF

        # Step 5: Modulo 10^6 formatting with zero-padding
        code_str = str(code_int % (10 ** cls.CODE_DIGITS)).zfill(cls.CODE_DIGITS)
        return code_str

    @classmethod
    def verify_totp_code(cls, base32_secret: str, user_code: str, window_steps: int = 1) -> bool:
        """
        Verifies user-submitted code against current time with +/- window tolerance for clock drift.
        """
        user_code = user_code.strip()
        if len(user_code) != cls.CODE_DIGITS or not user_code.isdigit():
            return False

        now = time.time()
        for step_offset in range(-window_steps, window_steps + 1):
            t = now + (step_offset * cls.TIME_STEP_SECONDS)
            expected = cls.generate_totp_code(base32_secret, timestamp=t)
            if hmac.compare_digest(expected, user_code):
                return True

        return False

    @classmethod
    def generate_backup_recovery_codes(cls, count: int = 8) -> list[str]:
        """
        Generates single-use alphanumeric emergency recovery codes formatted as XXXX-XXXX.
        """
        codes = []
        for _ in range(count):
            c = secrets.token_hex(4).upper()
            codes.append(f"{c[:4]}-{c[4:]}")
        return codes
