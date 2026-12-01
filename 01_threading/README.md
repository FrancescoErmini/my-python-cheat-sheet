# 01_threading

## Start here: [the basics](00_basics.md)

The core idea through an everyday analogy, the essential operations, the minimal skeleton, a step-by-step walkthrough and the three questions that usually cause confusion.

## Recipes: [`00_recipes_threading.py`](00_recipes_threading.py)

One function per use case. Under each signature: **USE WHEN / WHAT IT DOES / WATCH OUT**.

**1. RUN IN PARALLEL**

| Use when… | Function |
|---|---|
| you apply the same function to many items and none of them fails (or you want the first error to stop everything). | [`parallel_map()`](00_recipes_threading.py#L73) |
| some calls may fail and you still want ALL the results, with successes and failures kept apart. | [`parallel_collect_errors()`](00_recipes_threading.py#L85) |
| you want to handle each result as soon as it arrives (save it, print progress "7/20") instead of waiting for the end. | [`parallel_with_progress()`](00_recipes_threading.py#L105) |
| parallel calls that can fail TRANSIENTLY (timeout, network, 429) and should be retried. | [`parallel_with_retry()`](00_recipes_threading.py#L124) |
| you have a TOTAL time budget and want whatever finished within it, dropping the slow ones. | [`parallel_with_timeout()`](00_recipes_threading.py#L146) |
| if one item fails there is no point continuing (fail-fast), e.g. validating an "all or nothing" batch. | [`parallel_fail_fast()`](00_recipes_threading.py#L164) |
| you can ask several sources for the same thing (replicas, mirrors, providers) and the FIRST valid answer is enough (hedging / race). | [`first_to_answer()`](00_recipes_threading.py#L184) |

**2. SHARED STATE BETWEEN THREADS**

| Use when… | Function |
|---|---|
| several threads increment a global counter (successful calls, errors, bytes downloaded...). | [`ThreadSafeCounter`](00_recipes_threading.py#L210) |
| the shared counter is a bottleneck (millions of increments). | [`count_with_subtotals()`](00_recipes_threading.py#L233) |
| several threads read/write the same map and do "create it if missing" (check-then-act), e.g. a cache or a session registry. | [`ThreadSafeDict`](00_recipes_threading.py#L246) |
| you use threading.Thread directly and need to collect the results. | [`collect_results_from_threads()`](00_recipes_threading.py#L271) |
| an object is NOT thread-safe (HTTP session, sqlite connection, parser) and you want a separate instance per thread. | [`per_thread_object()`](00_recipes_threading.py#L295) |

**3. QUEUES, WORKERS, PRODUCER / CONSUMER**

| Use when… | Function |
|---|---|
| items arrive over time (stream, file, another queue) or are too many to create one future each; you want N fixed workers. | [`producer_consumer()`](00_recipes_threading.py#L315) |
| the work has several phases (download -> process -> save) and you want the phases to run in parallel with each other. | [`staged_pipeline()`](00_recipes_threading.py#L354) |
| you need a periodic background task (heartbeat, metrics flush, polling) that can be stopped cleanly. | [`stoppable_background_worker()`](00_recipes_threading.py#L387) |

**4. LIMIT, COORDINATE, AVOID DEADLOCK**

| Use when… | Function |
|---|---|
| you have many threads but a resource that only handles N concurrent users (API with a connection limit, licences, GPU). | [`limit_resource_access()`](00_recipes_threading.py#L413) |
| parallel calls to an API limited to "N requests per second". | [`pool_with_rate_limit()`](00_recipes_threading.py#L441) |
| you want N threads to start at the SAME instant (load testing, reproducing a race condition). | [`start_all_at_once()`](00_recipes_threading.py#L466) |
| one thread must wait until another produces something (wait/notify), without polling. | [`wait_for_condition()`](00_recipes_threading.py#L491) |
| an operation must take TWO (or more) locks together, e.g. a transfer between two accounts, updating two resources. | [`transfer_without_deadlock()`](00_recipes_threading.py#L517) |
| a lock-protected method calls ANOTHER method that takes the same lock (e.g. deposit_twice -> deposit). | [`ResourceWithNestedMethods`](00_recipes_threading.py#L532) |

## Deep dives

Theory plus code in three levels: L1 basic, L2 variant, L3 production.

| File | Topic |
|---|---|
| [`01_lock_thread_safe_counter.py`](deep_dives/01_lock_thread_safe_counter.py) | Lock: thread-safe shared counter |
| [`02_lock_vs_rlock_condition.py`](deep_dives/02_lock_vs_rlock_condition.py) | Lock vs RLock, Condition |
| [`03_race_condition_check_then_act.py`](deep_dives/03_race_condition_check_then_act.py) | race conditions (check-then-act) |
| [`04_thread_local_aggregation.py`](deep_dives/04_thread_local_aggregation.py) | reduce lock contention (thread-local, map-reduce) |
| [`05_queue_producer_consumer.py`](deep_dives/05_queue_producer_consumer.py) | queue.Queue producer-consumer |
| [`06_queue_resource_pool.py`](deep_dives/06_queue_resource_pool.py) | queue.Queue resource / connection pool |
| [`07_deadlock_lock_ordering.py`](deep_dives/07_deadlock_lock_ordering.py) | deadlock and lock ordering |
| [`08_deadlock_livelock_starvation.py`](deep_dives/08_deadlock_livelock_starvation.py) | deadlock vs livelock vs starvation |
