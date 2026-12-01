"""
ASYNCIO RECIPES - one function per common use case
==================================================
Find your case in the index, jump to the function: under the signature you'll find
USE WHEN / WHAT IT DOES / WATCH OUT. Demo: `python 03_asyncio/00_recipes_asyncio.py`

Asyncio = many I/O waits (HTTP, DB, sockets) in ONE thread. It does not speed up CPU work.
In Jupyter use `await main()` instead of asyncio.run(main()).

<!-- INDEX -->
INDEX (use case -> function)

1. RUN CONCURRENTLY

  - async run_all()                        you start many async calls together and none of them should fail.
  - async collect_errors()                 some calls may fail and you want every result, with successes and failures kept apart.
  - async as_they_arrive()                 you want to handle each result as soon as it's ready (save it, show progress, stream it to the client).
  - async cancel_all_on_first_error()      "all or nothing": if one call fails the others are useless and should be CANCELLED (fail-fast, structured concurrency).
  - async first_to_answer()                you ask several sources for the same thing and the FIRST valid answer is enough (replicas, fallback providers, hedging).

2. LIMIT: CONCURRENCY, RATE, TIME

  - async with_concurrency_limit()         you have thousands of calls but the server (or you) can only handle N at once.
  - async with_rate_limit()                the API accepts at most N requests per second (otherwise 429).
  - async with_timeout()                   a single call must not take longer than N seconds.
  - async with_total_deadline()            you have a time budget for the WHOLE batch and take whatever arrives.
  - async with_retry()                     a call can fail transiently and should be retried.

3. QUEUES AND WORKERS

  - async worker_pool()                    a huge number of items, or items that arrive over time (producer/consumer); you want N fixed workers and bounded memory.
  - async periodic_task()                  you need a repeating background task (heartbeat, token refresh, polling) that can be stopped cleanly.
  - async stream_results()                 you want to expose results as a stream (`async for`), e.g. a streaming response or paginating an API.

4. SYNC CODE AND CPU WORK INSIDE ASYNC

  - async call_blocking_function()         you must use a SYNCHRONOUS library (requests, SDK, files, time.sleep) inside async code.
  - async cpu_in_processes()               in an async app you need heavy computation (parsing, hashing, ML).

5. SHARED STATE IN ASYNC

  - AsyncCounter                           several coroutines update the same state and there's an await BETWEEN read and write (e.g. read balance, await a call, write balance).
  - async once_per_key()                   many coroutines ask for the same thing at the same moment (cache miss) and you want ONE real call (singleflight).

6. COMMON COMBINATIONS

  - async parallel_with_retry()            the classic case: "download N URLs in parallel, at most K at once, retry transient errors, give me successes and failures".
  - async limit_per_key()                  you want to limit concurrency PER host/user/tenant (e.g. at most 2 concurrent requests to the same domain), not globally.
  - async staged_pipeline()                several phases (download -> process -> save) that should run in parallel with each other, each with its own workers.
  - async start_all_at_once()              N coroutines must all start when a signal arrives (e.g. "go!" after setup), or wait until something is ready.
  - fire_and_forget()                      "fire and forget": start some work (log, notification, metric) without waiting for it.
  - call_async_from_sync()                 you're in SYNCHRONOUS code (script, test, legacy library) and need to use an async function.
<!-- /INDEX -->
"""
import asyncio
import random
import time
from collections.abc import AsyncIterator, Awaitable, Callable, Iterable
from concurrent.futures import ProcessPoolExecutor
from typing import Any

FAILING_IDS = {3, 7}


async def download(id: int) -> str:
    """Fake coroutine for the demos: ~0.1s, some ids always fail."""
    await asyncio.sleep(0.1)
    if id in FAILING_IDS:
        raise ConnectionError(f"id {id} unavailable")
    return f"data-{id}"


# =============================================================================
# 1. RUN CONCURRENTLY
# =============================================================================
async def run_all(fn: Callable[[Any], Awaitable], items: Iterable) -> list:
    """
    USE WHEN:     you start many async calls together and none of them should fail.
    WHAT IT DOES: asyncio.gather -> list of results in the SAME ORDER as the inputs.
    WATCH OUT:    on the first error gather re-raises it and you lose the other results
                  (the other coroutines are NOT cancelled). If errors are possible
                  use collect_errors or cancel_all_on_first_error.
    """
    return await asyncio.gather(*(fn(x) for x in items))


