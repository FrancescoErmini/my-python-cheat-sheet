"""
EXERCISE 3 - Multiprocessing: CPU-bound work
============================================
`compute(n)` is CPU-bound (sum of squares, no I/O). Process every value in
NUMBERS and compare the timings.

PART 1 - Serial
    A for loop. Measure the time.
PART 2 - ThreadPoolExecutor
    With 4 threads. Why is it NOT faster? (GIL)
PART 3 - ProcessPoolExecutor.map
    With 4 processes. Remember `if __name__ == "__main__":`.
PART 4 - chunksize and overhead
    Many small tasks: compare chunksize=1 with a large chunksize.
PART 5 - Errors in processes + submit/as_completed
    One value raises an exception: collect successes and failures.
PART 6 - Shared state between processes
    Global variables are NOT shared: use multiprocessing.Value with a lock,
    or (better) return the results and add them up in main.

KEYWORDS: multiprocessing, ProcessPoolExecutor, GIL, CPU-bound, chunksize,
          pickle, __main__ guard, multiprocessing.Value, get_lock, Pool
"""
import multiprocessing as mp
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed

NUMBERS = [3_000_000] * 8


def compute(n: int) -> int:
    # must be at module level: the processes import it (pickle)
    if n < 0:
        raise ValueError(f"negative n: {n}")
    return sum(i * i for i in range(n))


def timed(label: str, fn) -> None:
    start = time.perf_counter()
    fn()
    print(f"{label}: {time.perf_counter() - start:.2f}s")


# PART 1 - serial: baseline
def part1() -> None:
    timed("PART 1 serial", lambda: [compute(n) for n in NUMBERS])


# PART 2 - threads: with the GIL only one thread at a time runs Python
# bytecode -> same time as serial (or worse). Threads only help with I/O.
def part2() -> None:
    def run():
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(compute, NUMBERS))
    timed("PART 2 threads (GIL, no gain)", run)


# PART 3 - processes: each has its own interpreter and GIL -> true parallelism.
# Costs: starting processes + serialising (pickle) arguments and results.
def part3() -> None:
    def run():
        with ProcessPoolExecutor(4) as pool:
            list(pool.map(compute, NUMBERS))
    timed("PART 3 processes", run)


# PART 4 - chunksize: with thousands of small tasks, IPC overhead dominates.
# chunksize groups several items into a single send to the process.
def part4() -> None:
    small = [200] * 20_000

    def run(chunk: int):
        with ProcessPoolExecutor(4) as pool:
            list(pool.map(compute, small, chunksize=chunk))
    timed("PART 4 chunksize=1   ", lambda: run(1))
    timed("PART 4 chunksize=1000", lambda: run(1000))


# PART 5 - errors: the child process's exception is re-raised by
# future.result() in main. Handle it per future.
def part5() -> None:
    values = [100_000, -1, 200_000, -5, 300_000]
    ok, failed = {}, []
    with ProcessPoolExecutor(4) as pool:
        futures = {pool.submit(compute, v): v for v in values}
        for fut in as_completed(futures):
            try:
                ok[futures[fut]] = fut.result()
            except ValueError:
                failed.append(futures[fut])
    print(f"PART 5 errors: ok={sorted(ok)}, failed={sorted(failed)}")


# PART 6 - shared state. Each process has a COPY of the globals.
global_total = 0


def increment_global(_: int) -> None:
    global global_total
    global_total += 1                         # changes the child's copy!


def increment_value(v, n: int) -> None:
    for _ in range(n):
        with v.get_lock():                    # += is not atomic here either
            v.value += 1


def part6() -> None:
    with ProcessPoolExecutor(2) as pool:
        list(pool.map(increment_global, range(10)))
    print(f"PART 6a global in main: {global_total} (the changes stay in the children)")

    v = mp.Value("i", 0)
    procs = [mp.Process(target=increment_value, args=(v, 1000)) for _ in range(4)]
    for p in procs:
        p.start()
    for p in procs:
        p.join()
    print(f"PART 6b multiprocessing.Value: {v.value}")

    with ProcessPoolExecutor(4) as pool:     # better solution: no shared state at all
        print(f"PART 6c map-reduce: {sum(pool.map(compute, [10, 20, 30]))}")


if __name__ == "__main__":                    # REQUIRED with multiprocessing (spawn)
    part1()
    part2()
    part3()
    part4()
    part5()
    part6()
