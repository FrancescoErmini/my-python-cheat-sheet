"""
TOPIC: Typing > ABC vs Protocol
QUESTION: ABC vs Protocol: when would you use each?

SUMMARY: ABC = NOMINAL typing: subclasses explicitly inherit; Python refuses to
         instantiate a subclass with unimplemented @abstractmethods (runtime
         check). Can share common code. Use for your own class hierarchies.
         Protocol = STRUCTURAL typing ("duck typing" checked statically by
         mypy/pyright): any class with matching methods fits, no inheritance.
         Use for third-party classes, loose coupling, fakes in tests.
         @runtime_checkable allows isinstance() but only checks method NAMES.
KEY IDEA: ABC: what you inherit. Protocol: what you can do.
KEYWORDS: abc.ABC, abstractmethod, typing.Protocol, structural typing,
          nominal typing, duck typing, runtime_checkable, interface

LEVELS:
  L1 basic      - ABC with abstractmethod (refuses instantiation)
  L2 variant    - Protocol, no inheritance
  L3 production - @runtime_checkable isinstance (names only!), ABC shared behavior
"""
from abc import ABC, abstractmethod
from typing import Protocol, runtime_checkable


# ---- ABC ------------------------------------------------------------------
class BaseRenderer(ABC):
    @abstractmethod
    def render(self, text: str) -> str: ...

    def render_many(self, texts: list[str]) -> list[str]:   # shared behavior
        return [self.render(p) for p in texts]


class UpperRenderer(BaseRenderer):
    def render(self, text: str) -> str:
        return text.upper()


class Incomplete(BaseRenderer):
    pass


# ---- Protocol -------------------------------------------------------------
@runtime_checkable
class Renderer(Protocol):
    def render(self, text: str) -> str: ...


class FakeRenderer:                      # NO inheritance
    def render(self, text: str) -> str:
        return "fixed response"


def answer(provider: Renderer, q: str) -> str:
    return provider.render(q)


if __name__ == "__main__":
    print(UpperRenderer().render_many(["a", "b"]))
    try:
        Incomplete()
    except TypeError as e:
        print("ABC refuses:", e)
    try:
        BaseRenderer()
    except TypeError as e:
        print("ABC itself:", e)

    print(answer(FakeRenderer(), "hi"))
    print("isinstance via runtime_checkable:", isinstance(FakeRenderer(), Renderer))
    print("UpperRenderer also satisfies Protocol:", isinstance(UpperRenderer(), Renderer))
