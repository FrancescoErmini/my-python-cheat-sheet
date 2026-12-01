"""
TOPIC: Iterators > iterator protocol, iterable vs iterator, itertools

SUMMARY: An ITERABLE has __iter__() returning an iterator (list, dict, file).
         An ITERATOR has __next__() and raises StopIteration when done; it is
         consumed once. `for` calls iter() then next() repeatedly. Generators are
         the easiest way to write iterators. itertools gives lazy building
         blocks: islice, chain, groupby, count, cycle, accumulate, batched (3.12),
         pairwise, product, permutations, combinations.
KEY IDEA: Iterable gives an iterator; iterator gives values once.
KEYWORDS: iterator, iterable, __iter__, __next__, StopIteration, iter, next,
          itertools, islice, chain, groupby, pairwise, batched, accumulate, lazy

LEVELS:
  L1 basic      - class-based iterator (Countdown) with __iter__/__next__
  L2 variant    - iterable vs iterator (re-iterable container), iter(callable, sentinel)
  L3 production - itertools toolbox: chain, islice, groupby, pairwise, accumulate, batched
"""
import itertools
import random


# ---- L1 --------------------------------------------------------------------
class Countdown:
    def __init__(self, start: int) -> None:
        self.current = start

    def __iter__(self):
        return self

    def __next__(self) -> int:
        if self.current <= 0:
            raise StopIteration
        self.current -= 1
        return self.current + 1


# ---- L2 --------------------------------------------------------------------
class Range3:
    """ITERABLE: each __iter__ call returns a fresh iterator -> re-iterable."""

    def __iter__(self):
        return iter([1, 2, 3])            # or: yield from (1, 2, 3)


if __name__ == "__main__":
    c = Countdown(3)
    print("L1:", list(c), "| again (consumed):", list(c))

    r = Range3()
    print("L2 re-iterable:", list(r), list(r))
    it = iter([10, 20])
    print("L2 manual next:", next(it), next(it), next(it, "default when exhausted"))
    random.seed(0)
    rolls = list(iter(lambda: random.randint(1, 6), 6))   # call until it returns 6
    print("L2 iter(callable, sentinel):", rolls)

    print("L3 chain:     ", list(itertools.chain([1, 2], (3,), "ab")))
    print("L3 islice:    ", list(itertools.islice(itertools.count(10, 5), 4)))
    data = sorted(["apple", "avocado", "banana", "blueberry", "cherry"], key=lambda w: w[0])
    print("L3 groupby:   ", {k: list(g) for k, g in itertools.groupby(data, key=lambda w: w[0])})
    print("L3 pairwise:  ", list(itertools.pairwise([1, 4, 9, 16])))
    print("L3 accumulate:", list(itertools.accumulate([1, 2, 3, 4])))
    batched = getattr(itertools, "batched", None)
    if batched:
        print("L3 batched:   ", list(batched(range(7), 3)))
    print("L3 combos:    ", list(itertools.combinations("abc", 2)))
