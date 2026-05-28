import time
from docvault.storage.cache import LRUCache, make_cache_key, CacheEntry, QueryCache


def test_set_and_get():
    c = LRUCache()
    c.set("key1", "value1")
    assert c.get("key1") == "value1"


def test_miss():
    c = LRUCache()
    assert c.get("nonexistent") is None


def test_expiration():
    c = LRUCache(default_ttl=0.1)
    c.set("expire", "soon")
    time.sleep(0.2)
    assert c.get("expire") is None


def test_lru_eviction():
    c = LRUCache(max_size=3)
    c.set("a", 1)
    c.set("b", 2)
    c.set("c", 3)
    c.set("d", 4)
    assert c.get("a") is None
    assert c.get("d") == 4


def test_delete():
    c = LRUCache()
    c.set("del", "me")
    assert c.delete("del")
    assert c.get("del") is None


def test_delete_nonexistent():
    c = LRUCache()
    assert not c.delete("fake")


def test_clear():
    c = LRUCache()
    c.set("a", 1)
    c.set("b", 2)
    c.clear()
    assert c.size == 0


def test_has():
    c = LRUCache()
    c.set("exists", True)
    assert c.has("exists")
    assert not c.has("nope")


def test_hit_rate():
    c = LRUCache()
    c.set("key", "val")
    c.get("key")
    c.get("key")
    c.get("miss")
    assert c.hit_rate > 50


def test_cleanup():
    c = LRUCache(default_ttl=0.1)
    c.set("a", 1)
    c.set("b", 2)
    time.sleep(0.2)
    removed = c.cleanup_expired()
    assert removed == 2


def test_stats():
    c = LRUCache()
    c.set("k", "v")
    c.get("k")
    stats = c.get_stats()
    assert stats["entries"] == 1
    assert stats["hits"] == 1


def test_get_or_set():
    c = LRUCache()
    val = c.get_or_set("computed", lambda: 42)
    assert val == 42
    val2 = c.get_or_set("computed", lambda: 99)
    assert val2 == 42


def test_make_cache_key():
    k1 = make_cache_key("search", query="python")
    k2 = make_cache_key("search", query="python")
    k3 = make_cache_key("search", query="java")
    assert k1 == k2
    assert k1 != k3


def test_query_cache():
    qc = QueryCache()
    qc.invalidate_all()
    stats = qc.cache.get_stats()
    assert stats["entries"] == 0
