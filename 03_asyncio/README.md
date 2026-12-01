# 03_asyncio

## Start here: [the basics](00_basics.md)

The core idea through an everyday analogy, the essential operations, the minimal skeleton, a step-by-step walkthrough and the three questions that usually cause confusion.

## Recipes: [`00_recipes_asyncio.py`](00_recipes_asyncio.py)

One function per use case. Under each signature: **USE WHEN / WHAT IT DOES / WATCH OUT**.

**1. RUN CONCURRENTLY**

| Use when… | Function |
|---|---|
| you start many async calls together and none of them should fail. | [`async run_all()`](00_recipes_asyncio.py#L76) |
| some calls may fail and you want every result, with successes and failures kept apart. | [`async collect_errors()`](00_recipes_asyncio.py#L87) |
| you want to handle each result as soon as it's ready (save it, show progress, stream it to the client). | [`async as_they_arrive()`](00_recipes_asyncio.py#L102) |
| "all or nothing": if one call fails the others are useless and should be CANCELLED (fail-fast, structured concurrency). | [`async cancel_all_on_first_error()`](00_recipes_asyncio.py#L121) |
| you ask several sources for the same thing and the FIRST valid answer is enough (replicas, fallback providers, hedging). | [`async first_to_answer()`](00_recipes_asyncio.py#L134) |

**2. LIMIT: CONCURRENCY, RATE, TIME**

| Use when… | Function |
|---|---|
| you have thousands of calls but the server (or you) can only handle N at once. | [`async with_concurrency_limit()`](00_recipes_asyncio.py#L160) |
| the API accepts at most N requests per second (otherwise 429). | [`async with_rate_limit()`](00_recipes_asyncio.py#L176) |
| a single call must not take longer than N seconds. | [`async with_timeout()`](00_recipes_asyncio.py#L197) |
| you have a time budget for the WHOLE batch and take whatever arrives. | [`async with_total_deadline()`](00_recipes_asyncio.py#L211) |
| a call can fail transiently and should be retried. | [`async with_retry()`](00_recipes_asyncio.py#L227) |

**3. QUEUES AND WORKERS**

| Use when… | Function |
|---|---|
| a huge number of items, or items that arrive over time (producer/consumer); you want N fixed workers and bounded memory. | [`async worker_pool()`](00_recipes_asyncio.py#L251) |
| you need a repeating background task (heartbeat, token refresh, polling) that can be stopped cleanly. | [`async periodic_task()`](00_recipes_asyncio.py#L279) |
| you want to expose results as a stream (`async for`), e.g. a streaming response or paginating an API. | [`async stream_results()`](00_recipes_asyncio.py#L311) |

**4. SYNC CODE AND CPU WORK INSIDE ASYNC**

| Use when… | Function |
|---|---|
| you must use a SYNCHRONOUS library (requests, SDK, files, time.sleep) inside async code. | [`async call_blocking_function()`](00_recipes_asyncio.py#L328) |
| in an async app you need heavy computation (parsing, hashing, ML). | [`async cpu_in_processes()`](00_recipes_asyncio.py#L339) |

**5. SHARED STATE IN ASYNC**

| Use when… | Function |
|---|---|
| several coroutines update the same state and there's an await BETWEEN read and write (e.g. read balance, await a call, write balance). | [`AsyncCounter`](00_recipes_asyncio.py#L358) |
| many coroutines ask for the same thing at the same moment (cache miss) and you want ONE real call (singleflight). | [`async once_per_key()`](00_recipes_asyncio.py#L378) |

**6. COMMON COMBINATIONS**

| Use when… | Function |
|---|---|
| the classic case: "download N URLs in parallel, at most K at once, retry transient errors, give me successes and failures". | [`async parallel_with_retry()`](00_recipes_asyncio.py#L394) |
| you want to limit concurrency PER host/user/tenant (e.g. at most 2 concurrent requests to the same domain), not globally. | [`async limit_per_key()`](00_recipes_asyncio.py#L420) |
| several phases (download -> process -> save) that should run in parallel with each other, each with its own workers. | [`async staged_pipeline()`](00_recipes_asyncio.py#L437) |
| N coroutines must all start when a signal arrives (e.g. "go!" after setup), or wait until something is ready. | [`async start_all_at_once()`](00_recipes_asyncio.py#L474) |
| "fire and forget": start some work (log, notification, metric) without waiting for it. | [`fire_and_forget()`](00_recipes_asyncio.py#L496) |
| you're in SYNCHRONOUS code (script, test, legacy library) and need to use an async function. | [`call_async_from_sync()`](00_recipes_asyncio.py#L516) |

## Deep dives

Theory plus code in three levels: L1 basic, L2 variant, L3 production.

| File | Topic |
|---|---|
| [`01_asyncio_basics.py`](deep_dives/01_asyncio_basics.py) | basics: gather, Task, TaskGroup, timeout, cancel |
| [`02_semaphore_limit_concurrency.py`](deep_dives/02_semaphore_limit_concurrency.py) | Semaphore and worker pool |
| [`03_to_thread_blocking_calls.py`](deep_dives/03_to_thread_blocking_calls.py) | blocking calls: to_thread / run_in_executor |
| [`04_queue_pipeline_process_pool.py`](deep_dives/04_queue_pipeline_process_pool.py) | Queue pipeline + ProcessPoolExecutor |
