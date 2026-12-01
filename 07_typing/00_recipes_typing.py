"""
TYPING RECIPES - how to annotate the common cases
=================================================
Find your case in the index, jump to the function: under it you'll find
USE WHEN / WHAT IT DOES / WATCH OUT. Demo: `python 07_typing/00_recipes_typing.py`
Annotations are checked by mypy/pyright, NOT by Python at runtime.

<!-- INDEX -->
INDEX (use case -> function)

1. BASICS

  - find_user()                            a function may return a value OR nothing.
  - set_level()                            a parameter only accepts a few specific string/number values.
  - User                                   a dict with fixed keys (JSON from an API) and you want to type each key.
  - Coordinate                             a lightweight immutable tuple with named fields.
  - load()                                 two values share a base type but mean different things (UserId vs OrderId) and you don't want to mix them up.

2. FUNCTIONS AND CALLBACKS

  - apply()                                a parameter is a function (callback, strategy, handler).
  - numbers()                              annotating a generator.
  - parse()                                the return type depends on the argument's type.

3. GENERICS AND CONTRACTS

  - first()                                a function works on any type but the output has the SAME type as the input. -> TypeVar
  - Cache                                  a reusable container class for different types. -> Generic
  - Saveable                               you want an interface WITHOUT forcing inheritance (duck typing checked by the type checker): dependencies, fakes in tests. -> Protocol
  - is_list_of_str()                       you write a check function and want the checker to "understand" the type after the if. -> TypeGuard
  - normalize()                            you accept "anything" but want to stay type-safe.
  - async run()                            typing functions that accept/return coroutines.
<!-- /INDEX -->
"""
from collections.abc import Awaitable, Callable, Iterable, Iterator, Mapping, Sequence
from typing import (Any, Generic, Literal, NamedTuple, NewType, Optional, Protocol, TypedDict,
                    TypeGuard, TypeVar, overload, runtime_checkable)

T = TypeVar("T")
K = TypeVar("K")
V = TypeVar("V")


# =============================================================================
# 1. BASICS
# =============================================================================
def find_user(id: int, users: Mapping[int, str]) -> str | None:
    """
    USE WHEN:     a function may return a value OR nothing.
    WHAT IT DOES: `X | None` (3.10+) = Optional[X]; the caller has to handle None.
    WATCH OUT:    Mapping/Sequence/Iterable for parameters (accept more),
                  concrete types (dict, list) for return values.
    """
    return users.get(id)


def set_level(level: Literal["debug", "info", "error"]) -> str:
    """
    USE WHEN:     a parameter only accepts a few specific string/number values.
    WHAT IT DOES: Literal[...]: the type checker flags values that aren't allowed.
    WATCH OUT:    for richer sets or values with behaviour use an Enum.
    """
    return level.upper()


class User(TypedDict):
    """
    USE WHEN:     a dict with fixed keys (JSON from an API) and you want to type each key.
    WHAT IT DOES: TypedDict: a plain dict at runtime, the checker knows the keys.
    WATCH OUT:    no runtime validation (for that: Pydantic).
    """
    id: int
    name: str


class Coordinate(NamedTuple):
    """
    USE WHEN:     a lightweight immutable tuple with named fields.
    WHAT IT DOES: access by name (c.lat) and by index/unpacking.
    WATCH OUT:    modern alternative: @dataclass(frozen=True).
    """
    lat: float
    lon: float


UserId = NewType("UserId", int)


def load(uid: UserId) -> str:
    """
    USE WHEN:     two values share a base type but mean different things
                  (UserId vs OrderId) and you don't want to mix them up.
    WHAT IT DOES: NewType creates a distinct type for the checker, zero runtime cost.
    WATCH OUT:    load(5) is an error for mypy, load(UserId(5)) isn't.
    """
    return f"user {uid}"


# =============================================================================
# 2. FUNCTIONS AND CALLBACKS
# =============================================================================
def apply(fn: Callable[[int], str], values: Iterable[int]) -> list[str]:
    """
    USE WHEN:     a parameter is a function (callback, strategy, handler).
    WHAT IT DOES: Callable[[arg1, arg2], return_type].
    WATCH OUT:    for a coroutine: Callable[[int], Awaitable[str]].
    """
    return [fn(v) for v in values]


