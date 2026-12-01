"""
TOPIC: Caching > LRU and TTL
QUESTION: What is the difference between LRU and TTL caches?

SUMMARY: LRU (Least Recently Used) bounds SIZE: when full, evict the entry
         unused for the longest time. TTL (time-to-live) bounds AGE: entries
         expire after N seconds (freshness). Combine them: bounded + fresh.
         functools.lru_cache: count-based, not bytes; don't use on async
         functions (caches the coroutine object) or methods (holds self).
         cachetools.TTLCache / LRUCache are NOT thread-safe -> add a lock.
KEY IDEA: LRU = capacity. TTL = freshness.
KEYWORDS: LRU cache, TTL cache, OrderedDict, move_to_end, functools.lru_cache,
          functools.cache, cachetools, TTLCache, eviction, expiry, cache_info

LEVELS:
  L1 basic      - functools.lru_cache + cache_info()
  L2 variant    - LRU from scratch with OrderedDict (classic live-coding question)
  L3 production - LRU + TTL combined, thread-safe; cachetools equivalent
"""
import threading
import time
from collections import OrderedDict
from functools import lru_cache


# ---- L1 --------------------------------------------------------------------
@lru_cache(maxsize=128)
def tokenize(text: str) -> tuple[str, ...]:      # args must be hashable
    return tuple(text.split())


# ---- L2 --------------------------------------------------------------------
class LRUCache:
    def __init__(self, capacity: int) -> None:
        self.capacity = capacity
        self.data: OrderedDict[str, object] = OrderedDict()

    def get(self, key: str):
        if key not in self.data:
            return None
        self.data.move_to_end(key)               # mark as most recently used
        return self.data[key]

    def put(self, key: str, value) -> None:
        if key in self.data:
            self.data.move_to_end(key)
        self.data[key] = value
        if len(self.data) > self.capacity:
            self.data.popitem(last=False)        # evict LEAST recently used (front)


# ---- L3 --------------------------------------------------------------------
class TTLLRUCache:
    def __init__(self, capacity: int, ttl: float) -> None:
        self.capacity, self.ttl = capacity, ttl
        self.data: OrderedDict[str, tuple[float, object]] = OrderedDict()
        self.lock = threading.Lock()

    def get(self, key: str):
        with self.lock:
            item = self.data.get(key)
            if item is None:
                return None
            expires, value = item
            if time.monotonic() >= expires:      # lazy expiration on read
                del self.data[key]
                return None
            self.data.move_to_end(key)
            return value

    def put(self, key: str, value) -> None:
        with self.lock:
            self.data[key] = (time.monotonic() + self.ttl, value)
            self.data.move_to_end(key)
            while len(self.data) > self.capacity:
                self.data.popitem(last=False)

# cachetools (pip install cachetools):
#   from cachetools import TTLCache, cached
#   cache = TTLCache(maxsize=1024, ttl=60); lock = threading.Lock()
#   @cached(cache, lock=lock)
#   def embed(text): ...


if __name__ == "__main__":
    tokenize("a b c"); tokenize("a b c")
    print("L1:", tokenize.cache_info())

    lru = LRUCache(2)
    lru.put("a", 1); lru.put("b", 2)
    lru.get("a")                                 # a is now most recent
    lru.put("c", 3)                              # evicts b
    print("L2 keys after eviction:", list(lru.data), "get(b):", lru.get("b"))

    c = TTLLRUCache(capacity=2, ttl=0.1)
    c.put("x", "fresh")
    print("L3 before ttl:", c.get("x"))
    time.sleep(0.12)
    print("L3 after ttl: ", c.get("x"))
