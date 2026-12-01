"""
TOPIC: Threading > Lock: thread-safe shared counter
INTERVIEW Q01: How do you make a shared counter thread-safe?

ANSWER: Wrap the whole read-modify-write (`count += 1`) in a `threading.Lock`
        (`with lock:`). Keep the critical section short.
HOOK:   Mutual exclusion - one thread at a time.
KEYWORDS: thread-safe counter, threading.Lock, mutex, race condition,
          critical section, count += 1 not atomic

LEVELS:
  L1 basic      - Counter with threading.Lock
  L2 variant    - UnsafeCounter showing lost updates (why += is not atomic)
  L3 production - processes: multiprocessing.Value + get_lock(); asyncio needs no lock
                  unless there is an `await` inside the read-modify-write
"""
import threading
import time


class Counter:
    def __init__(self) -> None:
        self._value = 0
        self._lock = threading.Lock()

    def increment(self) -> None:
        with self._lock:          # read + add + write happen as one unit
            self._value += 1

    @property
    def value(self) -> int:
        with self._lock:
            return self._value


class UnsafeCounter:
    def __init__(self) -> None:
        self.value = 0

    def increment(self) -> None:
        current = self.value      # LOAD
        time.sleep(0)             # yield the GIL -> makes the race visible
        self.value = current + 1  # STORE (lost updates!)


def hammer(counter, threads: int = 8, per_thread: int = 100_000) -> int:
    def work() -> None:
        for _ in range(per_thread):
            counter.increment()

    ts = [threading.Thread(target=work) for _ in range(threads)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    return counter.value


# ---- L3: processes and asyncio ----------------------------------------------
def mp_worker(shared, n: int) -> None:
    for _ in range(n):
        with shared.get_lock():            # Value has its own lock
            shared.value += 1


async def async_counter_demo() -> int:
    import asyncio
    count = 0
    lock = asyncio.Lock()

    async def inc() -> None:
        nonlocal count
        async with lock:                   # needed ONLY because of the await below
            current = count
            await asyncio.sleep(0)         # suspension point inside read-modify-write
            count = current + 1

    await asyncio.gather(*(inc() for _ in range(1000)))
    return count


if __name__ == "__main__":
    expected = 8 * 100_000
    safe = hammer(Counter())
    print(f"safe:   {safe} (expected {expected})")
    assert safe == expected
    print(f"unsafe: {hammer(UnsafeCounter(), per_thread=2_000)} (expected 16000, lost updates)")

    import asyncio
    import multiprocessing as mp
    shared = mp.Value("i", 0)
    procs = [mp.Process(target=mp_worker, args=(shared, 1000)) for _ in range(4)]
    for p in procs:
        p.start()
    for p in procs:
        p.join()
    print("L3 multiprocessing.Value:", shared.value)
    print("L3 asyncio.Lock counter:", asyncio.run(async_counter_demo()))
