"""
TOPIC: Asyncio > blocking calls: to_thread / run_in_executor
QUESTION: How do you call a blocking HTTP tool from an async AI agent?

SUMMARY: Calling a sync function (requests.get, time.sleep, sync SDK) directly
         inside `async def` BLOCKS THE EVENT LOOP: every other task freezes.
         Offload it: `await asyncio.to_thread(tool, *args)` (3.9+) or
         loop.run_in_executor(pool, fn, *args). Prefer a native async client
         (httpx.AsyncClient). CPU-heavy Python -> ProcessPoolExecutor.
         Note: cancelling the await does NOT stop the running thread.
         Add asyncio.timeout + Semaphore to bound it.
KEY IDEA: Never block the event loop. Offload blocking I/O to threads.
KEYWORDS: asyncio.to_thread, run_in_executor, blocking call, event loop blocked,
          sync in async, AI agent tool, requests in async, httpx, timeout

LEVELS:
  L1 basic      - blocking call freezes loop vs to_thread keeps it responsive
  L2 variant    - run_in_executor with a dedicated bounded ThreadPoolExecutor + timeout
  L3 production - agent tool registry: sync & async tools handled uniformly, concurrency limit
"""
import asyncio
import inspect
import time
from concurrent.futures import ThreadPoolExecutor


def blocking_tool(query: str) -> str:            # e.g. requests.get(...), sync SDK
    time.sleep(0.3)
    return f"result({query})"


async def heartbeat(label: str, stop: asyncio.Event) -> int:
    beats = 0
    while not stop.is_set():
        beats += 1
        await asyncio.sleep(0.05)
    return beats


async def measure(call) -> int:
    stop = asyncio.Event()
    hb = asyncio.create_task(heartbeat("hb", stop))
    await asyncio.sleep(0)                       # let heartbeat start
    await call()
    stop.set()
    return await hb


# ---- L1 --------------------------------------------------------------------
async def bad() -> str:
    return blocking_tool("x")                    # blocks the whole loop


async def good() -> str:
    return await asyncio.to_thread(blocking_tool, "x")


# ---- L2 --------------------------------------------------------------------
TOOL_POOL = ThreadPoolExecutor(max_workers=4, thread_name_prefix="tools")


async def with_executor(query: str, timeout: float = 1.0) -> str:
    loop = asyncio.get_running_loop()
    async with asyncio.timeout(timeout):         # 3.11+; thread keeps running if it fires
        return await loop.run_in_executor(TOOL_POOL, blocking_tool, query)


# ---- L3 --------------------------------------------------------------------
async def async_search(query: str) -> str:       # native async tool (httpx.AsyncClient)
    await asyncio.sleep(0.1)
    return f"async_result({query})"


class ToolRunner:
    def __init__(self, tools: dict, max_concurrency: int = 4) -> None:
        self.tools = tools
        self.sem = asyncio.Semaphore(max_concurrency)

    async def run(self, name: str, *args) -> str:
        fn = self.tools[name]
        async with self.sem, asyncio.timeout(2):
            if inspect.iscoroutinefunction(fn):
                return await fn(*args)
            return await asyncio.to_thread(fn, *args)


if __name__ == "__main__":
    async def main():
        print("L1 heartbeats while BLOCKING call:", await measure(bad), "(loop frozen)")
        print("L1 heartbeats while to_thread call:", await measure(good), "(loop alive)")
        print("L2 executor:", await with_executor("q"))
        runner = ToolRunner({"web": blocking_tool, "search": async_search})
        t = time.perf_counter()
        out = await asyncio.gather(*(runner.run(n, f"q{i}") for i, n in enumerate(["web", "search"] * 3)))
        print(f"L3 6 mixed tool calls in {time.perf_counter() - t:.2f}s:", out[:2], "...")
    asyncio.run(main())
    TOOL_POOL.shutdown()