async def collect_errors(fn: Callable[[Any], Awaitable], items: Iterable) -> tuple[dict, dict]:
    """
    USE WHEN:     some calls may fail and you want every result, with successes
                  and failures kept apart.
    WHAT IT DOES: gather(return_exceptions=True): exceptions become values;
                  then split with isinstance. Returns (ok, failed) per item.
    WATCH OUT:    CancelledError is not an Exception (it's a BaseException): it isn't mixed in.
    """
    items = list(items)
    results = await asyncio.gather(*(fn(x) for x in items), return_exceptions=True)
    ok = {x: r for x, r in zip(items, results) if not isinstance(r, BaseException)}
    failed = {x: r for x, r in zip(items, results) if isinstance(r, BaseException)}
    return ok, failed


async def as_they_arrive(fn: Callable[[Any], Awaitable], items: Iterable,
                         on_result: Callable[[Any, Any], None]) -> None:
    """
    USE WHEN:     you want to handle each result as soon as it's ready (save it, show
                  progress, stream it to the client).
    WHAT IT DOES: asyncio.as_completed; a wrapper returns (item, result|error)
                  so you know which item it belongs to.
    WATCH OUT:    as_completed yields in COMPLETION order, not input order.
    """
    async def with_item(x):
        try:
            return x, await fn(x)
        except Exception as e:
            return x, e
    for coro in asyncio.as_completed([with_item(x) for x in items]):
        x, r = await coro
        on_result(x, r)


async def cancel_all_on_first_error(fn: Callable[[Any], Awaitable], items: Iterable) -> list:
    """
    USE WHEN:     "all or nothing": if one call fails the others are useless
                  and should be CANCELLED (fail-fast, structured concurrency).
    WHAT IT DOES: asyncio.TaskGroup (3.11+): on the first error it cancels the sibling
                  tasks and raises an ExceptionGroup. If all succeed -> results in order.
    WATCH OUT:    catch it with `except* ErrorType` or `except ExceptionGroup`.
    """
    async with asyncio.TaskGroup() as tg:
        tasks = [tg.create_task(fn(x)) for x in items]
    return [t.result() for t in tasks]


async def first_to_answer(*coros: Awaitable) -> Any:
    """
    USE WHEN:     you ask several sources for the same thing and the FIRST valid
                  answer is enough (replicas, fallback providers, hedging).
    WHAT IT DOES: asyncio.wait(FIRST_COMPLETED) in a loop; as soon as a task succeeds
                  it cancels the others and returns the result.
    WATCH OUT:    if all of them fail, re-raises the last error.
    """
    pending = {asyncio.ensure_future(c) for c in coros}
    error: BaseException | None = None
    try:
        while pending:
            done, pending = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
            for t in done:
                if t.exception() is None:
                    return t.result()
                error = t.exception()
        raise error  # type: ignore[misc]
    finally:
        for t in pending:
            t.cancel()


# =============================================================================
# 2. LIMIT: CONCURRENCY, RATE, TIME
# =============================================================================
async def with_concurrency_limit(fn: Callable[[Any], Awaitable], items: Iterable,
                                 max_concurrent: int = 10) -> tuple[dict, dict]:
    """
    USE WHEN:     you have thousands of calls but the server (or you) can only handle N at once.
    WHAT IT DOES: asyncio.Semaphore(N) around each call + collect_errors.
    WATCH OUT:    it still creates one coroutine per item (memory); for millions of
                  items use worker_pool. It limits concurrency, NOT requests per second.
    """
    sem = asyncio.Semaphore(max_concurrent)

    async def limited(x):
        async with sem:
            return await fn(x)
    return await collect_errors(limited, items)


async def with_rate_limit(fn: Callable[[Any], Awaitable], items: Iterable,
                          per_second: float) -> tuple[dict, dict]:
    """
    USE WHEN:     the API accepts at most N requests per second (otherwise 429).
    WHAT IT DOES: each call books its "slot" (a point in time) 1/per_second after
                  the previous one and sleeps until then.
    WATCH OUT:    for controlled bursts use a token bucket (10_resilience).
                  Combines well with with_concurrency_limit.
    """
    next_slot = time.monotonic()
    interval = 1 / per_second

    async def limited(x):
        nonlocal next_slot
        slot = max(time.monotonic(), next_slot)   # no await here: atomic within the loop
        next_slot = slot + interval
        await asyncio.sleep(slot - time.monotonic())
        return await fn(x)
    return await collect_errors(limited, items)


