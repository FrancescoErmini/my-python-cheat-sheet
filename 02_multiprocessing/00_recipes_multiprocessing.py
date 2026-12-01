"""
MULTIPROCESSING RECIPES - one function per common use case
==========================================================
Find your case in the index, jump to the function: under the signature you'll find
USE WHEN / WHAT IT DOES / WATCH OUT. Demo: `python 02_multiprocessing/00_recipes_multiprocessing.py`

Processes = REAL parallelism for CPU-bound Python work (each process has its own GIL).
Golden rules: module-level functions (pickle), serialisable arguments/results,
and `if __name__ == "__main__":` in the script.

<!-- INDEX -->
INDEX (use case -> function)

1. RUN COMPUTATIONS IN PARALLEL

  - parallel_cpu()                         CPU-bound work (computation, parsing, compression, images) on many independent items.
  - parallel_cpu_many_small()              you have MANY small tasks (thousands/millions of fast items).
  - parallel_cpu_collect_errors()          some computations may raise and you still want every result, split into successes and failures.
  - parallel_cpu_streaming_results()       you want to handle results as soon as they're ready without keeping them all in memory, and order doesn't matter.
  - map_reduce()                           you need to aggregate lots of data (count words, sum statistics) in parallel.
  - with_timeout()                         a computation might never finish (pathological input) and you want to really kill it after N seconds.

2. RESOURCES AND STATE ACROSS PROCESSES

  - expensive_resource_per_process()       each process needs an expensive resource (ML model, connection, large dictionary) loaded ONCE, not per item.
  - shared_counter_across_processes()      you really need to share a number between processes (global counter).
  - shared_dict_across_processes()         several processes must write into a common data structure (dict, list).
  - producer_consumer_processes()          a producer/consumer pipeline with heavy CPU work per item.
  - choose_threads_or_processes()          you're not sure whether to use threads, processes or asyncio.

3. OTHER COMMON CASES

  - multiple_arguments()                   the function you parallelise takes SEVERAL arguments.
  - parallel_cpu_with_retry()              work in processes that can fail transiently and should be retried.
  - parallel_cpu_fail_fast()               "all or nothing": after the first error there is no point continuing.
  - parallel_cpu_with_progress()           long computations in processes and you want to show progress.
  - shared_memory_large_array()            a LARGE array must be read by several processes and copying it (pickle) to each one would be too expensive.
<!-- /INDEX -->
"""
import multiprocessing as mp
import os
import time
from collections import Counter
from collections.abc import Callable, Iterable
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from typing import Any


def cpu_heavy(n: int) -> int:
    """Fake CPU work for the demos."""
    if n < 0:
        raise ValueError(f"negative n: {n}")
    return sum(i * i for i in range(n))


# =============================================================================
# 1. RUN COMPUTATIONS IN PARALLEL
# =============================================================================
def parallel_cpu(fn: Callable, items: Iterable, workers: int | None = None) -> list:
    """
    USE WHEN:     CPU-bound work (computation, parsing, compression, images) on
                  many independent items.
    WHAT IT DOES: ProcessPoolExecutor.map -> results in order. workers=None uses os.cpu_count().
    WATCH OUT:    on the first error the exception surfaces while iterating (as with threads).
                  For I/O work use threads: processes are more expensive.
    """
    with ProcessPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(fn, items))


def parallel_cpu_many_small(fn: Callable, items: list, workers: int = 4,
                            chunksize: int = 1000) -> list:
    """
    USE WHEN:     you have MANY small tasks (thousands/millions of fast items).
    WHAT IT DOES: map with chunksize: sends items to the processes in batches,
                  reducing communication overhead (pickle + IPC).
    WATCH OUT:    chunksize=1 (the default) with many small items can be slower
                  than the serial version.
    """
    with ProcessPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(fn, items, chunksize=chunksize))


def parallel_cpu_collect_errors(fn: Callable, items: Iterable, workers: int = 4) -> tuple[dict, dict]:
    """
    USE WHEN:     some computations may raise and you still want every result,
                  split into successes and failures.
    WHAT IT DOES: submit + as_completed; the child process's exception re-surfaces
                  in future.result() in the main process.
    WATCH OUT:    the exception must be picklable to travel back.
    """
    ok, failed = {}, {}
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(fn, x): x for x in items}
        for fut in as_completed(futures):
            try:
                ok[futures[fut]] = fut.result()
            except Exception as e:
                failed[futures[fut]] = e
    return ok, failed


