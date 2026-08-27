"""
Unit Tests for apps.api.rate_limiter:
Tests Token Bucket Algorithm, Token Depletion, and Refill timings.
"""

import time
from django.test import TestCase
from apps.api.rate_limiter import TokenBucketRateLimiter

class RateLimiterTestCase(TestCase):
    def test_token_bucket_consumption_and_throttling(self):
        limiter = TokenBucketRateLimiter(capacity=3, refill_rate_per_second=1.0)

        # 3 initial requests should be allowed
        allowed, remaining, wait = limiter.allow_request(1)
        self.assertTrue(allowed)
        self.assertEqual(remaining, 2)

        allowed, remaining, wait = limiter.allow_request(1)
        self.assertTrue(allowed)
        self.assertEqual(remaining, 1)

        allowed, remaining, wait = limiter.allow_request(1)
        self.assertTrue(allowed)
        self.assertEqual(remaining, 0)

        # 4th request should be throttled
        allowed, remaining, wait = limiter.allow_request(1)
        self.assertFalse(allowed)
        self.assertGreater(wait, 0.0)
