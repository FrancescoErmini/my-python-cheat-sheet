"""
THREADING RECIPES - one function per common use case
====================================================
Find your case in the index, jump to the function: under the signature you'll
find USE WHEN / WHAT IT DOES / WATCH OUT. Every function is independent and
copy-pasteable. Run the demo: `python 01_threading/00_recipes_threading.py`

Threads are for I/O-bound work (network, disk, sleep). For CPU-bound work -> 02_multiprocessing.

<!-- INDEX -->
INDEX (use case -> function)

1. RUN IN PARALLEL

  - parallel_map()                         you apply the same function to many items and none of them fails (or you want the first error to stop everything).
  - parallel_collect_errors()              some calls may fail and you still want ALL the results, with successes and failures kept apart.
  - parallel_with_progress()               you want to handle each result as soon as it arrives (save it, print progress "7/20") instead of waiting for the end.
  - parallel_with_retry()                  parallel calls that can fail TRANSIENTLY (timeout, network, 429) and should be retried.
  - parallel_with_timeout()                you have a TOTAL time budget and want whatever finished within it, dropping the slow ones.
  - parallel_fail_fast()                   if one item fails there is no point continuing (fail-fast), e.g. validating an "all or nothing" batch.
  - first_to_answer()                      you can ask several sources for the same thing (replicas, mirrors, providers) and the FIRST valid answer is enough (hedging / race).

2. SHARED STATE BETWEEN THREADS

  - ThreadSafeCounter                      several threads increment a global counter (successful calls, errors, bytes downloaded...).
  - count_with_subtotals()                 the shared counter is a bottleneck (millions of increments).
  - ThreadSafeDict                         several threads read/write the same map and do "create it if missing" (check-then-act), e.g. a cache or a session registry.
  - collect_results_from_threads()         you use threading.Thread directly and need to collect the results.
  - per_thread_object()                    an object is NOT thread-safe (HTTP session, sqlite connection, parser) and you want a separate instance per thread.

3. QUEUES, WORKERS, PRODUCER / CONSUMER

  - producer_consumer()                    items arrive over time (stream, file, another queue) or are too many to create one future each; you want N fixed workers.
  - staged_pipeline()                      the work has several phases (download -> process -> save) and you want the phases to run in parallel with each other.
  - stoppable_background_worker()          you need a periodic background task (heartbeat, metrics flush, polling) that can be stopped cleanly.

4. LIMIT, COORDINATE, AVOID DEADLOCK

  - limit_resource_access()                you have many threads but a resource that only handles N concurrent users (API with a connection limit, licences, GPU).
  - pool_with_rate_limit()                 parallel calls to an API limited to "N requests per second".
  - start_all_at_once()                    you want N threads to start at the SAME instant (load testing, reproducing a race condition).
  - wait_for_condition()                   one thread must wait until another produces something (wait/notify), without polling.
  - transfer_without_deadlock()            an operation must take TWO (or more) locks together, e.g. a transfer between two accounts, updating two resources.
  - ResourceWithNestedMethods              a lock-protected method calls ANOTHER method that takes the same lock (e.g. deposit_twice -> deposit).
<!-- /INDEX -->
"""
import queue
import random
import threading
import time
from collections.abc import Callable, Iterable
from concurrent.futures import (FIRST_COMPLETED, FIRST_EXCEPTION, ThreadPoolExecutor,
                                as_completed, wait)
from typing import Any


# ---------------------------------------------------------------------------
# Fake function used in the demos: slow (~0.1s), some ids always fail
# ---------------------------------------------------------------------------
FAILING_IDS = {3, 7}


def download(id: int) -> str:
    time.sleep(0.1)
    if id in FAILING_IDS:
        raise ConnectionError(f"id {id} unavailable")
    return f"data-{id}"


