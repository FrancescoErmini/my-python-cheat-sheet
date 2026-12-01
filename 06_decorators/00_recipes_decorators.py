"""
DECORATOR RECIPES - add behaviour to a function without changing it
===================================================================
Find your case in the index, jump to the function: under the signature you'll find
USE WHEN / WHAT IT DOES / WATCH OUT. Demo: `python 06_decorators/00_recipes_decorators.py`

Basic shape:     def deco(fn): @wraps(fn) def wrapper(*a, **kw): ...; return fn(*a, **kw); return wrapper
With arguments:  def deco(arg): def decorator(fn): ...; return decorator   (one more level)

<!-- INDEX -->
INDEX (use case -> function)

1. OBSERVE

  - timed()                                you want to know how long a function takes (the most common decorator).
  - logged()                               tracing calls: arguments, result, exceptions.
  - count_calls                            the decorator needs STATE accessible from outside (counter, metrics).

2. MAKE IT ROBUST

  - retry()                                @retry(attempts=3, exceptions=(TimeoutError,)) on flaky calls.
  - rate_limited()                         a function must not be called more than N times per second (external API with a rate limit).
  - memoize()                              you need to write a cache "by hand" as a decorator.
  - check_types()                          you want to check at RUNTIME that arguments match the annotations.
  - deprecated()                           a function is about to be removed and you want to warn its callers.

3. ADVANCED CASES

  - timed_sync_and_async()                 the same decorator must work on normal functions AND async def.
  - with_or_without_parens()               you want to allow both @deco and @deco(prefix="...").
  - register()                             plugins, commands, event handlers or routes: you want to register functions by name and call them from configuration/input.
  - singleton()                            a class must have ONE instance only (config, pool, shared client).

4. OTHER COMMON CASES

  - with_timeout()                         a SYNCHRONOUS function must not block the caller for more than N seconds.
  - requires_role()                        permission/authentication checks before running a function (like route decorators in web frameworks).
  - inject_connection()                    many functions need the same resource (DB connection, client) opened and closed correctly around the call.
  - time_all_methods()                     applying the same decorator to ALL methods of a class.
  - decorator_order()                      the question is "in which order are stacked decorators applied/run?".
<!-- /INDEX -->
"""
import asyncio
import functools
import inspect
import threading
import time
import warnings
from collections.abc import Callable
from typing import Any


# =============================================================================
# 1. OBSERVE
# =============================================================================
def timed(fn: Callable) -> Callable:
    """
    USE WHEN:     you want to know how long a function takes (the most common decorator).
    WHAT IT DOES: measures with perf_counter and prints, even if the function raises (finally).
    WATCH OUT:    functools.wraps keeps the original's name and docstring.
    """
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            return fn(*args, **kwargs)
        finally:
            print(f"   [timed] {fn.__name__}: {time.perf_counter() - start:.3f}s")
    return wrapper


def logged(fn: Callable) -> Callable:
    """
    USE WHEN:     tracing calls: arguments, result, exceptions.
    WHAT IT DOES: prints entry/exit; on error it records it and re-raises.
    WATCH OUT:    don't log sensitive data (passwords, tokens, personal data).
    """
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        print(f"   [log] {fn.__name__}{args} {kwargs or ''}")
        try:
            r = fn(*args, **kwargs)
        except Exception as e:
            print(f"   [log] {fn.__name__} raised {e!r}")
            raise
        print(f"   [log] {fn.__name__} -> {r!r}")
        return r
    return wrapper


class count_calls:
    """
    USE WHEN:     the decorator needs STATE accessible from outside (counter, metrics).
    WHAT IT DOES: class-based decorator: __init__ receives fn, __call__ runs it;
                  the state lives on the instance (f.calls).
    WATCH OUT:    on methods you also need __get__; for plain functions this is enough.
    """

    def __init__(self, fn: Callable) -> None:
        functools.update_wrapper(self, fn)
        self.fn, self.calls = fn, 0
        self._lock = threading.Lock()

    def __call__(self, *args, **kwargs):
        with self._lock:
            self.calls += 1
        return self.fn(*args, **kwargs)


