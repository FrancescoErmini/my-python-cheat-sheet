"""
EXERCISE 2 - Asyncio: the same download(id) scenario, async version
===================================================================
`download(id)` is now a coroutine (async def) that takes ~0.2s.
Some ids always fail. Download every id in IDS and print the timings.

PART 1 - Serial await
    One await after another. Handle errors without stopping. (~3s: async is NOT magic)
PART 2 - gather
    All together with asyncio.gather. What happens on the first error?
PART 3 - gather with return_exceptions=True
    Separate successes and failures.
PART 4 - as_completed / TaskGroup
    Handle results as they arrive; then TaskGroup (3.11+).
PART 5 - Semaphore: at most 3 concurrent calls
    Measure the peak concurrency.
PART 6 - Producer / consumer with asyncio.Queue
    3 workers; they stop on their own when the ids run out.
PART 7 - Timeout and retry
    asyncio.timeout for a slow id, retry with backoff for transient errors.
PART 8 - Calling BLOCKING code from async
    time.sleep / requests inside async blocks everything: use asyncio.to_thread.

KEYWORDS: asyncio, gather, return_exceptions, as_completed, TaskGroup,
          Semaphore, asyncio.Queue, sentinel, asyncio.timeout, wait_for,
          retry, to_thread, blocked event loop
"""
import asyncio
import time

IDS = list(range(1, 16))
FAILING = {4, 9, 13}


async def download(id: int) -> str:
    await asyncio.sleep(0.2)          # async I/O: meanwhile the loop does other work
    if id in FAILING:
        raise ConnectionError(f"id {id} unavailable")
    return f"data-{id}"


# =============================================================================
# PART 1 - Serial await
# Each await waits for completion before moving on -> ~3s, like the sync for loop.
# Async only gets fast when you start several coroutines TOGETHER.
# =============================================================================
async def part1() -> None:
    start = time.perf_counter()
    ok, failed = {}, []
    for id in IDS:
        try:
            ok[id] = await download(id)
        except ConnectionError:
            failed.append(id)
    print(f"PART 1 serial: {len(ok)} ok, failed {failed} in {time.perf_counter() - start:.2f}s")


# =============================================================================
# PART 2 - gather
# Starts every coroutine together -> ~0.2s in total.
# On the first error gather RE-RAISES the exception and you lose every result
# (the other coroutines keep running in the background).
# =============================================================================
async def part2() -> None:
    start = time.perf_counter()
    try:
        await asyncio.gather(*(download(id) for id in IDS))
    except ConnectionError as e:
        print(f"   gather stops: {e} -> no results")
    print(f"PART 2 gather: {time.perf_counter() - start:.2f}s")


# =============================================================================
# PART 3 - gather(return_exceptions=True)
# Exceptions become VALUES in the results list (same order as IDS).
# Then separate them with isinstance(r, Exception).
# =============================================================================
async def part3() -> None:
    start = time.perf_counter()
    results = await asyncio.gather(*(download(id) for id in IDS), return_exceptions=True)
    ok = {id: r for id, r in zip(IDS, results) if not isinstance(r, Exception)}
    failed = [id for id, r in zip(IDS, results) if isinstance(r, Exception)]
    print(f"PART 3 return_exceptions: {len(ok)} ok, failed {failed} in {time.perf_counter() - start:.2f}s")


# =============================================================================
# PART 4 - as_completed and TaskGroup
# as_completed: results in ARRIVAL order. To know the id, the coroutine
# returns (id, result) through a small wrapper.
# TaskGroup (3.11+): "structured concurrency"; if one task fails it cancels
# the others and raises an ExceptionGroup -> handle errors INSIDE the task.
# =============================================================================
async def download_with_id(id: int) -> tuple[int, str | None, Exception | None]:
    try:
        return id, await download(id), None
    except ConnectionError as e:
        return id, None, e


async def part4() -> None:
    start = time.perf_counter()
    ok, failed = {}, []
    for coro in asyncio.as_completed([download_with_id(id) for id in IDS]):
        id, data, err = await coro
        if err:
            failed.append(id)
        else:
            ok[id] = data
    print(f"PART 4a as_completed: {len(ok)} ok, failed {sorted(failed)} in {time.perf_counter() - start:.2f}s")

    start = time.perf_counter()
    async with asyncio.TaskGroup() as tg:
        tasks = [tg.create_task(download_with_id(id)) for id in IDS]
    # every task has finished here
    failed = [t.result()[0] for t in tasks if t.result()[2]]
    print(f"PART 4b TaskGroup: failed {failed} in {time.perf_counter() - start:.2f}s")


