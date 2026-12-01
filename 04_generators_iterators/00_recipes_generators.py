"""
GENERATOR AND ITERATOR RECIPES - large, lazy, batched and streaming data
========================================================================
Find your case in the index, jump to the function: under the signature you'll find
USE WHEN / WHAT IT DOES / WATCH OUT. Demo: `python 04_generators_iterators/00_recipes_generators.py`

<!-- INDEX -->
INDEX (use case -> function)

1. READ LARGE DATA WITHOUT LOADING IT INTO MEMORY

  - read_lines()                           a huge text/log file to process line by line.
  - read_jsonl()                           a large JSON Lines file (one JSON per line), possibly with corrupt lines.
  - read_binary_chunks()                   a large binary file (upload, hashing, copying) to read in pieces.
  - api_pages()                            an API returns paginated data and you want to iterate over ALL items as if they were one list.

2. TRANSFORM AS A PIPELINE

  - pipeline()                             filter -> transform -> aggregate over lots of data, with no intermediate lists.
  - in_batches()                           you must process in groups of N (DB inserts, batched API calls).
  - sliding_window()                       moving averages, n-grams, comparing consecutive items.
  - unique()                               removing duplicates from a stream while keeping the order.
  - flatten()                              a list of lists (possibly several levels deep) to flatten.
  - merge_sorted()                         you have several ALREADY sorted sequences (daily log files, shards) and want one sorted stream.
  - group_by_key()                         grouping by key (e.g. orders by customer).
  - take()                                 taking the first N items of a generator (even an infinite one).

3. STATEFUL ITERATORS AND GENERATORS

  - Span                                   you need to write a custom iterable (iterator protocol).
  - running_average()                      a generator must RECEIVE values over time and keep state (accumulator, "classic" generator-based coroutine).
  - id_generator()                         an infinite sequence (incremental ids, endless retries, round-robin).
<!-- /INDEX -->
"""
import heapq
import itertools
import json
from collections import deque
from collections.abc import Callable, Iterable, Iterator
from pathlib import Path
from typing import Any


# =============================================================================
# 1. READ LARGE DATA WITHOUT LOADING IT INTO MEMORY
# =============================================================================
def read_lines(path: Path) -> Iterator[str]:
    """
    USE WHEN:     a huge text/log file to process line by line.
    WHAT IT DOES: the file object is already a lazy iterator: yields one line at a time without '\\n'.
    WATCH OUT:    don't use read()/readlines(): they load everything into RAM.
    """
    with path.open(encoding="utf-8") as f:
        for line in f:
            yield line.rstrip("\n")