async def with_timeout(coro: Awaitable, seconds: float, default: Any = None) -> Any:
    """
    USE WHEN:     a single call must not take longer than N seconds.
    WHAT IT DOES: asyncio.timeout (3.11+) CANCELS the coroutine when time is up;
                  returns default instead of raising TimeoutError.
    WATCH OUT:    pre-3.11 equivalent: await asyncio.wait_for(coro, seconds).
    """
    try:
        async with asyncio.timeout(seconds):
            return await coro
    except TimeoutError:
        return default


async def with_total_deadline(fn: Callable[[Any], Awaitable], items: Iterable,
                              seconds: float) -> tuple[dict, list]:
    """
    USE WHEN:     you have a time budget for the WHOLE batch and take whatever arrives.
    WHAT IT DOES: asyncio.wait(tasks, timeout): returns (ok from the finished ones, unfinished items);
                  unfinished ones are cancelled.
    WATCH OUT:    finished tasks that raised are left out of ok.
    """
    tasks = {asyncio.create_task(fn(x)): x for x in items}
    done, pending = await asyncio.wait(tasks, timeout=seconds)
    for t in pending:
        t.cancel()
    ok = {tasks[t]: t.result() for t in done if t.exception() is None}
    return ok, [tasks[t] for t in pending]


async def with_retry(fn: Callable[[], Awaitable], attempts: int = 3, base: float = 0.05,
                     retry_on: tuple = (TimeoutError, ConnectionError),
                     attempt_timeout: float | None = None) -> Any:
    """
    USE WHEN:     a call can fail transiently and should be retried.
    WHAT IT DOES: retry with exponential backoff + jitter; optional per-attempt timeout.
    WATCH OUT:    fn is a FUNCTION that creates the coroutine (lambda: download(1)):
                  a coroutine can only be awaited once.
    """
    for i in range(attempts):
        try:
            if attempt_timeout:
                async with asyncio.timeout(attempt_timeout):
                    return await fn()
            return await fn()
        except retry_on:
            if i == attempts - 1:
                raise
            await asyncio.sleep(random.uniform(0, base * 2 ** i))


# =============================================================================
# 3. QUEUES AND WORKERS
# =============================================================================
async def worker_pool(fn: Callable[[Any], Awaitable], items: Iterable,
                      n_workers: int = 5, maxsize: int = 100) -> tuple[dict, dict]:
    """
    USE WHEN:     a huge number of items, or items that arrive over time (producer/consumer);
                  you want N fixed workers and bounded memory.
    WHAT IT DOES: bounded asyncio.Queue + producer + N workers; one None sentinel per worker.
    WATCH OUT:    handle errors inside the worker; one sentinel per worker.
    """
    q: asyncio.Queue = asyncio.Queue(maxsize=maxsize)
    ok, failed = {}, {}

    async def producer():
        for x in items:
            await q.put(x)
        for _ in range(n_workers):
            await q.put(None)

    async def worker():
        while (x := await q.get()) is not None:
            try:
                ok[x] = await fn(x)          # no lock needed: single thread
            except Exception as e:
                failed[x] = e

    await asyncio.gather(producer(), *(worker() for _ in range(n_workers)))
    return ok, failed


async def periodic_task(job: Callable[[], Awaitable], interval: float,
                        duration: float) -> int:
    """
    USE WHEN:     you need a repeating background task (heartbeat, token refresh,
                  polling) that can be stopped cleanly.
    WHAT IT DOES: creates a Task with an infinite loop; cancels it after `duration`;
                  the task catches CancelledError, cleans up and re-raises it.
    WATCH OUT:    keep a reference to the task (otherwise it may be garbage-collected)
                  and ALWAYS re-raise CancelledError.
    """
    rounds = 0

    async def loop():
        nonlocal rounds
        try:
            while True:
                await job()
                rounds += 1
                await asyncio.sleep(interval)
        except asyncio.CancelledError:
            # cleanup goes here (close connections, flush)
            raise
    task = asyncio.create_task(loop())
    await asyncio.sleep(duration)
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass
    return rounds


