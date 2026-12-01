# Decorators: the basics

Start here. Once this is clear, move on to [`00_recipes_decorators.py`](00_recipes_decorators.py).

## 1. The idea: gift wrapping

- You have a present (your **function**). You don't want to change it.
- You **wrap** it in gift paper (the **decorator**): from the outside you use it as before, but now there is something extra around it (a card, a bow).
- The "something extra" can be: timing it, logging, retrying on failure, caching.
- `@decorator` above a function simply means: **"wrap this function"**.

## 2. The operations

```python
@timed               # this is EXACTLY the same as writing, after the def:
def f(): ...         #     f = timed(f)

# a decorator is a function that:
#   receives a function     -> fn
#   creates a "wrapper"     -> wrapper, which calls fn and adds something
#   returns the wrapper
```

## 3. The skeleton, always the same

```python
import functools
import time


def timed(fn):                                   # 1. receives the original function
    @functools.wraps(fn)                         #    (keeps fn's name and docstring)
    def wrapper(*args, **kwargs):                # 2. the wrapper accepts any arguments
        start = time.perf_counter()              #    BEFORE the call
        result = fn(*args, **kwargs)             # 3. call the original function
        print(f"{fn.__name__}: {time.perf_counter() - start:.2f}s")   # AFTER
        return result                            # 4. return its result
    return wrapper                               # 5. return the wrapper


@timed
def download(id):
    time.sleep(0.2)
    return f"data-{id}"


print(download(1))         # prints "download: 0.20s" then "data-1"
print(download.__name__)   # "download" (thanks to functools.wraps)


# ---- version WITH arguments: one more level
def repeat(times):                               # receives the argument
    def decorator(fn):                           # receives the function
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            return [fn(*args, **kwargs) for _ in range(times)]
        return wrapper
    return decorator


@repeat(3)
def greet(name):
    return f"hi {name}"


print(greet("ann"))        # ['hi ann', 'hi ann', 'hi ann']
```

## 4. What happens, step by step

1. When Python reads `@timed def download`, it runs `download = timed(download)`: the name `download` now points to `wrapper`.
2. When you call `download(1)`, you are actually calling `wrapper(1)`.
3. `wrapper` records the time, calls the **original** `download` (kept in `fn`), prints the duration and returns the result.
4. With `@repeat(3)` Python first runs `repeat(3)`, which returns `decorator`, then `greet = decorator(greet)`.

## The 3 questions that usually cause confusion

**"Why `*args, **kwargs`?"** So the wrapper works with any function, whatever its arguments, and passes them unchanged to the original.

**"What is `functools.wraps` for?"** Without it the decorated function would be called "wrapper" and lose its docstring: logs and debugging get confusing.

**"Why does a decorator with arguments have three nested functions?"** Because `@repeat(3)` first **calls** `repeat(3)`, and the result must be a normal decorator (one that receives the function). So: arguments → decorator → wrapper.
