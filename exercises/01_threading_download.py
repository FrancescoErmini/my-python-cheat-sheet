"""
EXERCISE 1 - Threading: download many ids with a slow function
==============================================================
You have a slow function, `download(id)`, that simulates a network call:
it takes ~0.2 seconds and returns a string. Some ids always fail.
Download every id in IDS. Print the timing of each part.

PART 1 - Serial
    Download the ids one after another. Measure the time.
    Errors must not stop the program.
PART 2 - Pool with map
    Same thing with a 5-thread ThreadPoolExecutor, using map.
    What happens with the ids that fail?
PART 3 - Pool with submit + as_completed
    Handle results as they arrive.
    At the end: successful results and failed ids, kept apart.
PART 4 - Shared counter
    Threads increment a global counter of successful calls.
    First without protection, then fixed.
PART 5 - Producer / consumer
    One thread puts ids on a queue. 3 workers take them and download them.
    When the ids run out, the workers stop on their own.
    Main waits for everyone and prints the results.
BONUS
    PART 6 - per-id timeout with future.result(timeout=...)
    PART 7 - retry inside the worker for transient errors

KEYWORDS: ThreadPoolExecutor, map, submit, as_completed, Lock, race condition,
          queue.Queue, sentinel, poison pill, task_done, join, producer consumer
"""
import queue
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

IDS = list(range(1, 16))
FAILING = {4, 9, 13}             # these ids ALWAYS fail


def download(id: int) -> str:
    time.sleep(0.2)              # simulates the network (releases the GIL -> threads help)
    if id in FAILING:
        raise ConnectionError(f"id {id} unavailable")
    return f"data-{id}"


# =============================================================================
# PART 1 - Serial
# Idea: a plain for loop. try/except INSIDE the loop, so an error skips only
# that id and doesn't stop the program. Expected time: 15 x 0.2 = ~3s.
# =============================================================================
def part1() -> None:
    start = time.perf_counter()
    ok, failed = {}, []
    for id in IDS:
        try:
            ok[id] = download(id)
        except ConnectionError as e:
            failed.append(id)
            print(f"   error: {e}")
    print(f"PART 1 serial: {len(ok)} ok, failed {failed} in {time.perf_counter() - start:.2f}s")


# =============================================================================
# PART 2 - ThreadPoolExecutor.map
# What changes: 5 threads work in parallel -> ~3s / 5 = ~0.6s.
# Watch out: map returns results IN ORDER and, if a call raises, the exception
# is re-raised when you ITERATE to that result: the loop stops and you lose
# every later result.
# Fix 2b: wrap the function in a "wrapper" that never raises.
# =============================================================================
def safe_download(id: int) -> tuple[int, str | None, str | None]:
    try:
        return id, download(id), None
    except Exception as e:
        return id, None, str(e)


def part2() -> None:
    start = time.perf_counter()
    results = []
    try:
        with ThreadPoolExecutor(max_workers=5) as pool:
            for r in pool.map(download, IDS):         # order = order of IDS
                results.append(r)
    except ConnectionError as e:
        print(f"   2a: map stops at the first error ({e}); only {len(results)} results collected")
    print(f"PART 2a bare map: {time.perf_counter() - start:.2f}s")

    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=5) as pool:
        everything = list(pool.map(safe_download, IDS))
    ok = {id: data for id, data, err in everything if err is None}
    failed = [id for id, data, err in everything if err is not None]
    print(f"PART 2b map + wrapper: {len(ok)} ok, failed {failed} in {time.perf_counter() - start:.2f}s")


# =============================================================================
# PART 3 - submit + as_completed
# What changes: submit returns a Future per id; as_completed yields them in
# the order they FINISH (not in id order).
# A future -> id map tells you which one failed. future.result() re-raises
# the thread's exception: we catch it for each future separately.
# =============================================================================
def part3() -> tuple[dict[int, str], list[int]]:
    start = time.perf_counter()
    ok: dict[int, str] = {}
    failed: list[int] = []
    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = {pool.submit(download, id): id for id in IDS}
        for fut in as_completed(futures):
            id = futures[fut]
            try:
                ok[id] = fut.result()
                print(f"   arrived id {id}")
            except ConnectionError:
                failed.append(id)
    print(f"PART 3 as_completed: {len(ok)} ok, failed {sorted(failed)} in {time.perf_counter() - start:.2f}s")
    return ok, failed


# =============================================================================
# PART 4 - Shared counter
# 4a WITHOUT protection: `counter += 1` is NOT atomic (read, add, write).
#    Two threads read the same value -> one increment is lost.
#    To make the bug visible we force a thread switch between read and write.
# 4b WITH a Lock: `with lock:` makes the critical section atomic.
# =============================================================================
counter = 0
lock = threading.Lock()


def unsafe_worker(ids: list[int]) -> None:
    global counter
    for id in ids:
        try:
            download(id)
        except ConnectionError:
            continue
        value = counter              # read
        time.sleep(0.001)            # "unlucky" thread switch
        counter = value + 1          # write -> overwrites another thread's increment


def safe_worker(ids: list[int]) -> None:
    global counter
    for id in ids:
        try:
            download(id)
        except ConnectionError:
            continue
        with lock:                   # only one thread at a time in here
            counter += 1             # critical section: keep it SHORT (no network here)


