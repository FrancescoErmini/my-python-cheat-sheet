"""
TOPIC: Typing > Any vs object, narrowing, TypeGuard
QUESTION: What is the difference between Any and object?

SUMMARY: Any switches OFF static checking: every operation is allowed (escape
         hatch, bugs slip through). object accepts any value too, but the checker
         only allows operations valid on ALL objects -> you must NARROW
         (isinstance) before using type-specific methods.
KEY IDEA: Any bypasses checks; object requires proof.
KEYWORDS: typing.Any, object, type narrowing, isinstance, TypeGuard,
          static typing, mypy, escape hatch

LEVELS:
  L1 basic      - object requires isinstance narrowing
  L2 variant    - Any lets a runtime crash through
  L3 production - TypeGuard for custom narrowing functions
"""
from typing import Any, TypeGuard


def normalize(value: object) -> str:
    # value.strip()                 # mypy error: "object" has no attribute "strip"
    if isinstance(value, str):      # narrowing -> now it's str
        return value.strip()
    if isinstance(value, (int, float)):
        return str(value)
    raise TypeError(f"unsupported {type(value).__name__}")


def unsafe(value: Any) -> str:
    return value.strip()            # checker is silent; crashes at runtime for int


def is_str_list(val: list[object]) -> TypeGuard[list[str]]:
    return all(isinstance(x, str) for x in val)


def join_all(val: list[object]) -> str:
    if is_str_list(val):            # checker now knows list[str]
        return ",".join(val)
    return "not all strings"


if __name__ == "__main__":
    print(repr(normalize("  hi ")), repr(normalize(3)))
    try:
        unsafe(3)
    except AttributeError as e:
        print("Any let this through:", e)
    print("L3 TypeGuard:", join_all(["a", "b"]), "|", join_all(["a", 1]))
