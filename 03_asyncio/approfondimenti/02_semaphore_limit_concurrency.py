"""
TOPIC: Asyncio > Semaphore and worker pool
INTERVIEW Q08: How do you limit 10,000 async requests to 10 concurrent calls?

ANSWER: asyncio.Semaphore(10) and `async with sem:` around each call. Waiting
        coroutines are suspended, they do NOT block the event loop.
        For huge batches prefer N workers + bounded asyncio.Queue (avoids
        creating 10k task objects at once).
        Note: Semaphore limits IN-FLIGHT calls, NOT requests per minute (see 10_resilience/approfondimenti/03_rate_limiter_token_bucket.py).
HOOK:   Semaphore - limit in-flight operations.
KEYWORDS: asyncio.Semaphore, bounded concurrency, max concurrent requests,
          gather, worker pool, asyncio.Queue, limit parallel calls

LEVELS:
  L1 basic      - Semaphore + gather (peak concurrency asserted)
  L2 variant    - fixed worker pool + asyncio.Queue (memory friendly for huge batches)
  L3 production - combine with rate limiter (AsyncTokenBucket in 10_resilience/approfondimenti/03_rate_limiter_token_bucket.py) and timeouts
"""
import asyncio

in_flight = 0
peak = 0


async def call_api(i: int) -> int:
    global in_flight, peak
    in_flight += 1
    peak = max(peak, in_flight)
    await asyncio.sleep(0.01)            # simulated network I/O
    in_flight -= 1
    return i


# ---- Option A: semaphore + gather -------------------------------------------
async def bounded_gather(n: int, limit: int = 10) -> list[int]:
    sem = asyncio.Semaphore(limit)

    async def one(i: int) -> int:
        async with sem:
            return await call_api(i)

    return await asyncio.gather(*(one(i) for i in range(n)))


# ---- Option B: fixed worker pool + queue (memory friendly) -----------------
async def worker_pool(n: int, workers: int = 10) -> list[int]:
    queue: asyncio.Queue[int] = asyncio.Queue()
    for i in range(n):
        queue.put_nowait(i)
    results: list[int] = []

    async def worker() -> None:
        while True:
            try:
                i = queue.get_nowait()
            except asyncio.QueueEmpty:
                return
            results.append(await call_api(i))

    await asyncio.gather(*(worker() for _ in range(workers)))
    return results


if __name__ == "__main__":
    res = asyncio.run(bounded_gather(10_000, limit=10))
    print("semaphore: results", len(res), "peak concurrency", peak)
    assert peak <= 10
    peak = 0
    res = asyncio.run(worker_pool(1_000, workers=10))
    print("worker pool: results", len(res), "peak concurrency", peak)
