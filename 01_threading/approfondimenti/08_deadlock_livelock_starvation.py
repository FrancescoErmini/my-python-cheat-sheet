"""
TOPIC: Threading > deadlock vs livelock vs starvation
INTERVIEW Q32: Deadlock vs livelock vs starvation?

ANSWER: Deadlock: threads BLOCKED forever waiting on each other (circular wait).
          Fix: lock ordering.
        Livelock: threads ACTIVE (keep reacting/retrying) but make NO progress,
          e.g. both back off and retry in lock-step forever.
          Fix: RANDOMIZED backoff / jitter, priority.
        Starvation: system progresses but ONE thread is repeatedly denied the
          resource (unfair scheduling, greedy threads, priority).
          Fix: fair queues (FIFO), aging, bounded hold times.
HOOK:   Deadlock: stopped. Livelock: moving nowhere. Starvation: left behind.
KEYWORDS: deadlock, livelock, starvation, fairness, jitter, randomized backoff,
          priority inversion, fair lock, FIFO queue

LEVELS:
  L1 basic      - definitions table (above) + deadlock: see 07_deadlock_lock_ordering.py
  L2 variant    - livelock simulation (polite threads with fixed backoff) and jitter fix
  L3 production - starvation: greedy thread vs fair FIFO ticket queue
"""
import queue
import random
import threading
import time


# ---- L2: livelock ---------------------------------------------------------------
def polite_pair(jitter: bool, rounds: int = 50) -> tuple[int, int]:
    """Two threads each need both forks. If the other one is 'reaching', yield and retry."""
    reaching = [False, False]
    done = [0]
    backoffs = [0]
    stop = threading.Event()

    def diner(me: int) -> None:
        other = 1 - me
        for _ in range(rounds):
            if stop.is_set():
                return
            reaching[me] = True
            time.sleep(0.001)
            if reaching[other]:                          # be polite: back off
                reaching[me] = False
                backoffs[0] += 1
                time.sleep(random.uniform(0, 0.004) if jitter else 0.001)   # same delay => lockstep
                continue
            done[0] += 1                                 # "ate"
            reaching[me] = False
            stop.set()
            return

    ts = [threading.Thread(target=diner, args=(i,)) for i in range(2)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    return done[0], backoffs[0]


# ---- L3: starvation vs fairness -----------------------------------------------------
def unfair(duration: float = 0.3) -> dict[str, int]:
    lock = threading.Lock()                              # no fairness guarantee
    counts = {"greedy": 0, "polite": 0}
    end = time.monotonic() + duration

    def greedy() -> None:
        while time.monotonic() < end:
            with lock:
                counts["greedy"] += 1
                time.sleep(0.001)                        # holds lock, immediately re-grabs

    def polite() -> None:
        while time.monotonic() < end:
            with lock:
                counts["polite"] += 1
            time.sleep(0.01)

    ts = [threading.Thread(target=greedy), threading.Thread(target=polite)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    return counts


def fair_fifo(n_jobs: int = 6) -> list[str]:
    """Fair alternative: a FIFO queue serves requests in arrival order."""
    q: queue.Queue[str] = queue.Queue()
    order: list[str] = []
    for i in range(n_jobs):
        q.put("greedy" if i % 2 == 0 else "polite")
    while not q.empty():
        order.append(q.get())
    return order


if __name__ == "__main__":
    print("L1 deadlock demo: see 01_threading/approfondimenti/07_deadlock_lock_ordering.py")
    print("L2 fixed backoff  (ate, wasted back-offs):", polite_pair(jitter=False), "<- busy but stuck = livelock")
    print("L2 jitter backoff (ate, wasted back-offs):", polite_pair(jitter=True))
    print("L3 unfair lock counts (polite may starve):", unfair())
    print("L3 FIFO fair order:", fair_fifo())
