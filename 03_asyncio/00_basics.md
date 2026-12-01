# Asyncio: the basics

Start here. Once this is clear, move on to [`00_recipes_asyncio.py`](00_recipes_asyncio.py).

## 1. The idea: one waiter, many tables

- A restaurant with **a single waiter** (a single thread).
- They take the order at table 1 and pass it to the kitchen. They **don't stand there waiting** for the dish: they go to table 2, then 3.
- When a dish is ready, they go back to that table and serve it.
- `await` = "I have to wait here: meanwhile, go serve other tables".

One waiter can serve 100 tables because almost all the time is **waiting** (kitchen, network). If the waiter had to **cook** (CPU work), every other table would be stuck.

## 2. The operations

```python
import asyncio

async def f():                 # a "coroutine": a function that can pause itself
    await asyncio.sleep(1)     # pause: meanwhile the loop runs other coroutines
    return "ok"

results = await asyncio.gather(f(), f(), f())   # start them all TOGETHER and wait for all
asyncio.run(main())                             # start the "waiter" (event loop) from normal code
```

## 3. The skeleton, always the same

```python
import asyncio
import time


async def download(id):
    await asyncio.sleep(0.5)          # <-- the real call goes here: await client.get(url)
    return f"data-{id}"


async def main():
    # all together: ~0.5s in total, not 10 x 0.5s
    results = await asyncio.gather(*(download(i) for i in range(10)))
    print(results)


start = time.perf_counter()
asyncio.run(main())                   # entry point: once
print(f"{time.perf_counter() - start:.1f}s")   # ~0.5s
```

## 4. What happens, step by step

1. `asyncio.run(main())` creates the event loop (the waiter) and runs `main`.
2. `gather` creates 10 `download` coroutines and starts them all.
3. The first reaches `await asyncio.sleep(0.5)`: it pauses and the loop moves on to the second, and so on.
4. In an instant all 10 are "waiting" at the same time.
5. After 0.5s they wake up and return; `gather` collects the results **in the order** you started them.
6. `main` prints and `asyncio.run` closes the loop.

## The 3 questions that usually cause confusion

**"What happens if I call `download(1)` without await?"** Nothing: you get a coroutine object that never ran (and a warning). A coroutine only runs through `await`, `gather` or `create_task`.

**"Can I use `requests` or `time.sleep` inside `async def`?"** No: they are **blocking** and stop the waiter, and therefore every table. Use async libraries (`httpx.AsyncClient`, `asyncio.sleep`) or `await asyncio.to_thread(blocking_function, ...)`.

**"Is asyncio parallel?"** No, it is **concurrent**: one thread that never sits idle waiting. It speeds up waiting (network), not computation. For computation: processes.
