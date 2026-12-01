"""
TOPIC: Caching > cache stampede and singleflight
INTERVIEW Q33: How do you prevent duplicate LLM calls on a cache miss?

ANSWER: Cache stampede: N concurrent requests miss the same key and ALL call
        the backend. Singleflight / request coalescing: keep ONE in-flight
        task per key; other callers await that same task. Check+register with
        no await in between (atomic in asyncio). Remove the pending entry when
        done (also on error). asyncio.shield so one caller's cancellation
        doesn't cancel the shared work. Key must include tenant, model,
        params, permissions/context. Multi-pod -> distributed lock (Redis SET NX).
HOOK:   Cache stampede -> request coalescing: one key, one in-flight call.
KEYWORDS: singleflight, cache stampede, thundering herd, request coalescing,
          dogpile, in-flight dedup, asyncio.shield, Future, cache key, tenant

LEVELS:
  L1 basic      - asyncio singleflight (dict of pending tasks)
  L2 variant    - singleflight + cache + error handling + tenant-scoped key
  L3 production - thread-based singleflight (Future + lock) for sync code
"""
import asyncio
import hashlib
import json
import threading
import time
from concurrent.futures import Future, ThreadPoolExecutor

calls = 0


async def fetch_remote(query: str) -> str:
    global calls
    calls += 1
    await asyncio.sleep(0.1)
    return f"answer({query})"


# ---- L1 --------------------------------------------------------------------
class SingleFlight:
    def __init__(self) -> None:
        self._pending: dict[str, asyncio.Task] = {}

    async def do(self, key: str, fn):
        task = self._pending.get(key)
        if task is None:                               # no await between check & insert
            task = asyncio.create_task(fn())
            self._pending[key] = task
            task.add_done_callback(lambda _: self._pending.pop(key, None))
        return await asyncio.shield(task)              # caller cancel != work cancel


# ---- L2 --------------------------------------------------------------------
def cache_key(tenant: str, model: str, query: str, **params) -> str:
    raw = json.dumps({"t": tenant, "m": model, "p": query, **params}, sort_keys=True)
    return hashlib.sha256(raw.encode()).hexdigest()


class CachedClient:
    def __init__(self) -> None:
        self.cache: dict[str, str] = {}               # add TTL/LRU in prod (see 11_caching/approfondimenti/01_lru_ttl_cache.py)
        self.sf = SingleFlight()

    async def ask(self, tenant: str, query: str, model: str = "m1", temperature: float = 0) -> str:
        key = cache_key(tenant, model, query, temperature=temperature)
        if key in self.cache:
            return self.cache[key]

        async def load() -> str:
            value = await fetch_remote(query)             # if it raises: all waiters get the error,
            self.cache[key] = value                    # pending entry removed -> next call retries
            return value
        return await self.sf.do(key, load)


# ---- L3: threads -------------------------------------------------------------------
class ThreadSingleFlight:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._pending: dict[str, Future] = {}

    def do(self, key: str, fn):
        with self._lock:
            fut = self._pending.get(key)
            leader = fut is None
            if leader:
                fut = Future()
                self._pending[key] = fut
        if leader:
            try:
                fut.set_result(fn())
            except Exception as e:
                fut.set_exception(e)
            finally:
                with self._lock:
                    self._pending.pop(key, None)
        return fut.result()


if __name__ == "__main__":
    async def main():
        global calls
        sf = SingleFlight()
        res = await asyncio.gather(*(sf.do("k", lambda: fetch_remote("hi")) for _ in range(10)))
        print(f"L1: 10 callers, {calls} backend call, results equal: {len(set(res)) == 1}")

        calls = 0
        client = CachedClient()
        await asyncio.gather(*(client.ask("acme", "hi") for _ in range(10)),
                             *(client.ask("globex", "hi") for _ in range(10)))
        await client.ask("acme", "hi")                    # cache hit
        print(f"L2: 21 requests, 2 tenants -> {calls} backend call")
    asyncio.run(main())

    n = [0]

    def slow() -> str:
        n[0] += 1
        time.sleep(0.1)
        return "v"
    tsf = ThreadSingleFlight()
    with ThreadPoolExecutor(10) as ex:
        list(ex.map(lambda _: tsf.do("k", slow), range(10)))
    print(f"L3 threads: 10 callers -> {n[0]} call")