def parallel_cpu_streaming_results(fn: Callable, items: Iterable, workers: int = 4) -> list:
    """
    USE WHEN:     you want to handle results as soon as they're ready without keeping
                  them all in memory, and order doesn't matter.
    WHAT IT DOES: multiprocessing.Pool.imap_unordered: a lazy iterator over results.
    WATCH OUT:    Pool also has apply_async, starmap (several args), imap (ordered).
    """
    out = []
    with mp.Pool(workers) as pool:
        for r in pool.imap_unordered(fn, items, chunksize=2):
            out.append(r)                      # e.g. write to a file straight away
    return out


def map_reduce(texts: list[str], workers: int = 4) -> Counter:
    """
    USE WHEN:     you need to aggregate lots of data (count words, sum statistics)
                  in parallel.
    WHAT IT DOES: MAP: each process returns a partial Counter for its chunk;
                  REDUCE: main adds the Counters up. No shared state.
    WATCH OUT:    this is the PREFERRED way to share results between processes:
                  return them, don't write to global variables.
    """
    chunks = [texts[i::workers] for i in range(workers)]
    with ProcessPoolExecutor(workers) as pool:
        partials = pool.map(count_words, chunks)
    return sum(partials, Counter())


def count_words(chunk: list[str]) -> Counter:
    c: Counter = Counter()
    for t in chunk:
        c.update(t.lower().split())
    return c


def with_timeout(fn: Callable, x: Any, seconds: float) -> Any:
    """
    USE WHEN:     a computation might never finish (pathological input) and you want
                  to really kill it after N seconds.
    WHAT IT DOES: starts a dedicated mp.Process and terminates it when time is up;
                  the result comes back through an mp.Queue.
    WATCH OUT:    unlike threads, processes CAN be killed.
                  A pool's future.result(timeout) only stops waiting.
    """
    q: mp.Queue = mp.Queue()
    p = mp.Process(target=_run_into_queue, args=(fn, x, q))
    p.start()
    p.join(seconds)
    if p.is_alive():
        p.terminate()
        p.join()
        return "TIMEOUT"
    return q.get()


def _run_into_queue(fn, x, q) -> None:
    q.put(fn(x))


def sleep_and_return(s: float) -> str:
    time.sleep(s)
    return f"done after {s}s"


# =============================================================================
# 2. RESOURCES AND STATE ACROSS PROCESSES
# =============================================================================
_model = None


def _init_worker(name: str) -> None:
    global _model
    _model = f"{name} loaded in process {os.getpid()}"   # e.g. load an ML model


def _use_model(x: int) -> str:
    return f"{x} -> {_model is not None}"


def expensive_resource_per_process(items: list, workers: int = 2) -> list:
    """
    USE WHEN:     each process needs an expensive resource (ML model, connection,
                  large dictionary) loaded ONCE, not per item.
    WHAT IT DOES: ProcessPoolExecutor(initializer=..., initargs=...): the initializer
                  runs once per process and stores the resource in a process global.
    WATCH OUT:    the resource lives in EVERY process (memory x N).
    """
    with ProcessPoolExecutor(workers, initializer=_init_worker, initargs=("model-v1",)) as pool:
        return list(pool.map(_use_model, items))


def _increment(counter, n: int) -> None:
    for _ in range(n):
        with counter.get_lock():
            counter.value += 1


def shared_counter_across_processes(n_processes: int = 4, n: int = 1000) -> int:
    """
    USE WHEN:     you really need to share a number between processes (global counter).
    WHAT IT DOES: multiprocessing.Value("i", 0) in shared memory + get_lock().
    WATCH OUT:    global variables are NOT shared (each process has a copy).
                  `+=` is not atomic: you need the lock. If you can, use map_reduce.
    """
    counter = mp.Value("i", 0)
    procs = [mp.Process(target=_increment, args=(counter, n)) for _ in range(n_processes)]
    for p in procs:
        p.start()
    for p in procs:
        p.join()
    return counter.value


def _register(d, k) -> None:
    d[k] = os.getpid()


def shared_dict_across_processes(keys: list[str]) -> dict:
    """
    USE WHEN:     several processes must write into a common data structure (dict, list).
    WHAT IT DOES: mp.Manager().dict(): a proxy to a server process that holds the dict.
    WATCH OUT:    every access goes through IPC (slow); compound operations
                  (read-modify-write) still need a Manager().Lock().
    """
    with mp.Manager() as manager:
        d = manager.dict()
        procs = [mp.Process(target=_register, args=(d, k)) for k in keys]
        for p in procs:
            p.start()
        for p in procs:
            p.join()
        return dict(d)


