"""
TOPIC: Decorators > function decorators, with arguments, class-based, async-aware
INTERVIEW Q18 (related): Adapter vs Decorator -> see 09_design_patterns/approfondimenti/02_adapter_vs_decorator.py

ANSWER: A decorator is a callable that takes a function and returns a new one:
        `@deco` above `def f` means `f = deco(f)`. Use functools.wraps to keep
        __name__/__doc__. Decorator WITH arguments = a function returning a
        decorator (3 levels of nesting). Can also be a class with __call__.
        For async functions the wrapper must be `async def` and `await`.
HOOK:   @deco means f = deco(f). Arguments? Add one more layer.
KEYWORDS: decorator, functools.wraps, decorator with arguments, class decorator,
          __call__, timing decorator, retry decorator, memoize, async decorator,
          stacking decorators, closure

LEVELS:
  L1 basic      - @timer with functools.wraps
  L2 variant    - @retry(times=3) decorator with arguments; stacking order
  L3 production - class-based decorator with state (@CountCalls), async-aware decorator,
                  decorator usable with or without parentheses
"""
import asyncio
import functools
import inspect
import time


# ---- L1 --------------------------------------------------------------------
def timer(fn):
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            return fn(*args, **kwargs)
        finally:
            print(f"  [timer] {fn.__name__} took {time.perf_counter() - start:.4f}s")
    return wrapper


@timer
def slow_add(a: int, b: int) -> int:
    """Add two numbers slowly."""
    time.sleep(0.01)
    return a + b


# ---- L2 --------------------------------------------------------------------
def retry(times: int = 3, exceptions: tuple = (Exception,), delay: float = 0.0):
    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            for attempt in range(1, times + 1):
                try:
                    return fn(*args, **kwargs)
                except exceptions as e:
                    if attempt == times:
                        raise
                    print(f"  [retry] {fn.__name__} attempt {attempt} failed: {e}")
                    time.sleep(delay)
        return wrapper
    return decorator


attempts = {"n": 0}


@timer                      # outer: runs first, wraps everything below
@retry(times=3, exceptions=(ValueError,))
def flaky() -> str:
    attempts["n"] += 1
    if attempts["n"] < 3:
        raise ValueError("not yet")
    return "ok"


# ---- L3 --------------------------------------------------------------------
class CountCalls:                         # class-based: keeps state on the instance
    def __init__(self, fn) -> None:
        functools.update_wrapper(self, fn)
        self.fn, self.calls = fn, 0

    def __call__(self, *args, **kwargs):
        self.calls += 1
        return self.fn(*args, **kwargs)


@CountCalls
def greet(name: str) -> str:
    return f"hi {name}"


def log_calls(fn=None, *, prefix: str = "[log]"):
    """Works as @log_calls AND @log_calls(prefix=...); sync and async."""
    def decorator(f):
        if inspect.iscoroutinefunction(f):
            @functools.wraps(f)
            async def awrapper(*a, **kw):
                print(f"  {prefix} await {f.__name__}{a}")
                return await f(*a, **kw)
            return awrapper

        @functools.wraps(f)
        def wrapper(*a, **kw):
            print(f"  {prefix} call {f.__name__}{a}")
            return f(*a, **kw)
        return wrapper
    return decorator(fn) if fn else decorator


@log_calls
def double(x: int) -> int:
    return x * 2


@log_calls(prefix="[async]")
async def fetch(x: int) -> int:
    await asyncio.sleep(0)
    return x


if __name__ == "__main__":
    print("L1:", slow_add(1, 2), "| name/doc kept:", slow_add.__name__, "-", slow_add.__doc__)
    print("L2:", flaky())
    greet("a"); greet("b")
    print("L3 CountCalls:", greet.calls)
    print("L3 no-parens:", double(4))
    print("L3 async:", asyncio.run(fetch(7)))
