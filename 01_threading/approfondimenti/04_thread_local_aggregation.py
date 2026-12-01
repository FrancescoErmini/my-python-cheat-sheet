"""
TOPIC: Threading > reduce lock contention (thread-local, map-reduce)
INTERVIEW Q02: How do you reduce lock contention on a shared counter?

ANSWER: Each thread counts in a LOCAL variable, then merges its subtotal into
        the shared total under the lock ONCE. Final count is exact; intermediate
        totals lag behind.
HOOK:   Thread-local aggregation - count locally, merge globally.
KEYWORDS: lock contention, thread-local, local subtotal, merge, sharding,
          threading.local, reduce locking

LEVELS:
  L1 basic      - local subtotal per thread, merge once under lock
  L2 variant    - threading.local() per-thread namespace
  L3 production - concurrent.futures: workers RETURN subtotals, main thread sums (no shared state)
"""
import threading
from concurrent.futures import ThreadPoolExecutor

total = 0
total_lock = threading.Lock()


def worker(items: list[int]) -> None:
    global total
    local = 0
    for x in items:              # no lock in the hot loop
        local += x
    with total_lock:             # 1 acquisition per thread instead of N
        total += local


# Alternative: threading.local() gives each thread its own attribute namespace
tls = threading.local()


def tls_worker(n: int, results: list[int], lock: threading.Lock) -> None:
    tls.count = 0
    for _ in range(n):
        tls.count += 1
    with lock:
        results.append(tls.count)


if __name__ == "__main__":
    chunks = [list(range(1000)) for _ in range(4)]
    threads = [threading.Thread(target=worker, args=(c,)) for c in chunks]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert total == 4 * sum(range(1000))
    print("total:", total)

    results: list[int] = []
    lock = threading.Lock()
    ts = [threading.Thread(target=tls_worker, args=(500, results, lock)) for _ in range(4)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    print("threading.local subtotals:", results, "sum:", sum(results))

    # L3: no shared state at all - workers return, main thread reduces
    with ThreadPoolExecutor(4) as ex:
        print("L3 map-reduce total:", sum(ex.map(sum, chunks)))