def _queue_worker(inbox, outbox) -> None:
    while (x := inbox.get()) is not None:
        outbox.put((x, cpu_heavy(x)))


def producer_consumer_processes(items: list, n_workers: int = 3) -> dict:
    """
    USE WHEN:     a producer/consumer pipeline with heavy CPU work per item.
    WHAT IT DOES: input mp.Queue + output mp.Queue; N worker processes;
                  one None sentinel each.
    WATCH OUT:    read the output queue BEFORE joining the processes:
                  a process with unread data in its queue may never exit.
    """
    inbox, outbox = mp.Queue(), mp.Queue()
    procs = [mp.Process(target=_queue_worker, args=(inbox, outbox)) for _ in range(n_workers)]
    for p in procs:
        p.start()
    for x in items:
        inbox.put(x)
    for _ in procs:
        inbox.put(None)
    results = dict(outbox.get() for _ in items)    # read first...
    for p in procs:
        p.join()                                    # ...then join
    return results


def choose_threads_or_processes(kind_of_work: str) -> str:
    """
    USE WHEN:     you're not sure whether to use threads, processes or asyncio.
    WHAT IT DOES: rule of thumb: I/O with a sync library -> threads; I/O with many
                  connections and an async library -> asyncio; pure-Python CPU -> processes;
                  CPU in NumPy / C libraries that release the GIL -> threads work too.
    WATCH OUT:    always measure; process overhead can cancel out the gain.
    """
    return {"io_sync": "ThreadPoolExecutor", "io_async": "asyncio",
            "cpu_python": "ProcessPoolExecutor", "cpu_numpy": "ThreadPoolExecutor"}[kind_of_work]


# =============================================================================
# 3. OTHER COMMON CASES
# =============================================================================
def power(base: int, exponent: int) -> int:
    return base ** exponent


def multiple_arguments(pairs: list[tuple[int, int]], workers: int = 4) -> list:
    """
    USE WHEN:     the function you parallelise takes SEVERAL arguments.
    WHAT IT DOES: Pool.starmap(fn, [(a1, b1), (a2, b2)]); with ProcessPoolExecutor:
                  pool.map(fn, list_a, list_b) (zips the iterables).
    WATCH OUT:    for fixed arguments use functools.partial(fn, fixed) (it is picklable).
    """
    with mp.Pool(workers) as pool:
        return pool.starmap(power, pairs)


def _with_retry(fn: Callable, attempts: int, x: Any) -> Any:
    for i in range(attempts):
        try:
            return fn(x)
        except (TimeoutError, ConnectionError, OSError):
            if i == attempts - 1:
                raise
            time.sleep(0.01 * 2 ** i)


def parallel_cpu_with_retry(fn: Callable, items: Iterable, attempts: int = 3,
                            workers: int = 4) -> tuple[dict, dict]:
    """
    USE WHEN:     work in processes that can fail transiently and should be retried.
    WHAT IT DOES: functools.partial(_with_retry, fn, attempts) at module level:
                  the retry runs INSIDE the child process; then ok/failed as above.
    WATCH OUT:    lambdas and nested functions are NOT picklable: use module-level
                  functions + partial.
    """
    import functools
    return parallel_cpu_collect_errors(functools.partial(_with_retry, fn, attempts), items, workers)


def parallel_cpu_fail_fast(fn: Callable, items: list, workers: int = 4) -> list:
    """
    USE WHEN:     "all or nothing": after the first error there is no point continuing.
    WHAT IT DOES: wait(FIRST_EXCEPTION), then shutdown(cancel_futures=True) cancels
                  tasks not yet started; re-raises the error.
    WATCH OUT:    tasks already running still finish.
    """
    from concurrent.futures import FIRST_EXCEPTION, wait
    pool = ProcessPoolExecutor(workers)
    futures = [pool.submit(fn, x) for x in items]
    done, _ = wait(futures, return_when=FIRST_EXCEPTION)
    errors = [f.exception() for f in done if f.exception()]
    pool.shutdown(wait=True, cancel_futures=True)
    if errors:
        raise errors[0]
    return [f.result() for f in futures]