# =============================================================================
# 1. RUN IN PARALLEL
# =============================================================================
def parallel_map(fn: Callable, items: Iterable, workers: int = 5) -> list:
    """
    USE WHEN:     you apply the same function to many items and none of them fails
                  (or you want the first error to stop everything).
    WHAT IT DOES: ThreadPoolExecutor.map -> list of results IN THE SAME ORDER as the inputs.
    WATCH OUT:    if a call raises, the exception surfaces while you iterate and you lose
                  the remaining results. If errors are possible use parallel_collect_errors.
    """
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(fn, items))


def parallel_collect_errors(fn: Callable, items: Iterable, workers: int = 5) -> tuple[dict, dict]:
    """
    USE WHEN:     some calls may fail and you still want ALL the results,
                  with successes and failures kept apart.
    WHAT IT DOES: submit + as_completed; returns (ok: {item: result}, failed: {item: exception}).
                  Results arrive in completion order.
    WATCH OUT:    you need the future -> item map to know which item failed.
    """
    ok, failed = {}, {}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(fn, item): item for item in items}
        for fut in as_completed(futures):
            item = futures[fut]
            try:
                ok[item] = fut.result()
            except Exception as e:
                failed[item] = e
    return ok, failed


def parallel_with_progress(fn: Callable, items: list, workers: int = 5,
                           on_progress: Callable[[int, int], None] | None = None) -> dict:
    """
    USE WHEN:     you want to handle each result as soon as it arrives (save it, print
                  progress "7/20") instead of waiting for the end.
    WHAT IT DOES: as_completed + a progress callback from the main thread.
    WATCH OUT:    the callback runs in the main thread: no locks needed there.
    """
    results, done = {}, 0
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(fn, x): x for x in items}
        for fut in as_completed(futures):
            done += 1
            results[futures[fut]] = fut.exception() or fut.result()
            if on_progress:
                on_progress(done, len(items))
    return results


def parallel_with_retry(fn: Callable, items: Iterable, workers: int = 5, attempts: int = 3,
                        retry_on: tuple = (TimeoutError, ConnectionError),
                        base: float = 0.05) -> tuple[dict, dict]:
    """
    USE WHEN:     parallel calls that can fail TRANSIENTLY (timeout, network, 429)
                  and should be retried.
    WHAT IT DOES: each item runs in a thread with its own retry loop, exponential backoff
                  + jitter; returns (ok, failed) like parallel_collect_errors.
    WATCH OUT:    only retry transient errors (retry_on); a 401/400 must not be retried.
                  The retry lives INSIDE the thread: it doesn't block other items.
    """
    def with_retry(item):
        for i in range(attempts):
            try:
                return fn(item)
            except retry_on:
                if i == attempts - 1:
                    raise
                time.sleep(random.uniform(0, base * 2 ** i))
    return parallel_collect_errors(with_retry, items, workers)


def parallel_with_timeout(fn: Callable, items: Iterable, timeout: float,
                          workers: int = 5) -> tuple[dict, list]:
    """
    USE WHEN:     you have a TOTAL time budget and want whatever finished within it,
                  dropping the slow ones.
    WHAT IT DOES: wait(futures, timeout) -> (done, not_done); returns
                  ({item: result} for those done without error, [items not done in time]).
    WATCH OUT:    slow threads CANNOT be killed: they keep running in the background.
                  shutdown(wait=False, cancel_futures=True) just stops you waiting for them.
    """
    pool = ThreadPoolExecutor(max_workers=workers)
    futures = {pool.submit(fn, x): x for x in items}
    done, not_done = wait(futures, timeout=timeout)
    pool.shutdown(wait=False, cancel_futures=True)
    ok = {futures[f]: f.result() for f in done if f.exception() is None}
    return ok, [futures[f] for f in not_done]


def parallel_fail_fast(fn: Callable, items: Iterable, workers: int = 5) -> list:
    """
    USE WHEN:     if one item fails there is no point continuing (fail-fast),
                  e.g. validating an "all or nothing" batch.
    WHAT IT DOES: wait(..., FIRST_EXCEPTION); on the first error, cancels tasks that haven't
                  started yet and re-raises. If everything succeeds -> results in order.
    WATCH OUT:    tasks ALREADY running still finish (cancel doesn't stop them).
    """
    items = list(items)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(fn, x) for x in items]
        done, pending = wait(futures, return_when=FIRST_EXCEPTION)
        for f in done:
            if f.exception():
                for p in pending:
                    p.cancel()
                raise f.exception()
        return [f.result() for f in futures]


