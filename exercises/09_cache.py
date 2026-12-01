"""
EXERCISE 9 - Caching: avoid repeated slow calls
===============================================
`profile(user_id)` is slow (0.2s). Many requests ask for the same users.

PART 1 - A dict as a cache
PART 2 - functools.lru_cache
    cache_info(); why not use it on methods or async functions?
PART 3 - A hand-written LRU with OrderedDict and a maximum size
PART 4 - TTL: entries expire after N seconds
PART 5 - Thread-safe
    10 threads ask for the same user: how many real calls?
PART 6 - Cache stampede: singleflight with threads
    A single real call per key even when 10 threads arrive together.
PART 7 - Singleflight with asyncio

KEYWORDS: cache, dict, lru_cache, LRU, OrderedDict, move_to_end, TTL, expiry,
          thread-safe cache, cache stampede, singleflight, Future, asyncio.Task
"""
import asyncio
import threading
import time
from collections import OrderedDict
from concurrent.futures import Future, ThreadPoolExecutor
from functools import lru_cache

calls = 0
calls_lock = threading.Lock()


def profile(user_id: int) -> dict:
    global calls
    with calls_lock:
        calls += 1
    time.sleep(0.2)
    return {"id": user_id, "name": f"user{user_id}"}


REQUESTS = [1, 2, 1, 3, 1, 2, 4, 1]


def measure(name: str, fn) -> None:
    global calls
    calls = 0
    start = time.perf_counter()
    fn()
    print(f"{name}: {calls} real calls in {time.perf_counter() - start:.2f}s")


# PART 1 - simple; but it grows forever and entries never expire
dict_cache: dict[int, dict] = {}


def profile_dict(uid: int) -> dict:
    if uid not in dict_cache:
        dict_cache[uid] = profile(uid)
    return dict_cache[uid]


# PART 2 - lru_cache: hashable arguments; on a method it keeps `self` alive;
# on an async function it would cache the COROUTINE (usable only once).
@lru_cache(maxsize=2)
def profile_lru(uid: int) -> dict:
    return profile(uid)


# PART 3 - LRU: OrderedDict remembers order; move_to_end = "just used";
# popitem(last=False) drops the least recent.
class LRU:
    def __init__(self, capacity: int) -> None:
        self.capacity = capacity
        self.data: OrderedDict[int, dict] = OrderedDict()

    def get(self, k):
        if k not in self.data:
            return None
        self.data.move_to_end(k)
        return self.data[k]

    def put(self, k, v) -> None:
        self.data[k] = v
        self.data.move_to_end(k)
        if len(self.data) > self.capacity:
            self.data.popitem(last=False)


# PART 4 + 5 - TTL + LRU + lock
class TTLCache:
    def __init__(self, capacity: int, ttl: float) -> None:
        self.capacity, self.ttl = capacity, ttl
        self.data: OrderedDict[int, tuple[float, dict]] = OrderedDict()
        self.lock = threading.Lock()

    def get(self, k):
        with self.lock:
            entry = self.data.get(k)
            if entry is None:
                return None
            expires, v = entry
            if time.monotonic() > expires:        # expired: drop it
                del self.data[k]
                return None
            self.data.move_to_end(k)
            return v

    def put(self, k, v) -> None:
        with self.lock:
            self.data[k] = (time.monotonic() + self.ttl, v)
            self.data.move_to_end(k)
            while len(self.data) > self.capacity:
                self.data.popitem(last=False)


def cached(cache: TTLCache, uid: int) -> dict:
    v = cache.get(uid)
    if v is None:                     # note: two threads can get here together
        v = profile(uid)              # -> duplicate calls (cache stampede)
        cache.put(uid, v)
    return v


# PART 6 - singleflight: the first thread for a key makes the call,
# the others wait on the same Future.
class SingleFlight:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.in_flight: dict[int, Future] = {}

    def run(self, k, fn):
        with self.lock:
            fut = self.in_flight.get(k)
            leader = fut is None
            if leader:
                fut = Future()
                self.in_flight[k] = fut
        if leader:
            try:
                fut.set_result(fn())
            except Exception as e:
                fut.set_exception(e)
            finally:
                with self.lock:
                    del self.in_flight[k]
        return fut.result()


# PART 7 - asyncio: a dict key -> Task is enough (no await between check and insert)
async def profile_async(uid: int) -> dict:
    global calls
    calls += 1
    await asyncio.sleep(0.2)
    return {"id": uid}


in_flight_async: dict[int, asyncio.Task] = {}


async def profile_singleflight(uid: int) -> dict:
    if uid not in in_flight_async:
        task = asyncio.create_task(profile_async(uid))
        in_flight_async[uid] = task
        task.add_done_callback(lambda _: in_flight_async.pop(uid, None))
    return await in_flight_async[uid]


if __name__ == "__main__":
    measure("PART 1 dict     ", lambda: [profile_dict(u) for u in REQUESTS])
    measure("PART 2 lru(2)   ", lambda: [profile_lru(u) for u in REQUESTS])
    print("   ", profile_lru.cache_info())

    lru = LRU(2)
    lru.put(1, "a"); lru.put(2, "b"); lru.get(1); lru.put(3, "c")
    print("PART 3 LRU after put(3): keys", list(lru.data), "(2 evicted: least recent)")

    c = TTLCache(capacity=10, ttl=0.3)
    measure("PART 4 TTL fresh  ", lambda: [cached(c, u) for u in (1, 1, 2)])
    time.sleep(0.35)
    measure("PART 4 TTL expired", lambda: [cached(c, u) for u in (1, 2)])

    c = TTLCache(capacity=10, ttl=10)
    with ThreadPoolExecutor(10) as pool:
        measure("PART 5 10 threads, cache only (stampede)", lambda: list(pool.map(lambda _: cached(c, 7), range(10))))
        sf, c2 = SingleFlight(), TTLCache(10, 10)

        def with_singleflight(uid: int) -> dict:
            v = c2.get(uid)
            if v is None:
                v = sf.run(uid, lambda: profile(uid))
                c2.put(uid, v)
            return v
        measure("PART 6 10 threads + singleflight       ", lambda: list(pool.map(lambda _: with_singleflight(7), range(10))))

    async def main():
        await asyncio.gather(*(profile_singleflight(9) for _ in range(10)))
    measure("PART 7 asyncio singleflight           ", lambda: asyncio.run(main()))
