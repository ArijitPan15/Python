"""Bounded LRU cache with per-entry expiration."""
from collections import OrderedDict
from time import monotonic
from math import isfinite


class TTLCache:
    def __init__(self, capacity, ttl, clock=monotonic):
        if type(capacity) is not int or capacity < 1:
            raise ValueError('capacity must be a positive integer')
        if not isfinite(ttl) or ttl <= 0:
            raise ValueError('ttl must be positive and finite')
        self.capacity, self.ttl, self.clock = capacity, ttl, clock
        self._items = OrderedDict()

    def put(self, key, value):
        now = self.clock()
        for k, (_, expiry) in list(self._items.items()):
            if expiry <= now:
                del self._items[k]
        self._items[key] = (value, now + self.ttl)
        self._items.move_to_end(key)
        if len(self._items) > self.capacity:
            self._items.popitem(last=False)

    def get(self, key):
        value, expiry = self._items[key]
        if expiry <= self.clock():
            del self._items[key]
            raise KeyError(key)
        self._items.move_to_end(key)
        return value
