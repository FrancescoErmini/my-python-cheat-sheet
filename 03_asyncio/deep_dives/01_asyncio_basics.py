"""
TOPIC: Asyncio > basics: gather, Task, TaskGroup, timeout, cancel

SUMMARY: coroutine (async def) = suspendable computation; Task = coroutine
         scheduled on the event loop; Future = placeholder for a result.
         gather -> run many, collect results in order (return_exceptions=True
         to not fail fast). TaskGroup (3.11+) -> structured concurrency,
         cancels siblings on error. asyncio.timeout / wait_for -> deadlines.
         as_completed -> process results as they arrive. Cancellation raises
         CancelledError inside the task: clean up and RE-RAISE.
KEY IDEA: Asyncio overlaps waiting, not CPU work.
KEYWORDS: asyncio, event loop, coroutine, Task, Future, gather, TaskGroup,
          as_completed, wait_for, asyncio.timeout, cancel, CancelledError,
          return_exceptions, create_task, asyncio.run, Jupyter await

LEVELS:
  L1 basic      - asyncio.run, await, gather
  L2 variant    - create_task, as_completed, gather(return_exceptions=True)
  L3 production - TaskGroup error handling, timeouts, cancellation cleanup
"""
import asyncio
import time


async def fetch(i: int, delay: float = 0.05) -> int:
    await asyncio.sleep(delay)          # simulated I/O
    if i < 0:
        raise ValueError(f"bad id {i}")
    return i * 2


async def level1() -> None:
    t = time.perf_counter()
    results = await asyncio.gather(*(fetch(i) for i in range(5)))   # order preserved
    print(f"L1 gather: {results} in {time.perf_counter() - t:.2f}s (not 0.25s)")


async def level2() -> None:
    task = asyncio.create_task(fetch(1))       # starts running NOW in background
    print("L2 task done before await?", task.done())
    print("L2 task result:", await task)

    order = []
    for coro in asyncio.as_completed([fetch(3, 0.03), fetch(1, 0.01), fetch(2, 0.02)]):
        order.append(await coro)               # fastest first
    print("L2 as_completed order:", order)

    res = await asyncio.gather(fetch(1), fetch(-1), return_exceptions=True)
    print("L2 gather return_exceptions:", res)


async def worker_with_cleanup() -> None:
    try:
        await asyncio.sleep(10)
    except asyncio.CancelledError:
        print("L3 cleanup on cancel")          # close connections, etc.
        raise                                  # ALWAYS re-raise


async def level3() -> None:
    try:
        async with asyncio.TaskGroup() as tg:
            tg.create_task(fetch(1))
            tg.create_task(fetch(-1))          # fails -> siblings cancelled
            tg.create_task(worker_with_cleanup())
    except* ValueError as eg:                  # ExceptionGroup (3.11+)
        print("L3 TaskGroup error:", [str(e) for e in eg.exceptions])

    try:
        async with asyncio.timeout(0.05):      # or: await asyncio.wait_for(coro, 0.05)
            await fetch(1, delay=1)
    except TimeoutError:
        print("L3 timeout hit")

    t = asyncio.create_task(worker_with_cleanup())
    await asyncio.sleep(0.01)
    t.cancel()
    try:
        await t
    except asyncio.CancelledError:
        print("L3 task cancelled:", t.cancelled())


if __name__ == "__main__":
    # In Jupyter use `await level1()` instead of asyncio.run(...)
    asyncio.run(level1())
    asyncio.run(level2())
    asyncio.run(level3())
