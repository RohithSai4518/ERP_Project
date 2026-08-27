"""
Unit Tests for apps.api.webhook_dispatcher:
Tests HMAC-SHA256 Signatures and Outbound Event Payloads.
"""

from django.test import TestCase
from apps.api.webhook_dispatcher import WebhookDispatcher

class WebhookDispatcherTestCase(TestCase):
    def test_hmac_sha256_signature_generation(self):
        secret = "super_secret_webhook_key_2026"
        payload = '{"event": "sales_order.created", "order_id": 1001}'
        sig = WebhookDispatcher.generate_hmac_signature(secret, payload)
        self.assertTrue(sig.startswith("sha256="))
        self.assertEqual(len(sig), 7 + 64)  # 'sha256=' + 64 hex chars

    def test_construct_webhook_payload(self):
        secret = "key123"
        envelope = WebhookDispatcher.construct_webhook_payload(
            event_type="customer.invoice_paid",
            event_data={"invoice_number": "INV-2026-0001", "amount": 5000.0},
            secret_key=secret
        )
        self.assertEqual(envelope['headers']['X-Nexus-Event'], "customer.invoice_paid")
        self.assertIn('X-Nexus-Signature', envelope['headers'])
        self.assertEqual(envelope['payload']['data']['invoice_number'], "INV-2026-0001")
