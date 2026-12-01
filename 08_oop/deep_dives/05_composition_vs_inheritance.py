"""
TOPIC: OOP > composition vs inheritance, mixins
QUESTION: Composition vs inheritance: why prefer composition?

SUMMARY: Inheritance = IS-A: tight coupling to the parent, deep hierarchies,
         subclass explosion (CachedLoggedHttp, CachedFile, ...). Must
         respect Liskov substitution. Composition = HAS-A: build objects from
         independent, swappable parts injected at construction -> flexible,
         testable, combinations without new classes.
KEY IDEA: Inheritance = is-a. Composition = has-a. Favor composition over inheritance.
KEYWORDS: composition over inheritance, has-a, is-a, Liskov substitution,
          mixin, delegation, class explosion, super()

LEVELS:
  L1 basic      - inheritance version vs composition version
  L2 variant    - class explosion problem solved by composing parts
  L3 production - when inheritance IS fine: ABC base w/ template method, mixins, super()
"""
from abc import ABC, abstractmethod
from typing import Protocol


# ---- L1: inheritance ---------------------------------------------------------
class HttpSource:
    def load(self, p: str) -> str:
        return f"http({p})"


class CachedHttpSource(HttpSource):           # is-a: tied to HTTP forever
    def __init__(self) -> None:
        self.cache: dict[str, str] = {}

    def load(self, p: str) -> str:
        if p not in self.cache:
            self.cache[p] = super().load(p)
        return self.cache[p]


# ---- L1/L2: composition --------------------------------------------------------
class Provider(Protocol):
    def load(self, p: str) -> str: ...


class Cache(Protocol):
    def get(self, k: str) -> str | None: ...
    def set(self, k: str, v: str) -> None: ...


class DictCache:
    def __init__(self) -> None:
        self.d: dict[str, str] = {}

    def get(self, k: str) -> str | None:
        return self.d.get(k)

    def set(self, k: str, v: str) -> None:
        self.d[k] = v


class FileSource:
    def load(self, p: str) -> str:
        return f"file({p})"


class Assistant:                                   # has-a provider, has-a cache
    def __init__(self, provider: Provider, cache: Cache | None = None) -> None:
        self.provider, self.cache = provider, cache

    def ask(self, p: str) -> str:
        if self.cache and (hit := self.cache.get(p)) is not None:
            return hit
        out = self.provider.load(p)
        if self.cache:
            self.cache.set(p, out)
        return out


# ---- L3: legit inheritance - template method + mixin ----------------------------
class BaseTool(ABC):
    def __call__(self, arg: str) -> str:          # template method: fixed skeleton
        self.validate(arg)
        return self.execute(arg)

    def validate(self, arg: str) -> None:
        if not arg:
            raise ValueError("empty input")

    @abstractmethod
    def execute(self, arg: str) -> str: ...


class ReprMixin:                                   # small reusable behavior
    def __repr__(self) -> str:
        return f"{type(self).__name__}({vars(self)})"


class SearchTool(ReprMixin, BaseTool):
    def __init__(self) -> None:
        self.index = "docs"

    def execute(self, arg: str) -> str:
        return f"results for {arg}"


if __name__ == "__main__":
    print("L1 inheritance:", CachedHttpSource().load("hi"))
    for provider in (HttpSource(), FileSource()):           # any combo, zero new classes
        print("L2 composition:", Assistant(provider, DictCache()).ask("hi"))
    t = SearchTool()
    print("L3 template method:", t("python"), t, "MRO:", [c.__name__ for c in SearchTool.__mro__])
