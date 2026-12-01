"""
TOPIC: I/O > streaming large files (JSON Lines)
QUESTION: How do you process a 20 GB JSON Lines file with 8 GB RAM?

SUMMARY: Stream it: iterate the file line by line (file objects are lazy
         iterators), json.loads each line, process/yield each record and do
         NOT accumulate results. Memory ~ one record + what you keep.
         Batch for efficiency (e.g. DB inserts of 1000), aggregate incrementally.
KEY IDEA: Stream, don't load. Lazy evaluation.
KEYWORDS: large file, jsonl, json lines, streaming, generator, lazy,
          memory efficient, itertools.islice, batched, chunk, readline, ijson

LEVELS:
  L1 basic      - for line in file: json.loads
  L2 variant    - generator pipeline: read -> filter -> transform (lazy, composable)
  L3 production - batching (itertools.batched), bad-line handling, running aggregates
"""
import itertools
import json
import os
import tempfile
from collections import Counter
from collections.abc import Iterable, Iterator
from pathlib import Path


# ---- L1 --------------------------------------------------------------------
def count_records(path: Path) -> int:
    n = 0
    with path.open(encoding="utf-8") as f:
        for line in f:                         # ONE line in memory at a time
            json.loads(line)
            n += 1
    return n


# ---- L2: generator pipeline -----------------------------------------------
def read_jsonl(path: Path) -> Iterator[dict]:
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def only_lang(records: Iterable[dict], lang: str) -> Iterator[dict]:
    return (r for r in records if r.get("lang") == lang)        # generator expression


def to_text(records: Iterable[dict]) -> Iterator[str]:
    for r in records:
        yield r["text"].strip().lower()


# ---- L3: robust + batched -----------------------------------------------------
def read_jsonl_safe(path: Path, errors: list[int]) -> Iterator[dict]:
    with path.open(encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                errors.append(lineno)                           # log & skip, don't crash


def batched(it: Iterable, n: int) -> Iterator[tuple]:
    # Python 3.12+: itertools.batched(it, n)
    it = iter(it)
    while chunk := tuple(itertools.islice(it, n)):
        yield chunk


if __name__ == "__main__":
    tmp = Path(tempfile.mkdtemp()) / "docs.jsonl"
    with tmp.open("w", encoding="utf-8") as f:
        for i in range(10_000):
            f.write(json.dumps({"id": i, "lang": "it" if i % 3 else "en", "text": f" Doc {i} "}) + "\n")
        f.write("{not json}\n")

    errs: list[int] = []
    print("L1 count (bad line raises, so use safe reader):", sum(1 for _ in read_jsonl_safe(tmp, [])))
    print("L2 first 3 EN texts:", list(itertools.islice(to_text(only_lang(read_jsonl_safe(tmp, []), "en")), 3)))

    langs: Counter[str] = Counter()
    batches = 0
    for batch in batched(read_jsonl_safe(tmp, errs), 1000):   # e.g. db.insert_many(batch)
        batches += 1
        langs.update(r["lang"] for r in batch)                  # running aggregate
    print("L3 batches:", batches, "langs:", dict(langs), "bad lines:", errs)
    os.remove(tmp)