async def stream_results(fn: Callable[[Any], Awaitable], items: Iterable) -> AsyncIterator:
    """
    USE WHEN:     you want to expose results as a stream (`async for`), e.g. a streaming
                  response or paginating an API.
    WHAT IT DOES: async generator: yields each result as soon as it's ready.
    WATCH OUT:    consume it with `async for x in stream_results(...)`.
    """
    for coro in asyncio.as_completed([fn(x) for x in items]):
        try:
            yield await coro
        except Exception as e:
            yield e


# =============================================================================
# 4. SYNC CODE AND CPU WORK INSIDE ASYNC
# =============================================================================
async def call_blocking_function(fn: Callable, *args) -> Any:
    """
    USE WHEN:     you must use a SYNCHRONOUS library (requests, SDK, files, time.sleep)
                  inside async code.
    WHAT IT DOES: asyncio.to_thread(fn, *args): runs it in a thread, the loop stays free.
    WATCH OUT:    calling it directly BLOCKS the event loop and every other task.
                  Cancelling the await does not stop the thread.
    """
    return await asyncio.to_thread(fn, *args)


async def cpu_in_processes(fn: Callable, items: list, workers: int = 2) -> list:
    """
    USE WHEN:     in an async app you need heavy computation (parsing, hashing, ML).
    WHAT IT DOES: loop.run_in_executor(ProcessPoolExecutor, fn, x) for each item + gather.
    WATCH OUT:    fn must be module-level (pickle); the script needs
                  `if __name__ == "__main__":`.
    """
    loop = asyncio.get_running_loop()
    with ProcessPoolExecutor(workers) as pool:
        return await asyncio.gather(*(loop.run_in_executor(pool, fn, x) for x in items))


def cpu_heavy(n: int) -> int:
    return sum(i * i for i in range(n))


# =============================================================================
# 5. SHARED STATE IN ASYNC
# =============================================================================
class AsyncCounter:
    """
    USE WHEN:     several coroutines update the same state and there's an await BETWEEN
                  read and write (e.g. read balance, await a call, write balance).
    WHAT IT DOES: asyncio.Lock around the critical section.
    WATCH OUT:    with no await in the critical section the lock is NOT needed (one thread,
                  no interruption). asyncio.Lock is not thread-safe.
    """

    def __init__(self) -> None:
        self.value = 0
        self._lock = asyncio.Lock()

    async def increment_with_io(self) -> None:
        async with self._lock:
            current = self.value
            await asyncio.sleep(0)            # suspension point
            self.value = current + 1


async def once_per_key(cache: dict, key, fn: Callable[[], Awaitable]):
    """
    USE WHEN:     many coroutines ask for the same thing at the same moment
                  (cache miss) and you want ONE real call (singleflight).
    WHAT IT DOES: stores the Task in a dict by key; the others await the same Task.
    WATCH OUT:    no await between the check and the insert. In production, remove
                  failed tasks so the next request retries.
    """
    if key not in cache:
        cache[key] = asyncio.create_task(fn())
    return await cache[key]


# =============================================================================
# 6. COMMON COMBINATIONS
# =============================================================================
async def parallel_with_retry(fn: Callable[[Any], Awaitable], items: Iterable,
                              max_concurrent: int = 10, attempts: int = 3,
                              retry_on: tuple = (TimeoutError, ConnectionError),
                              base: float = 0.05) -> tuple[dict, dict]:
    """
    USE WHEN:     the classic case: "download N URLs in parallel, at most K at once,
                  retry transient errors, give me successes and failures".
    WHAT IT DOES: Semaphore(K) + a retry loop with backoff/jitter per item +
                  gather(return_exceptions=True) -> (ok, failed).
    WATCH OUT:    the backoff sleep happens OUTSIDE the semaphore, so it doesn't hold
                  a slot while sleeping.
    """
    sem = asyncio.Semaphore(max_concurrent)

    async def one(x):
        for i in range(attempts):
            try:
                async with sem:
                    return await fn(x)
            except retry_on:
                if i == attempts - 1:
                    raise
            await asyncio.sleep(random.uniform(0, base * 2 ** i))
    return await collect_errors(one, items)


