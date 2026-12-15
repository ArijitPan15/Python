"""Thread-safe, in-process token bucket for backend rate limiting.

Run tests: python token_bucket.py
Example: limiter = TokenBucket(10, 2); limiter.allow()
Capacity is the burst limit; rate is tokens per second.
Use one instance per client if isolation is needed. This is not a
distributed limiter: separate processes do not share state.
"""
import math
import threading
import time
import unittest


class TokenBucket:
    def __init__(self, capacity, rate, clock=time.monotonic):
        if not all(math.isfinite(x) and x > 0 for x in (capacity, rate)):
            raise ValueError("capacity and rate must be positive and finite")
        self.capacity = capacity
        self.rate = rate
        self._clock = clock
        self._tokens = capacity
        self._last = clock()
        self._lock = threading.Lock()

    def allow(self, cost=1):
        """Consume cost tokens if available; return a boolean without waiting."""
        if not math.isfinite(cost) or not 0 < cost <= self.capacity:
            raise ValueError("cost must be positive and at most capacity")
        with self._lock:
            now = self._clock()
            elapsed = max(0, now - self._last)
            self._last = max(now, self._last)
            self._tokens = min(self.capacity, self._tokens + elapsed * self.rate)
            if self._tokens < cost:
                return False
            self._tokens -= cost
            return True


class TokenBucketTests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.bucket = TokenBucket(3, 2, lambda: self.now)

    def test_burst(self):
        self.assertEqual([self.bucket.allow() for _ in range(4)],
                         [True, True, True, False])

    def test_refill(self):
        self.assertTrue(self.bucket.allow(3))
        self.now = 0.25
        self.assertFalse(self.bucket.allow())
        self.now = 0.5
        self.assertTrue(self.bucket.allow())

    def test_capacity(self):
        self.now = 100
        self.assertTrue(self.bucket.allow(3))
        self.assertFalse(self.bucket.allow())

    def test_invalid(self):
        for cost in (0, -1, 4, float("nan")):
            with self.assertRaises(ValueError):
                self.bucket.allow(cost)
        with self.assertRaises(ValueError):
            TokenBucket(1, 0)

    def test_concurrent_burst(self):
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: self.bucket.allow(), range(30)))
        self.assertEqual(sum(results), 3)


if __name__ == "__main__":
    unittest.main()
