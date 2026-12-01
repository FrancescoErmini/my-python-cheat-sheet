"""
OOP RECIPES - which object-oriented tool for which case
=======================================================
Find your case in the index, jump to the class/function: under it you'll find
USE WHEN / WHAT IT DOES / WATCH OUT. Demo: `python 08_oop/00_recipes_oop.py`

<!-- INDEX -->
INDEX (use case -> function)

1. MODELLING DATA

  - Product                                a class mostly exists to hold data. -> @dataclass
  - Point                                  immutable data to use as dict keys or in sets. -> frozen=True
  - Status                                 a value can only be one of a fixed set (states, roles). -> Enum
  - Measurement                            millions of small objects and you want less memory. -> slots=True

2. METHODS AND ATTRIBUTES

  - Account                                choosing between an instance method, @classmethod, @staticmethod and @property.
  - Version                                objects to compare/sort (sorted, <, ==) or print nicely.
  - Cart                                   your class should behave like a container (len, for, in, []).

3. INHERITANCE AND COMPOSITION

  - Exporter                               several classes share a fixed outline and only some steps change; you want to PREVENT instantiating incomplete classes. -> ABC + template method
  - Shop                                   a class "uses" others (has-a catalogue, has-an exporter) instead of "being" one of them. -> COMPOSITION
  - LoggingMixin                           a small reusable behaviour to add to several unrelated classes. -> MIXIN

4. CLASSIC PITFALLS

  - safe_copy()                            you need to modify a copy of a nested structure without touching the original. -> copy.deepcopy
  - add_message()                          an optional parameter is a list/dict. -> default None
<!-- /INDEX -->
"""
import copy
from abc import ABC, abstractmethod
from dataclasses import dataclass, field, replace
from enum import Enum
from functools import cached_property, total_ordering


# =============================================================================
# 1. MODELLING DATA
# =============================================================================
@dataclass
class Product:
    """
    USE WHEN:     a class mostly exists to hold data.                -> @dataclass
    WHAT IT DOES: generates __init__, __repr__, __eq__; default_factory for lists/dicts.
    WATCH OUT:    it does NOT validate types at runtime (for external data: Pydantic).
                  Never `tags: list = []` -> field(default_factory=list).
    """
    name: str
    price: float
    tags: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:          # optional manual validation
        if self.price < 0:
            raise ValueError("negative price")


@dataclass(frozen=True)
class Point:
    """
    USE WHEN:     immutable data to use as dict keys or in sets.     -> frozen=True
    WHAT IT DOES: prevents changes; makes the object hashable; replace() for modified copies.
    WATCH OUT:    mutable fields inside (lists) can still change: use tuples.
    """
    x: float
    y: float


class Status(Enum):
    """
    USE WHEN:     a value can only be one of a fixed set (states, roles).   -> Enum
    WHAT IT DOES: named constants, comparable with `is`, iterable.
    WATCH OUT:    Status("active") converts from a value; Status["ACTIVE"] from a name.
    """
    ACTIVE = "active"
    SUSPENDED = "suspended"


@dataclass(slots=True)
class Measurement:
    """
    USE WHEN:     millions of small objects and you want less memory.  -> slots=True
    WHAT IT DOES: no per-instance __dict__: less RAM, faster attribute access.
    WATCH OUT:    you can't add attributes that weren't declared.
    """
    value: float
    unit: str


# =============================================================================
# 2. METHODS AND ATTRIBUTES
# =============================================================================
class Account:
    """
    USE WHEN:     choosing between an instance method, @classmethod, @staticmethod
                  and @property.
    WHAT IT DOES: instance (self) = uses state; classmethod (cls) = alternative
                  constructors; staticmethod = stateless utility; property = computed /
                  validated attribute; cached_property = computed once.
    WATCH OUT:    a classmethod that calls cls(...) also works for subclasses.
    """
    rate = 0.02                                    # class attribute (shared)

    def __init__(self, owner: str, balance: float = 0) -> None:
        self.owner = owner
        self._balance = balance

    def deposit(self, x: float) -> None:           # instance method
        self.balance = self._balance + x

    @classmethod
    def from_string(cls, s: str) -> "Account":     # alternative constructor
        name, balance = s.split(":")
        return cls(name, float(balance))

    @staticmethod
    def is_valid_iban(iban: str) -> bool:          # utility
        return iban.startswith("IT") and len(iban) == 27

    @property
    def balance(self) -> float:
        return self._balance

    @balance.setter
    def balance(self, v: float) -> None:
        if v < 0:
            raise ValueError("negative balance")
        self._balance = v

    @cached_property
    def expensive_report(self) -> str:
        return f"report for {self.owner}"


@total_ordering
class Version:
    """
    USE WHEN:     objects to compare/sort (sorted, <, ==) or print nicely.
    WHAT IT DOES: __eq__ + __lt__ (total_ordering generates the rest), a __hash__ consistent
                  with __eq__, __repr__ for debugging, __str__ for users.
    WATCH OUT:    if you define __eq__ you must define __hash__ (or the object isn't hashable).
    """

    def __init__(self, s: str) -> None:
        self.parts = tuple(int(p) for p in s.split("."))

    def __eq__(self, o) -> bool:
        return isinstance(o, Version) and self.parts == o.parts

    def __lt__(self, o: "Version") -> bool:
        return self.parts < o.parts

    def __hash__(self) -> int:
        return hash(self.parts)

    def __repr__(self) -> str:
        return f"Version('{'.'.join(map(str, self.parts))}')"


