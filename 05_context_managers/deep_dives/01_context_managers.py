"""
TOPIC: Context managers > __enter__/__exit__, contextmanager, ExitStack
QUESTION: How does a context manager work?

SUMMARY: `with obj as x:` calls obj.__enter__() (its return value is bound to x),
         then ALWAYS calls __exit__(exc_type, exc, tb) when the block ends,
         even on exception. If __exit__ returns True the exception is
         suppressed. @contextmanager expresses it with try/yield/finally.
         Async version: __aenter__/__aexit__, @asynccontextmanager, `async with`.
KEY IDEA: Acquire -> use -> release. Guaranteed cleanup.
KEYWORDS: context manager, with statement, __enter__, __exit__, contextlib,
          contextmanager, asynccontextmanager, ExitStack, suppress, cleanup, RAII

LEVELS:
  L1 basic      - class with __enter__/__exit__ (timer)
  L2 variant    - @contextmanager lock wrapper, exception still releases
  L3 production - @asynccontextmanager (async client/session), ExitStack, suppress
"""
import asyncio
import threading
import time
from contextlib import ExitStack, asynccontextmanager, contextmanager, suppress


# ---- L1 --------------------------------------------------------------------
class Timer:
    def __enter__(self):
        self.start = time.perf_counter()
        return self                                    # bound to `as t`

    def __exit__(self, exc_type, exc, tb) -> bool:
        self.elapsed = time.perf_counter() - self.start
        print(f"  Timer: {self.elapsed:.4f}s, exception={exc_type.__name__ if exc_type else None}")
        return False                                   # don't swallow exceptions


# ---- L2 --------------------------------------------------------------------
lock = threading.Lock()


@contextmanager
def protected(name: str):
    lock.acquire()
    print(f"  acquired for {name}")
    try:
        yield name.upper()
    finally:                                           # runs even on exception
        lock.release()
        print("  released")


# ---- L3 --------------------------------------------------------------------
class FakeSession:
    async def close(self) -> None:
        print("  session closed")


@asynccontextmanager
async def llm_session():
    session = FakeSession()                            # e.g. httpx.AsyncClient()
    try:
        yield session
    finally:
        await session.close()


if __name__ == "__main__":
    with Timer() as t:
        sum(range(100_000))

    try:
        with protected("job") as value:
            print("  inside with", value)
            raise ValueError("boom")
    except ValueError:
        print("L2 lock released after exception:", not lock.locked())

    async def main():
        async with llm_session() as s:
            print("  using", type(s).__name__)
    asyncio.run(main())

    with ExitStack() as stack:                         # dynamic number of resources
        timers = [stack.enter_context(Timer()) for _ in range(2)]
        print("  L3 ExitStack holds", len(timers), "timers")

    with suppress(FileNotFoundError):                  # ignore expected error
        open("/does/not/exist")
    print("L3 suppress: continued")