def first_to_answer(fns: list[Callable[[], Any]]) -> Any:
    """
    USE WHEN:     you can ask several sources for the same thing (replicas, mirrors,
                  providers) and the FIRST valid answer is enough (hedging / race).
    WHAT IT DOES: starts every function; returns the first result without an error;
                  if all of them fail, re-raises the last error.
    WATCH OUT:    the other calls keep running in the background (wasted resources).
    """
    pool = ThreadPoolExecutor(max_workers=len(fns))
    pending = {pool.submit(f) for f in fns}
    last_error: BaseException | None = None
    try:
        while pending:
            done, pending = wait(pending, return_when=FIRST_COMPLETED)
            for f in done:
                if f.exception() is None:
                    return f.result()
                last_error = f.exception()
        raise last_error  # type: ignore[misc]
    finally:
        pool.shutdown(wait=False, cancel_futures=True)


# =============================================================================
# 2. SHARED STATE BETWEEN THREADS
# =============================================================================
class ThreadSafeCounter:
    """
    USE WHEN:     several threads increment a global counter (successful calls,
                  errors, bytes downloaded...).
    WHAT IT DOES: increment guarded by a Lock: read + add + write become atomic.
    WATCH OUT:    `x += 1` is NOT atomic, even with the GIL. Keep the critical section
                  short: never make network calls while holding the lock.
    """

    def __init__(self) -> None:
        self._value = 0
        self._lock = threading.Lock()

    def increment(self, n: int = 1) -> None:
        with self._lock:
            self._value += n

    @property
    def value(self) -> int:
        with self._lock:
            return self._value


def count_with_subtotals(fn: Callable[[Any], bool], items: list, n_threads: int = 4) -> int:
    """
    USE WHEN:     the shared counter is a bottleneck (millions of increments).
    WHAT IT DOES: each thread counts in a LOCAL variable and adds to the total ONCE
                  at the end (or returns its subtotal: map-reduce).
    WATCH OUT:    the total is only exact at the end; intermediate values lag behind.
    """
    def subtotal(chunk: list) -> int:
        return sum(1 for x in chunk if fn(x))
    with ThreadPoolExecutor(n_threads) as pool:
        return sum(pool.map(subtotal, [items[i::n_threads] for i in range(n_threads)]))


class ThreadSafeDict:
    """
    USE WHEN:     several threads read/write the same map and do "create it if missing"
                  (check-then-act), e.g. a cache or a session registry.
    WHAT IT DOES: get_or_create under a lock: creation happens only once per key.
    WATCH OUT:    if creation is slow, the global lock blocks everyone: then use a lock
                  per key (see deep_dives/03_race_condition_check_then_act.py L3)
                  or singleflight (11_caching).
    """

    def __init__(self) -> None:
        self._data: dict = {}
        self._lock = threading.Lock()

    def get_or_create(self, key, create: Callable[[], Any]):
        with self._lock:
            if key not in self._data:
                self._data[key] = create()
            return self._data[key]

    def snapshot(self) -> dict:
        with self._lock:
            return dict(self._data)          # copy: iterating the original dict is not safe


