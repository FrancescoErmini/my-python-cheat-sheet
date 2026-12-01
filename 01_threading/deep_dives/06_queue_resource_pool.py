"""
TOPIC: Threading > queue.Queue resource / connection pool
QUESTION: How do you build a thread-safe database connection pool?

SUMMARY: Preload N connections into a queue.Queue (thread-safe, blocking).
         Acquire = get(timeout=...), release = put() inside a context manager
         (finally) so connections are never leaked. Production: timeouts,
         health check / replace broken connections, rollback before returning,
         clean shutdown. Prefer the driver's pool (SQLAlchemy, psycopg_pool,
         asyncpg.create_pool) in real code.
KEY IDEA: Borrow, use, return. Bounded pool + thread-safe queue.
KEYWORDS: connection pool, queue.Queue, thread-safe pool, context manager,
          timeout, queue.Empty, health check, rollback, psycopg_pool, asyncpg

LEVELS:
  L1 basic      - Queue + @contextmanager
  L2 variant    - pool class: timeout -> clear error, many threads, max concurrency check
  L3 production - health check + replace broken conn, rollback on release, close(); async pool
"""
import asyncio
import queue
import sqlite3
import threading
import time
from contextlib import asynccontextmanager, contextmanager

# ---- L1 --------------------------------------------------------------------
simple_pool: queue.Queue[str] = queue.Queue(maxsize=10)
for i in range(10):
    simple_pool.put(f"conn-{i}")


@contextmanager
def connection():
    conn = simple_pool.get(timeout=2)
    try:
        yield conn
    finally:
        simple_pool.put(conn)


# ---- L2 + L3 -----------------------------------------------------------------
class PoolExhausted(Exception):
    pass


class ConnectionPool:
    def __init__(self, factory, size: int = 10, timeout: float = 2.0) -> None:
        self._factory, self._timeout = factory, timeout
        self._q: queue.Queue = queue.Queue(maxsize=size)
        for _ in range(size):
            self._q.put(factory())
        self._closed = False

    @staticmethod
    def _healthy(conn) -> bool:
        try:
            conn.execute("SELECT 1")
            return True
        except Exception:
            return False

    @contextmanager
    def acquire(self):
        if self._closed:
            raise RuntimeError("pool closed")
        try:
            conn = self._q.get(timeout=self._timeout)
        except queue.Empty:
            raise PoolExhausted(f"no connection within {self._timeout}s") from None
        if not self._healthy(conn):                     # L3: replace broken one
            conn = self._factory()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()                             # L3: never return dirty txn
            raise
        finally:
            self._q.put(conn)

    def close(self) -> None:
        self._closed = True
        while not self._q.empty():
            self._q.get_nowait().close()


def make_conn():
    return sqlite3.connect(":memory:", check_same_thread=False)


# ---- L3 async (asyncpg-style) -------------------------------------------------
class AsyncPool:
    def __init__(self, size: int) -> None:
        self._q: asyncio.Queue[str] = asyncio.Queue()
        for i in range(size):
            self._q.put_nowait(f"aconn-{i}")

    @asynccontextmanager
    async def acquire(self, timeout: float = 1.0):
        conn = await asyncio.wait_for(self._q.get(), timeout)
        try:
            yield conn
        finally:
            self._q.put_nowait(conn)


if __name__ == "__main__":
    with connection() as c:
        print("L1 got", c)

    pool = ConnectionPool(make_conn, size=3, timeout=0.5)
    active = peak = 0
    lock = threading.Lock()

    def job() -> None:
        global active, peak
        with pool.acquire() as conn:
            with lock:
                active += 1
                peak = max(peak, active)
            conn.execute("SELECT 1")
            time.sleep(0.05)
            with lock:
                active -= 1

    ts = [threading.Thread(target=job) for _ in range(12)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    print("L2 12 jobs, pool size 3, peak concurrent:", peak)

    with pool.acquire(), pool.acquire(), pool.acquire():
        try:
            with pool.acquire():
                pass
        except PoolExhausted as e:
            print("L2 exhausted:", e)
    pool.close()

    async def main():
        ap = AsyncPool(2)
        async with ap.acquire() as c:
            print("L3 async got", c)
    asyncio.run(main())
