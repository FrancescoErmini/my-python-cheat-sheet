"""
CONTEXT MANAGER RECIPES - acquire and release resources reliably
================================================================
Find your case in the index, jump to the function: under the signature you'll find
USE WHEN / WHAT IT DOES / WATCH OUT. Demo: `python 05_context_managers/00_recipes_context_managers.py`

Rule: anything that must be "opened and then closed" (files, locks, connections,
transactions, timers) -> `with`. Cleanup happens even when an exception is raised.

<!-- INDEX -->
INDEX (use case -> function)

1. WRITING A CONTEXT MANAGER

  - Timer                                  you need a class-based context manager (with __enter__/__exit__), here to measure how long a block of code takes.
  - resource()                             you want to write a context manager in a few lines (the quickest way).

2. COMMON USE CASES

  - transaction()                          several DB writes must all succeed or none of them.
  - lock_with_timeout()                    acquiring a lock without risking waiting forever (deadlock).
  - temporary_folder()                     temporary files that must disappear at the end (tests, intermediate processing).
  - working_directory()                    a piece of code must run in a different working directory.
  - env_var()                              a test or block temporarily needs an environment variable (or, in general, a temporary change to global state).
  - ignore_expected_error()                an error is expected and should simply be ignored (file already deleted, missing key).
  - many_resources()                       you must open a number of resources decided at runtime (N files, N connections) and close them all.
  - async async_session()                  an async resource (async HTTP client, async DB connection) to open/close with `async with`.

3. OTHER COMMON CASES

  - ResourcePool                           N expensive resources (connections) shared between threads: take, use, ALWAYS give back.
  - capture_output()                       capturing what a function prints (tests, noisy libraries).
  - optional_lock()                        sometimes you need a context manager and sometimes you don't (optional lock, optional transaction) and you don't want to duplicate code.
  - FakeHttpClient                         you write a class that owns a resource (client, file, socket) and want it usable with both `with` and `async with`.
<!-- /INDEX -->
"""
import asyncio
import os
import sqlite3
import tempfile
import threading
import time
from collections.abc import Iterator
from contextlib import ExitStack, asynccontextmanager, contextmanager, suppress
from pathlib import Path


# =============================================================================
# 1. WRITING A CONTEXT MANAGER
# =============================================================================
class Timer:
    """
    USE WHEN:     you need a class-based context manager (with __enter__/__exit__),
                  here to measure how long a block of code takes.
    WHAT IT DOES: __enter__ stores the start and returns self (goes into `as t`);
                  __exit__ computes the duration, even if the block raises.
    WATCH OUT:    an __exit__ that returns True SUPPRESSES the exception: usually return False.
    """

    def __init__(self, name: str = "block") -> None:
        self.name = name

    def __enter__(self) -> "Timer":
        self.start = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        self.duration = time.perf_counter() - self.start
        print(f"   [{self.name}] {self.duration:.3f}s" + (f" (error: {exc_type.__name__})" if exc_type else ""))
        return False


@contextmanager
def resource(name: str) -> Iterator[str]:
    """
    USE WHEN:     you want to write a context manager in a few lines (the quickest way).
    WHAT IT DOES: @contextmanager: code before yield = setup, yield = the `as` value,
                  finally after yield = guaranteed cleanup.
    WATCH OUT:    without try/finally, an exception in the block skips the cleanup.
    """
    print(f"   open {name}")
    try:
        yield name
    finally:
        print(f"   close {name}")


