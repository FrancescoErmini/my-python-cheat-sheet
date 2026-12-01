"""
TOPIC: Threading > Lock vs RLock, Condition
QUESTION: What is the difference between Lock and RLock?

SUMMARY: Lock is NON-reentrant: if the same thread acquires it twice it
         deadlocks itself. RLock (reentrant) tracks an owner + recursion count:
         the same thread can acquire it again; each acquire needs a release.
         Use RLock for nested methods that take the same lock.
KEY IDEA: RLock = Reentrant Lock.
KEYWORDS: Lock vs RLock, reentrant, recursive lock, nested acquire,
          self-deadlock, owner thread

LEVELS:
  L1 basic      - nested method calls with RLock
  L2 variant    - prove Lock blocks on 2nd acquire (acquire(blocking=False))
  L3 production - threading.Condition (wraps an RLock) for wait/notify between threads
"""
import threading


class Account:
    def __init__(self) -> None:
        self._lock = threading.RLock()   # try threading.Lock() -> hangs
        self.balance = 0

    def deposit(self, amount: int) -> None:
        with self._lock:
            self.balance += amount

    def deposit_twice(self, amount: int) -> None:
        with self._lock:                 # outer acquire
            self.deposit(amount)         # inner acquire by SAME thread -> ok with RLock
            self.deposit(amount)


if __name__ == "__main__":
    acc = Account()
    acc.deposit_twice(10)
    print("balance:", acc.balance)
    assert acc.balance == 20

    # Show Lock would block: non-blocking second acquire fails
    plain = threading.Lock()
    plain.acquire()
    print("Lock second acquire succeeds?", plain.acquire(blocking=False))   # False
    plain.release()

    r = threading.RLock()
    r.acquire()
    print("RLock second acquire succeeds?", r.acquire(blocking=False))      # True
    r.release()
    r.release()                          # one release per acquire

    # L3: Condition = lock + wait/notify (default underlying lock is an RLock)
    cond = threading.Condition()
    items: list[int] = []

    def consumer() -> None:
        with cond:
            cond.wait_for(lambda: items)       # releases lock while waiting
            print("L3 consumer got", items.pop())

    t = threading.Thread(target=consumer)
    t.start()
    with cond:
        items.append(42)
        cond.notify()
    t.join()