class Cart:
    """
    USE WHEN:     your class should behave like a container (len, for, in, []).
    WHAT IT DOES: implements __len__, __iter__, __contains__, __getitem__.
    WATCH OUT:    "dunder" methods are called by Python; don't call them directly.
    """

    def __init__(self) -> None:
        self._items: list[Product] = []

    def add(self, p: Product) -> None:
        self._items.append(p)

    def __len__(self) -> int:
        return len(self._items)

    def __iter__(self):
        return iter(self._items)

    def __contains__(self, name: str) -> bool:
        return any(p.name == name for p in self._items)

    def __getitem__(self, i: int) -> Product:
        return self._items[i]


# =============================================================================
# 3. INHERITANCE AND COMPOSITION
# =============================================================================
class Exporter(ABC):
    """
    USE WHEN:     several classes share a fixed outline and only some steps change;
                  you want to PREVENT instantiating incomplete classes.  -> ABC + template method
    WHAT IT DOES: export() defines the skeleton; format_row() is an @abstractmethod.
    WATCH OUT:    for contracts without inheritance use typing.Protocol (07_typing).
    """

    def export(self, rows: list[dict]) -> str:
        return self.header() + "\n".join(self.format_row(r) for r in rows)

    def header(self) -> str:
        return ""

    @abstractmethod
    def format_row(self, row: dict) -> str: ...


class CsvExporter(Exporter):
    def header(self) -> str:
        return "name,price\n"

    def format_row(self, row: dict) -> str:
        return f"{row['name']},{row['price']}"


class Shop:
    """
    USE WHEN:     a class "uses" others (has-a catalogue, has-an exporter) instead
                  of "being" one of them.                       -> COMPOSITION
    WHAT IT DOES: receives its components in the constructor and delegates; components
                  can be swapped without new subclasses.
    WATCH OUT:    prefer composition; inherit only when "is-a" holds and the
                  subtype is truly substitutable (Liskov).
    """

    def __init__(self, exporter: Exporter) -> None:
        self.exporter = exporter
        self.catalogue: list[dict] = []

    def report(self) -> str:
        return self.exporter.export(self.catalogue)


class Base:
    def greet(self) -> str:
        return "base"


class LoggingMixin:
    """
    USE WHEN:     a small reusable behaviour to add to several unrelated
                  classes.                                         -> MIXIN
    WHAT IT DOES: a class with no state of its own, combined via multiple inheritance;
                  super() follows the MRO (Class.__mro__).
    WATCH OUT:    put mixins BEFORE the base class: class X(Mixin, Base).
    """

    def greet(self) -> str:
        return f"[log] {super().greet()}"


class Service(LoggingMixin, Base):
    pass


# =============================================================================
# 4. CLASSIC PITFALLS
# =============================================================================
def safe_copy(data: dict) -> tuple[dict, dict]:
    """
    USE WHEN:     you need to modify a copy of a nested structure without touching
                  the original.                                  -> copy.deepcopy
    WHAT IT DOES: returns (shallow, deep): the shallow copy shares inner lists,
                  the deep copy duplicates them.
    WATCH OUT:    dict.copy(), list(x), x[:] are SHALLOW.
    """
    return copy.copy(data), copy.deepcopy(data)


def add_message(msg: str, history: list[str] | None = None) -> list[str]:
    """
    USE WHEN:     an optional parameter is a list/dict.             -> default None
    WHAT IT DOES: creates a new list on every call if none is passed.
    WATCH OUT:    `history: list = []` is created ONCE, when the function is defined,
                  and shared by every call.
    """
    if history is None:
        history = []
    history.append(msg)
    return history


# =============================================================================
# DEMO
# =============================================================================
if __name__ == "__main__":
    p = Product("pen", 1.5)
    print("dataclass:", p, "| equal:", p == Product("pen", 1.5))
    pt = Point(1, 2)
    print("frozen:", {pt: "ok"}, replace(pt, x=9))
    print("Enum:", Status("active"), [s.value for s in Status])
    print("slots: has __dict__?", hasattr(Measurement(1, "kg"), "__dict__"))
    a = Account.from_string("ann:100")
    a.deposit(50)
    print("Account:", a.balance, Account.is_valid_iban("IT" + "0" * 25), a.expensive_report)
    try:
        a.balance = -1
    except ValueError as e:
        print("property setter:", e)
    print("ordering:", sorted([Version("1.10.0"), Version("1.2.0"), Version("1.9.9")]))
    cart = Cart()
    cart.add(p)
    print("container:", len(cart), "pen" in cart, cart[0].name, [x.name for x in cart])
    s = Shop(CsvExporter())
    s.catalogue.append({"name": "pen", "price": 1.5})
    print("composition + template method:\n" + s.report())
    print("mixin:", Service().greet(), [k.__name__ for k in Service.__mro__])
    orig = {"a": [1]}
    sh, dp = safe_copy(orig)
    orig["a"].append(2)
    print("copy: shallow", sh, "deep", dp)
    print("default None:", add_message("a"), add_message("b"))