def parallel_cpu_with_progress(fn: Callable, items: list, workers: int = 4) -> dict:
    """
    USE WHEN:     long computations in processes and you want to show progress.
    WHAT IT DOES: as_completed in the main process: prints "k/N" for each result.
    WATCH OUT:    don't print from child processes (interleaved output): do it in main.
    """
    out = {}
    with ProcessPoolExecutor(workers) as pool:
        futures = {pool.submit(fn, x): x for x in items}
        for k, fut in enumerate(as_completed(futures), 1):
            out[futures[fut]] = fut.result()
            if k in (1, len(items)):
                print(f"   progress {k}/{len(items)}")
    return out


def _sum_block(name: str, start: int, end: int) -> int:
    from multiprocessing import shared_memory
    shm = shared_memory.SharedMemory(name=name)
    data = shm.buf.cast("q")                # view as 64-bit ints, no copy
    chunk = data[start:end]
    try:
        return sum(chunk)
    finally:
        chunk.release()                     # release the views before close()
        data.release()
        shm.close()


def shared_memory_large_array(n: int = 1_000_000, workers: int = 4) -> int:
    """
    USE WHEN:     a LARGE array must be read by several processes and copying it
                  (pickle) to each one would be too expensive.
    WHAT IT DOES: multiprocessing.shared_memory: main creates the block and writes to it;
                  children open it by name and read their slice without copies.
    WATCH OUT:    close() in every process and unlink() in main.
                  With NumPy: np.ndarray(shape, dtype, buffer=shm.buf).
    """
    import array
    from multiprocessing import shared_memory
    data = array.array("q", range(n))
    shm = shared_memory.SharedMemory(create=True, size=data.itemsize * n)
    try:
        shm.buf[:len(data.tobytes())] = data.tobytes()
        step = n // workers
        blocks = [(shm.name, i * step, n if i == workers - 1 else (i + 1) * step) for i in range(workers)]
        with mp.Pool(workers) as pool:
            return sum(pool.starmap(_sum_block, blocks))
    finally:
        shm.close()
        shm.unlink()


# =============================================================================
# DEMO
# =============================================================================
if __name__ == "__main__":
    def t(name, fn):
        start = time.perf_counter()
        r = fn()
        print(f"{name:<36} {time.perf_counter() - start:5.2f}s  {str(r)[:90]}")

    work = [2_000_000] * 4
    t("serial (baseline)", lambda: len([cpu_heavy(n) for n in work]))
    t("threads (GIL: no gain)", lambda: len(list(ThreadPoolExecutor(4).map(cpu_heavy, work))))
    t("parallel_cpu", lambda: len(parallel_cpu(cpu_heavy, work, 4)))
    t("parallel_cpu_many_small", lambda: len(parallel_cpu_many_small(cpu_heavy, [100] * 50_000)))
    t("parallel_cpu_collect_errors", lambda: (lambda ok, ko: f"ok={sorted(ok)} failed={sorted(ko)}")(
        *parallel_cpu_collect_errors(cpu_heavy, [10, -1, 20, -2])))
    t("parallel_cpu_streaming_results", lambda: sorted(parallel_cpu_streaming_results(cpu_heavy, [10, 20, 30])))
    t("map_reduce", lambda: map_reduce(["a b a", "b c", "a"] * 1000).most_common(2))
    t("with_timeout (1s, limit 0.2)", lambda: with_timeout(sleep_and_return, 1, 0.2))
    t("with_timeout (0.05s, limit 1)", lambda: with_timeout(sleep_and_return, 0.05, 1))
    t("expensive_resource_per_process", lambda: expensive_resource_per_process([1, 2, 3]))
    t("shared_counter_across_processes", shared_counter_across_processes)
    t("shared_dict_across_processes", lambda: len(shared_dict_across_processes(["a", "b", "c"])))
    t("producer_consumer_processes", lambda: len(producer_consumer_processes([100_000 + i for i in range(6)])))
    print("choose_threads_or_processes('cpu_python') ->", choose_threads_or_processes("cpu_python"))
    t("multiple_arguments", lambda: multiple_arguments([(2, 10), (3, 3)]))
    t("parallel_cpu_with_retry", lambda: (lambda ok, ko: f"ok={sorted(ok)} failed={sorted(ko)}")(
        *parallel_cpu_with_retry(cpu_heavy, [10, -1, 20])))
    try:
        parallel_cpu_fail_fast(cpu_heavy, [10, -1, 2_000_000, 2_000_000])
    except ValueError as e:
        print(f"{'parallel_cpu_fail_fast':<36} stopped: {e}")
    t("parallel_cpu_with_progress", lambda: len(parallel_cpu_with_progress(cpu_heavy, [100_000 + i for i in range(8)])))
    t("shared_memory_large_array", lambda: shared_memory_large_array())