# =============================================================================
# PART 5 - Semaphore
# Semaphore(3): at most 3 coroutines inside `async with sem`. The others
# WAIT without blocking the loop. 15 ids / 3 = 5 rounds x 0.2 = ~1s.
# Note: it limits concurrency, NOT requests per minute (that's a rate limiter).
# =============================================================================
async def part5() -> None:
    start = time.perf_counter()
    sem = asyncio.Semaphore(3)
    active = peak = 0

    async def limited(id: int):
        nonlocal active, peak
        async with sem:
            active += 1
            peak = max(peak, active)
            try:
                return await download_with_id(id)
            finally:
                active -= 1

    results = await asyncio.gather(*(limited(id) for id in IDS))
    failed = [id for id, _, err in results if err]
    print(f"PART 5 Semaphore(3): peak={peak}, failed {failed} in {time.perf_counter() - start:.2f}s")


# =============================================================================
# PART 6 - Producer / consumer with asyncio.Queue
# Like the threaded version, but with await. One None sentinel per worker.
# No lock: code between two awaits is never interrupted (single thread).
# Advantage over gather+Semaphore: you don't create 10,000 tasks in memory.
# =============================================================================
async def part6() -> None:
    start = time.perf_counter()
    q: asyncio.Queue[int | None] = asyncio.Queue(maxsize=5)
    ok, failed = {}, []

    async def producer() -> None:
        for id in IDS:
            await q.put(id)                  # waits if the queue is full
        for _ in range(3):
            await q.put(None)

    async def worker(name: str) -> None:
        while (id := await q.get()) is not None:
            try:
                ok[id] = await download(id)
            except ConnectionError:
                failed.append(id)
        print(f"   {name} stops")

    await asyncio.gather(producer(), *(worker(f"worker-{i}") for i in range(3)))
    print(f"PART 6 Queue: {len(ok)} ok, failed {sorted(failed)} in {time.perf_counter() - start:.2f}s")


# =============================================================================
# PART 7 - Timeout and retry
# asyncio.timeout(s) (3.11+, or asyncio.wait_for) really CANCELS the slow
# coroutine (unlike threads). The retry only retries transient errors
# (TimeoutError), with exponential backoff and a maximum number of attempts.
# =============================================================================
attempts: dict[int, int] = {}


async def flaky_download(id: int) -> str:
    attempts[id] = attempts.get(id, 0) + 1
    slow = id == 7 and attempts[id] == 1         # id 7 is very slow the first time only
    await asyncio.sleep(2 if slow else 0.1)
    if id in FAILING:
        raise ConnectionError(f"id {id} unavailable")
    return f"data-{id}"


async def with_timeout_and_retry(id: int, max_attempts: int = 3) -> str:
    for i in range(max_attempts):
        try:
            async with asyncio.timeout(0.5):
                return await flaky_download(id)
        except TimeoutError:
            if i == max_attempts - 1:
                raise
            await asyncio.sleep(0.05 * 2 ** i)   # backoff
    raise AssertionError("unreachable")


async def part7() -> None:
    start = time.perf_counter()
    results = await asyncio.gather(*(with_timeout_and_retry(id) for id in IDS), return_exceptions=True)
    failed = {id: type(r).__name__ for id, r in zip(IDS, results) if isinstance(r, Exception)}
    print(f"PART 7 timeout+retry: id 7 attempts={attempts[7]}, failed {failed} "
          f"in {time.perf_counter() - start:.2f}s")


# =============================================================================
# PART 8 - Blocking code inside async
# time.sleep (or requests.get, or a sync SDK) inside a coroutine BLOCKS the
# event loop: no other coroutine makes progress -> back to ~3s.
# Fix: asyncio.to_thread(blocking_function, args) runs it in a thread.
# =============================================================================
def blocking_download(id: int) -> str:
    time.sleep(0.2)
    return f"data-{id}"


async def part8() -> None:
    async def wrong(id: int) -> str:
        return blocking_download(id)                         # blocks the loop!

    async def right(id: int) -> str:
        return await asyncio.to_thread(blocking_download, id)

    for name, fn in (("blocking", wrong), ("to_thread", right)):
        start = time.perf_counter()
        await asyncio.gather(*(fn(id) for id in IDS))
        print(f"PART 8 {name}: {time.perf_counter() - start:.2f}s")


async def main() -> None:
    await part1()
    await part2()
    await part3()
    await part4()
    await part5()
    await part6()
    await part7()
    await part8()


if __name__ == "__main__":
    asyncio.run(main())        # in Jupyter: await main()
