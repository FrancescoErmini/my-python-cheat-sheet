"""
RESILIENCE RECIPES - retry, timeouts, circuit breaker, rate limiting, idempotency
=================================================================================
Find your case in the index, jump to the function: under the signature you'll find
USE WHEN / WHAT IT DOES / WATCH OUT. Demo: `python 10_resilience/00_recipes_resilience.py`

<!-- INDEX -->
INDEX (use case -> function)

1. RETRYING

  - simple_retry()                         you need the simplest possible retry, written in 30 seconds.
  - is_transient()                         deciding WHETHER an error should be retried.
  - retry_decorator()                      you want to add retry to several functions with @retry_decorator(...).
  - async retry_async()                    retry in asyncio code, with an overall time limit.

2. PROTECTING YOURSELF FROM A FAILING SERVICE

  - CircuitBreaker                         an external service is down and you don't want to keep hammering it (or make users wait on every request).
  - with_fallback()                        you have alternatives (secondary provider, cache, default value) if the main source fails.
  - sync_timeout()                         a synchronous function with no timeout parameter might hang.
  - Bulkhead                               one slow service must not consume ALL of the application's threads/connections (resource isolation).

3. RATE LIMITING

  - TokenBucket                            an "N requests per second/minute" limit that allows bursts.
  - SlidingWindow                          a STRICT limit: "never more than N requests in any T-second window".
  - PerUserRateLimiter                     each user / API key / tenant has its own separate limit.

4. NEVER DO THE SAME OPERATION TWICE

  - Idempotency                            the client may repeat a request (retry, double click) and the operation must not run twice (payment, report).

5. COMBINATIONS AND ADVANCED PATTERNS

  - resilient_call()                       the full package for an external call: retry on transient errors, a circuit breaker so a dead service isn't hammered, a fallback if nothing works.
  - hedged_request()                       high tail latency (p99): every now and then a request is very slow and you want to cut the worst cases.
  - Deadline                               a request goes through several steps/services and the TOTAL time is limited (e.g. 2s for the whole HTTP request).
  - degrade_gracefully()                   stale data is better than an error (recommendations, indicative prices).
  - health_check()                         a /health or readiness endpoint: check in parallel that the DB, cache and external APIs respond.
<!-- /INDEX -->
"""
import asyncio
import functools
import random
import sqlite3
import threading
import time
from collections import deque
from collections.abc import Callable
from typing import Any


class HTTPError(Exception):
    def __init__(self, status: int, retry_after: float | None = None) -> None:
        super().__init__(f"HTTP {status}")
        self.status, self.retry_after = status, retry_after


# =============================================================================
# 1. RETRYING
# =============================================================================
def simple_retry(fn: Callable[[], Any], attempts: int = 3, delay: float = 0.05) -> Any:
    """
    USE WHEN:     you need the simplest possible retry, written in 30 seconds.
    WHAT IT DOES: a for loop with try/except; the delay doubles each time (exponential backoff).
    WATCH OUT:    only catch TRANSIENT errors (here TimeoutError/ConnectionError).
    """
    for i in range(attempts):
        try:
            return fn()
        except (TimeoutError, ConnectionError):
            if i == attempts - 1:
                raise
            time.sleep(delay * 2 ** i)


def is_transient(e: Exception) -> bool:
    """
    USE WHEN:     deciding WHETHER an error should be retried.
    WHAT IT DOES: True for timeouts, network errors, HTTP 429 and 5xx; False for 4xx
                  (400 bad request, 401/403 credentials: retrying won't help).
    WATCH OUT:    only retry idempotent operations (or use an idempotency key).
    """
    if isinstance(e, (TimeoutError, ConnectionError)):
        return True
    return isinstance(e, HTTPError) and (e.status == 429 or e.status >= 500)


