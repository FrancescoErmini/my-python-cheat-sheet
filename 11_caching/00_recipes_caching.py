"""
CACHING RECIPES - memoise, bound, expire, avoid duplicate calls
===============================================================
Find your case in the index, jump to the function: under the signature you'll find
USE WHEN / WHAT IT DOES / WATCH OUT. Demo: `python 11_caching/00_recipes_caching.py`

<!-- INDEX -->
INDEX (use case -> function)

1. SIMPLE CACHES

  - fibonacci()                            a PURE function (same input -> same output) called often with the same arguments, few distinct inputs (recursion, DP).
  - load_config()                          memoising, but with a MAXIMUM number of entries.
  - LRUCache                               you need to implement an LRU cache "by hand" (a classic exercise) or you need explicit get/put.
  - TTLCache                               data goes stale after a while (prices, tokens, profiles): you need expiry + a maximum size, used by several threads.
  - ttl_cache()                            you want a @ttl_cache(60) decorator on a function.

2. CACHE STAMPEDE: MANY IDENTICAL REQUESTS AT ONCE

  - SingleFlight                           when a cache entry expires, 100 requests arrive for the same key and fire 100 expensive calls (cache stampede).
  - get_or_load()                          the complete thread-safe "cache-aside" pattern: read from the cache, on a miss load ONCE and store.
  - AsyncSingleFlight                      the same stampede problem, but in asyncio code.

3. OTHER COMMON CASES

  - cache_key()                            building a cache key for calls with many parameters (user/tenant, model, prompt, temperature, language...).
  - Repo                                   you need to cache the result of a METHOD (per instance).
  - NegativeCache                          many requests for keys that DON'T exist (missing user) hammer the DB on every miss.
  - invalidate_prefix()                    some data changes and you must drop every related cache entry (e.g. all keys "user:42:*").
  - async_ttl_cache()                      memoising an ASYNC function (lru_cache doesn't work: it would cache the coroutine) with expiry and no duplicate concurrent calls.
  - disk_cache()                           expensive results to keep between runs (embeddings, API responses during development).
<!-- /INDEX -->
"""
import asyncio
import functools
import threading
import time
from collections import OrderedDict
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from typing import Any


# =============================================================================
# 1. SIMPLE CACHES
# =============================================================================
@functools.cache
def fibonacci(n: int) -> int:
    """
    USE WHEN:     a PURE function (same input -> same output) called often with
                  the same arguments, few distinct inputs (recursion, DP).
    WHAT IT DOES: functools.cache (= lru_cache(maxsize=None)): unbounded memo.
    WATCH OUT:    grows without limit; arguments must be hashable; don't use it on methods
                  (it keeps self alive) or async functions (it would cache the coroutine).
    """
    return n if n < 2 else fibonacci(n - 1) + fibonacci(n - 2)


@functools.lru_cache(maxsize=256)
def load_config(name: str) -> dict:
    """
    USE WHEN:     memoising, but with a MAXIMUM number of entries.
    WHAT IT DOES: lru_cache(maxsize=N): when full it evicts the least recently used;
                  .cache_info() for hits/misses, .cache_clear() to empty it.
    WATCH OUT:    it limits the NUMBER of entries, not bytes. Thread-safe for basic use.
    """
    time.sleep(0.05)
    return {"name": name}


class LRUCache:
    """
    USE WHEN:     you need to implement an LRU cache "by hand" (a classic exercise)
                  or you need explicit get/put.
    WHAT IT DOES: OrderedDict: get moves the key to the end (move_to_end = just used);
                  put over capacity drops the first one (popitem(last=False)). O(1).
    WATCH OUT:    not thread-safe: add a lock if several threads use it.
    """

    def __init__(self, capacity: int) -> None:
        self.capacity = capacity
        self.data: OrderedDict = OrderedDict()

    def get(self, k, default=None):
        if k not in self.data:
            return default
        self.data.move_to_end(k)
        return self.data[k]

    def put(self, k, v) -> None:
        self.data[k] = v
        self.data.move_to_end(k)
        if len(self.data) > self.capacity:
            self.data.popitem(last=False)


