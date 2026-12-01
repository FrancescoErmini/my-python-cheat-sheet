# Generators: the basics

Start here. Once this is clear, move on to [`00_recipes_generators.py`](00_recipes_generators.py).

## 1. The idea: the sushi conveyor belt

- A **list** is a tray with all 1,000 dishes already prepared: it takes a huge table (memory).
- A **generator** is the **sushi conveyor belt**: the chef prepares **one dish at a time**, only when someone takes one. There is always little on the belt.
- After placing a dish, the chef **stops and remembers where they were** (`yield`). When you take the next dish, they continue from there.
- When the dishes run out, the belt stops. And it doesn't rewind: a generator can be used **only once**.

Use it for **large** or **infinite** data: 20 GB files, streams, API pages.

## 2. The operations

```python
def numbers():
    yield 1        # "put a dish on the belt and stop here"
    yield 2

g = numbers()      # runs NOTHING: it just creates the belt
next(g)            # 1  -> runs up to the first yield
for x in g:        # 2  -> the for loop calls next() until the generator is exhausted
    print(x)

squares = (x * x for x in range(10))   # generator expression: like a list comprehension, but lazy
```

## 3. The skeleton, always the same

```python
import json
import tempfile
from pathlib import Path


# ---- SOURCE: reads one record at a time (never the whole file in memory)
def read_records(path):
    with path.open(encoding="utf-8") as f:
        for line in f:                       # files are read line by line too
            yield json.loads(line)           # hand over ONE record and pause here


# ---- TRANSFORMATION: takes a generator, returns a generator
def only_italy(records):
    for r in records:
        if r["country"] == "IT":
            yield r


# ---- USE: the pipeline is consumed by a for loop (or sum, max, ...)
path = Path(tempfile.mkdtemp()) / "orders.jsonl"
path.write_text("\n".join(json.dumps({"id": i, "country": "IT" if i % 2 else "FR", "eur": i})
                          for i in range(10)), encoding="utf-8")

total = sum(r["eur"] for r in only_italy(read_records(path)))
print(total)             # 25  (1 + 3 + 5 + 7 + 9)
```

There are always three parts: a **source** that yields, zero or more **transformations** that take and return generators, and a final **consumer** (`for`, `sum`, `list`...).

## 4. What happens, step by step

1. `read_records(path)` and `only_italy(...)` **read nothing**: they only create generators.
2. `sum` asks `only_italy` for the first item, which asks `read_records`.
3. `read_records` reads **one line**, turns it into a dict, yields it and pauses.
4. `only_italy` looks at the record: if it's FR it drops it and asks for another; if it's IT it passes it to `sum`.
5. This repeats until the file ends. There is always **one record** in memory.

## The 3 questions that usually cause confusion

**"What's the difference between `yield` and `return`?"** `return` ends the function and returns a value. `yield` hands over a value and **pauses** the function, remembering its variables and position; it resumes on the next `next()`.

**"Why is my generator empty the second time?"** Because it is consumed once, like a belt that doesn't rewind. If you need it twice, recreate it (call the function again) or store it in a list (if it is small).

**"When should I use a list instead?"** When the data is small, you need it several times, or you need `len()` / index access like `[3]`.
