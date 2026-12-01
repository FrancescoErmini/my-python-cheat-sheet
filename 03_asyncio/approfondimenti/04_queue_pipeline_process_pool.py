"""
TOPIC: Asyncio > Queue pipeline + ProcessPoolExecutor
INTERVIEW Q12: How do you combine async downloads with CPU-intensive processing?

ANSWER: Producer downloads with asyncio -> puts into a BOUNDED asyncio.Queue
        (backpressure: producer waits when full, memory stays bounded) ->
        a few consumers send CPU work to a ProcessPoolExecutor via
        loop.run_in_executor. Sentinel (None) stops each consumer; TaskGroup
        propagates errors.
HOOK:   Producer-Consumer + backpressure: overlap I/O and CPU, bound memory.
KEYWORDS: producer consumer, asyncio.Queue maxsize, backpressure,
          run_in_executor, ProcessPoolExecutor, hybrid pipeline, TaskGroup, sentinel

LEVELS:
  L1 basic      - see 02_multiprocessing/approfondimenti/02_threads_vs_processes_vs_asyncio.py
  L2 variant    - bounded asyncio.Queue producer/consumer with sentinels
  L3 production - + Semaphore on downloads, run_in_executor(ProcessPool), TaskGroup error propagation
"""
import asyncio
from concurrent.futures import ProcessPoolExecutor

N_CONSUMERS = 2


def cpu_work(doc: str) -> int:                       # must be top-level (picklable)
    return sum(i * i for i in range(200_000)) % 1000 + len(doc)


async def download(i: int, sem: asyncio.Semaphore) -> str:
    async with sem:                                  # also limit concurrent downloads
        await asyncio.sleep(0.01)                    # e.g. await client.get(url)
        return f"doc-{i}"


async def pipeline(pool: ProcessPoolExecutor, n_docs: int = 20) -> list[int]:
    queue: asyncio.Queue[str | None] = asyncio.Queue(maxsize=8)
    loop = asyncio.get_running_loop()
    sem = asyncio.Semaphore(5)
    results: list[int] = []

    async def producer() -> None:
        for i in range(n_docs):
            await queue.put(await download(i, sem))  # blocks when queue full
        for _ in range(N_CONSUMERS):
            await queue.put(None)                    # one sentinel per consumer

    async def consumer() -> None:
        while True:
            doc = await queue.get()
            try:
                if doc is None:
                    return
                results.append(await loop.run_in_executor(pool, cpu_work, doc))
            finally:
                queue.task_done()

    async with asyncio.TaskGroup() as tg:            # Python 3.11+
        tg.create_task(producer())
        for _ in range(N_CONSUMERS):
            tg.create_task(consumer())
    return results


if __name__ == "__main__":                           # required for multiprocessing
    with ProcessPoolExecutor(max_workers=N_CONSUMERS) as pool:
        out = asyncio.run(pipeline(pool))
    print("processed", len(out), "docs; sample:", out[:5])
