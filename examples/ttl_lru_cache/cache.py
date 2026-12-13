"""Bounded, single-threaded TTL/LRU cache with executable tests."""
from collections import OrderedDict
from math import isfinite
from time import monotonic
import unittest


class TTLCache:
    """Expire entries at their deadline; evict least recently used live entry.

    Example:
        cache = TTLCache(128, 30)
        cache.put("user:1", {"name": "Ada"})
        user = cache.get("user:1")

    Use a monotonic clock. Values are stored by reference. Not thread-safe.
    Expiration cleanup is O(n) on insertion; lookup is O(1).
    """
    def __init__(self, capacity, ttl, clock=monotonic):
        if type(capacity) is not int or capacity < 1:
            raise ValueError("capacity must be a positive integer")
        if not isfinite(ttl) or ttl <= 0:
            raise ValueError("ttl must be finite and positive")
        self.capacity, self.ttl, self.clock = capacity, ttl, clock
        self._items = OrderedDict()

    def put(self, key, value):
        now = self.clock()
        for old_key, (_, deadline) in list(self._items.items()):
            if deadline <= now:
                del self._items[old_key]
        self._items[key] = (value, now + self.ttl)
        self._items.move_to_end(key)
        if len(self._items) > self.capacity:
            self._items.popitem(last=False)

    def get(self, key, default=None):
        if key not in self._items:
            return default
        value, deadline = self._items[key]
        if deadline <= self.clock():
            del self._items[key]
            return default
        self._items.move_to_end(key)
        return value


class CacheTests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.cache = TTLCache(2, 5, lambda: self.now)

    def test_expiration_boundary(self):
        self.cache.put("a", 1)
        self.now = 4
        self.assertEqual(self.cache.get("a"), 1)
        self.now = 5
        self.assertIsNone(self.cache.get("a"))

    def test_lru(self):
        self.cache.put("a", 1)
        self.cache.put("b", 2)
        self.cache.get("a")
        self.cache.put("c", 3)
        self.assertIsNone(self.cache.get("b"))
        self.assertEqual(self.cache.get("a"), 1)

    def test_expired_before_eviction(self):
        self.cache.put("a", 1)
        self.now = 3
        self.cache.put("b", 2)
        self.cache.get("a")
        self.now = 5
        self.cache.put("c", 3)
        self.assertEqual(self.cache.get("b"), 2)

    def test_update_refreshes_deadline(self):
        self.cache.put("a", 1)
        self.now = 4
        self.cache.put("a", 2)
        self.now = 5
        self.assertEqual(self.cache.get("a"), 2)

    def test_default_and_validation(self):
        self.assertEqual(self.cache.get("missing", 9), 9)
        for capacity, ttl in [(0, 1), (True, 1), (1, 0), (1, float("nan"))]:
            with self.assertRaises(ValueError):
                TTLCache(capacity, ttl)


if __name__ == "__main__":
    unittest.main()