# =============================================================================
# 2. MAKE IT ROBUST
# =============================================================================
def retry(attempts: int = 3, exceptions: tuple = (Exception,), delay: float = 0.05):
    """
    USE WHEN:     @retry(attempts=3, exceptions=(TimeoutError,)) on flaky calls.
    WHAT IT DOES: decorator WITH arguments; exponential backoff between attempts.
    WATCH OUT:    transient errors only; a full version with jitter and Retry-After
                  is in 10_resilience/00_recipes_resilience.py.
    """
    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            for i in range(attempts):
                try:
                    return fn(*args, **kwargs)
                except exceptions:
                    if i == attempts - 1:
                        raise
                    time.sleep(delay * 2 ** i)
        return wrapper
    return decorator


def rate_limited(calls_per_second: float):
    """
    USE WHEN:     a function must not be called more than N times per second
                  (external API with a rate limit).
    WHAT IT DOES: keeps the time of the next slot (thread-safe) and sleeps if needed.
    WATCH OUT:    it slows the caller down instead of rejecting.
    """
    interval = 1 / calls_per_second

    def decorator(fn):
        lock, next_slot = threading.Lock(), [0.0]

        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            with lock:
                now = time.monotonic()
                slot = max(now, next_slot[0])
                next_slot[0] = slot + interval
            time.sleep(max(0.0, slot - now))
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def memoize(fn: Callable) -> Callable:
    """
    USE WHEN:     you need to write a cache "by hand" as a decorator.
    WHAT IT DOES: a dict in the closure, key = positional arguments.
    WATCH OUT:    in production: functools.lru_cache / cache (11_caching).
    """
    memo: dict = {}

    @functools.wraps(fn)
    def wrapper(*args):
        if args not in memo:
            memo[args] = fn(*args)
        return memo[args]
    return wrapper


def check_types(fn: Callable) -> Callable:
    """
    USE WHEN:     you want to check at RUNTIME that arguments match the annotations.
    WHAT IT DOES: inspect.signature + bind; for each argument annotated with a simple
                  type it runs isinstance, otherwise raises TypeError.
    WATCH OUT:    only handles simple types (int, str...); for external data use Pydantic.
    """
    sig = inspect.signature(fn)

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        for name, value in sig.bind(*args, **kwargs).arguments.items():
            expected = fn.__annotations__.get(name)
            if isinstance(expected, type) and not isinstance(value, expected):
                raise TypeError(f"{name} must be {expected.__name__}, not {type(value).__name__}")
        return fn(*args, **kwargs)
    return wrapper


def deprecated(message: str):
    """
    USE WHEN:     a function is about to be removed and you want to warn its callers.
    WHAT IT DOES: emits a DeprecationWarning on every call.
    WATCH OUT:    Python 3.13+: @warnings.deprecated.
    """
    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            warnings.warn(f"{fn.__name__} is deprecated: {message}", DeprecationWarning, stacklevel=2)
            return fn(*args, **kwargs)
        return wrapper
    return decorator


# =============================================================================
# 3. ADVANCED CASES
# =============================================================================
def timed_sync_and_async(fn: Callable) -> Callable:
    """
    USE WHEN:     the same decorator must work on normal functions AND async def.
    WHAT IT DOES: if fn is a coroutine function it builds an async wrapper with await,
                  otherwise a normal wrapper.
    WATCH OUT:    a sync wrapper around an async function would return the coroutine
                  without running it (and measure ~0s).
    """
    if inspect.iscoroutinefunction(fn):
        @functools.wraps(fn)
        async def async_wrapper(*args, **kwargs):
            start = time.perf_counter()
            try:
                return await fn(*args, **kwargs)
            finally:
                print(f"   [async] {fn.__name__}: {time.perf_counter() - start:.3f}s")
        return async_wrapper
    return timed(fn)