# =============================================================================
# 2. COMMON USE CASES
# =============================================================================
@contextmanager
def transaction(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """
    USE WHEN:     several DB writes must all succeed or none of them.
    WHAT IT DOES: commit if the block finishes cleanly, rollback (and re-raise) if it raises.
    WATCH OUT:    with sqlite3, `with conn:` also commits/rolls back, but does NOT close the connection.
    """
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise


@contextmanager
def lock_with_timeout(lock: threading.Lock, seconds: float) -> Iterator[None]:
    """
    USE WHEN:     acquiring a lock without risking waiting forever (deadlock).
    WHAT IT DOES: lock.acquire(timeout=...); raises TimeoutError if it expires; always releases.
    WATCH OUT:    only release if you acquired it (the release comes after the check).
    """
    if not lock.acquire(timeout=seconds):
        raise TimeoutError(f"lock not acquired within {seconds}s")
    try:
        yield
    finally:
        lock.release()


@contextmanager
def temporary_folder() -> Iterator[Path]:
    """
    USE WHEN:     temporary files that must disappear at the end (tests, intermediate processing).
    WHAT IT DOES: tempfile.TemporaryDirectory: creates the folder and deletes it on exit.
    WATCH OUT:    all contents are deleted; don't return paths to be used afterwards.
    """
    with tempfile.TemporaryDirectory() as d:
        yield Path(d)


@contextmanager
def working_directory(path: Path) -> Iterator[None]:
    """
    USE WHEN:     a piece of code must run in a different working directory.
    WHAT IT DOES: os.chdir, then back to the original folder on exit.
    WATCH OUT:    it changes the cwd of the WHOLE process (not thread-safe).
                  Python 3.11+: contextlib.chdir.
    """
    before = os.getcwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(before)


@contextmanager
def env_var(name: str, value: str) -> Iterator[None]:
    """
    USE WHEN:     a test or block temporarily needs an environment variable
                  (or, in general, a temporary change to global state).
    WHAT IT DOES: saves the previous value, sets the new one, restores it on exit.
    WATCH OUT:    in pytest there is monkeypatch.setenv.
    """
    old = os.environ.get(name)
    os.environ[name] = value
    try:
        yield
    finally:
        if old is None:
            del os.environ[name]
        else:
            os.environ[name] = old


def ignore_expected_error() -> str:
    """
    USE WHEN:     an error is expected and should simply be ignored (file already deleted,
                  missing key).
    WHAT IT DOES: with contextlib.suppress(FileNotFoundError): ... instead of try/except/pass.
    WATCH OUT:    the rest of the block after the error is skipped.
    """
    with suppress(FileNotFoundError):
        os.remove("/file/that/does/not/exist")
    return "continuing"


def many_resources(names: list[str]) -> list[str]:
    """
    USE WHEN:     you must open a number of resources decided at runtime (N files, N connections)
                  and close them all.
    WHAT IT DOES: contextlib.ExitStack: enter_context for each; on exit it closes them
                  in reverse order, even if one of the openings fails half way.
    WATCH OUT:    for a fixed number `with a() as x, b() as y:` is enough.
    """
    with ExitStack() as stack:
        return [stack.enter_context(resource(n)) for n in names]


@asynccontextmanager
async def async_session(name: str):
    """
    USE WHEN:     an async resource (async HTTP client, async DB connection) to
                  open/close with `async with`.
    WHAT IT DOES: @asynccontextmanager: like @contextmanager but with await in the cleanup.
    WATCH OUT:    class-based: __aenter__ / __aexit__ (async def).
    """
    await asyncio.sleep(0)
    try:
        yield f"session {name}"
    finally:
        await asyncio.sleep(0)
        print(f"   session {name} closed")


# =============================================================================
# 3. OTHER COMMON CASES
# =============================================================================
class ResourcePool:
    """
    USE WHEN:     N expensive resources (connections) shared between threads: take,
                  use, ALWAYS give back.
    WHAT IT DOES: a pre-filled queue.Queue; acquire() is a context manager that does
                  get(timeout) and, in finally, put().
    WATCH OUT:    in production use the driver's pool (psycopg_pool, SQLAlchemy);
                  roll back before returning a "dirty" connection.
    """

    def __init__(self, factory, n: int) -> None:
        import queue
        self.q: "queue.Queue" = queue.Queue()
        for _ in range(n):
            self.q.put(factory())

    @contextmanager
    def acquire(self, timeout: float = 1.0):
        import queue
        try:
            r = self.q.get(timeout=timeout)
        except queue.Empty:
            raise TimeoutError("pool exhausted") from None
        try:
            yield r
        finally:
            self.q.put(r)


def capture_output(fn) -> str:
    """
    USE WHEN:     capturing what a function prints (tests, noisy libraries).
    WHAT IT DOES: contextlib.redirect_stdout into an io.StringIO.
    WATCH OUT:    it changes sys.stdout globally: not thread-safe.
    """
    import io
    from contextlib import redirect_stdout
    buf = io.StringIO()
    with redirect_stdout(buf):
        fn()
    return buf.getvalue()


def optional_lock(lock: threading.Lock | None):
    """
    USE WHEN:     sometimes you need a context manager and sometimes you don't (optional lock,
                  optional transaction) and you don't want to duplicate code.
    WHAT IT DOES: contextlib.nullcontext(): a `with` that does nothing.
    WATCH OUT:    nullcontext(value) gives `value` to `as`.
    """
    from contextlib import nullcontext
    return lock if lock is not None else nullcontext()


class FakeHttpClient:
    """
    USE WHEN:     you write a class that owns a resource (client, file, socket) and
                  want it usable with both `with` and `async with`.
    WHAT IT DOES: __enter__/__exit__ and __aenter__/__aexit__ that open and close;
                  an idempotent close().
    WATCH OUT:    __exit__ must return False (or None) so errors aren't swallowed.
    """

    def __init__(self) -> None:
        self.is_open = False

    def __enter__(self):
        self.is_open = True
        return self

    def __exit__(self, *exc) -> bool:
        self.close()
        return False

    async def __aenter__(self):
        return self.__enter__()

    async def __aexit__(self, *exc) -> bool:
        return self.__exit__(*exc)

    def close(self) -> None:
        self.is_open = False


# =============================================================================
# DEMO
# =============================================================================
if __name__ == "__main__":
    with Timer("sum"):
        sum(range(100_000))
    try:
        with Timer("with error"):
            raise ValueError
    except ValueError:
        pass
    with resource("file") as r:
        print("   using", r)

    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE t (x INT)")
    with transaction(conn):
        conn.execute("INSERT INTO t VALUES (1)")
    with suppress(ZeroDivisionError):
        with transaction(conn):
            conn.execute("INSERT INTO t VALUES (2)")
            1 / 0
    print("transaction: rows =", conn.execute("SELECT COUNT(*) FROM t").fetchone()[0], "(the second was rolled back)")

    lk = threading.Lock()
    lk.acquire()
    try:
        with lock_with_timeout(lk, 0.05):
            pass
    except TimeoutError as e:
        print("lock_with_timeout:", e)
    lk.release()
    with temporary_folder() as d:
        (d / "x.txt").write_text("hello")
        with working_directory(d):
            print("working_directory:", os.listdir("."))
    print("temporary_folder still exists?", d.exists())
    with env_var("APP_MODE", "test"):
        print("env_var:", os.environ["APP_MODE"])
    print("after:", os.environ.get("APP_MODE"))
    print("ignore_expected_error:", ignore_expected_error())
    print("many_resources:", many_resources(["a", "b"]))

    async def main():
        async with async_session("http") as s:
            print("  ", s)
    asyncio.run(main())
    pool = ResourcePool(lambda: object(), 1)
    with pool.acquire() as r1:
        try:
            with pool.acquire(timeout=0.05):
                pass
        except TimeoutError as e:
            print("ResourcePool:", e)
    print("capture_output:", repr(capture_output(lambda: print("noise"))))
    with optional_lock(None):
        print("optional_lock: no lock, same code")
    with FakeHttpClient() as c:
        print("FakeHttpClient open:", c.is_open)
    print("FakeHttpClient after:", c.is_open)
