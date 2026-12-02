import unittest
from cache import TTLCache


class CacheTests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.cache = TTLCache(2, 5, lambda: self.now)

    def test_expiry_boundary(self):
        self.cache.put('a', None)
        self.now = 4
        self.assertIsNone(self.cache.get('a'))
        self.now = 5
        with self.assertRaises(KeyError):
            self.cache.get('a')

    def test_lru(self):
        self.cache.put('a', 1)
        self.cache.put('b', 2)
        self.cache.get('a')
        self.cache.put('c', 3)
        with self.assertRaises(KeyError):
            self.cache.get('b')
        self.assertEqual(self.cache.get('a'), 1)

    def test_refresh(self):
        self.cache.put('a', 1)
        self.now = 4
        self.cache.put('a', 2)
        self.now = 5
        self.assertEqual(self.cache.get('a'), 2)

    def test_expired_recent_entry_does_not_evict_live_entry(self):
        self.cache.put('a', 1)
        self.now = 2
        self.cache.put('b', 2)
        self.cache.get('a')
        self.now = 5
        self.cache.put('c', 3)
        self.assertEqual(self.cache.get('b'), 2)

    def test_invalid_configuration(self):
        for capacity, ttl in [(0, 1), (1, 0), (1, float('nan'))]:
            with self.assertRaises(ValueError):
                TTLCache(capacity, ttl)
