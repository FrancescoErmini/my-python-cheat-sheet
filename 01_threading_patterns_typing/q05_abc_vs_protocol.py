"""
Q05 - ABC vs Protocol: when would you use each?

ANSWER: ABC = NOMINAL typing: subclasses explicitly inherit; Python refuses to
        instantiate a subclass with unimplemented @abstractmethods (runtime
        check). Can share common code. Use for your own class hierarchies.
        Protocol = STRUCTURAL typing ("duck typing" checked statically by
        mypy/pyright): any class with matching methods fits, no inheritance.
        Use for third-party classes, loose coupling, fakes in tests.
        @runtime_checkable allows isinstance() but only checks method NAMES.
HOOK:   ABC: what you inherit. Protocol: what you can do.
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
class BaseProvider(ABC):
    @abstractmethod
    def generate(self, prompt: str) -> str: ...

    def generate_many(self, prompts: list[str]) -> list[str]:   # shared behavior
        return [self.generate(p) for p in prompts]


class EchoProvider(BaseProvider):
    def generate(self, prompt: str) -> str:
        return prompt.upper()


class Incomplete(BaseProvider):
    pass


# ---- Protocol -------------------------------------------------------------
@runtime_checkable
class AIProvider(Protocol):
    def generate(self, prompt: str) -> str: ...


class FakeProvider:                      # NO inheritance
    def generate(self, prompt: str) -> str:
        return "fixed response"


def answer(provider: AIProvider, q: str) -> str:
    return provider.generate(q)


if __name__ == "__main__":
    print(EchoProvider().generate_many(["a", "b"]))
    try:
        Incomplete()
    except TypeError as e:
        print("ABC refuses:", e)
    try:
        BaseProvider()
    except TypeError as e:
        print("ABC itself:", e)

    print(answer(FakeProvider(), "hi"))
    print("isinstance via runtime_checkable:", isinstance(FakeProvider(), AIProvider))
    print("EchoProvider also satisfies Protocol:", isinstance(EchoProvider(), AIProvider))
