"""
EXERCISE 6 - Rate limiting: at most N requests over time
========================================================
An external API accepts at most 5 requests per second, otherwise it
answers 429. Call it 20 times while respecting the limit.

PART 1 - Fixed sleep
    The simplest way: sleep 1/5 s between one call and the next.
PART 2 - Fixed window
    A counter that resets every second. What's the problem at the edges?
PART 3 - Sliding window
    A deque of the last second's timestamps: a strict limit.
PART 4 - Token bucket
    Capacity (burst) + refill at a constant rate.
PART 5 - Thread-safe + wait instead of rejecting
    acquire() that waits for the next token; 4 threads use it together.
PART 6 - asyncio version + Semaphore
    Rate limit (requests/second) AND concurrency limit (in flight) together.

KEYWORDS: rate limiter, fixed window, sliding window, token bucket, deque,
          monotonic, 429, throttling, asyncio rate limit, semaphore vs rate limit
"""
import asyncio
import threading
import time
from collections import deque

LIMIT, WINDOW = 5, 1.0             # 5 requests per second


def call_api(i: int) -> str:
    return f"ok-{i}"


# PART 1 - simple but wasteful: you always wait, even if the API is idle.
def part1() -> None:
    start = time.perf_counter()
    for i in range(10):
        call_api(i)
        time.sleep(WINDOW / LIMIT)
    print(f"PART 1 fixed sleep: 10 calls in {time.perf_counter() - start:.2f}s")


# PART 2 - fixed window: at the boundary between two windows you can make
# 2 x LIMIT requests very quickly (5 at the end of one + 5 at the start of the next).
class FixedWindow:
    def __init__(self, limit: int, window: float) -> None:
        self.limit, self.window = limit, window
        self.start, self.count = time.monotonic(), 0

    def allow(self) -> bool:
        now = time.monotonic()
        if now - self.start >= self.window:        # new window
            self.start, self.count = now, 0
        if self.count < self.limit:
            self.count += 1
            return True
        return False


# PART 3 - sliding window log: keep the timestamps; drop the old ones.
class SlidingWindow:
    def __init__(self, limit: int, window: float) -> None:
        self.limit, self.window = limit, window
        self.timestamps: deque[float] = deque()

    def allow(self) -> bool:
        now = time.monotonic()
        while self.timestamps and self.timestamps[0] <= now - self.window:
            self.timestamps.popleft()
        if len(self.timestamps) < self.limit:
            self.timestamps.append(now)
            return True
        return False


# PART 4 - token bucket: tokens refill at `rate` per second up to
# `capacity`. Each request spends 1 token. Allows controlled bursts.
class TokenBucket:
    def __init__(self, capacity: int, rate: float) -> None:
        self.capacity, self.rate = capacity, rate
        self.tokens, self.last = float(capacity), time.monotonic()
        self.lock = threading.Lock()                      # PART 5: thread-safe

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

    # PART 5 - instead of rejecting, wait as long as needed for 1 token
    def acquire(self) -> None:
        while True:
            with self.lock:
                self._refill()
                if self.tokens >= 1:
                    self.tokens -= 1
                    return
                delay = (1 - self.tokens) / self.rate
            time.sleep(delay)                             # sleep OUTSIDE the lock


def try_limiter(name: str, limiter, n: int = 12) -> None:
    results = [limiter.allow() for _ in range(n)]
    print(f"{name}: allowed {sum(results)}/{n} immediately -> {''.join('✓' if r else '✗' for r in results)}")


def part5() -> None:
    bucket = TokenBucket(capacity=5, rate=5)
    start = time.perf_counter()
    times: list[float] = []
    lock = threading.Lock()

    def worker(k: int) -> None:
        for _ in range(5):
            bucket.acquire()
            with lock:
                times.append(time.perf_counter() - start)

    threads = [threading.Thread(target=worker, args=(k,)) for k in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    print(f"PART 5 4 threads x 5 = 20 calls in {time.perf_counter() - start:.2f}s "
          f"(5 as a burst, then 5/s -> ~3s)")


# PART 6 - asyncio: rate limit + concurrency. asyncio.Lock instead of threading.Lock.
class AsyncTokenBucket:
    def __init__(self, capacity: int, rate: float) -> None:
        self.capacity, self.rate = capacity, rate
        self.tokens, self.last = float(capacity), time.monotonic()
        self.lock = asyncio.Lock()

    async def acquire(self) -> None:
        async with self.lock:                             # callers go through one at a time
            while True:
                now = time.monotonic()
                self.tokens = min(self.capacity, self.tokens + (now - self.last) * self.rate)
                self.last = now
                if self.tokens >= 1:
                    self.tokens -= 1
                    return
                await asyncio.sleep((1 - self.tokens) / self.rate)


async def part6() -> None:
    bucket = AsyncTokenBucket(capacity=5, rate=5)
    sem = asyncio.Semaphore(3)                            # at most 3 requests in flight
    start = time.perf_counter()

    async def call(i: int) -> str:
        await bucket.acquire()                            # respects requests/second
        async with sem:                                   # respects concurrency
            await asyncio.sleep(0.3)                      # network latency
            return f"ok-{i}"

    results = await asyncio.gather(*(call(i) for i in range(15)))
    print(f"PART 6 async: {len(results)} calls in {time.perf_counter() - start:.2f}s")


if __name__ == "__main__":
    part1()
    try_limiter("PART 2 fixed window  ", FixedWindow(LIMIT, WINDOW))
    try_limiter("PART 3 sliding window", SlidingWindow(LIMIT, WINDOW))
    tb = TokenBucket(capacity=5, rate=5)
    try_limiter("PART 4 token bucket  ", tb)
    time.sleep(0.4)
    print(f"PART 4 after 0.4s ~2 tokens have refilled: {sum(tb.allow() for _ in range(5))} allowed")
    part5()
    asyncio.run(part6())
