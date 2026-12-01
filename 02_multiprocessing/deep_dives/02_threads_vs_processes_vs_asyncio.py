"""
TOPIC: Multiprocessing > threads vs processes vs asyncio
QUESTION: Threads, processes or asyncio for concurrent HTTP requests?

SUMMARY: HTTP is I/O-bound -> asyncio with an async client (httpx.AsyncClient,
         aiohttp): one thread, the event loop runs other tasks while one awaits.
         Threads (ThreadPoolExecutor) also work with blocking clients (requests).
         Processes only for CPU-bound Python work (bypass the GIL).
KEY IDEA: I/O-bound: asyncio or threads. CPU-bound: processes.
KEYWORDS: asyncio vs threading vs multiprocessing, I/O-bound, CPU-bound,
          ThreadPoolExecutor, ProcessPoolExecutor, asyncio.gather, httpx, aiohttp

LEVELS:
  L1 basic      - sequential vs ThreadPoolExecutor
  L2 variant    - asyncio.gather (with httpx.AsyncClient in comments)
  L3 production - ProcessPoolExecutor for CPU-bound work
"""
import asyncio
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor


def blocking_http(i: int) -> int:          # e.g. requests.get(...)
    time.sleep(0.2)
    return i


async def async_http(i: int) -> int:       # e.g. await client.get(...)
    await asyncio.sleep(0.2)
    return i


def cpu_heavy(n: int) -> int:
    return sum(i * i for i in range(n))


async def run_async(n: int) -> list[int]:
    # Real code:
    #   async with httpx.AsyncClient(timeout=10) as client:
    #       resps = await asyncio.gather(*(client.get(u) for u in urls))
    return await asyncio.gather(*(async_http(i) for i in range(n)))


if __name__ == "__main__":
    t = time.perf_counter()
    print("sequential", [blocking_http(i) for i in range(5)], f"{time.perf_counter()-t:.2f}s")

    t = time.perf_counter()
    with ThreadPoolExecutor(max_workers=5) as pool:
        print("threads   ", list(pool.map(blocking_http, range(5))), f"{time.perf_counter()-t:.2f}s")

    t = time.perf_counter()
    print("asyncio   ", asyncio.run(run_async(5)), f"{time.perf_counter()-t:.2f}s")

    t = time.perf_counter()
    with ProcessPoolExecutor(max_workers=2) as pool:      # CPU-bound -> processes
        print("processes ", list(pool.map(cpu_heavy, [2_000_000] * 2)), f"{time.perf_counter()-t:.2f}s")
