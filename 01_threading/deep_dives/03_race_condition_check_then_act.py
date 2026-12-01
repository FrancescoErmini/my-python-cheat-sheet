"""
TOPIC: Threading > race conditions (check-then-act)
QUESTION: Can a dictionary check-then-insert race occur despite the GIL?

SUMMARY: YES. `if key not in d: d[key] = make()` is TWO operations; a thread
         switch can happen between them -> two threads both see "missing" and
         both create (duplicate expensive work / overwritten value). The GIL
         only makes single bytecodes atomic. Protect the whole check-and-act
         with a lock, or use an atomic primitive (dict.setdefault for cheap
         values). For expensive creation use per-key locks or double-checked locking.
KEY IDEA: The GIL is not a substitute for thread safety.
KEYWORDS: check-then-act, race condition, GIL, atomic, setdefault,
          double-checked locking, lazy initialization, per-key lock, TOCTOU

LEVELS:
  L1 basic      - show the race (duplicate creation) and fix with a lock
  L2 variant    - dict.setdefault (atomic for cheap values); double-checked locking
  L3 production - per-key locks so different keys don't block each other
"""
import threading
import time
from collections import defaultdict

created: list[str] = []


def expensive(key: str) -> str:
    created.append(key)
    time.sleep(0.01)                     # simulates slow init -> widens race window
    return key.upper()


# ---- L1 --------------------------------------------------------------------
unsafe_cache: dict[str, str] = {}


def get_unsafe(key: str) -> str:
    if key not in unsafe_cache:          # check
        unsafe_cache[key] = expensive(key)   # act  (another thread may be here too)
    return unsafe_cache[key]


lock = threading.Lock()
safe_cache: dict[str, str] = {}


def get_safe(key: str) -> str:
    with lock:                           # whole check+act is atomic
        if key not in safe_cache:
            safe_cache[key] = expensive(key)
        return safe_cache[key]


# ---- L2 --------------------------------------------------------------------
def get_double_checked(key: str) -> str:
    value = safe_cache.get(key)          # fast path, no lock
    if value is not None:
        return value
    with lock:
        if key not in safe_cache:        # re-check under lock
            safe_cache[key] = expensive(key)
        return safe_cache[key]


# ---- L3: per-key locks --------------------------------------------------------
key_locks: defaultdict[str, threading.Lock] = defaultdict(threading.Lock)
key_locks_guard = threading.Lock()
per_key_cache: dict[str, str] = {}


def get_per_key(key: str) -> str:
    if key in per_key_cache:
        return per_key_cache[key]
    with key_locks_guard:                # protect the lock registry itself
        klock = key_locks[key]
    with klock:                          # only same-key callers wait
        if key not in per_key_cache:
            per_key_cache[key] = expensive(key)
        return per_key_cache[key]


def run(fn, keys) -> int:
    created.clear()
    ts = [threading.Thread(target=fn, args=(k,)) for k in keys]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    return len(created)


if __name__ == "__main__":
    print("L1 unsafe creations for 1 key x 10 threads:", run(get_unsafe, ["a"] * 10))
    print("L1 safe creations:                         ", run(get_safe, ["a"] * 10))
    safe_cache.clear()
    print("L2 double-checked creations:               ", run(get_double_checked, ["b"] * 10))
    d: dict[str, list] = {}
    d.setdefault("k", []).append(1)      # atomic insert-if-absent for cheap values
    print("L2 setdefault:", d)
    t = time.perf_counter()
    n = run(get_per_key, ["x", "y", "z"] * 5)
    print(f"L3 per-key creations: {n} (3 keys) in {time.perf_counter() - t:.3f}s (parallel across keys)")