def collect_results_from_threads(fn: Callable, items: list, n_threads: int = 3) -> list:
    """
    USE WHEN:     you use threading.Thread directly and need to collect the results.
    WHAT IT DOES: threads put results in a queue.Queue (already thread-safe),
                  main reads them after join().
    WATCH OUT:    Thread doesn't return values: target's return value is lost.
                  With ThreadPoolExecutor none of this is needed.
    """
    out: queue.Queue = queue.Queue()

    def worker(chunk):
        for x in chunk:
            try:
                out.put((x, fn(x), None))
            except Exception as e:
                out.put((x, None, e))
    ts = [threading.Thread(target=worker, args=(items[i::n_threads],)) for i in range(n_threads)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    return list(out.queue)


def per_thread_object(create: Callable[[], Any]) -> Callable[[], Any]:
    """
    USE WHEN:     an object is NOT thread-safe (HTTP session, sqlite connection,
                  parser) and you want a separate instance per thread.
    WHAT IT DOES: threading.local(): returns a get() function that creates the object
                  on first use in each thread and reuses it afterwards.
    WATCH OUT:    pool threads are reused, so the object lives as long as the pool.
    """
    local = threading.local()

    def get():
        if not hasattr(local, "obj"):
            local.obj = create()
        return local.obj
    return get


# =============================================================================
# 3. QUEUES, WORKERS, PRODUCER / CONSUMER
# =============================================================================
def producer_consumer(fn: Callable, items: Iterable, n_workers: int = 3,
                      maxsize: int = 10) -> tuple[dict, dict]:
    """
    USE WHEN:     items arrive over time (stream, file, another queue) or are too many
                  to create one future each; you want N fixed workers.
    WHAT IT DOES: the producer puts into a bounded Queue (backpressure); N workers take,
                  process and store into ok/failed; one None sentinel per worker
                  stops them; main waits with join().
    WATCH OUT:    one sentinel PER worker. Handle exceptions inside the worker,
                  otherwise it dies and the queue stays blocked.
    """
    q: queue.Queue = queue.Queue(maxsize=maxsize)
    ok, failed = {}, {}
    lock = threading.Lock()

    def producer():
        for x in items:
            q.put(x)                        # blocks if the queue is full
        for _ in range(n_workers):
            q.put(None)

    def worker():
        while (x := q.get()) is not None:
            try:
                r = fn(x)
                with lock:
                    ok[x] = r
            except Exception as e:
                with lock:
                    failed[x] = e

    ts = [threading.Thread(target=producer)] + [threading.Thread(target=worker) for _ in range(n_workers)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    return ok, failed


def staged_pipeline(items: Iterable, stage1: Callable, stage2: Callable) -> list:
    """
    USE WHEN:     the work has several phases (download -> process -> save) and you want
                  the phases to run in parallel with each other.
    WHAT IT DOES: two chained queues: stage1 thread -> queue -> stage2 thread -> results.
                  The sentinel propagates from one stage to the next.
    WATCH OUT:    with several workers per stage you need one sentinel each.
    """
    q1: queue.Queue = queue.Queue(maxsize=5)
    q2: queue.Queue = queue.Queue(maxsize=5)
    out: list = []

    def phase1():
        for x in items:
            q1.put(stage1(x))
        q1.put(None)

    def phase2():
        while (x := q1.get()) is not None:
            q2.put(stage2(x))
        q2.put(None)

    def collect():
        while (x := q2.get()) is not None:
            out.append(x)
    ts = [threading.Thread(target=f) for f in (phase1, phase2, collect)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    return out


def stoppable_background_worker(job: Callable[[], None], interval: float) -> Callable[[], None]:
    """
    USE WHEN:     you need a periodic background task (heartbeat, metrics flush,
                  polling) that can be stopped cleanly.
    WHAT IT DOES: starts a thread that runs job() every `interval` seconds;
                  returns stop(), which stops it and waits for it to end.
    WATCH OUT:    use Event.wait(interval) instead of sleep: it wakes up immediately on stop.
                  daemon=True threads get no cleanup when the program exits.
    """
    stop_event = threading.Event()

    def loop():
        while not stop_event.wait(interval):
            job()
    t = threading.Thread(target=loop, daemon=True)
    t.start()

    def stop():
        stop_event.set()
        t.join()
    return stop


# =============================================================================
# 4. LIMIT, COORDINATE, AVOID DEADLOCK
# =============================================================================
def limit_resource_access(fn: Callable, items: list, max_concurrent: int,
                          n_threads: int = 10) -> int:
    """
    USE WHEN:     you have many threads but a resource that only handles N concurrent
                  users (API with a connection limit, licences, GPU).
    WHAT IT DOES: threading.BoundedSemaphore(N) around the call; returns the
                  peak concurrency observed.
    WATCH OUT:    it limits CONCURRENCY, not requests per second (-> rate limiter).
    """
    sem = threading.BoundedSemaphore(max_concurrent)
    active = peak = 0
    lock = threading.Lock()

    def guarded(x):
        nonlocal active, peak
        with sem:
            with lock:
                active += 1
                peak = max(peak, active)
            try:
                return fn(x)
            finally:
                with lock:
                    active -= 1
    parallel_collect_errors(guarded, items, workers=n_threads)
    return peak


def pool_with_rate_limit(fn: Callable, items: list, per_second: float,
                         workers: int = 5) -> tuple[dict, dict]:
    """
    USE WHEN:     parallel calls to an API limited to "N requests per second".
    WHAT IT DOES: threads share a schedule guarded by a lock; each one waits for its
                  slot before calling fn.
    WATCH OUT:    sleep OUTSIDE the lock. Across processes/pods you need Redis (10_resilience).
    """
    lock = threading.Lock()
    next_slot = [time.monotonic()]
    interval = 1 / per_second

    def wait_for_slot():
        with lock:
            now = time.monotonic()
            slot = max(now, next_slot[0])
            next_slot[0] = slot + interval
        time.sleep(max(0.0, slot - now))

    def limited(x):
        wait_for_slot()
        return fn(x)
    return parallel_collect_errors(limited, items, workers)


def start_all_at_once(fn: Callable[[int], Any], n_threads: int) -> list:
    """
    USE WHEN:     you want N threads to start at the SAME instant (load testing,
                  reproducing a race condition).
    WHAT IT DOES: threading.Barrier(n): each thread waits until all of them are ready.
    WATCH OUT:    if one thread never reaches the barrier the others wait forever
                  (use Barrier(n, timeout=...)).
    """
    barrier = threading.Barrier(n_threads)
    out: list = []
    lock = threading.Lock()

    def w(i):
        barrier.wait()
        r = fn(i)
        with lock:
            out.append(r)
    ts = [threading.Thread(target=w, args=(i,)) for i in range(n_threads)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    return out


def wait_for_condition() -> list:
    """
    USE WHEN:     one thread must wait until another produces something
                  (wait/notify), without polling.
    WHAT IT DOES: threading.Condition: the consumer calls wait_for(predicate), the producer
                  changes the data and calls notify().
    WATCH OUT:    in most cases a queue.Queue is simpler and enough.
    """
    cond = threading.Condition()
    data: list = []
    received: list = []

    def consumer():
        with cond:
            cond.wait_for(lambda: len(data) >= 3)   # releases the lock while waiting
            received.extend(data)
    t = threading.Thread(target=consumer)
    t.start()
    for i in range(3):
        with cond:
            data.append(i)
            cond.notify()
    t.join()
    return received


def transfer_without_deadlock(a: dict, b: dict, amount: int) -> None:
    """
    USE WHEN:     an operation must take TWO (or more) locks together, e.g. a transfer
                  between two accounts, updating two resources.
    WHAT IT DOES: always acquires the locks in the same global order (by id):
                  removes circular waiting -> no deadlock.
    WATCH OUT:    every place in the code must follow the same order.
                  Alternative: lock.acquire(timeout=...) and retry with backoff.
    """
    first, second = sorted((a, b), key=id)
    with first["lock"], second["lock"]:
        a["balance"] -= amount
        b["balance"] += amount


class ResourceWithNestedMethods:
    """
    USE WHEN:     a lock-protected method calls ANOTHER method that takes the same
                  lock (e.g. deposit_twice -> deposit).
    WHAT IT DOES: uses threading.RLock (re-entrant): the same thread can re-acquire it.
    WATCH OUT:    with a plain Lock the thread would block on itself (self-deadlock).
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self.balance = 0

    def deposit(self, x: int) -> None:
        with self._lock:
            self.balance += x

    def deposit_twice(self, x: int) -> None:
        with self._lock:
            self.deposit(x)
            self.deposit(x)


# =============================================================================
# DEMO
# =============================================================================
if __name__ == "__main__":
    ids = list(range(1, 11))

    def t(name, fn):
        start = time.perf_counter()
        r = fn()
        print(f"{name:<32} {time.perf_counter() - start:5.2f}s  {r}")

    t("parallel_map", lambda: parallel_map(download, [1, 2, 4, 5]))
    t("parallel_collect_errors", lambda: (lambda ok, ko: (len(ok), sorted(ko)))(*parallel_collect_errors(download, ids)))
    t("parallel_with_progress", lambda: len(parallel_with_progress(
        download, ids, on_progress=lambda d, n: print(f"   progress {d}/{n}") if d in (1, n) else None)))

    n_calls = {"n": 0}

    def flaky(x):
        n_calls["n"] += 1
        if random.random() < 0.5:
            raise TimeoutError("transient")
        return x
    random.seed(1)
    t("parallel_with_retry", lambda: (lambda ok, ko: f"ok={len(ok)} failed={len(ko)} calls={n_calls['n']}")(
        *parallel_with_retry(flaky, ids, attempts=5)))
    t("parallel_with_timeout", lambda: (lambda ok, slow: f"ok={len(ok)} slow={slow}")(
        *parallel_with_timeout(lambda x: time.sleep(0.5 if x == 9 else 0.05) or x, ids, timeout=0.3)))
    try:
        parallel_fail_fast(download, ids)
    except ConnectionError as e:
        print(f"{'parallel_fail_fast':<32} stopped: {e}")
    t("first_to_answer", lambda: first_to_answer([
        lambda: time.sleep(0.3) or "slow", lambda: time.sleep(0.05) or "fast", lambda: 1 / 0]))

    c = ThreadSafeCounter()
    parallel_map(lambda _: c.increment(), range(1000), workers=8)
    print(f"{'ThreadSafeCounter':<32} {c.value}")
    t("count_with_subtotals", lambda: count_with_subtotals(lambda x: x % 2 == 0, list(range(100_000))))
    d = ThreadSafeDict()
    created = ThreadSafeCounter()
    parallel_map(lambda _: d.get_or_create("k", lambda: created.increment() or "v"), range(20))
    print(f"{'ThreadSafeDict':<32} creations={created.value}")
    t("collect_results_from_threads", lambda: len(collect_results_from_threads(download, ids)))
    get_session = per_thread_object(lambda: object())
    print(f"{'per_thread_object':<32} distinct sessions={len(set(parallel_map(lambda _: id(get_session()), range(20), workers=4)))}")

    t("producer_consumer", lambda: (lambda ok, ko: (len(ok), sorted(ko)))(*producer_consumer(download, ids)))
    t("staged_pipeline", lambda: staged_pipeline(range(5), lambda x: x * 10, lambda x: x + 1))
    beats = ThreadSafeCounter()
    stop = stoppable_background_worker(beats.increment, 0.05)
    time.sleep(0.28)
    stop()
    print(f"{'stoppable_background_worker':<32} beats={beats.value}")

    t("limit_resource_access", lambda: f"peak={limit_resource_access(lambda x: time.sleep(0.05), list(range(20)), 3)}")
    t("pool_with_rate_limit (10/s)", lambda: len(pool_with_rate_limit(lambda x: x, list(range(10)), per_second=10)[0]))
    t("start_all_at_once", lambda: len(start_all_at_once(lambda i: time.perf_counter(), 5)))
    t("wait_for_condition", wait_for_condition)
    a, b = {"balance": 100, "lock": threading.Lock()}, {"balance": 100, "lock": threading.Lock()}
    th = [threading.Thread(target=transfer_without_deadlock, args=(a, b, 10)),
          threading.Thread(target=transfer_without_deadlock, args=(b, a, 20))]
    for x in th:
        x.start()
    for x in th:
        x.join()
    print(f"{'transfer_without_deadlock':<32} total={a['balance'] + b['balance']}")
    r = ResourceWithNestedMethods()
    r.deposit_twice(5)
    print(f"{'ResourceWithNestedMethods':<32} balance={r.balance}")