def run_threads(target, n_threads: int = 5) -> None:
    # each thread gets a slice of the ids: IDS[0::5], IDS[1::5], ...
    threads = [threading.Thread(target=target, args=(IDS[i::n_threads],)) for i in range(n_threads)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()


def part4() -> None:
    global counter
    expected = len(IDS) - len(FAILING)
    counter = 0
    start = time.perf_counter()
    run_threads(unsafe_worker)
    print(f"PART 4a no lock:   counter={counter} (expected {expected}) in {time.perf_counter() - start:.2f}s")
    counter = 0
    start = time.perf_counter()
    run_threads(safe_worker)
    print(f"PART 4b with lock: counter={counter} (expected {expected}) in {time.perf_counter() - start:.2f}s")


# =============================================================================
# PART 5 - Producer / consumer with queue.Queue
# - queue.Queue is already thread-safe: no lock needed for the queue.
# - maxsize bounds the queue (backpressure): the producer blocks when it's full.
# - How do workers stop "on their own"? Once the ids run out, the producer puts
#   ONE SENTINEL (None) PER WORKER. Whoever receives None leaves the loop.
# - Results go into lock-protected structures (or another Queue).
# - Main joins the producer and the workers, then prints.
# =============================================================================
N_WORKERS = 3


def part5() -> None:
    start = time.perf_counter()
    q: queue.Queue[int | None] = queue.Queue(maxsize=5)
    ok: dict[int, str] = {}
    failed: list[int] = []
    results_lock = threading.Lock()

    def producer() -> None:
        for id in IDS:
            q.put(id)                        # blocks if the queue is full
        for _ in range(N_WORKERS):
            q.put(None)                      # one sentinel per worker

    def worker(name: str) -> None:
        while True:
            id = q.get()
            if id is None:                   # sentinel -> done
                print(f"   {name} stops")
                return
            try:
                data = download(id)
                with results_lock:
                    ok[id] = data
            except ConnectionError:
                with results_lock:
                    failed.append(id)

    threads = [threading.Thread(target=producer)]
    threads += [threading.Thread(target=worker, args=(f"worker-{i}",)) for i in range(N_WORKERS)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()                             # main waits for everyone
    print(f"PART 5 producer/consumer: {len(ok)} ok, failed {sorted(failed)} in {time.perf_counter() - start:.2f}s")
    # Variant: instead of sentinels, workers call q.task_done() and main calls
    # q.join(); you still need a way to make the workers exit
    # (sentinel, or threading.Event + get(timeout=...)).


# =============================================================================
# BONUS PART 6 - Per-id timeout
# fut.result(timeout=...) stops WAITING after N seconds, but the thread keeps
# running (threads can't be killed). Useful so you don't block forever.
# =============================================================================
def sometimes_slow_download(id: int) -> str:
    time.sleep(1.0 if id == 7 else 0.2)
    return f"data-{id}"


def part6() -> None:
    start = time.perf_counter()
    too_slow = []
    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = {id: pool.submit(sometimes_slow_download, id) for id in IDS}
        for id, fut in futures.items():
            try:
                fut.result(timeout=0.5)
            except TimeoutError:             # concurrent.futures.TimeoutError == TimeoutError (3.11+)
                too_slow.append(id)
    # note: leaving the `with` still waits for every thread to finish
    print(f"PART 6 timeout: too slow {too_slow} in {time.perf_counter() - start:.2f}s")


# =============================================================================
# BONUS PART 7 - Retry inside the worker
# Retry only transient errors, with exponential backoff and a maximum number
# of attempts. Here some ids fail the first time and then succeed.
# =============================================================================
attempts: dict[int, int] = {}
attempts_lock = threading.Lock()


def flaky_download(id: int) -> str:
    with attempts_lock:
        attempts[id] = attempts.get(id, 0) + 1
        n = attempts[id]
    time.sleep(0.05)
    if id % 3 == 0 and n == 1:               # fails only on the first attempt
        raise TimeoutError(f"id {id} transient timeout")
    if id in FAILING:
        raise ConnectionError(f"id {id} unavailable")
    return f"data-{id}"


def with_retry(id: int, max_attempts: int = 3) -> str:
    for i in range(max_attempts):
        try:
            return flaky_download(id)
        except TimeoutError:                 # transient -> retry
            time.sleep(0.05 * 2 ** i)
        # ConnectionError (permanent) is NOT caught -> it escapes immediately
    raise TimeoutError(f"id {id}: out of attempts")


def part7() -> None:
    start = time.perf_counter()
    ok, failed = {}, []
    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = {pool.submit(with_retry, id): id for id in IDS}
        for fut in as_completed(futures):
            try:
                ok[futures[fut]] = fut.result()
            except (ConnectionError, TimeoutError):
                failed.append(futures[fut])
    recovered = sorted(i for i, n in attempts.items() if n > 1 and i in ok)
    print(f"PART 7 retry: {len(ok)} ok (recovered on attempt 2: {recovered}), failed {sorted(failed)} "
          f"in {time.perf_counter() - start:.2f}s")


# =============================================================================
# SOLUTION: runs every part and prints the timings
# =============================================================================
if __name__ == "__main__":
    part1()
    part2()
    part3()
    part4()
    part5()
    part6()
    part7()
