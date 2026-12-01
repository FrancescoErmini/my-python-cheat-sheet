# Multiprocessing: the basics

Start here. Once this is clear, move on to [`00_recipes_multiprocessing.py`](00_recipes_multiprocessing.py).

## 1. The idea: one kitchen vs separate kitchens

- **Threads** = 4 cooks in **the same kitchen with a single stove** (the GIL). If the work is "wait for the water to boil" (network, disk) that is fine: while one waits, another uses the stove. But if everyone needs to **cook** (compute), there is one stove and they take turns.
- **Processes** = 4 cooks in **4 separate kitchens**, each with its own stove. They really cook in parallel.
- The price: opening a kitchen is expensive, and ingredients must be **carried** between kitchens (data is copied between processes).

Use processes for **CPU-bound** work (computation, parsing, compression) in pure Python.

## 2. The operations

```python
from concurrent.futures import ProcessPoolExecutor

with ProcessPoolExecutor(max_workers=4) as pool:      # open 4 "kitchens"
    results = list(pool.map(function, items))        # function(x) in parallel, results in order
```

It is the **same interface** as `ThreadPoolExecutor`: you change one word.

## 3. The skeleton, always the same

```python
import time
from concurrent.futures import ProcessPoolExecutor


def compute(n):                      # MUST be defined at module level (not inside another function)
    return sum(i * i for i in range(n))


if __name__ == "__main__":           # REQUIRED with processes
    numbers = [3_000_000] * 8

    start = time.perf_counter()
    serial = [compute(n) for n in numbers]
    print(f"serial:    {time.perf_counter() - start:.2f}s")

    start = time.perf_counter()
    with ProcessPoolExecutor(max_workers=4) as pool:
        parallel = list(pool.map(compute, numbers))
    print(f"processes: {time.perf_counter() - start:.2f}s")   # faster: depends on your core count

    print(serial == parallel)        # True
```

## 4. What happens, step by step

1. `ProcessPoolExecutor(4)` starts 4 separate Python processes, each with its own interpreter.
2. `pool.map` **serialises** (pickles) the function and each number and sends them to the processes.
3. Each process computes on its own core, truly in parallel.
4. Results are pickled, sent back to main and put back **in input order**.
5. Leaving the `with` block shuts the processes down.

## The 3 questions that usually cause confusion

**"Why do I need `if __name__ == "__main__":`?"** Every new process **re-imports** your file. Without that guard, each process would create its own pool, forever (or fail with an error).

**"Why does my lambda / nested function fail?"** Data and functions are sent to processes with `pickle`, which can only send functions defined at module level. No lambdas, no nested functions.

**"If I change a global variable in a process, does main see it?"** No. Each process has its own **copy** of memory. To get data back, **return** it (the right way), or use `multiprocessing.Value` / `Manager` (see the recipes).
