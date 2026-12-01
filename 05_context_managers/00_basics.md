# Context managers: the basics

Start here. Once this is clear, move on to [`00_recipes_context_managers.py`](00_recipes_context_managers.py).

## 1. The idea: the café restroom key

- At a café you ask for the **restroom key** (acquire the resource).
- You use it (the block of code).
- You **always give it back** at the counter, even if you dropped your phone in the sink (even if there is an error).
- `with` is the barista who hands it over and takes it back **no matter what**: you don't have to remember to return it.

Use it for anything that must be **opened and then closed**: files, locks, DB connections, transactions.

## 2. The operations

```python
with open("file.txt") as f:     # opens, puts the file in f
    data = f.read()             # use the resource
# here the file is ALREADY closed, even if there was an error inside

# the quickest way to write your own:
from contextlib import contextmanager

@contextmanager
def resource():
    # before yield = setup
    yield value
    # after yield = teardown (put it in finally!)
```

## 3. The skeleton, always the same

```python
from contextlib import contextmanager


# ---- OPTION 1: a function with @contextmanager (the most common)
@contextmanager
def connection(name):
    print(f"open {name}")             # 1. acquire
    conn = {"name": name}
    try:
        yield conn                    # 2. hand the resource to the with block
    finally:
        print(f"close {name}")        # 3. ALWAYS release, even on error


# ---- OPTION 2: a class with __enter__ / __exit__ (same thing)
class Connection:
    def __init__(self, name):
        self.name = name

    def __enter__(self):              # = before yield
        print(f"open {self.name}")
        return self                   # this is what "as c" receives

    def __exit__(self, exc_type, exc, traceback):   # = finally
        print(f"close {self.name}")
        return False                  # False: the error (if any) propagates


# ---- USE
with connection("db") as c:
    print("using", c["name"])

try:
    with Connection("db2") as c:
        raise ValueError("something went wrong")
except ValueError:
    print("error handled, but the connection was closed anyway")
```

## 4. What happens, step by step

1. `with connection("db") as c:` runs the code **up to `yield`**: prints "open db".
2. The yielded value ends up in `c`.
3. Python runs the body of the `with` ("using db").
4. Leaving the block it resumes **after `yield`**: the `finally` prints "close db".
5. In the second example the block raises: Python **still** calls `__exit__` (prints "close db2") and then the error propagates to the `except`.

## The 3 questions that usually cause confusion

**"Why isn't calling `close()` at the end enough?"** Because if there is an error before `close()`, that line never runs and the resource stays open. `with` guarantees the cleanup.

**"What does `__exit__` return?"** If it returns `True` the error is **suppressed**; with `False` (or nothing) the error propagates. You almost always want `False`.

**"Why do I need `try/finally` around `yield`?"** If the `with` block raises, the error "comes out" at the `yield`: without `finally` the cleanup code would be skipped.