class TTLCache:
    """
    USE WHEN:     data goes stale after a while (prices, tokens, profiles):
                  you need expiry + a maximum size, used by several threads.
    WHAT IT DOES: LRU + per-entry expiry (monotonic timestamp) + a lock.
    WATCH OUT:    "lazy" expiry (checked on read). Library: cachetools.TTLCache
                  (not thread-safe on its own).
    """

    def __init__(self, capacity: int, ttl: float) -> None:
        self.capacity, self.ttl = capacity, ttl
        self.data: OrderedDict = OrderedDict()
        self.lock = threading.Lock()

    def get(self, k, default=None):
        with self.lock:
            entry = self.data.get(k)
            if entry is None:
                return default
            expires, v = entry
            if time.monotonic() >= expires:
                del self.data[k]
                return default
            self.data.move_to_end(k)
            return v

    def put(self, k, v) -> None:
        with self.lock:
            self.data[k] = (time.monotonic() + self.ttl, v)
            self.data.move_to_end(k)
            while len(self.data) > self.capacity:
                self.data.popitem(last=False)


def ttl_cache(ttl: float, maxsize: int = 128):
    """
    USE WHEN:     you want a @ttl_cache(60) decorator on a function.
    WHAT IT DOES: uses TTLCache with key = (args, sorted kwargs).
    WATCH OUT:    keys must be hashable; add the user/tenant to the key if the data
                  depends on who is calling.
    """
    def deco(fn):
        c = TTLCache(maxsize, ttl)
        missing = object()

        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            k = (args, tuple(sorted(kwargs.items())))
            v = c.get(k, missing)
            if v is missing:
                v = fn(*args, **kwargs)
                c.put(k, v)
            return v
        wrapper.cache = c
        return wrapper
    return deco


# =============================================================================
# 2. CACHE STAMPEDE: MANY IDENTICAL REQUESTS AT ONCE
# =============================================================================
class SingleFlight:
    """
    USE WHEN:     when a cache entry expires, 100 requests arrive for the same key
                  and fire 100 expensive calls (cache stampede).
    WHAT IT DOES: the first thread per key makes the call; the others wait on the
                  same Future and receive the same result (or error).
    WATCH OUT:    remove the key when the call ends, even on error.
                  Across processes/pods you need a distributed lock (Redis SET NX).
    """

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.in_flight: dict[Any, Future] = {}

    def run(self, key, fn: Callable[[], Any]) -> Any:
        with self.lock:
            fut = self.in_flight.get(key)
            leader = fut is None
            if leader:
                fut = self.in_flight[key] = Future()
        if leader:
            try:
                fut.set_result(fn())
            except Exception as e:
                fut.set_exception(e)
            finally:
                with self.lock:
                    del self.in_flight[key]
        return fut.result()


def get_or_load(cache: TTLCache, sf: SingleFlight, key, load: Callable[[], Any]) -> Any:
    """
    USE WHEN:     the complete thread-safe "cache-aside" pattern: read from the cache,
                  on a miss load ONCE and store.
    WHAT IT DOES: TTLCache.get -> on a miss SingleFlight.run(load) -> put.
    WATCH OUT:    this is the pattern to reach for when caching expensive API/LLM calls.
    """
    missing = object()
    v = cache.get(key, missing)
    if v is missing:
        v = sf.run(key, load)
        cache.put(key, v)
    return v


class AsyncSingleFlight:
    """
    USE WHEN:     the same stampede problem, but in asyncio code.
    WHAT IT DOES: dict key -> Task; the others await the same Task
                  (asyncio.shield: if one caller is cancelled, the work continues).
    WATCH OUT:    no await between the check and the insert into the dict.
    """

    def __init__(self) -> None:
        self.in_flight: dict[Any, asyncio.Task] = {}

    async def run(self, key, fn: Callable[[], Any]) -> Any:
        if key not in self.in_flight:
            task = asyncio.create_task(fn())
            self.in_flight[key] = task
            task.add_done_callback(lambda _: self.in_flight.pop(key, None))
        return await asyncio.shield(self.in_flight[key])