def with_or_without_parens(fn: Callable | None = None, *, prefix: str = "[x]"):
    """
    USE WHEN:     you want to allow both @deco and @deco(prefix="...").
    WHAT IT DOES: if it receives the function directly it decorates it, otherwise it returns
                  the decorator (keyword-only parameters after *).
    WATCH OUT:    the decorator's arguments MUST be keyword arguments.
    """
    def decorator(f):
        @functools.wraps(f)
        def wrapper(*a, **kw):
            return f"{prefix} {f(*a, **kw)}"
        return wrapper
    return decorator(fn) if fn else decorator


REGISTRY: dict[str, Callable] = {}


def register(name: str):
    """
    USE WHEN:     plugins, commands, event handlers or routes: you want to register functions
                  by name and call them from configuration/input.
    WHAT IT DOES: stores the function in a dict and returns it UNCHANGED.
    WATCH OUT:    registration happens when the module is imported.
    """
    def decorator(fn):
        REGISTRY[name] = fn
        return fn
    return decorator


def singleton(cls):
    """
    USE WHEN:     a class must have ONE instance only (config, pool, shared client).
    WHAT IT DOES: CLASS decorator: replaces the class with a function that creates the
                  instance the first time (under a lock) and then always returns it.
    WATCH OUT:    often a module-level instance or dependency injection is enough.
    """
    instances: dict = {}
    lock = threading.Lock()

    @functools.wraps(cls)
    def get(*args, **kwargs):
        with lock:
            if cls not in instances:
                instances[cls] = cls(*args, **kwargs)
        return instances[cls]
    return get


# =============================================================================
# 4. OTHER COMMON CASES
# =============================================================================
def with_timeout(seconds: float):
    """
    USE WHEN:     a SYNCHRONOUS function must not block the caller for more than N seconds.
    WHAT IT DOES: runs it in a thread and waits on future.result(timeout); when time is up
                  it raises TimeoutError.
    WATCH OUT:    the thread keeps running in the background (it can't be killed). For async:
                  asyncio.timeout. To really kill it: a process.
    """
    from concurrent.futures import ThreadPoolExecutor
    from concurrent.futures import TimeoutError as FuturesTimeout

    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            pool = ThreadPoolExecutor(1)
            try:
                return pool.submit(fn, *args, **kwargs).result(timeout=seconds)
            except FuturesTimeout:
                raise TimeoutError(f"{fn.__name__} exceeded {seconds}s") from None
            finally:
                pool.shutdown(wait=False)
        return wrapper
    return decorator


def requires_role(role: str):
    """
    USE WHEN:     permission/authentication checks before running a function
                  (like route decorators in web frameworks).
    WHAT IT DOES: reads the user from the first argument and raises PermissionError if they
                  don't have the role.
    WATCH OUT:    on METHODS the user is the second argument: adjust the position
                  (args[1] after self).
    """
    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(user: dict, *args, **kwargs):
            if role not in user.get("roles", []):
                raise PermissionError(f"{user.get('name')} lacks the {role} role")
            return fn(user, *args, **kwargs)
        return wrapper
    return decorator


def inject_connection(factory: Callable[[], Any]):
    """
    USE WHEN:     many functions need the same resource (DB connection, client)
                  opened and closed correctly around the call.
    WHAT IT DOES: opens the resource, passes it as the keyword `conn`, closes it in finally.
    WATCH OUT:    the function's signature must accept `conn`.
    """
    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            conn = factory()
            try:
                return fn(*args, conn=conn, **kwargs)
            finally:
                conn.close()
        return wrapper
    return decorator


def time_all_methods(cls):
    """
    USE WHEN:     applying the same decorator to ALL methods of a class.
    WHAT IT DOES: class decorator: walks the attributes and wraps every public
                  method with timed.
    WATCH OUT:    skips dunders (__init__ etc.) and non-function attributes.
    """
    for name, attr in list(vars(cls).items()):
        if callable(attr) and not name.startswith("_"):
            setattr(cls, name, timed(attr))
    return cls


