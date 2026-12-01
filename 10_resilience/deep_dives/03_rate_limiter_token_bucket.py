"""
TOPIC: Resilience > rate limiting: token bucket, sliding window
QUESTION: How do you enforce 100 requests per minute?

SUMMARY: A rate limiter.
         - Token Bucket: refill `rate` tokens/sec up to `capacity`; each request
           spends 1 token. Allows controlled BURSTS up to capacity.
         - Sliding Window (log): keep timestamps of the last window; reject if
           count >= limit. STRICT rolling limit.
         Concurrency limit (Semaphore) != rate limit (requests over time).
KEY IDEA: Concurrency limits simultaneous work; rate limiting limits work over time.
KEYWORDS: rate limiter, token bucket, sliding window, leaky bucket, requests per
          minute, RPM, throttling, async rate limiter, 429, monotonic

LEVELS:
  L1 basic      - TokenBucket.allow() (reject when empty)
  L2 variant    - SlidingWindow log (strict rolling limit)
  L3 production - AsyncTokenBucket.acquire() that WAITS instead of rejecting
"""
import asyncio
import threading
import time
from collections import deque


class TokenBucket:
    """Thread-safe token bucket. capacity = burst, rate = tokens/second."""

    def __init__(self, capacity: int, rate: float) -> None:
        self.capacity, self.rate = capacity, rate
        self.tokens = float(capacity)
        self.last = time.monotonic()
        self._lock = threading.Lock()

    def _refill(self) -> None:
        now = time.monotonic()
        self.tokens = min(self.capacity, self.tokens + (now - self.last) * self.rate)
        self.last = now

    def allow(self) -> bool:
        with self._lock:
            self._refill()
            if self.tokens >= 1:
                self.tokens -= 1
                return True
            return False

    def wait_time(self) -> float:
        with self._lock:
            self._refill()
            return max(0.0, (1 - self.tokens) / self.rate)


class SlidingWindow:
    """Strict: at most `limit` calls in any rolling `seconds` window."""

    def __init__(self, limit: int, seconds: float) -> None:
        self.limit, self.seconds = limit, seconds
        self.timestamps: deque[float] = deque()
        self._lock = threading.Lock()

    def allow(self) -> bool:
        with self._lock:
            now = time.monotonic()
            while self.timestamps and self.timestamps[0] <= now - self.seconds:
                self.timestamps.popleft()
            if len(self.timestamps) >= self.limit:
                return False
            self.timestamps.append(now)
            return True


class AsyncTokenBucket:
    """Awaiting version: callers WAIT for a token instead of being rejected."""

    def __init__(self, capacity: int, rate: float) -> None:
        self.capacity, self.rate = capacity, rate
        self.tokens = float(capacity)
        self.last = time.monotonic()
        self._lock = asyncio.Lock()

    async def acquire(self) -> None:
        async with self._lock:               # serialize waiters (fair, FIFO-ish)
            while True:
                now = time.monotonic()
                self.tokens = min(self.capacity, self.tokens + (now - self.last) * self.rate)
                self.last = now
                if self.tokens >= 1:
                    self.tokens -= 1
                    return
                await asyncio.sleep((1 - self.tokens) / self.rate)


async def demo_async() -> None:
    bucket = AsyncTokenBucket(capacity=2, rate=10)    # 10 req/s, burst 2
    start = time.monotonic()

    async def call(i: int) -> None:
        await bucket.acquire()
        print(f"  req {i} at {time.monotonic() - start:.2f}s")

    await asyncio.gather(*(call(i) for i in range(6)))


if __name__ == "__main__":
    rpm = TokenBucket(capacity=100, rate=100 / 60)    # 100 requests per minute
    print("token bucket burst allowed:", sum(rpm.allow() for _ in range(150)), "of 150")

    sw = SlidingWindow(limit=3, seconds=0.5)
    print("sliding window:", [sw.allow() for _ in range(5)])
    time.sleep(0.55)
    print("after window:  ", sw.allow())

    print("async token bucket (waits instead of rejecting):")
    asyncio.run(demo_async())
