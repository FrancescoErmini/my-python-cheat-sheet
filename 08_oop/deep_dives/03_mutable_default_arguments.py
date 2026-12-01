"""
TOPIC: OOP > mutable default arguments, late binding
QUESTION: Why are mutable default arguments dangerous?

SUMMARY: Default values are evaluated ONCE, when `def` runs, not at each call.
         A default list/dict is shared across all calls -> state leaks between
         calls (e.g. between users!). Use `None` and create inside, or
         dataclasses.field(default_factory=list).
KEY IDEA: Defaults are created at definition time, not call time.
KEYWORDS: mutable default argument, default list, None sentinel,
          default_factory, __defaults__, shared state bug, late binding closure

LEVELS:
  L1 basic      - bad list default vs None pattern
  L2 variant    - dataclass default_factory; sentinel object when None is valid
  L3 production - related trap: late-binding closures in loops (lambda i=i)
"""
from dataclasses import dataclass, field


# ---- L1 --------------------------------------------------------------------
def bad(msg: str, history: list[str] = []) -> list[str]:
    history.append(msg)
    return history


def good(msg: str, history: list[str] | None = None) -> list[str]:
    if history is None:
        history = []
    history.append(msg)
    return history


# ---- L2 --------------------------------------------------------------------
@dataclass
class Conversation:
    messages: list[str] = field(default_factory=list)   # fresh list per instance


_MISSING = object()                                      # sentinel when None is meaningful


def get_setting(name: str, default=_MISSING):
    settings = {"temperature": None}
    if name in settings:
        return settings[name]
    if default is _MISSING:
        raise KeyError(name)
    return default


if __name__ == "__main__":
    print("L1 bad:", bad("A"), bad("B"), "defaults:", bad.__defaults__)
    print("L1 good:", good("A"), good("B"))

    c1, c2 = Conversation(), Conversation()
    c1.messages.append("hi")
    print("L2 dataclass:", c1.messages, c2.messages)
    print("L2 sentinel:", get_setting("temperature"), get_setting("x", 0.7))

    # ---- L3: late binding ----
    fns = [lambda: i for i in range(3)]
    print("L3 late binding:", [f() for f in fns])        # [2, 2, 2]
    fns = [lambda i=i: i for i in range(3)]              # default captures NOW
    print("L3 fixed:       ", [f() for f in fns])        # [0, 1, 2]
