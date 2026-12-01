"""
EXTRA - Mini async AI Gateway: all patterns together (likely live-coding task)

ANSWER: Contract (Protocol) -> Adapters per vendor -> Registry/Factory ->
        Decorators stacked around the provider: Cache (singleflight) ->
        RateLimit (semaphore) -> CircuitBreaker -> Retry -> Adapter.
        Strategy routes requests; DI wires it in a composition root.
HOOK:   Adapter adapts, Strategy selects, Factory creates, DI injects,
        Decorators add cross-cutting behavior.
KEYWORDS: AI gateway, LLM gateway, multi-provider, fallback, routing,
          async decorator, retry, circuit breaker, semaphore, cache,
          singleflight, composition root, design patterns together

LEVELS:
  L1 basic      - Protocol + 2 async adapters + registry
  L2 variant    - decorators: Logging, Retry, Concurrency limit, Cache
  L3 production - CircuitBreaker + fallback chain + routing strategy, all composed
"""
import asyncio
import random
import time
from collections.abc import Awaitable, Callable
from typing import Protocol


# ========================= L1: contract + adapters + registry ====================
class LLM(Protocol):
    async def generate(self, prompt: str) -> str: ...


class VendorA:                                     # fake SDK: flaky
    async def complete(self, text: str) -> dict:
        await asyncio.sleep(0.02)
        if random.random() < 0.3:
            raise TimeoutError("vendor A timeout")
        return {"output": f"A:{text}"}


class VendorB:                                     # fake SDK: always down
    async def chat(self, messages: list[dict]) -> str:
        raise ConnectionError("vendor B down")


class AdapterA:
    def __init__(self, sdk: VendorA) -> None:
        self.sdk = sdk

    async def generate(self, prompt: str) -> str:
        return (await self.sdk.complete(prompt))["output"]


class AdapterB:
    def __init__(self, sdk: VendorB) -> None:
        self.sdk = sdk

    async def generate(self, prompt: str) -> str:
        return await self.sdk.chat([{"role": "user", "content": prompt}])


class EchoLLM:                                     # local fallback / tests
    async def generate(self, prompt: str) -> str:
        return f"echo:{prompt}"


REGISTRY: dict[str, Callable[[], LLM]] = {
    "a": lambda: AdapterA(VendorA()),
    "b": lambda: AdapterB(VendorB()),
    "echo": EchoLLM,
}


# ========================= L2: decorators (same interface) =======================
class Logged:
    def __init__(self, inner: LLM, name: str) -> None:
        self.inner, self.name = inner, name

    async def generate(self, prompt: str) -> str:
        t = time.perf_counter()
        try:
            return await self.inner.generate(prompt)
        finally:
            print(f"    [{self.name}] {1000 * (time.perf_counter() - t):.0f}ms")


class Retry:
    def __init__(self, inner: LLM, attempts: int = 3, base: float = 0.01) -> None:
        self.inner, self.attempts, self.base = inner, attempts, base

    async def generate(self, prompt: str) -> str:
        for i in range(self.attempts):
            try:
                return await self.inner.generate(prompt)
            except (TimeoutError, ConnectionError):
                if i == self.attempts - 1:
                    raise
                await asyncio.sleep(random.uniform(0, self.base * 2 ** i))
        raise AssertionError("unreachable")


class Limited:
    def __init__(self, inner: LLM, max_concurrency: int) -> None:
        self.inner, self.sem = inner, asyncio.Semaphore(max_concurrency)

    async def generate(self, prompt: str) -> str:
        async with self.sem:
            return await self.inner.generate(prompt)


class Cached:                                      # cache + singleflight
    def __init__(self, inner: LLM) -> None:
        self.inner = inner
        self.cache: dict[str, str] = {}
        self.pending: dict[str, asyncio.Task] = {}

    async def generate(self, prompt: str) -> str:
        if prompt in self.cache:
            return self.cache[prompt]
        if prompt not in self.pending:
            async def load() -> str:
                try:
                    self.cache[prompt] = await self.inner.generate(prompt)
                    return self.cache[prompt]
                finally:
                    self.pending.pop(prompt, None)
            self.pending[prompt] = asyncio.create_task(load())
        return await asyncio.shield(self.pending[prompt])


# ========================= L3: breaker + fallback + routing ======================
class CircuitOpen(Exception):
    pass


class Breaker:
    def __init__(self, inner: LLM, threshold: int = 2, cooldown: float = 1.0) -> None:
        self.inner, self.threshold, self.cooldown = inner, threshold, cooldown
        self.failures, self.opened_at = 0, None

    async def generate(self, prompt: str) -> str:
        if self.opened_at and time.monotonic() - self.opened_at < self.cooldown:
            raise CircuitOpen("open")
        try:
            out = await self.inner.generate(prompt)
        except (TimeoutError, ConnectionError):
            self.failures += 1
            if self.failures >= self.threshold:
                self.opened_at = time.monotonic()
            raise
        self.failures, self.opened_at = 0, None
        return out


class Fallback:
    def __init__(self, chain: list[LLM]) -> None:
        self.chain = chain

    async def generate(self, prompt: str) -> str:
        last: Exception | None = None
        for llm in self.chain:
            try:
                return await llm.generate(prompt)
            except (TimeoutError, ConnectionError, CircuitOpen) as e:
                last = e
        raise RuntimeError(f"all providers failed: {last}")


def build_provider(name: str) -> LLM:              # composition of decorators
    return Breaker(Retry(Logged(REGISTRY[name](), name)))


class Gateway:
    def __init__(self, routes: dict[str, LLM], strategy: Callable[[str], str],
                 max_concurrency: int = 5) -> None:
        self.routes = {k: Limited(Cached(v), max_concurrency) for k, v in routes.items()}
        self.strategy = strategy

    async def ask(self, prompt: str) -> str:
        return await self.routes[self.strategy(prompt)].generate(prompt)


def by_length(prompt: str) -> str:                 # routing strategy
    return "premium" if len(prompt) > 20 else "cheap"


if __name__ == "__main__":
    random.seed(1)

    async def main():
        print("L1:", await REGISTRY["echo"]().generate("hi"))
        gw = Gateway(
            routes={
                "cheap": Fallback([build_provider("a"), EchoLLM()]),
                "premium": Fallback([build_provider("b"), build_provider("a"), EchoLLM()]),
            },
            strategy=by_length,
        )
        prompts = ["hello"] * 5 + ["a much longer premium prompt"] * 2 + ["bye"]
        answers = await asyncio.gather(*(gw.ask(p) for p in prompts))
        for p, a in zip(prompts, answers):
            print(f"  {p[:20]:<20} -> {a}")
    asyncio.run(main())
