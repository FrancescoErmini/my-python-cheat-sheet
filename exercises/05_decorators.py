"""
EXERCISE 5 - Decorators: add behaviour without touching the function
====================================================================
You have a slow and sometimes flaky `download(id)`. Without changing its code,
add behaviour with decorators, from the simplest to the most complete.

PART 1 - @timer
    Print how long each call takes. Use functools.wraps.
PART 2 - @log with arguments and result
PART 3 - @retry(attempts=3, exceptions=(TimeoutError,))
    A decorator WITH arguments: one extra level of functions.
PART 4 - A hand-written @cache, then functools.lru_cache
PART 5 - Decorator order
    @timer above or below @retry: what does it measure?
PART 6 - Class-based decorator with state: @count_calls
PART 7 - A decorator that also works with async functions

KEYWORDS: decorator, functools.wraps, decorator with arguments,
          retry decorator, cache, lru_cache, class decorator, __call__,
          async decorator, decorator order, closure
"""
import asyncio
import functools
import inspect
import time


# PART 1 - @deco above def f is equivalent to: f = deco(f)
def timer(fn):
    @functools.wraps(fn)              # keeps fn's __name__ and __doc__
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            return fn(*args, **kwargs)
        finally:                      # measures even if it raises
            print(f"   [timer] {fn.__name__}{args} {time.perf_counter() - start:.3f}s")
    return wrapper


# PART 2
def log(fn):
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        print(f"   [log] -> {fn.__name__} args={args} kwargs={kwargs}")
        result = fn(*args, **kwargs)
        print(f"   [log] <- {result!r}")
        return result
    return wrapper


# PART 3 - a decorator with arguments = a function that RETURNS a decorator
def retry(attempts: int = 3, exceptions: tuple = (Exception,), delay: float = 0.01):
    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            for i in range(1, attempts + 1):
                try:
                    return fn(*args, **kwargs)
                except exceptions as e:
                    if i == attempts:
                        raise
                    print(f"   [retry] attempt {i} failed: {e}")
                    time.sleep(delay * 2 ** (i - 1))          # exponential backoff
        return wrapper
    return decorator


# PART 4 - cache: the dict lives in the wrapper's closure
def cache(fn):
    memo: dict = {}

    @functools.wraps(fn)
    def wrapper(*args):
        if args not in memo:          # arguments must be hashable
            memo[args] = fn(*args)
        return memo[args]
    wrapper.memo = memo
    return wrapper


real_calls = {"n": 0}
flaky = {"n": 0}


@cache
def slow_download(id: int) -> str:
    real_calls["n"] += 1
    time.sleep(0.1)
    return f"data-{id}"


@functools.lru_cache(maxsize=128)     # standard version (also has cache_info())
def lru_download(id: int) -> str:
    time.sleep(0.1)
    return f"data-{id}"


@retry(attempts=3, exceptions=(TimeoutError,))
def download_with_retry(id: int) -> str:
    flaky["n"] += 1
    if flaky["n"] < 3:                 # fails twice, then works
        raise TimeoutError("transient timeout")
    return f"data-{id}"


# PART 5 - order matters: the TOPMOST decorator is the outermost.
@timer                                 # measures ALL attempts together
@retry(attempts=3, exceptions=(TimeoutError,))
def flaky_download_a(id: int) -> str:
    flaky["n"] += 1
    time.sleep(0.05)
    if flaky["n"] % 3 != 0:
        raise TimeoutError("transient timeout")
    return f"data-{id}"


@retry(attempts=3, exceptions=(TimeoutError,))
@timer                                 # measures EACH single attempt
def flaky_download_b(id: int) -> str:
    flaky["n"] += 1
    time.sleep(0.05)
    if flaky["n"] % 3 != 0:
        raise TimeoutError("transient timeout")
    return f"data-{id}"


# PART 6 - decorator as a class: the state lives on the instance
class count_calls:
    def __init__(self, fn) -> None:
        functools.update_wrapper(self, fn)
        self.fn, self.calls = fn, 0

    def __call__(self, *args, **kwargs):
        self.calls += 1
        return self.fn(*args, **kwargs)


@count_calls
def greet(name: str) -> str:
    return f"hi {name}"


# PART 7 - if fn is async, the wrapper must be async and await it
def universal_timer(fn):
    if inspect.iscoroutinefunction(fn):
        @functools.wraps(fn)
        async def async_wrapper(*args, **kwargs):
            start = time.perf_counter()
            try:
                return await fn(*args, **kwargs)
            finally:
                print(f"   [async] {fn.__name__} {time.perf_counter() - start:.3f}s")
        return async_wrapper
    return timer(fn)


@universal_timer
async def download_async(id: int) -> str:
    await asyncio.sleep(0.1)
    return f"data-{id}"


if __name__ == "__main__":
    print("PART 1:", timer(lambda x: x * 2)(21))
    print("PART 2:", log(lambda a, b=1: a + b)(1, b=2))

    print("PART 3:", download_with_retry(1))

    start = time.perf_counter()
    [slow_download(i) for i in (1, 2, 1, 1, 2)]
    print(f"PART 4 cache: 5 calls, {real_calls['n']} real, {time.perf_counter() - start:.2f}s")
    [lru_download(i) for i in (1, 1, 2)]
    print("PART 4 lru_cache:", lru_download.cache_info())

    flaky["n"] = 0
    print("PART 5a timer OUTSIDE the retry:")
    flaky_download_a(1)
    flaky["n"] = 0
    print("PART 5b timer INSIDE the retry:")
    flaky_download_b(1)

    greet("a"); greet("b")
    print("PART 6 calls:", greet.calls)
    print("PART 7:", asyncio.run(download_async(5)))
