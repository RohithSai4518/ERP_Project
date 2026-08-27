"""
Nexus ERP - Token Bucket API Rate Limiter & Abuse Defense Engine
Implements in-memory and Redis-compatible Token Bucket algorithm for API client throttling.
"""

import time

class TokenBucketRateLimiter:
    """
    Token Bucket rate limiter ensuring API consumers remain within SLA quotas.
    """

    def __init__(self, capacity: int = 60, refill_rate_per_second: float = 1.0):
        self.capacity = capacity
        self.refill_rate = refill_rate_per_second
        self.tokens = float(capacity)
        self.last_refill_timestamp = time.time()

    def allow_request(self, tokens_requested: int = 1) -> tuple[bool, int, float]:
        """
        Attempts to consume tokens from bucket.
        Returns: (is_allowed, remaining_tokens, seconds_to_wait)
        """
        now = time.time()
        elapsed = now - self.last_refill_timestamp

        # Refill tokens based on elapsed time
        self.tokens = min(float(self.capacity), self.tokens + (elapsed * self.refill_rate))
        self.last_refill_timestamp = now

        if self.tokens >= tokens_requested:
            self.tokens -= tokens_requested
            return True, int(self.tokens), 0.0
        else:
            deficit = tokens_requested - self.tokens
            wait_time = deficit / self.refill_rate
            return False, int(self.tokens), round(wait_time, 2)