# =============================================================================
# 3. OTHER COMMON CASES
# =============================================================================
def cache_key(*parts: Any, **params: Any) -> str:
    """
    USE WHEN:     building a cache key for calls with many parameters
                  (user/tenant, model, prompt, temperature, language...).
    WHAT IT DOES: JSON with sorted keys -> sha256: same request = same key,
                  fixed length.
    WATCH OUT:    include EVERYTHING that changes the result (tenant and permissions
                  too) or you risk showing one user's data to another.
    """
    import hashlib
    import json
    raw = json.dumps({"p": parts, "k": params}, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode()).hexdigest()


class Repo:
    """
    USE WHEN:     you need to cache the result of a METHOD (per instance).
    WHAT IT DOES: @functools.cached_property for expensive attributes with no arguments;
                  a self._cache dict for methods with arguments (see search()).
    WATCH OUT:    @lru_cache on methods keeps instances alive (self is in the key):
                  memory leak.
    """

    def __init__(self, name: str) -> None:
        self.name = name
        self._cache: dict = {}

    @functools.cached_property
    def stats(self) -> dict:
        time.sleep(0.05)
        return {"rows": 42}

    def search(self, q: str) -> str:
        if q not in self._cache:              # per-instance cache, dies with the object
            self._cache[q] = f"{self.name}:{q}"
        return self._cache[q]


class NegativeCache(TTLCache):
    """
    USE WHEN:     many requests for keys that DON'T exist (missing user)
                  hammer the DB on every miss.
    WHAT IT DOES: also stores "not found" (a sentinel) with a shorter TTL.
    WATCH OUT:    keep the negative TTL short: the item might be created soon.
    """
    NOT_FOUND = object()

    def __init__(self, capacity: int, ttl: float, negative_ttl: float) -> None:
        super().__init__(capacity, ttl)
        self.negatives = TTLCache(capacity, negative_ttl)

    def get_or_load(self, k, load: Callable[[], Any]) -> Any:
        if (v := self.get(k)) is not None:
            return v
        if self.negatives.get(k) is self.NOT_FOUND:
            return None
        v = load()
        if v is None:
            self.negatives.put(k, self.NOT_FOUND)
        else:
            self.put(k, v)
        return v


def invalidate_prefix(cache: TTLCache, prefix: str) -> int:
    """
    USE WHEN:     some data changes and you must drop every related cache entry
                  (e.g. all keys "user:42:*").
    WHAT IT DOES: removes string keys starting with the prefix; returns how many.
    WATCH OUT:    O(n) over the keys; with Redis use SCAN + DEL or tags/versions in the key.
                  Alternative: a "version" in the key (user:42:v7) that you bump.
    """
    with cache.lock:
        to_remove = [k for k in cache.data if isinstance(k, str) and k.startswith(prefix)]
        for k in to_remove:
            del cache.data[k]
    return len(to_remove)


def async_ttl_cache(ttl: float):
    """
    USE WHEN:     memoising an ASYNC function (lru_cache doesn't work: it would cache
                  the coroutine) with expiry and no duplicate concurrent calls.
    WHAT IT DOES: dict key -> (expiry, Task): concurrent requests await the same
                  Task; after the TTL it recomputes; failed Tasks are removed.
    WATCH OUT:    it lives in a single event loop.
    """
    def deco(fn):
        entries: dict = {}

        @functools.wraps(fn)
        async def wrapper(*args):
            now = time.monotonic()
            entry = entries.get(args)
            if entry is None or entry[0] < now:
                task = asyncio.ensure_future(fn(*args))
                entries[args] = (now + ttl, task)
                task.add_done_callback(lambda t: entries.pop(args, None) if t.exception() else None)
            return await asyncio.shield(entries[args][1])
        return wrapper
    return deco


