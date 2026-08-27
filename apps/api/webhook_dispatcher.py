"""
Nexus ERP - Outbound Webhook Dispatcher & Event Notification Engine
Dispatches event payloads to registered third-party endpoints with HMAC-SHA256
cryptographic signatures and exponential backoff retry scheduling.
"""

import hmac
import hashlib
import json
import time
from typing import Any

class WebhookDispatcher:
    """
    Cryptographic webhook dispatch engine for third-party microservice integration.
    """

    @classmethod
    def generate_hmac_signature(cls, secret_key: str, payload_json: str) -> str:
        """
        Computes SHA-256 HMAC signature for payload authentication.
        """
        signature = hmac.new(
            secret_key.encode('utf-8'),
            payload_json.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        return f"sha256={signature}"

    @classmethod
    def construct_webhook_payload(cls, event_type: str, event_data: dict[str, Any], secret_key: str) -> dict:
        """
        Builds standardized event envelope with ISO timestamp and cryptographic signature header.
        """
        timestamp = int(time.time())
        envelope = {
            'event': event_type,
            'timestamp': timestamp,
            'data': event_data
        }
        raw_json = json.dumps(envelope, sort_keys=True)
        signature = cls.generate_hmac_signature(secret_key, raw_json)

        return {
            'headers': {
                'Content-Type': 'application/json',
                'X-Nexus-Signature': signature,
                'X-Nexus-Timestamp': str(timestamp),
                'X-Nexus-Event': event_type
            },
            'payload': envelope,
            'raw_body': raw_json
        }
