"""
EXERCISE 7 - Context managers: acquire and release resources safely
===================================================================
You have a "connection" to a fake database. It must ALWAYS be closed, even
if the code in between raises an exception.

PART 1 - try/finally by hand
PART 2 - Class with __enter__ / __exit__
    `with Connection() as c:` ; print whether an exception happened.
PART 3 - Transaction: commit if ok, rollback on exception
PART 4 - @contextmanager with yield
    The same transaction written as a generator.
PART 5 - Suppressing an exception: an __exit__ that returns True
    and contextlib.suppress.
PART 6 - Connection pool with queue.Queue + context manager
    Several threads take and return connections; timeout if the pool is empty.
PART 7 - A variable number of resources with ExitStack; async version

KEYWORDS: context manager, with, __enter__, __exit__, contextmanager, yield,
          try finally, transaction, commit rollback, suppress, ExitStack,
          asynccontextmanager, connection pool, queue.Queue
"""
import asyncio
import queue
import threading
import time
from contextlib import ExitStack, asynccontextmanager, contextmanager, suppress


class Connection:
    open_count = 0

    def __init__(self, name: str = "db") -> None:
        self.name = name
        Connection.open_count += 1
        self.closed = False

    def execute(self, sql: str) -> str:
        if "ERROR" in sql:
            raise ValueError(f"invalid SQL: {sql}")
        return f"{self.name}: {sql} ok"

    def commit(self) -> None:
        print(f"   {self.name} COMMIT")

    def rollback(self) -> None:
        print(f"   {self.name} ROLLBACK")

    def close(self) -> None:
        if not self.closed:
            Connection.open_count -= 1
            self.closed = True


# PART 1 - it works, but you have to remember it every time
def part1() -> None:
    c = Connection()
    try:
        c.execute("SELECT 1")
    finally:
        c.close()
    print("PART 1 open afterwards:", Connection.open_count)


# PART 2 + 3 - __enter__ returns what goes into `as`; __exit__ receives
# (type, exception, traceback), or (None, None, None) if everything went well.
class Transaction:
    def __init__(self, name: str = "db") -> None:
        self.name = name

    def __enter__(self) -> Connection:
        self.conn = Connection(self.name)
        return self.conn

    def __exit__(self, exc_type, exc, tb) -> bool:
        try:
            if exc_type is None:
                self.conn.commit()
            else:
                print(f"   exception caught: {exc_type.__name__}: {exc}")
                self.conn.rollback()
        finally:
            self.conn.close()
        return False                  # False = the exception PROPAGATES (not swallowed)


def part2_3() -> None:
    with Transaction() as c:
        c.execute("INSERT 1")
    try:
        with Transaction() as c:
            c.execute("INSERT ERROR")
    except ValueError:
        pass
    print("PART 2/3 open afterwards:", Connection.open_count)


# PART 4 - before yield = __enter__, after = __exit__. The try/except/finally
# around yield catches exceptions raised inside the with block.
@contextmanager
def transaction(name: str = "db"):
    conn = Connection(name)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def part4() -> None:
    with transaction() as c:
        c.execute("UPDATE 1")
    with suppress(ValueError):
        with transaction() as c:
            c.execute("UPDATE ERROR")
    print("PART 4 open afterwards:", Connection.open_count)


# PART 5 - an __exit__ that returns True "swallows" the exception
class IgnoreErrors:
    def __init__(self, *types) -> None:
        self.types = types

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        return exc_type is not None and issubclass(exc_type, self.types)


def part5() -> None:
    with IgnoreErrors(KeyError):
        {}["missing"]
    with suppress(FileNotFoundError):          # standard equivalent
        open("/does/not/exist")
    print("PART 5 the program carries on")


# PART 6 - pool: Queue is thread-safe and blocking; the context manager
# guarantees the connection goes back to the pool even on error.
class Pool:
    def __init__(self, size: int) -> None:
        self.q: queue.Queue[Connection] = queue.Queue()
        for i in range(size):
            self.q.put(Connection(f"conn-{i}"))

    @contextmanager
    def connection(self, timeout: float = 1.0):
        try:
            c = self.q.get(timeout=timeout)
        except queue.Empty:
            raise TimeoutError("pool exhausted") from None
        try:
            yield c
        finally:
            self.q.put(c)                      # ALWAYS give it back


def part6() -> None:
    pool = Pool(2)
    used: list[str] = []
    lock = threading.Lock()

    def job(i: int) -> None:
        with pool.connection() as c:
            time.sleep(0.1)
            with lock:
                used.append(c.name)

    start = time.perf_counter()
    ts = [threading.Thread(target=job, args=(i,)) for i in range(6)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    print(f"PART 6 6 jobs with 2 connections in {time.perf_counter() - start:.2f}s, used {sorted(set(used))}")
    with pool.connection(), pool.connection():
        try:
            with pool.connection(timeout=0.1):
                pass
        except TimeoutError as e:
            print("PART 6 third checkout:", e)


# PART 7 - ExitStack: open N resources decided at runtime, all closed at the end
@asynccontextmanager
async def async_session(name: str):
    print(f"   open {name}")
    try:
        yield name
    finally:
        await asyncio.sleep(0)
        print(f"   close {name}")


def part7() -> None:
    with ExitStack() as stack:
        conns = [stack.enter_context(transaction(f"shard-{i}")) for i in range(3)]
        print("PART 7 open together:", [c.name for c in conns])
    print("PART 7 open afterwards:", Connection.open_count - 2)   # the pool's 2 stay open

    async def main():
        async with async_session("http-client") as s:
            print("   using", s)
    asyncio.run(main())


if __name__ == "__main__":
    part1()
    part2_3()
    part4()
    part5()
    part6()
    part7()