def decorator_order() -> list[str]:
    """
    USE WHEN:     the question is "in which order are stacked decorators applied/run?".
    WHAT IT DOES: @a above @b above def f  ==  f = a(b(f)). Applied BOTTOM-up;
                  run TOP-down (a enters first and exits last).
    WATCH OUT:    @timed above @retry measures all attempts together; below, each one.
    """
    trace: list[str] = []

    def label(name):
        def deco(fn):
            trace.append(f"apply {name}")

            @functools.wraps(fn)
            def w(*a):
                trace.append(f"enter {name}")
                r = fn(*a)
                trace.append(f"exit {name}")
                return r
            return w
        return deco

    @label("A")
    @label("B")
    def f():
        trace.append("f")
    f()
    return trace


# =============================================================================
# DEMO
# =============================================================================
@timed
def slow(x: int) -> int:
    """Original docstring."""
    time.sleep(0.05)
    return x * 2


@logged
def divide(a: int, b: int) -> float:
    return a / b


@count_calls
def greet(n: str) -> str:
    return f"hi {n}"


state = {"n": 0}


@retry(attempts=3, exceptions=(TimeoutError,))
def flaky() -> str:
    state["n"] += 1
    if state["n"] < 3:
        raise TimeoutError
    return f"ok on attempt {state['n']}"


@rate_limited(10)
def call_api(i: int) -> int:
    return i


@memoize
def fib(n: int) -> int:
    return n if n < 2 else fib(n - 1) + fib(n - 2)


@check_types
def create_user(name: str, age: int) -> str:
    return f"{name} ({age})"


@deprecated("use new_function")
def old() -> str:
    return "old"


@timed_sync_and_async
async def download_async() -> str:
    await asyncio.sleep(0.05)
    return "data"


@with_or_without_parens
def a() -> str:
    return "without parentheses"


@with_or_without_parens(prefix="[!]")
def b() -> str:
    return "with parentheses"


@register("csv")
def export_csv(data: list) -> str:
    return ",".join(map(str, data))


@singleton
class Config:
    def __init__(self) -> None:
        self.values = {"debug": True}


@with_timeout(0.1)
def blocking(s: float) -> str:
    time.sleep(s)
    return "finished"


@requires_role("admin")
def delete_everything(user: dict) -> str:
    return "deleted"


class FakeConn:
    open_count = 0

    def __init__(self) -> None:
        FakeConn.open_count += 1

    def close(self) -> None:
        FakeConn.open_count -= 1


@inject_connection(FakeConn)
def count_orders(customer: str, conn: FakeConn) -> str:
    return f"orders for {customer} (connections open now: {FakeConn.open_count})"


@time_all_methods
class Service:
    def work(self) -> str:
        time.sleep(0.01)
        return "done"


if __name__ == "__main__":
    print("timed:", slow(2), "| name/doc kept:", slow.__name__, slow.__doc__)
    divide(1, 2)
    try:
        divide(1, 0)
    except ZeroDivisionError:
        pass
    greet("a"); greet("b")
    print("count_calls:", greet.calls)
    print("retry:", flaky())
    start = time.perf_counter()
    [call_api(i) for i in range(5)]
    print(f"rate_limited: 5 calls at 10/s in {time.perf_counter() - start:.2f}s")
    print("memoize: fib(80) =", fib(80))
    try:
        create_user("ann", "thirty")
    except TypeError as e:
        print("check_types:", e)
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        old()
        print("deprecated:", w[0].message)
    print("timed_sync_and_async:", asyncio.run(download_async()))
    print("with_or_without_parens:", a(), "|", b())
    print("register:", REGISTRY["csv"]([1, 2, 3]))
    print("singleton:", Config() is Config())
    print("with_timeout:", blocking(0.01), end=" | ")
    try:
        blocking(0.5)
    except TimeoutError as e:
        print(e)
    print("requires_role:", delete_everything({"name": "ann", "roles": ["admin"]}), end=" | ")
    try:
        delete_everything({"name": "bob", "roles": []})
    except PermissionError as e:
        print(e)
    print("inject_connection:", count_orders("ann"), "| after:", FakeConn.open_count)
    print("time_all_methods:", Service().work())
    print("decorator_order:", decorator_order())
