"""
TOPIC: Threading > deadlock and lock ordering
QUESTION: What is a deadlock and how do you prevent it?

SUMMARY: Two+ threads each HOLD a resource and WAIT for one held by the other
         -> circular wait, nobody progresses. Coffman conditions: mutual
         exclusion, hold-and-wait, no preemption, circular wait. Break circular
         wait: acquire locks in a consistent GLOBAL ORDER. Also: minimize nested
         locks, use timeouts (acquire(timeout=)) to detect/back off, never hold
         a lock while calling slow remote services. In asyncio: awaiting a task
         that awaits you, or a full bounded queue with no consumer.
KEY IDEA: Circular wait -> deadlock. Consistent lock ordering breaks the cycle.
KEYWORDS: deadlock, lock ordering, circular wait, Coffman conditions,
          acquire timeout, nested locks, bank transfer, dining philosophers

LEVELS:
  L1 basic      - classic A->B vs B->A deadlock (detected with timeout)
  L2 variant    - fix: global ordering (sort locks by id) - bank transfer
  L3 production - acquire with timeout + back off & retry (try-lock)
"""
import random
import threading
import time


class Account:
    def __init__(self, name: str, balance: int) -> None:
        self.name, self.balance = name, balance
        self.lock = threading.Lock()


# ---- L1: deadlock-prone ------------------------------------------------------
def transfer_unsafe(src: Account, dst: Account, amount: int) -> bool:
    with src.lock:
        time.sleep(0.05)                                   # widen window
        if not dst.lock.acquire(timeout=0.5):              # timeout only to DETECT it in demo
            return False                                   # would hang forever with plain `with`
        try:
            src.balance -= amount
            dst.balance += amount
            return True
        finally:
            dst.lock.release()


# ---- L2: global ordering --------------------------------------------------------
def transfer_ordered(src: Account, dst: Account, amount: int) -> None:
    first, second = sorted((src, dst), key=id)             # same order for everyone
    with first.lock, second.lock:
        src.balance -= amount
        dst.balance += amount


# ---- L3: try-lock with backoff -----------------------------------------------------
def transfer_trylock(src: Account, dst: Account, amount: int, attempts: int = 10) -> None:
    for i in range(attempts):
        with src.lock:
            if dst.lock.acquire(timeout=0.01):
                try:
                    src.balance -= amount
                    dst.balance += amount
                    return
                finally:
                    dst.lock.release()
        time.sleep(random.uniform(0, 0.01 * 2 ** i))        # randomized backoff avoids livelock
    raise TimeoutError("could not acquire both locks")


def both_ways(fn) -> list:
    a, b = Account("A", 100), Account("B", 100)
    results: list = []
    t1 = threading.Thread(target=lambda: results.append(fn(a, b, 10)))
    t2 = threading.Thread(target=lambda: results.append(fn(b, a, 20)))
    t1.start(); t2.start(); t1.join(); t2.join()
    return [results, a.balance + b.balance]


if __name__ == "__main__":
    print("L1 unsafe (False = would have deadlocked):", both_ways(transfer_unsafe))
    print("L2 ordered (total conserved):           ", both_ways(transfer_ordered))
    print("L3 try-lock + backoff:                  ", both_ways(transfer_trylock))
