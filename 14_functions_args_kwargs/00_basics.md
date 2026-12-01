# Functions, `*args` and `**kwargs`: the basics

Start here. Once this is clear, move on to [`00_recipes_functions.py`](00_recipes_functions.py).

---

## 1. The idea: the waiter taking an order

- The customer says: *"two pizzas, a beer, a tiramisu"*. The waiter doesn't know in advance **how many** things you'll order: they write them all down one after another on a **list**. That's `*args`: all extra **positional** arguments end up in a **tuple**.
- Then you add: *"pizza without onion, medium beer, table=7"*. These are requests **with a name**: the waiter writes them as **"name: value"**. That's `**kwargs`: all extra **keyword** arguments end up in a **dict**.
- In the kitchen the waiter does the opposite: they **unpack** the list and the note and pass everything to the cook. That's **unpacking** with `*` and `**` when you **call** a function.

Golden rule: **in the `def` the stars collect, in the call the stars unpack.**

## 2. The operations

```python
def order(*args, **kwargs):      # IN THE DEF: collect
    print(args)                  # tuple: ('pizza', 'beer')
    print(kwargs)                # dict:  {'table': 7}

order("pizza", "beer", table=7)

dishes = ["pizza", "beer"]
extra = {"table": 7}
order(*dishes, **extra)          # IN THE CALL: unpack (same as the line above)
```

The order of parameters in a `def` is **always** this:

```python
def f(pos_only, /, normal, *args, kw_only, **kwargs): ...
#     ^^^^^^^^          ^^^^^  ^^^^^  ^^^^^^^   ^^^^^^^^
#     before /:         rest   extra  after *args: rest by
#     positional only          pos.   keyword only
```

## 3. The skeleton, always the same

The case you actually need: **a function that forwards everything to another one** (wrapper, decorator, subclass).

```python
import functools


def order(dish, quantity=1, *, table):
    return f"{quantity} x {dish} for table {table}"


def logged(fn):
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):              # 1. collect EVERYTHING that comes in
        print(f"calling {fn.__name__} args={args} kwargs={kwargs}")
        return fn(*args, **kwargs)             # 2. pass it on UNCHANGED, unpacked
    return wrapper


logged_order = logged(order)
print(logged_order("pizza", 2, table=7))
print(logged_order(dish="beer", table=3))

# unpack data you already have in a list / dict
row = ("tiramisu", 1)
options = {"table": 5}
print(order(*row, **options))

# a function that takes "as many numbers as you like"
def total(*numbers):
    return sum(numbers)

print(total(), total(1, 2, 3), total(*range(5)))
```

## 4. What happens, step by step

1. `logged_order("pizza", 2, table=7)` calls `wrapper`.
2. `wrapper` **collects**: `args = ("pizza", 2)`, `kwargs = {"table": 7}`. It doesn't care which parameters `order` has.
3. It prints the log line.
4. `fn(*args, **kwargs)` **unpacks**: it becomes exactly `order("pizza", 2, table=7)`.
5. `order` receives its normal parameters and returns the string, which the wrapper returns.
6. In `order(*row, **options)`: `*row` becomes `"tiramisu", 1`, `**options` becomes `table=5`.
7. `total()` with no arguments: `numbers` is the empty tuple `()`, and `sum(()) == 0`.

## The 3 questions that usually cause confusion

**1. What is a bare `*` in a `def`, like `def f(a, *, b)`? And `/`?**
A bare `*` collects nothing: it means "from here on, **keyword only**". So `f(1, b=2)` works and `f(1, 2)` raises `TypeError`. Use it for parameters that are easy to mix up (`timeout=`, `force=True`).
`/` is the opposite: "everything **before** me is **positional only**". `def f(a, /)` → `f(1)` works, `f(a=1)` doesn't. You see it in `len(obj, /)`; it lets you rename the parameter without breaking callers.

**2. Are `args` and `kwargs` special words?**
No. Only `*` and `**` are special. You could write `*numbers`, `**options`. `args`/`kwargs` is just the convention: use it in generic wrappers and clearer names elsewhere.

**3. What are the usual mistakes?**
- `fn(args, kwargs)` instead of `fn(*args, **kwargs)` in a wrapper: you pass **a tuple and a dict** as two arguments, not their contents.
- Wrong order in a call: positional arguments come **before** keyword ones: `f(x=1, 2)` is a `SyntaxError`.
- Same argument twice: `def f(a, **kw)` called as `f(1, a=2)` → `TypeError: got multiple values for argument 'a'`.
- `**` only works with **string** keys: `f(**{1: "x"})` → `TypeError`.
- Bonus: `def f(x, items=[])` → the default list is **shared** across calls. Use `items=None` and then `if items is None: items = []`.
