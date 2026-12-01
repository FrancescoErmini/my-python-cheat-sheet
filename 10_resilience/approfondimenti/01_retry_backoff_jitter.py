"""
TOPIC: Resilience > retry, exponential backoff, jitter
INTERVIEW Q15: Should you retry timeouts, HTTP 429 and HTTP 401?

ANSWER: Retry TRANSIENT failures when safe: timeouts, connection errors, 429,
        502/503/504. Respect `Retry-After`. Fail FAST on permanent errors:
        401/403 (bad credentials), 400/422 (bad request). Use exponential
        backoff + jitter + bounded attempts + overall deadline. Only retry
        idempotent operations (or use an idempotency key: 10_resilience/approfondimenti/05_idempotency_key.py).
HOOK:   Retry transient failures; fail fast on permanent failures.
KEYWORDS: retry, exponential backoff, jitter, full jitter, Retry-After, 429,
          401, transient error, tenacity, retry decorator, deadline, asyncio.timeout

LEVELS:
  L1 basic      - sync retry loop with exponential backoff
  L2 variant    - reusable @retry decorator, classify errors, Retry-After, jitter
  L3 production - async retry with overall deadline (asyncio.timeout) + tenacity equivalent
"""
import asyncio
import functools
import random
import time


class HTTPError(Exception):
    def __init__(self, status: int, retry_after: float | None = None) -> None:
        super().__init__(f"HTTP {status}")
        self.status, self.retry_after = status, retry_after


RETRYABLE_STATUS = {429, 500, 502, 503, 504}


def is_retryable(exc: Exception) -> bool:
    if isinstance(exc, (TimeoutError, ConnectionError)):
        return True
    return isinstance(exc, HTTPError) and exc.status in RETRYABLE_STATUS


# ---- L1: simple loop ---------------------------------------------------------
def retry_simple(fn, attempts: int = 3, base: float = 0.05):
    for i in range(attempts):
        try:
            return fn()
        except (TimeoutError, ConnectionError):
            if i == attempts - 1:
                raise
            time.sleep(base * 2 ** i)          # 0.05, 0.1, 0.2 ...


# ---- L2: decorator with classification + Retry-After + full jitter -----------
def retry(attempts: int = 4, base: float = 0.05, cap: float = 2.0):
    def deco(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            for i in range(attempts):
                try:
                    return fn(*args, **kwargs)
                except Exception as exc:
                    if not is_retryable(exc) or i == attempts - 1:
                        raise                   # 401 -> raises immediately
                    delay = random.uniform(0, min(cap, base * 2 ** i))   # full jitter
                    if isinstance(exc, HTTPError) and exc.retry_after:
                        delay = exc.retry_after                       # server knows best
                    print(f"  attempt {i + 1} failed ({exc}); sleeping {delay:.3f}s")
                    time.sleep(delay)
        return wrapper
    return deco


# ---- L3: async + overall deadline -------------------------------------------
async def retry_async(call, attempts: int = 5, base: float = 0.05, deadline: float = 2.0):
    async with asyncio.timeout(deadline):      # total budget, not per attempt (3.11+)
        for i in range(attempts):
            try:
                return await call()
            except Exception as exc:
                if not is_retryable(exc) or i == attempts - 1:
                    raise
                await asyncio.sleep(random.uniform(0, base * 2 ** i))

# Tenacity equivalent (pip install tenacity):
#   from tenacity import retry, stop_after_attempt, wait_random_exponential, retry_if_exception
#   @retry(stop=stop_after_attempt(4), wait=wait_random_exponential(multiplier=0.1, max=2),
#          retry=retry_if_exception(is_retryable), reraise=True)
#   def call_llm(...): ...


def flaky(failures: list[Exception]):
    """Returns a function that raises the given errors in order, then succeeds."""
    it = iter(failures)

    def fn():
        exc = next(it, None)
        if exc:
            raise exc
        return "ok"
    return fn


if __name__ == "__main__":
    print("L1:", retry_simple(flaky([TimeoutError(), ConnectionError()])))

    print("L2 429 then ok:", retry()(flaky([HTTPError(429, retry_after=0.1)]))())
    try:
        retry()(flaky([HTTPError(401)]))()
    except HTTPError as e:
        print("L2 401 fails fast:", e)

    async def main():
        calls = flaky([TimeoutError(), TimeoutError()])

        async def call():
            return calls()
        print("L3 async:", await retry_async(call))
    asyncio.run(main())
