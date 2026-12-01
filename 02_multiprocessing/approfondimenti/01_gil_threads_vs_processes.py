"""
TOPIC: Multiprocessing > GIL, CPU-bound vs I/O-bound
INTERVIEW Q11: What is the GIL and why does it matter?

ANSWER: The Global Interpreter Lock lets only ONE thread per interpreter execute
        Python bytecode at a time (GIL-enabled CPython). Blocking I/O (sockets,
        sleep, file reads) releases it -> threads are fine for I/O. CPU-bound
        pure Python does NOT speed up with threads -> use processes (or C
        extensions like NumPy that release the GIL). Python 3.13+ has an
        optional free-threaded build (PEP 703).
        The GIL does NOT make compound operations atomic (see 01_threading/approfondimenti/03_race_condition_check_then_act.py).
HOOK:   GIL - concurrency is not necessarily parallelism.
KEYWORDS: GIL, global interpreter lock, CPython, CPU-bound, I/O-bound,
          free-threaded, PEP 703, nogil, parallelism vs concurrency

LEVELS:
  L1 basic      - CPU sequential vs threads (no gain)
  L2 variant    - CPU with processes (gain)
  L3 production - I/O with threads (gain); sys._is_gil_enabled() for free-threaded builds
"""
import sys
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor


def cpu(n: int) -> int:
    return sum(i * i for i in range(n))


def io(_: int) -> None:
    time.sleep(0.3)                     # releases the GIL


def timed(label: str, executor_cls, fn, args) -> None:
    t = time.perf_counter()
    with executor_cls(max_workers=4) as ex:
        list(ex.map(fn, args))
    print(f"{label:<22} {time.perf_counter() - t:.2f}s")


if __name__ == "__main__":
    gil = getattr(sys, "_is_gil_enabled", lambda: True)()
    print("GIL enabled:", gil)
    N = [3_000_000] * 4
    t = time.perf_counter()
    [cpu(n) for n in N]
    print(f"{'CPU sequential':<22} {time.perf_counter() - t:.2f}s")
    timed("CPU threads (no gain)", ThreadPoolExecutor, cpu, N)
    timed("CPU processes (gain)", ProcessPoolExecutor, cpu, N)
    timed("I/O threads (gain)", ThreadPoolExecutor, io, range(4))
