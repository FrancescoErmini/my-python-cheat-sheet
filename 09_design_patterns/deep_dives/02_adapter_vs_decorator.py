"""
TOPIC: Design patterns > Adapter vs Decorator
QUESTION: Adapter vs Decorator: what is the difference?

SUMMARY: Adapter CHANGES the interface: makes an incompatible API look like the
         one your code expects (vendor.complete() -> process()).
         Decorator KEEPS the interface and ADDS behavior (logging, caching,
         retries, timing) by wrapping an object with the same interface.
         Decorators stack. GoF Decorator != Python @decorator syntax (but the
         @ syntax is the function-level version of the same idea).
KEY IDEA: Adapter changes the interface; Decorator adds behavior.
KEYWORDS: adapter pattern, decorator pattern, wrapper, functools.wraps,
          logging decorator, caching decorator, timing decorator, GoF

LEVELS:
  L1 basic      - Adapter class wrapping a vendor SDK
  L2 variant    - GoF Decorator classes stacked (Logged(Cached(Adapter)))
  L3 production - Python @decorators: timing, decorator with args, async-aware
"""
import asyncio
import functools
import inspect
import time
from typing import Protocol


class Provider(Protocol):
    def process(self, text: str) -> str: ...


# ---- L1: Adapter -------------------------------------------------------------
class VendorSDK:                               # incompatible third-party API
    def complete(self, text: str, max_tokens: int = 100) -> dict:
        return {"output": text.upper()}


class VendorAdapter:
    def __init__(self, sdk: VendorSDK) -> None:
        self.sdk = sdk

    def process(self, text: str) -> str:    # the interface WE want
        return self.sdk.complete(text)["output"]


# ---- L2: GoF Decorators (same interface, extra behavior) ---------------------
class Logged:
    def __init__(self, inner: Provider) -> None:
        self.inner = inner

    def process(self, text: str) -> str:
        print(f"  [log] process({text!r})")
        return self.inner.process(text)


class Cached:
    def __init__(self, inner: Provider) -> None:
        self.inner, self.cache = inner, {}

    def process(self, text: str) -> str:
        if text not in self.cache:
            self.cache[text] = self.inner.process(text)
        return self.cache[text]


# ---- L3: Python function decorators -------------------------------------------
def timed(fn):
    @functools.wraps(fn)                       # keep __name__, __doc__
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            return fn(*args, **kwargs)
        finally:
            print(f"  [timed] {fn.__name__} {time.perf_counter() - start:.4f}s")
    return wrapper


def tag(label: str):                           # decorator WITH arguments = factory
    def deco(fn):
        if inspect.iscoroutinefunction(fn):    # async-aware
            @functools.wraps(fn)
            async def awrapper(*a, **kw):
                return f"[{label}] " + await fn(*a, **kw)
            return awrapper

        @functools.wraps(fn)
        def wrapper(*a, **kw):
            return f"[{label}] " + fn(*a, **kw)
        return wrapper
    return deco


@timed
@tag("v1")
def answer(q: str) -> str:
    return q[::-1]


@tag("async")
async def answer_async(q: str) -> str:
    await asyncio.sleep(0)
    return q


if __name__ == "__main__":
    print("L1:", VendorAdapter(VendorSDK()).process("hi"))
    p = Logged(Cached(VendorAdapter(VendorSDK())))
    print("L2:", p.process("hi"), p.process("hi"))   # logged twice, computed once
    print("L3:", answer("abc"), answer.__name__)
    print("L3 async:", asyncio.run(answer_async("x")))