def read_jsonl(path: Path, errors: list | None = None) -> Iterator[dict]:
    """
    USE WHEN:     a large JSON Lines file (one JSON per line), possibly with corrupt lines.
    WHAT IT DOES: yields one dict per line; invalid lines are skipped and
                  (optionally) recorded in `errors`.
    WATCH OUT:    for ONE giant JSON document (not jsonl) you need an incremental parser (ijson).
    """
    with path.open(encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                if errors is not None:
                    errors.append(n)


def read_binary_chunks(path: Path, size: int = 1 << 20) -> Iterator[bytes]:
    """
    USE WHEN:     a large binary file (upload, hashing, copying) to read in pieces.
    WHAT IT DOES: iter(callable, sentinel): calls f.read(size) until it returns b"".
    WATCH OUT:    open in "rb" mode.
    """
    with path.open("rb") as f:
        yield from iter(lambda: f.read(size), b"")


def api_pages(fetch_page: Callable[[int], list]) -> Iterator[Any]:
    """
    USE WHEN:     an API returns paginated data and you want to iterate over ALL items
                  as if they were one list.
    WHAT IT DOES: requests page 1, 2, 3... and yields every item; stops at the
                  first empty page.
    WATCH OUT:    lazy: the next page is only requested when needed.
    """
    page = 1
    while items := fetch_page(page):
        yield from items
        page += 1


# =============================================================================
# 2. TRANSFORM AS A PIPELINE
# =============================================================================
def pipeline(records: Iterable[dict], keep: Callable[[dict], bool],
             transform: Callable[[dict], Any]) -> Iterator[Any]:
    """
    USE WHEN:     filter -> transform -> aggregate over lots of data, with no intermediate lists.
    WHAT IT DOES: generator expression: each item goes through the whole pipeline
                  before the next one. Constant memory.
    WATCH OUT:    a generator can be consumed ONCE: if you need it twice, recreate it.
    """
    return (transform(r) for r in records if keep(r))


def in_batches(items: Iterable, n: int) -> Iterator[list]:
    """
    USE WHEN:     you must process in groups of N (DB inserts, batched API calls).
    WHAT IT DOES: islice takes the next N; the last batch may be shorter.
    WATCH OUT:    Python 3.12+: itertools.batched(items, n) does the same (as tuples).
    """
    it = iter(items)
    while batch := list(itertools.islice(it, n)):
        yield batch


def sliding_window(items: Iterable, n: int) -> Iterator[tuple]:
    """
    USE WHEN:     moving averages, n-grams, comparing consecutive items.
    WHAT IT DOES: deque(maxlen=n): yields every window of n consecutive items.
    WATCH OUT:    for consecutive pairs itertools.pairwise is enough.
    """
    window: deque = deque(maxlen=n)
    for x in items:
        window.append(x)
        if len(window) == n:
            yield tuple(window)


def unique(items: Iterable, key: Callable = lambda x: x) -> Iterator:
    """
    USE WHEN:     removing duplicates from a stream while keeping the order.
    WHAT IT DOES: a set of seen keys; yields only the first occurrence.
    WATCH OUT:    the set grows with the distinct values. For small lists: dict.fromkeys(lst).
    """
    seen = set()
    for x in items:
        k = key(x)
        if k not in seen:
            seen.add(k)
            yield x


def flatten(nested: Iterable) -> Iterator:
    """
    USE WHEN:     a list of lists (possibly several levels deep) to flatten.
    WHAT IT DOES: recursion with `yield from`. For one level: itertools.chain.from_iterable.
    WATCH OUT:    strings are iterable: here they are treated as single items.
    """
    for x in nested:
        if isinstance(x, Iterable) and not isinstance(x, (str, bytes)):
            yield from flatten(x)
        else:
            yield x


def merge_sorted(*sources: Iterable) -> Iterator:
    """
    USE WHEN:     you have several ALREADY sorted sequences (daily log files, shards)
                  and want one sorted stream.
    WHAT IT DOES: heapq.merge: lazy, doesn't load everything into memory.
    WATCH OUT:    if the inputs aren't sorted, neither is the result.
    """
    return heapq.merge(*sources)


def group_by_key(items: Iterable, key: Callable) -> dict:
    """
    USE WHEN:     grouping by key (e.g. orders by customer).
    WHAT IT DOES: itertools.groupby groups CONSECUTIVE items with the same key.
    WATCH OUT:    you must SORT by key first, otherwise you get split groups.
                  Alternative without sorting: defaultdict(list).
    """
    return {k: list(g) for k, g in itertools.groupby(sorted(items, key=key), key=key)}


def take(items: Iterable, n: int) -> list:
    """
    USE WHEN:     taking the first N items of a generator (even an infinite one).
    WHAT IT DOES: itertools.islice(items, n).
    WATCH OUT:    generators don't support slicing like gen[:5].
    """
    return list(itertools.islice(items, n))


# =============================================================================
# 3. STATEFUL ITERATORS AND GENERATORS
# =============================================================================
class Span:
    """
    USE WHEN:     you need to write a custom iterable (iterator protocol).
    WHAT IT DOES: __iter__ returns a NEW generator on every call, so the object
                  can be iterated several times (like range).
    WATCH OUT:    an ITERATOR (with __next__) is consumed once; an ITERABLE is not.
    """

    def __init__(self, start: int, stop: int, step: int = 1) -> None:
        self.start, self.stop, self.step = start, stop, step

    def __iter__(self) -> Iterator[int]:
        x = self.start
        while x < self.stop:
            yield x
            x += self.step


def running_average() -> Iterator[float]:
    """
    USE WHEN:     a generator must RECEIVE values over time and keep state
                  (accumulator, "classic" generator-based coroutine).
    WHAT IT DOES: `value = yield avg`: send(x) sends a value and receives the updated average.
    WATCH OUT:    it must be "primed" with next(gen) before the first send.
    """
    total, n, avg = 0.0, 0, 0.0
    while True:
        value = yield avg
        total += value
        n += 1
        avg = total / n


def id_generator() -> Iterator[int]:
    """
    USE WHEN:     an infinite sequence (incremental ids, endless retries, round-robin).
    WHAT IT DOES: itertools.count(); for round-robin over a list: itertools.cycle(lst).
    WATCH OUT:    never call list() on an infinite generator: use islice or next().
    """
    yield from itertools.count(1)


# =============================================================================
# DEMO
# =============================================================================
if __name__ == "__main__":
    import tempfile
    p = Path(tempfile.mkdtemp()) / "data.jsonl"
    p.write_text("\n".join([json.dumps({"id": i, "country": "IT" if i % 2 else "FR", "price": i})
                            for i in range(10)] + ["{broken"]), encoding="utf-8")
    err: list = []
    print("read_lines:", take(read_lines(p), 1))
    print("read_jsonl:", sum(1 for _ in read_jsonl(p, err)), "records, broken lines", err)
    print("read_binary_chunks:", [len(c) for c in read_binary_chunks(p, 100)])
    db = {1: ["a", "b"], 2: ["c"]}
    print("api_pages:", list(api_pages(lambda n: db.get(n, []))))
    print("pipeline:", sum(pipeline(read_jsonl(p), lambda r: r["country"] == "IT", lambda r: r["price"] * 1.22)))
    print("in_batches:", list(in_batches(range(7), 3)))
    print("sliding_window:", list(sliding_window([1, 2, 3, 4], 3)))
    print("unique:", list(unique([3, 1, 3, 2, 1])))
    print("flatten:", list(flatten([1, [2, [3, "ab"]], (4,)])))
    print("merge_sorted:", list(merge_sorted([1, 4, 9], [2, 3, 10])))
    print("group_by_key:", group_by_key(["ant", "bee", "ape"], lambda s: s[0]))
    r = Span(0, 6, 2)
    print("Span:", list(r), list(r))
    m = running_average(); next(m)
    print("running_average:", [m.send(v) for v in (10, 20, 30)])
    print("id_generator:", take(id_generator(), 3))
