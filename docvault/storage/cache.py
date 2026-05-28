import time
import hashlib
import json
from collections import OrderedDict
from datetime import datetime, timedelta
from dataclasses import dataclass


@dataclass
class CacheEntry:
    key: str
    value: object
    created_at: float
    ttl_seconds: float
    hits: int = 0
    size_bytes: int = 0

    @property
    def is_expired(self):
        return time.time() > self.created_at + self.ttl_seconds

    @property
    def age_seconds(self):
        return time.time() - self.created_at


class LRUCache:
    def __init__(self, max_size=1000, default_ttl=300):
        self._cache = OrderedDict()
        self._max_size = max_size
        self._default_ttl = default_ttl
        self._hits = 0
        self._misses = 0

    def get(self, key):
        if key not in self._cache:
            self._misses += 1
            return None

        entry = self._cache[key]
        if entry.is_expired:
            del self._cache[key]
            self._misses += 1
            return None

        entry.hits += 1
        self._hits += 1
        self._cache.move_to_end(key)
        return entry.value

    def set(self, key, value, ttl=None):
        if ttl is None:
            ttl = self._default_ttl

        if key in self._cache:
            del self._cache[key]

        while len(self._cache) >= self._max_size:
            self._cache.popitem(last=False)

        size = len(json.dumps(value, default=str)) if value is not None else 0
        self._cache[key] = CacheEntry(
            key=key, value=value,
            created_at=time.time(),
            ttl_seconds=ttl,
            size_bytes=size,
        )

    def delete(self, key):
        if key in self._cache:
            del self._cache[key]
            return True
        return False

    def clear(self):
        self._cache.clear()
        self._hits = 0
        self._misses = 0

    def has(self, key):
        if key not in self._cache:
            return False
        return not self._cache[key].is_expired

    def cleanup_expired(self):
        expired = [k for k, v in self._cache.items() if v.is_expired]
        for k in expired:
            del self._cache[k]
        return len(expired)

    @property
    def size(self):
        return len(self._cache)

    @property
    def hit_rate(self):
        total = self._hits + self._misses
        if total == 0:
            return 0.0
        return round(self._hits / total * 100, 1)

    def get_stats(self):
        total_size = sum(e.size_bytes for e in self._cache.values())
        return {
            "entries": len(self._cache),
            "max_size": self._max_size,
            "hits": self._hits,
            "misses": self._misses,
            "hit_rate": self.hit_rate,
            "total_size_bytes": total_size,
            "oldest_age": max((e.age_seconds for e in self._cache.values()), default=0),
        }

    def get_or_set(self, key, factory_fn, ttl=None):
        value = self.get(key)
        if value is not None:
            return value
        value = factory_fn()
        self.set(key, value, ttl)
        return value


def make_cache_key(*args, **kwargs):
    parts = [str(a) for a in args]
    parts.extend(f"{k}={v}" for k, v in sorted(kwargs.items()))
    key_str = "|".join(parts)
    return hashlib.md5(key_str.encode()).hexdigest()[:16]


class QueryCache:
    def __init__(self, cache=None):
        self.cache = cache or LRUCache(max_size=200, default_ttl=60)

    def cached_list(self, db, **kwargs):
        key = make_cache_key("list", **kwargs)
        result = self.cache.get(key)
        if result is not None:
            return result
        result = db.list_docs(**kwargs)
        self.cache.set(key, result)
        return result

    def cached_search(self, search_index, query, **kwargs):
        key = make_cache_key("search", query, **kwargs)
        result = self.cache.get(key)
        if result is not None:
            return result
        result = search_index.search(query, **kwargs)
        self.cache.set(key, result)
        return result

    def cached_stats(self, db):
        key = "db_stats"
        result = self.cache.get(key)
        if result is not None:
            return result
        result = db.get_stats()
        self.cache.set(key, result, ttl=30)
        return result

    def invalidate_doc(self, doc_id):
        self.cache.clear()

    def invalidate_all(self):
        self.cache.clear()