def disk_cache(path: str, key: str, compute: Callable[[], Any]) -> Any:
    """
    USE WHEN:     expensive results to keep between runs
                  (embeddings, API responses during development).
    WHAT IT DOES: shelve (a persistent dict on disk, pickled values): reads if present,
                  otherwise computes and stores.
    WATCH OUT:    not thread/process-safe; to share between processes use SQLite or Redis.
    """
    import shelve
    with shelve.open(path) as db:
        if key not in db:
            db[key] = compute()
        return db[key]


# =============================================================================
# DEMO
# =============================================================================
if __name__ == "__main__":
    start = time.perf_counter()
    print(f"fibonacci(200) = {str(fibonacci(200))[:15]}... in {time.perf_counter() - start:.4f}s")
    [load_config(n) for n in ("a", "b", "a", "a")]
    print("lru_cache:", load_config.cache_info())
    lru = LRUCache(2)
    lru.put("a", 1); lru.put("b", 2); lru.get("a"); lru.put("c", 3)
    print("LRUCache keys:", list(lru.data))
    tc = TTLCache(10, 0.1)
    tc.put("x", 1)
    print("TTLCache:", tc.get("x"), end=" -> ")
    time.sleep(0.12)
    print(tc.get("x", "expired"))

    n = {"c": 0}

    @ttl_cache(ttl=0.1)
    def price(sku: str) -> float:
        n["c"] += 1
        return 9.99
    price("a"); price("a"); time.sleep(0.12); price("a")
    print("ttl_cache: real calls", n["c"])

    n["c"] = 0

    def slow():
        n["c"] += 1
        time.sleep(0.1)
        return "v"
    cache, sf = TTLCache(100, 60), SingleFlight()
    with ThreadPoolExecutor(20) as pool:
        list(pool.map(lambda _: get_or_load(cache, sf, "k", slow), range(20)))
    print("get_or_load: 20 threads ->", n["c"], "real call")

    async def demo_async():
        sfa, c = AsyncSingleFlight(), {"n": 0}

        async def slow_async():
            c["n"] += 1
            await asyncio.sleep(0.1)
            return "v"
        await asyncio.gather(*(sfa.run("k", slow_async) for _ in range(20)))
        return c["n"]
    print("AsyncSingleFlight: 20 coroutines ->", asyncio.run(demo_async()), "real call")

    print("cache_key:", cache_key("tenant-a", "summarise", model="m1", temperature=0)[:16],
          "== same?", cache_key("tenant-a", "summarise", temperature=0, model="m1") ==
          cache_key("tenant-a", "summarise", model="m1", temperature=0))
    r = Repo("r1")
    start = time.perf_counter()
    r.stats; r.stats
    print(f"cached_property: 2 accesses in {time.perf_counter() - start:.2f}s, search: {r.search('x')}")
    n["c"] = 0

    def missing_user():
        n["c"] += 1
        return None
    nc = NegativeCache(10, 60, 1)
    [nc.get_or_load("user:999", missing_user) for _ in range(5)]
    print("NegativeCache: 5 requests for a missing key ->", n["c"], "DB query")
    tc2 = TTLCache(10, 60)
    for k in ("user:42:profile", "user:42:orders", "user:7:profile"):
        tc2.put(k, 1)
    print("invalidate_prefix:", invalidate_prefix(tc2, "user:42:"), "removed, remaining", list(tc2.data))

    async def demo_async_cache():
        count = {"n": 0}

        @async_ttl_cache(ttl=0.1)
        async def weather(city: str) -> str:
            count["n"] += 1
            await asyncio.sleep(0.05)
            return f"sunny in {city}"
        await asyncio.gather(*(weather("Rome") for _ in range(10)))
        await weather("Rome")
        await asyncio.sleep(0.15)
        await weather("Rome")
        return count["n"]
    print("async_ttl_cache: 12 calls (1 after TTL) ->", asyncio.run(demo_async_cache()), "real")
    import tempfile
    import os
    db_path = os.path.join(tempfile.mkdtemp(), "cache")
    disk_cache(db_path, "k", lambda: "computed")
    print("disk_cache:", disk_cache(db_path, "k", lambda: "NOT recomputed"))
