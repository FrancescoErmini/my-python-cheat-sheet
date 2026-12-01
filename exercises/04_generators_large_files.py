"""
EXERCISE 4 - Generators: process a huge file with little memory
===============================================================
You have a JSON Lines file (one line = one JSON order) too large for RAM.
Some lines are corrupt. Compute statistics without loading it all.

PART 1 - Naive version
    readlines() + a list of every record. Why is that a problem with 20 GB?
PART 2 - Generator that reads line by line
    `yield` one record at a time. Corrupt lines must not stop everything.
PART 3 - Generator pipeline
    read -> filter (country "IT" only) -> transform (price incl. VAT) -> sum.
    All lazy: no intermediate lists.
PART 4 - Batches
    Group the records in blocks of 1000 (e.g. for DB inserts).
PART 5 - Streaming aggregation
    Total per country and top 3 customers with Counter, in a single pass.
PART 6 - Stateful generator: running average with send() (bonus)

KEYWORDS: generator, yield, lazy, streaming, json lines, jsonl, large file,
          itertools.islice, batched, Counter, generator pipeline, send, memory
"""
import itertools
import json
import random
import tempfile
import time
import tracemalloc
from collections import Counter
from collections.abc import Iterable, Iterator
from pathlib import Path


def create_file(n: int = 200_000) -> Path:
    random.seed(0)
    p = Path(tempfile.mkdtemp()) / "orders.jsonl"
    with p.open("w", encoding="utf-8") as f:
        for i in range(n):
            if i % 50_000 == 7:
                f.write("{corrupt line\n")
                continue
            f.write(json.dumps({"id": i, "customer": f"c{random.randint(1, 50)}",
                                "country": random.choice(["IT", "FR", "DE"]),
                                "price": round(random.uniform(1, 100), 2)}) + "\n")
    return p


def measure(label: str, fn):
    tracemalloc.start()
    start = time.perf_counter()
    result = fn()
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print(f"{label}: {result}  | {time.perf_counter() - start:.2f}s, peak memory {peak / 1e6:.1f} MB")


# PART 1 - everything in memory: RAM grows with the file size.
def part1(path: Path):
    lines = path.read_text(encoding="utf-8").splitlines()
    records = []
    for line in lines:
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return len(records)


# PART 2 - generator: the file is already an iterator over lines; yield pauses
# the function and resumes it on the next next(). Memory ~ one line.
def read(path: Path, errors: list[int] | None = None) -> Iterator[dict]:
    with path.open(encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                if errors is not None:
                    errors.append(n)        # log it and carry on


def part2(path: Path):
    errors: list[int] = []
    n = sum(1 for _ in read(path, errors))
    return f"{n} records, corrupt lines {errors}"


# PART 3 - pipeline: each stage takes an iterable and returns a generator.
def only_country(records: Iterable[dict], country: str) -> Iterator[dict]:
    return (r for r in records if r["country"] == country)


def with_vat(records: Iterable[dict], vat: float = 0.22) -> Iterator[float]:
    for r in records:
        yield r["price"] * (1 + vat)


def part3(path: Path):
    return round(sum(with_vat(only_country(read(path), "IT"))), 2)


# PART 4 - batches: islice takes the next N items from an iterator.
def in_batches(it: Iterable, n: int) -> Iterator[list]:
    it = iter(it)
    while batch := list(itertools.islice(it, n)):      # Python 3.12+: itertools.batched
        yield batch


def part4(path: Path):
    n_batches = 0
    for batch in in_batches(read(path), 1000):
        n_batches += 1                                  # e.g. db.insert_many(batch)
    return f"{n_batches} batches"


# PART 5 - aggregations in one pass.
def part5(path: Path):
    per_country: Counter[str] = Counter()
    per_customer: Counter[str] = Counter()
    for r in read(path):
        per_country[r["country"]] += r["price"]
        per_customer[r["customer"]] += r["price"]
    return {k: round(v) for k, v in per_country.items()}, [c for c, _ in per_customer.most_common(3)]


# PART 6 - send(): the generator receives values and returns the updated average.
def running_average() -> Iterator[float]:
    total, n, avg = 0.0, 0, 0.0
    while True:
        value = yield avg
        total += value
        n += 1
        avg = total / n


if __name__ == "__main__":
    path = create_file()
    measure("PART 1 everything in memory", lambda: part1(path))
    measure("PART 2 generator           ", lambda: part2(path))
    measure("PART 3 pipeline IT+VAT     ", lambda: part3(path))
    measure("PART 4 batches of 1000     ", lambda: part4(path))
    measure("PART 5 aggregations        ", lambda: part5(path))
    m = running_average()
    next(m)                                             # "prime" the generator
    print("PART 6 running average:", [m.send(x) for x in (10, 20, 60)])