async def limit_per_key(fn: Callable[[Any], Awaitable], items: Iterable,
                        key: Callable[[Any], str], max_per_key: int = 2) -> tuple[dict, dict]:
    """
    USE WHEN:     you want to limit concurrency PER host/user/tenant (e.g. at most 2
                  concurrent requests to the same domain), not globally.
    WHAT IT DOES: dict key -> Semaphore created on first use.
    WATCH OUT:    the semaphore is created with no await in between: safe within the loop.
    """
    semaphores: dict[str, asyncio.Semaphore] = {}

    async def one(x):
        sem = semaphores.setdefault(key(x), asyncio.Semaphore(max_per_key))
        async with sem:
            return await fn(x)
    return await collect_errors(one, items)


async def staged_pipeline(items: Iterable, stage1: Callable[[Any], Awaitable],
                          stage2: Callable[[Any], Awaitable], n_workers: int = 3) -> list:
    """
    USE WHEN:     several phases (download -> process -> save) that should run in
                  parallel with each other, each with its own workers.
    WHAT IT DOES: two chained asyncio.Queues; N workers per stage; None sentinels
                  propagate: when every stage-1 worker is done, stage 2 receives
                  one sentinel per worker.
    WATCH OUT:    bounded queues (maxsize) = backpressure between stages.
    """
    q1: asyncio.Queue = asyncio.Queue(maxsize=10)
    q2: asyncio.Queue = asyncio.Queue(maxsize=10)
    out: list = []

    async def producer():
        for x in items:
            await q1.put(x)
        for _ in range(n_workers):
            await q1.put(None)

    async def worker1():
        while (x := await q1.get()) is not None:
            await q2.put(await stage1(x))

    async def worker2():
        while (x := await q2.get()) is not None:
            out.append(await stage2(x))

    async def stage1_complete():
        await asyncio.gather(*(worker1() for _ in range(n_workers)))
        for _ in range(n_workers):
            await q2.put(None)

    await asyncio.gather(producer(), stage1_complete(), *(worker2() for _ in range(n_workers)))
    return out


async def start_all_at_once(fn: Callable[[int], Awaitable], n: int) -> list:
    """
    USE WHEN:     N coroutines must all start when a signal arrives
                  (e.g. "go!" after setup), or wait until something is ready.
    WHAT IT DOES: asyncio.Event: coroutines await event.wait(); event.set()
                  releases them all.
    WATCH OUT:    an Event stays "set" until you call clear().
    """
    go = asyncio.Event()

    async def one(i):
        await go.wait()
        return await fn(i)
    tasks = [asyncio.create_task(one(i)) for i in range(n)]
    await asyncio.sleep(0.01)       # setup...
    go.set()
    return await asyncio.gather(*tasks)


_BACKGROUND_TASKS: set[asyncio.Task] = set()


def fire_and_forget(coro: Awaitable) -> asyncio.Task:
    """
    USE WHEN:     "fire and forget": start some work (log, notification, metric)
                  without waiting for it.
    WHAT IT DOES: create_task + keeps a strong reference in a set and removes it
                  when the task ends; logs the exception if the task fails.
    WATCH OUT:    without a reference the task can be garbage-collected mid-way;
                  an unobserved exception only ends up as a warning.
    """
    task = asyncio.ensure_future(coro)
    _BACKGROUND_TASKS.add(task)

    def done(t: asyncio.Task):
        _BACKGROUND_TASKS.discard(t)
        if not t.cancelled() and t.exception():
            print(f"   [background] error: {t.exception()!r}")
    task.add_done_callback(done)
    return task


def call_async_from_sync(coro_fn: Callable[[], Awaitable]) -> Any:
    """
    USE WHEN:     you're in SYNCHRONOUS code (script, test, legacy library) and need
                  to use an async function.
    WHAT IT DOES: asyncio.run(coro_fn()): creates a loop, runs, closes it.
    WATCH OUT:    doesn't work if a loop is already running in the same thread
                  (Jupyter, inside async def): use await there. From ANOTHER thread into
                  an existing loop: asyncio.run_coroutine_threadsafe(coro, loop).result().
    """
    return asyncio.run(coro_fn())


