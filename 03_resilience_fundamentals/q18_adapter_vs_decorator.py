"""
Q18 - Adapter vs Decorator: what is the difference?

ANSWER: Adapter CHANGES the interface: makes an incompatible API look like the
        one your code expects (vendor.complete() -> generate()).
        Decorator KEEPS the interface and ADDS behavior (logging, caching,
        retries, timing) by wrapping an object with the same interface.
        Decorators stack. GoF Decorator != Python @decorator syntax (but the
        @ syntax is the function-level version of the same idea).
HOOK:   Adapter changes the interface; Decorator adds behavior.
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
    def generate(self, prompt: str) -> str: ...


# ---- L1: Adapter -------------------------------------------------------------
class VendorSDK:                               # incompatible third-party API
    def complete(self, text: str, max_tokens: int = 100) -> dict:
        return {"output": text.upper()}


class VendorAdapter:
    def __init__(self, sdk: VendorSDK) -> None:
        self.sdk = sdk

    def generate(self, prompt: str) -> str:    # the interface WE want
        return self.sdk.complete(prompt)["output"]


# ---- L2: GoF Decorators (same interface, extra behavior) ---------------------
class Logged:
    def __init__(self, inner: Provider) -> None:
        self.inner = inner

    def generate(self, prompt: str) -> str:
        print(f"  [log] generate({prompt!r})")
        return self.inner.generate(prompt)


class Cached:
    def __init__(self, inner: Provider) -> None:
        self.inner, self.cache = inner, {}

    def generate(self, prompt: str) -> str:
        if prompt not in self.cache:
            self.cache[prompt] = self.inner.generate(prompt)
        return self.cache[prompt]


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
    print("L1:", VendorAdapter(VendorSDK()).generate("hi"))
    p = Logged(Cached(VendorAdapter(VendorSDK())))
    print("L2:", p.generate("hi"), p.generate("hi"))   # logged twice, computed once
    print("L3:", answer("abc"), answer.__name__)
    print("L3 async:", asyncio.run(answer_async("x")))
