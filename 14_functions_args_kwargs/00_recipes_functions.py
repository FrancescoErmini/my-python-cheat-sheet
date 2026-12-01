"""
FUNCTION RECIPES - *args, **kwargs, unpacking, parameter kinds
==============================================================
Find your case in the index, jump to the function: under the signature you'll find
USE WHEN / WHAT IT DOES / WATCH OUT. Demo: `python 14_functions_args_kwargs/00_recipes_functions.py`

Golden rule: in the def the stars COLLECT, in the call they UNPACK.
Order:       def f(pos_only, /, normal, *args, kw_only, **kwargs)

<!-- INDEX -->
INDEX (use case -> function)

1. COLLECTING ARGUMENTS

  - total()                                the function should accept "as many arguments as you like" of the same kind.
  - create_user()                          besides the required fields you want to accept free-form named options.
  - log()                                  mixing a fixed parameter, a variable number of values and an option (like print).

2. UNPACKING AT CALL TIME

  - unpack_list_and_dict()                 you already have the arguments in a list/tuple and/or a dict (config, JSON, CSV row).
  - merge_dicts_and_lists()                merging configurations (defaults + overrides) or concatenating sequences.

3. CONTROLLING HOW A FUNCTION IS CALLED

  - transfer()                             parameters that are easy to mix up, or boolean flags: you want to FORCE callers to name them.
  - distance()                             the parameter names mean nothing to callers and you want to be free to rename them.
  - mutable_default()                      a parameter has a list/dict/set as its default.

4. FORWARDING ARGUMENTS (wrappers, subclasses, callbacks)

  - forward()                              writing a wrapper/decorator that must work with ANY signature.
  - Child                                  a subclass adds a parameter and must pass the rest to its parent.
  - call_later()                           you must hand a function WITH its arguments to something that calls it later (thread, pool.submit, callback, retry).
  - filter_kwargs()                        you have a big dict (config) and the function only accepts some of its keys.
<!-- /INDEX -->
"""
import functools
import inspect
from collections.abc import Callable
from typing import Any


# =============================================================================
# 1. COLLECTING ARGUMENTS
# =============================================================================
def total(*numbers: float) -> float:
    """
    USE WHEN:     the function should accept "as many arguments as you like" of the same kind.
    WHAT IT DOES: *numbers collects every positional argument into a TUPLE (empty if none).
    WATCH OUT:    callers holding a list must call total(*lst), not total(lst).
    """
    return sum(numbers)


def create_user(name: str, **attributes: Any) -> dict:
    """
    USE WHEN:     besides the required fields you want to accept free-form named options.
    WHAT IT DOES: **attributes collects extra keyword arguments into a DICT and merges them.
    WATCH OUT:    no name checking: a typo (emial=) passes silently.
                  If the options are known, prefer explicit parameters or a dataclass.
    """
    return {"name": name, **attributes}


def log(level: str, *messages: str, sep: str = " ") -> str:
    """
    USE WHEN:     mixing a fixed parameter, a variable number of values and an option (like print).
    WHAT IT DOES: everything AFTER *messages is automatically keyword-only (sep=).
    WATCH OUT:    log("INFO", "a", " ") does NOT set sep: " " ends up in messages.
    """
    return f"[{level}] " + sep.join(messages)


# =============================================================================
# 2. UNPACKING AT CALL TIME
# =============================================================================
def unpack_list_and_dict() -> str:
    """
    USE WHEN:     you already have the arguments in a list/tuple and/or a dict (config, JSON, CSV row).
    WHAT IT DOES: f(*sequence, **mapping) is the same as writing every argument by hand.
    WATCH OUT:    dict keys must be strings and existing parameter names.
    """
    def connect(host, port, *, timeout=5):
        return f"{host}:{port} t={timeout}"
    pos = ("db.local", 5432)
    options = {"timeout": 10}
    return connect(*pos, **options)


def merge_dicts_and_lists() -> tuple:
    """
    USE WHEN:     merging configurations (defaults + overrides) or concatenating sequences.
    WHAT IT DOES: {**a, **b} (the last one wins), [*a, *b]; first, *rest = seq to split.
    WATCH OUT:    SHALLOW copy: nested objects are still shared.
    """
    defaults = {"timeout": 5, "retries": 3}
    overrides = {"timeout": 30}
    config = {**defaults, **overrides}
    first, *rest = [1, 2, 3, 4]
    return config, [*rest, *"ab"], first