# =============================================================================
# DEMO
# =============================================================================
async def demo() -> None:
    ids = list(range(1, 11))

    async def t(name, coro):
        start = time.perf_counter()
        r = await coro
        print(f"{name:<30} {time.perf_counter() - start:5.2f}s  {r}")

    await t("run_all", run_all(download, [1, 2, 4]))
    await t("collect_errors", _summary(collect_errors(download, ids)))
    arrived = []
    await t("as_they_arrive", as_they_arrive(download, ids, lambda x, r: arrived.append(x)))
    try:
        await cancel_all_on_first_error(download, ids)
    except* ConnectionError as eg:
        print(f"{'cancel_all_on_first_error':<30} cancelled: {[str(e) for e in eg.exceptions]}")

    async def slow(v, s, fail=False):
        await asyncio.sleep(s)
        if fail:
            raise RuntimeError("ko")
        return v
    await t("first_to_answer", first_to_answer(slow("A", 0.3), slow("B", 0.05), slow("C", 0.01, True)))

    await t("with_concurrency_limit(3)", _summary(with_concurrency_limit(download, ids, 3)))
    await t("with_rate_limit(20/s)", _summary(with_rate_limit(download, ids, 20)))
    await t("with_timeout", with_timeout(slow("x", 1), 0.1, default="TIMEOUT"))
    await t("with_total_deadline", with_total_deadline(lambda x: slow(x, 0.5 if x > 8 else 0.05), ids, 0.2))
    n = {"c": 0}

    async def flaky():
        n["c"] += 1
        if n["c"] < 3:
            raise TimeoutError
        return "ok on attempt 3"
    await t("with_retry", with_retry(flaky, attempts=4))

    await t("worker_pool(3)", _summary(worker_pool(download, ids, 3)))

    async def heartbeat():
        pass
    await t("periodic_task", periodic_task(heartbeat, 0.05, 0.27))
    out = [r async for r in stream_results(download, [1, 2, 3])]
    print(f"{'stream_results':<30} {out}")
    await t("call_blocking_function x5", asyncio.gather(*(call_blocking_function(time.sleep, 0.2) for _ in range(5))))
    await t("cpu_in_processes", cpu_in_processes(cpu_heavy, [1_000_000] * 4))
    c = AsyncCounter()
    await asyncio.gather(*(c.increment_with_io() for _ in range(100)))
    print(f"{'AsyncCounter':<30} {c.value}")
    calls = {"n": 0}

    async def expensive():
        calls["n"] += 1
        await asyncio.sleep(0.1)
        return "v"
    cache: dict = {}
    await asyncio.gather(*(once_per_key(cache, "k", expensive) for _ in range(10)))
    print(f"{'once_per_key':<30} 10 requests -> {calls['n']} call")


async def demo_extra() -> None:
    random.seed(2)
    ids = list(range(1, 11))

    async def flaky(x):
        await asyncio.sleep(0.05)
        if x in FAILING_IDS:
            raise ConnectionError("down")
        if random.random() < 0.4:
            raise TimeoutError("transient")
        return x
    start = time.perf_counter()
    r = await _summary(parallel_with_retry(flaky, ids, max_concurrent=3, attempts=4))
    print(f"{'parallel_with_retry':<30} {time.perf_counter() - start:5.2f}s  {r}")
    urls = [f"https://{h}/p{i}" for h in ("a.com", "b.com") for i in range(4)]
    start = time.perf_counter()
    r = await _summary(limit_per_key(lambda u: asyncio.sleep(0.1, u), urls, lambda u: u.split("/")[2], 2))
    print(f"{'limit_per_key (2/host)':<30} {time.perf_counter() - start:5.2f}s  {r}")

    async def double(x):
        await asyncio.sleep(0.02)
        return x * 2

    async def plus_one(x):
        await asyncio.sleep(0.02)
        return x + 1
    print(f"{'staged_pipeline':<30} {sorted(await staged_pipeline(range(6), double, plus_one))}")
    print(f"{'start_all_at_once':<30} {await start_all_at_once(double, 4)}")

    async def fails():
        raise ValueError("oops")
    fire_and_forget(double(1))
    fire_and_forget(fails())
    await asyncio.sleep(0.05)
    print(f"{'fire_and_forget':<30} tasks still alive: {len(_BACKGROUND_TASKS)}")


async def _summary(coro):
    ok, ko = await coro
    return f"ok={len(ok)} failed={sorted(ko)}"


if __name__ == "__main__":
    asyncio.run(demo())
    asyncio.run(demo_extra())
    print(f"{'call_async_from_sync':<30} {call_async_from_sync(lambda: download(1))}")
