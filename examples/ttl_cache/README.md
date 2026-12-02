# TTL + LRU cache

A standard-library example of a bounded in-process cache. Entries expire a fixed number of seconds after insertion; reads update recency but do not extend lifetime. Missing and expired keys raise KeyError, so None is a valid cached value.

```python
from cache import TTLCache
cache = TTLCache(capacity=100, ttl=30)
cache.put('user:1', {'name': 'Demo'})
print(cache.get('user:1'))
```

Run `python -m unittest discover -s . -v` from this directory. Tests inject a fake monotonic clock and never sleep.

Reads are O(1) on average; writes scan up to capacity entries to purge expired items before LRU eviction. This educational implementation is not thread-safe or distributed; use locking or a production cache for concurrent workloads.