# =============================================================================
# 3. CONTROLLING HOW A FUNCTION IS CALLED
# =============================================================================
def transfer(amount: float, *, source: str, target: str, force: bool = False) -> str:
    """
    USE WHEN:     parameters that are easy to mix up, or boolean flags: you want to FORCE callers to name them.
    WHAT IT DOES: a bare * makes everything after it keyword-only: transfer(10, source="A", target="B").
    WATCH OUT:    transfer(10, "A", "B") -> TypeError. That's intended: readable calls.
    """
    return f"{amount} from {source} to {target}" + (" (forced)" if force else "")


def distance(x: float, y: float, /) -> float:
    """
    USE WHEN:     the parameter names mean nothing to callers and you want to be free to rename them.
    WHAT IT DOES: everything before / is positional-only: distance(3, 4) works, distance(x=3, y=4) doesn't.
    WATCH OUT:    it also allows f(a, /, **kw) where kw contains a key "a" without conflict.
    """
    return (x * x + y * y) ** 0.5


def mutable_default(item: Any, items: list | None = None) -> list:
    """
    USE WHEN:     a parameter has a list/dict/set as its default.
    WHAT IT DOES: uses None as the default and creates a fresh object inside the function.
    WATCH OUT:    def f(x, items=[]) creates the list ONCE: it's shared by every call.
    """
    if items is None:
        items = []
    items.append(item)
    return items


# =============================================================================
# 4. FORWARDING ARGUMENTS (wrappers, subclasses, callbacks)
# =============================================================================
def forward(fn: Callable) -> Callable:
    """
    USE WHEN:     writing a wrapper/decorator that must work with ANY signature.
    WHAT IT DOES: collects with (*args, **kwargs) and passes them on unchanged with fn(*args, **kwargs).
    WATCH OUT:    fn(args, kwargs) without stars passes a tuple and a dict as 2 arguments.
    """
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        print(f"  -> {fn.__name__} args={args} kwargs={kwargs}")
        return fn(*args, **kwargs)
    return wrapper


class Base:
    def __init__(self, name: str, *, debug: bool = False):
        self.name, self.debug = name, debug


class Child(Base):
    """
    USE WHEN:     a subclass adds a parameter and must pass the rest to its parent.
    WHAT IT DOES: takes its own parameter and forwards *args, **kwargs to super().__init__.
    WATCH OUT:    you don't have to repeat the parent's signature, but IDEs can no longer see it.
    """
    def __init__(self, *args, colour: str = "red", **kwargs):
        super().__init__(*args, **kwargs)
        self.colour = colour


def call_later(fn: Callable, *args, **kwargs) -> Callable[[], Any]:
    """
    USE WHEN:     you must hand a function WITH its arguments to something that calls it later
                  (thread, pool.submit, callback, retry).
    WHAT IT DOES: returns functools.partial(fn, *args, **kwargs): a function with no arguments.
    WATCH OUT:    Thread(target=f(x)) calls f IMMEDIATELY. Write Thread(target=f, args=(x,)).
    """
    return functools.partial(fn, *args, **kwargs)


def filter_kwargs(fn: Callable, **kwargs) -> Any:
    """
    USE WHEN:     you have a big dict (config) and the function only accepts some of its keys.
    WHAT IT DOES: reads the signature with inspect.signature and passes only existing parameters.
    WATCH OUT:    it hides typos; use it at the edges (config), not as a habit.
    """
    accepted = inspect.signature(fn).parameters
    return fn(**{k: v for k, v in kwargs.items() if k in accepted})


if __name__ == "__main__":
    print("total:", total(), total(1, 2, 3), total(*range(5)))
    print("create_user:", create_user("Ada", age=36, role="admin"))
    print("log:", log("INFO", "start", "ok", sep=" | "))
    print("unpack:", unpack_list_and_dict())
    print("merge:", merge_dicts_and_lists())
    print("transfer:", transfer(10, source="A", target="B", force=True))
    try:
        transfer(10, "A", "B")
    except TypeError as e:
        print("  keyword-only enforced:", e)
    print("distance:", distance(3, 4))
    print("mutable default:", mutable_default(1), mutable_default(2))
    forward(transfer)(5, source="X", target="Y")
    c = Child("pippo", colour="blue", debug=True)
    print("Child:", c.name, c.colour, c.debug)
    print("call_later:", call_later(total, 1, 2)())
    print("filter_kwargs:", filter_kwargs(transfer, amount=1, source="A", target="B", unused=99))