def numbers(n: int) -> Iterator[int]:
    """
    USE WHEN:     annotating a generator.
    WHAT IT DOES: Iterator[T] (or Generator[YieldT, SendT, ReturnT] if you use send/return).
    WATCH OUT:    for an async generator: AsyncIterator[T].
    """
    yield from range(n)


@overload
def parse(x: str) -> int: ...
@overload
def parse(x: bytes) -> str: ...
def parse(x):
    """
    USE WHEN:     the return type depends on the argument's type.
    WHAT IT DOES: @overload declares the combinations; the last def is the implementation.
    WATCH OUT:    the @overload versions are never executed.
    """
    return int(x) if isinstance(x, str) else x.decode()


# =============================================================================
# 3. GENERICS AND CONTRACTS
# =============================================================================
def first(items: Sequence[T]) -> T:
    """
    USE WHEN:     a function works on any type but the output has the SAME type
                  as the input.                                 -> TypeVar
    WHAT IT DOES: first([1, 2]) is int, first(["a"]) is str for the checker.
    WATCH OUT:    with Any you'd lose that information. Python 3.12+: def first[T](...).
    """
    return items[0]


class Cache(Generic[K, V]):
    """
    USE WHEN:     a reusable container class for different types.   -> Generic
    WHAT IT DOES: Cache[str, int]() only accepts str keys and int values.
    WATCH OUT:    Python 3.12+: class Cache[K, V]: ...
    """

    def __init__(self) -> None:
        self._d: dict[K, V] = {}

    def set(self, k: K, v: V) -> None:
        self._d[k] = v

    def get(self, k: K) -> V | None:
        return self._d.get(k)


@runtime_checkable
class Saveable(Protocol):
    """
    USE WHEN:     you want an interface WITHOUT forcing inheritance (duck typing checked
                  by the type checker): dependencies, fakes in tests.   -> Protocol
    WHAT IT DOES: any class with a save(str) -> None method is Saveable.
    WATCH OUT:    @runtime_checkable enables isinstance but only checks method NAMES,
                  not signatures.
    """

    def save(self, data: str) -> None: ...


def is_list_of_str(x: list[Any]) -> TypeGuard[list[str]]:
    """
    USE WHEN:     you write a check function and want the checker to "understand"
                  the type after the if.                           -> TypeGuard
    WHAT IT DOES: if it returns True, x is treated as list[str].
    WATCH OUT:    for simple checks isinstance is enough (automatic narrowing).
    """
    return all(isinstance(v, str) for v in x)


def normalize(value: object) -> str:
    """
    USE WHEN:     you accept "anything" but want to stay type-safe.
    WHAT IT DOES: `object` forces you to narrow with isinstance before using it;
                  `Any` turns checking off (avoid it).
    WATCH OUT:    Any spreads and hides bugs.
    """
    if isinstance(value, str):
        return value.strip()
    return str(value)


async def run(fn: Callable[[], Awaitable[T]]) -> T:
    """
    USE WHEN:     typing functions that accept/return coroutines.
    WHAT IT DOES: Awaitable[T] means "something you can await that returns T".
    WATCH OUT:    an `async def f() -> int` has type Callable[[], Coroutine[Any, Any, int]].
    """
    return await fn()


if __name__ == "__main__":
    import asyncio
    print("Optional:", find_user(1, {1: "ann"}), find_user(2, {}))
    print("Literal:", set_level("info"))
    u: User = {"id": 1, "name": "ann"}
    print("TypedDict:", u, "| NamedTuple:", Coordinate(45.4, 9.2).lat)
    print("NewType:", load(UserId(5)))
    print("Callable:", apply(str, [1, 2]), "| Iterator:", list(numbers(3)))
    print("overload:", parse("42"), parse(b"ok"))
    print("TypeVar:", first([1, 2]), first("abc"))
    c: Cache[str, int] = Cache()
    c.set("a", 1)
    print("Generic:", c.get("a"))

    class FakeFile:
        def save(self, data: str) -> None:
            pass
    print("Protocol:", isinstance(FakeFile(), Saveable))
    print("TypeGuard:", is_list_of_str(["a", "b"]), is_list_of_str(["a", 1]))
    print("object:", normalize("  x "), normalize(3))

    async def f() -> int:
        return 7
    print("Awaitable:", asyncio.run(run(f)))
