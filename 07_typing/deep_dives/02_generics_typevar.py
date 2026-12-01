"""
TOPIC: Typing > Generic and TypeVar
QUESTION: How do you implement a type-safe generic cache?

SUMMARY: T = TypeVar("T"); class Cache(Generic[T]). set(key, value: T),
         get(key) -> T | None. Cache[int] only accepts ints for the type checker.
         Python 3.12+ syntax: class Cache[T]: ...
KEY IDEA: Generics preserve type information; TypeVar links input and output types.
KEYWORDS: Generic, TypeVar, generic class, type-safe cache, mypy, pyright,
          PEP 695, bounded TypeVar, Repository[T]

LEVELS:
  L1 basic      - Cache(Generic[T])
  L2 variant    - Repository(Generic[K, T]), generic function first(list[T]) -> T
  L3 production - constrained TypeVar (str, bytes); Python 3.12 syntax: class Cache[T]: ...
"""
from typing import Generic, TypeVar

T = TypeVar("T")
K = TypeVar("K")


class Cache(Generic[T]):
    def __init__(self) -> None:
        self._data: dict[str, T] = {}

    def set(self, key: str, value: T) -> None:
        self._data[key] = value

    def get(self, key: str) -> T | None:
        return self._data.get(key)


class Repository(Generic[K, T]):                 # two type parameters
    def __init__(self) -> None:
        self._items: dict[K, T] = {}

    def add(self, key: K, item: T) -> None:
        self._items[key] = item

    def get(self, key: K) -> T:
        return self._items[key]


def first(items: list[T]) -> T:                  # generic function: output type = input elem type
    return items[0]


# Bounded TypeVar: only types with .__len__ ... (example with str/bytes constraint)
S = TypeVar("S", str, bytes)


def concat(a: S, b: S) -> S:
    return a + b


if __name__ == "__main__":
    tokens = Cache[int]()
    tokens.set("gpt", 42)
    v = tokens.get("gpt")            # type checker: int | None
    print("cached:", v)
    # tokens.set("gpt", "42")        # mypy: incompatible type "str"; expected "int"
    repo: Repository[int, str] = Repository()
    repo.add(1, "alice")
    print(repo.get(1), first([1, 2, 3]), concat("a", "b"))
