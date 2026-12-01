"""
TOPIC: OOP > shallow vs deep copy
QUESTION: Shallow copy vs deep copy: what happens to nested lists?

SUMMARY: copy.copy() / list(x) / x[:] / dict.copy() create a NEW outer
         container but SHARE nested objects. copy.deepcopy() recursively copies
         nested mutables (handles cycles via memo). Assignment (b = a) copies
         nothing at all.
KEY IDEA: Shallow shares; deep duplicates.
KEYWORDS: shallow copy, deep copy, copy.copy, copy.deepcopy, nested list,
          aliasing, reference, mutable, __deepcopy__, [[0]*3]*3 trap

LEVELS:
  L1 basic      - assignment vs shallow vs deep on nested list
  L2 variant    - the [[0]*3]*3 trap, dict of lists
  L3 production - custom __copy__/__deepcopy__, immutability as alternative
"""
import copy
from dataclasses import dataclass, field, replace

if __name__ == "__main__":
    # ---- L1 ----
    original = [[1, 2], [3, 4]]
    alias = original
    shallow = copy.copy(original)          # same as original[:] or list(original)
    deep = copy.deepcopy(original)
    original[0].append(99)
    print("L1 alias:  ", alias)            # [[1, 2, 99], [3, 4]]
    print("L1 shallow:", shallow)          # [[1, 2, 99], [3, 4]]  <- shared inner list
    print("L1 deep:   ", deep)             # [[1, 2], [3, 4]]
    print("L1 shallow[0] is original[0]:", shallow[0] is original[0])

    # ---- L2: the grid trap ----
    bad = [[0] * 3] * 3                    # 3 references to ONE row
    bad[0][0] = 1
    good = [[0] * 3 for _ in range(3)]
    good[0][0] = 1
    print("L2 bad grid: ", bad)
    print("L2 good grid:", good)
    cfg = {"models": ["gemini"]}
    c2 = cfg.copy()
    c2["models"].append("openai")
    print("L2 dict.copy shares lists:", cfg)

    # ---- L3: custom deepcopy + immutability ----
    class Client:
        def __init__(self) -> None:
            self.history: list[str] = []
            self.connection = object()     # e.g. socket: must NOT be copied

        def __deepcopy__(self, memo):
            new = Client.__new__(Client)
            new.history = copy.deepcopy(self.history, memo)
            new.connection = self.connection   # share the resource
            return new

    c = Client()
    c.history.append("hi")
    d = copy.deepcopy(c)
    d.history.append("bye")
    print("L3 custom deepcopy:", c.history, d.history, "conn shared:", c.connection is d.connection)

    @dataclass(frozen=True)
    class Settings:
        model: str
        stops: tuple[str, ...] = ()        # immutable -> safe to share
        tags: list[str] = field(default_factory=list)

    s1 = Settings("gpt")
    s2 = replace(s1, model="gemini")       # copy-with-changes for frozen dataclasses
    print("L3 frozen replace:", s1, s2)