def retry_decorator(attempts: int = 4, base: float = 0.05, cap: float = 2.0):
    """
    USE WHEN:     you want to add retry to several functions with @retry_decorator(...).
    WHAT IT DOES: exponential backoff with FULL JITTER (random wait between 0 and base*2^i),
                  honours Retry-After when the server sends it, doesn't retry permanent errors.
    WATCH OUT:    jitter stops every client retrying at the same instant
                  (thundering herd). Ready-made library: tenacity.
    """
    def deco(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            for i in range(attempts):
                try:
                    return fn(*args, **kwargs)
                except Exception as e:
                    if not is_transient(e) or i == attempts - 1:
                        raise
                    wait = random.uniform(0, min(cap, base * 2 ** i))
                    if isinstance(e, HTTPError) and e.retry_after:
                        wait = e.retry_after
                    time.sleep(wait)
        return wrapper
    return deco


async def retry_async(fn: Callable[[], Any], attempts: int = 4, base: float = 0.05,
                      total_deadline: float = 5.0) -> Any:
    """
    USE WHEN:     retry in asyncio code, with an overall time limit.
    WHAT IT DOES: like retry_decorator but with await and asyncio.timeout on the total
                  (the budget includes both waits and attempts).
    WATCH OUT:    fn must CREATE the coroutine on each attempt (lambda: call()).
    """
    async with asyncio.timeout(total_deadline):
        for i in range(attempts):
            try:
                return await fn()
            except Exception as e:
                if not is_transient(e) or i == attempts - 1:
                    raise
                await asyncio.sleep(random.uniform(0, base * 2 ** i))


# =============================================================================
# 2. PROTECTING YOURSELF FROM A FAILING SERVICE
# =============================================================================
class CircuitBreaker:
    """
    USE WHEN:     an external service is down and you don't want to keep hammering it
                  (or make users wait on every request).
    WHAT IT DOES: CLOSED (normal) -> after N failures OPEN (fails fast without
                  calling) -> after the cooldown HALF_OPEN (one trial) -> CLOSED if it works.
    WATCH OUT:    thread-safe with a lock; the retry goes INSIDE the breaker, not outside.
    """

    def __init__(self, threshold: int = 3, cooldown: float = 1.0) -> None:
        self.threshold, self.cooldown = threshold, cooldown
        self.state, self.failures, self.opened_at = "CLOSED", 0, 0.0
        self.lock = threading.Lock()

    def call(self, fn: Callable, *args) -> Any:
        with self.lock:
            if self.state == "OPEN":
                if time.monotonic() - self.opened_at < self.cooldown:
                    raise RuntimeError("circuit open: failing fast")
                self.state = "HALF_OPEN"
        try:
            result = fn(*args)
        except Exception:
            with self.lock:
                self.failures += 1
                if self.state == "HALF_OPEN" or self.failures >= self.threshold:
                    self.state, self.opened_at = "OPEN", time.monotonic()
            raise
        with self.lock:
            self.state, self.failures = "CLOSED", 0
        return result


def with_fallback(*sources: Callable[[], Any]) -> Any:
    """
    USE WHEN:     you have alternatives (secondary provider, cache, default value)
                  if the main source fails.
    WHAT IT DOES: tries the sources in order and returns the first successful result.
    WATCH OUT:    if all of them fail, raises an error listing every cause.
    """
    errors = []
    for source in sources:
        try:
            return source()
        except Exception as e:
            errors.append(repr(e))
    raise RuntimeError(f"all sources failed: {errors}")


def sync_timeout(fn: Callable[[], Any], seconds: float) -> Any:
    """
    USE WHEN:     a synchronous function with no timeout parameter might hang.
    WHAT IT DOES: runs it in a thread and waits at most `seconds`
                  (future.result(timeout)); then raises TimeoutError.
    WATCH OUT:    the thread is NOT killed. If the library has a native timeout
                  (requests.get(timeout=...)), use that.
    """
    from concurrent.futures import ThreadPoolExecutor
    pool = ThreadPoolExecutor(1)
    try:
        return pool.submit(fn).result(timeout=seconds)
    finally:
        pool.shutdown(wait=False)


class Bulkhead:
    """
    USE WHEN:     one slow service must not consume ALL of the application's
                  threads/connections (resource isolation).
    WHAT IT DOES: a semaphore per dependency: at most N concurrent calls; when full it
                  rejects immediately instead of queueing.
    WATCH OUT:    one bulkhead per external dependency.
    """

    def __init__(self, max_concurrent: int) -> None:
        self.sem = threading.BoundedSemaphore(max_concurrent)

    def call(self, fn: Callable, *args) -> Any:
        if not self.sem.acquire(blocking=False):
            raise RuntimeError("bulkhead full")
        try:
            return fn(*args)
        finally:
            self.sem.release()


# =============================================================================
# 3. RATE LIMITING
# =============================================================================
class TokenBucket:
    """
    USE WHEN:     an "N requests per second/minute" limit that allows bursts.
    WHAT IT DOES: tokens refill at `rate`/s up to `capacity`; allow() spends a
                  token or returns False; wait() blocks until a token is available.
    WATCH OUT:    thread-safe with a lock; sleep outside the lock.
    """

    def __init__(self, capacity: int, rate: float) -> None:
        self.capacity, self.rate = capacity, rate
        self.tokens, self.last = float(capacity), time.monotonic()
        self.lock = threading.Lock()

    def _refill(self) -> None:
        now = time.monotonic()
        self.tokens = min(self.capacity, self.tokens + (now - self.last) * self.rate)
        self.last = now

    def allow(self) -> bool:
        with self.lock:
            self._refill()
            if self.tokens >= 1:
                self.tokens -= 1
                return True
            return False

    def wait(self) -> None:
        while True:
            with self.lock:
                self._refill()
                if self.tokens >= 1:
                    self.tokens -= 1
                    return
                delay = (1 - self.tokens) / self.rate
            time.sleep(delay)


class SlidingWindow:
    """
    USE WHEN:     a STRICT limit: "never more than N requests in any T-second window".
    WHAT IT DOES: a deque of timestamps; drops those outside the window; rejects when full.
    WATCH OUT:    O(N) memory per key; per user use a dict key -> SlidingWindow.
    """

    def __init__(self, limit: int, seconds: float) -> None:
        self.limit, self.seconds = limit, seconds
        self.ts: deque[float] = deque()
        self.lock = threading.Lock()

    def allow(self) -> bool:
        with self.lock:
            now = time.monotonic()
            while self.ts and self.ts[0] <= now - self.seconds:
                self.ts.popleft()
            if len(self.ts) >= self.limit:
                return False
            self.ts.append(now)
            return True


class PerUserRateLimiter:
    """
    USE WHEN:     each user / API key / tenant has its own separate limit.
    WHAT IT DOES: a dict key -> TokenBucket created on first use (under a lock).
    WATCH OUT:    across processes/pods the quota lives in Redis with an atomic Lua script
                  (see deep_dives/04_rate_limiter_distributed_redis.py).
    """

    def __init__(self, capacity: int, rate: float) -> None:
        self.capacity, self.rate = capacity, rate
        self.buckets: dict[str, TokenBucket] = {}
        self.lock = threading.Lock()

    def allow(self, key: str) -> bool:
        with self.lock:
            b = self.buckets.setdefault(key, TokenBucket(self.capacity, self.rate))
        return b.allow()


# =============================================================================
# 4. NEVER DO THE SAME OPERATION TWICE
# =============================================================================
class Idempotency:
    """
    USE WHEN:     the client may repeat a request (retry, double click) and the
                  operation must not run twice (payment, report).
    WHAT IT DOES: the client sends an idempotency key; the server records it with a
                  UNIQUE constraint (INSERT ... ON CONFLICT DO NOTHING); if it already
                  exists it returns the stored result.
    WATCH OUT:    the bookkeeping is atomic, the external call isn't: idempotency
                  != exactly-once. Scope the key per user/tenant.
    """

    def __init__(self) -> None:
        self.db = sqlite3.connect(":memory:", check_same_thread=False)
        self.db.execute("CREATE TABLE ops (key TEXT PRIMARY KEY, status TEXT, result TEXT)")
        self.lock = threading.Lock()

    def run(self, key: str, fn: Callable[[], str]) -> tuple[str, str]:
        with self.lock, self.db:
            is_new = self.db.execute("INSERT INTO ops VALUES (?, 'pending', NULL) ON CONFLICT DO NOTHING",
                                     (key,)).rowcount == 1
            if not is_new:
                status, res = self.db.execute("SELECT status, result FROM ops WHERE key=?", (key,)).fetchone()
                return ("in progress", "") if status == "pending" else ("already done", res)
        res = fn()
        with self.lock, self.db:
            self.db.execute("UPDATE ops SET status='done', result=? WHERE key=?", (res, key))
        return "executed", res


# =============================================================================
# 5. COMBINATIONS AND ADVANCED PATTERNS
# =============================================================================
def resilient_call(fn: Callable[[], Any], breaker: "CircuitBreaker", attempts: int = 3,
                   fallback: Callable[[], Any] | None = None) -> Any:
    """
    USE WHEN:     the full package for an external call: retry on transient errors,
                  a circuit breaker so a dead service isn't hammered, a fallback
                  if nothing works.
    WHAT IT DOES: order: fallback( breaker( retry( fn ) ) ). The retry is INSIDE the
                  breaker: one failed "call" = all attempts failed.
    WATCH OUT:    with the circuit open it goes straight to the fallback, no retries.
    """
    def with_retry():
        for i in range(attempts):
            try:
                return fn()
            except Exception as e:
                if not is_transient(e) or i == attempts - 1:
                    raise
                time.sleep(random.uniform(0, 0.02 * 2 ** i))
    try:
        return breaker.call(with_retry)
    except Exception:
        if fallback is None:
            raise
        return fallback()


def hedged_request(fn: Callable[[], Any], delay: float = 0.1, copies: int = 2) -> Any:
    """
    USE WHEN:     high tail latency (p99): every now and then a request is very slow
                  and you want to cut the worst cases.
    WHAT IT DOES: sends the request; if it hasn't answered within `delay`, sends a
                  copy; returns the first valid answer.
    WATCH OUT:    idempotent operations (reads) only; it increases load.
    """
    from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
    pool = ThreadPoolExecutor(copies)
    pending = {pool.submit(fn)}
    try:
        for i in range(copies):
            done, pending = wait(pending, timeout=delay if i < copies - 1 else None,
                                 return_when=FIRST_COMPLETED)
            for f in done:
                if f.exception() is None:
                    return f.result()
            if i < copies - 1:
                pending.add(pool.submit(fn))
        done, _ = wait(pending, return_when=FIRST_COMPLETED)
        return next(iter(done)).result()
    finally:
        pool.shutdown(wait=False, cancel_futures=True)


class Deadline:
    """
    USE WHEN:     a request goes through several steps/services and the TOTAL time is
                  limited (e.g. 2s for the whole HTTP request).
    WHAT IT DOES: computes the end time once; each step asks remaining() and uses it
                  as its timeout; expired() to stop early.
    WATCH OUT:    pass the remaining time to downstream services (deadline propagation),
                  not a fixed timeout for each one.
    """

    def __init__(self, seconds: float) -> None:
        self.end = time.monotonic() + seconds

    def remaining(self) -> float:
        return max(0.0, self.end - time.monotonic())

    def expired(self) -> bool:
        return self.remaining() == 0


def degrade_gracefully(primary: Callable[[], Any], cache: dict, key: str) -> tuple[str, Any]:
    """
    USE WHEN:     stale data is better than an error (recommendations, indicative prices).
    WHAT IT DOES: tries the primary source and updates the cache; if it fails, returns
                  the last good value marked as "stale".
    WATCH OUT:    tell the caller the data is stale.
    """
    try:
        value = primary()
        cache[key] = value
        return "fresh", value
    except Exception:
        if key in cache:
            return "stale", cache[key]
        raise


def health_check(checks: dict[str, Callable[[], Any]], timeout: float = 0.5) -> dict[str, str]:
    """
    USE WHEN:     a /health or readiness endpoint: check in parallel that the DB, cache
                  and external APIs respond.
    WHAT IT DOES: runs the checks in threads, each with a timeout; returns
                  {name: "ok" | "error: ..." | "timeout"}.
    WATCH OUT:    checks must be lightweight (SELECT 1, ping).
    """
    from concurrent.futures import ThreadPoolExecutor
    from concurrent.futures import TimeoutError as FuturesTimeout
    pool = ThreadPoolExecutor(len(checks))
    futures = {name: pool.submit(fn) for name, fn in checks.items()}
    outcome = {}
    for name, f in futures.items():
        try:
            f.result(timeout=timeout)
            outcome[name] = "ok"
        except FuturesTimeout:
            outcome[name] = "timeout"
        except Exception as e:
            outcome[name] = f"error: {e}"
    pool.shutdown(wait=False, cancel_futures=True)
    return outcome


# =============================================================================
# DEMO
# =============================================================================
if __name__ == "__main__":
    def failing_n_times(n_failures: int, error: Exception):
        state = {"n": 0}

        def fn(*_):
            state["n"] += 1
            if state["n"] <= n_failures:
                raise error
            return f"ok after {state['n']} attempts"
        return fn

    print("simple_retry:", simple_retry(failing_n_times(2, TimeoutError())))
    print("retry_decorator 429:", retry_decorator()(failing_n_times(1, HTTPError(429, retry_after=0.05)))())
    try:
        retry_decorator()(failing_n_times(1, HTTPError(401)))()
    except HTTPError as e:
        print("retry_decorator 401: no retry ->", e)

    async def _a():
        f = failing_n_times(2, ConnectionError())

        async def call():
            return f()
        return await retry_async(call)
    print("retry_async:", asyncio.run(_a()))

    cb = CircuitBreaker(threshold=2, cooldown=0.2)
    calls = {"n": 0}

    def down():
        calls["n"] += 1
        raise ConnectionError("down")
    for _ in range(5):
        try:
            cb.call(down)
        except Exception:
            pass
    print(f"CircuitBreaker: 5 requests, service called {calls['n']} times, state {cb.state}")
    time.sleep(0.25)
    print("CircuitBreaker after cooldown:", cb.call(lambda: "ok"), cb.state)

    print("with_fallback:", with_fallback(down, lambda: "from cache"))
    try:
        sync_timeout(lambda: time.sleep(1), 0.1)
    except TimeoutError:
        print("sync_timeout: TimeoutError after 0.1s")
    bh = Bulkhead(1)
    t = threading.Thread(target=bh.call, args=(time.sleep, 0.2))
    t.start()
    time.sleep(0.02)
    try:
        bh.call(lambda: "x")
    except RuntimeError as e:
        print("Bulkhead:", e)
    t.join()

    tb = TokenBucket(capacity=3, rate=10)
    print("TokenBucket:", [tb.allow() for _ in range(5)])
    start = time.perf_counter()
    for _ in range(5):
        tb.wait()
    print(f"TokenBucket.wait: 5 requests at 10/s in {time.perf_counter() - start:.2f}s")
    sw = SlidingWindow(3, 0.2)
    print("SlidingWindow:", [sw.allow() for _ in range(4)])
    ru = PerUserRateLimiter(2, 1)
    print("PerUserRateLimiter:", [ru.allow("ann") for _ in range(3)], [ru.allow("bob") for _ in range(1)])

    idem = Idempotency()
    print("Idempotency:", idem.run("k1", lambda: "paid 10 EUR"), idem.run("k1", lambda: "paid AGAIN"))

    cb2 = CircuitBreaker(threshold=1, cooldown=5)
    print("resilient_call:", resilient_call(failing_n_times(2, TimeoutError()), cb2))
    print("resilient_call with service down:",
          resilient_call(failing_n_times(99, ConnectionError()), cb2, fallback=lambda: "fallback"),
          "| state", cb2.state)
    slow = iter([0.5, 0.05])
    start = time.perf_counter()
    print("hedged_request:", hedged_request(lambda: time.sleep(next(slow)) or "response", delay=0.1),
          f"in {time.perf_counter() - start:.2f}s (instead of 0.5s)")
    dl = Deadline(0.2)
    time.sleep(0.05)
    print(f"Deadline: {dl.remaining():.2f}s left, expired={dl.expired()}")
    price_cache: dict = {}
    print("degrade_gracefully:", degrade_gracefully(lambda: 10, price_cache, "p"), degrade_gracefully(down, price_cache, "p"))
    print("health_check:", health_check({"db": lambda: True, "api": down, "slow": lambda: time.sleep(1)}, 0.1))
