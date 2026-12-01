# 02_multiprocessing

## Start here: [the basics](00_basics.md)

The core idea through an everyday analogy, the essential operations, the minimal skeleton, a step-by-step walkthrough and the three questions that usually cause confusion.

## Recipes: [`00_recipes_multiprocessing.py`](00_recipes_multiprocessing.py)

One function per use case. Under each signature: **USE WHEN / WHAT IT DOES / WATCH OUT**.

**1. RUN COMPUTATIONS IN PARALLEL**

| Use when… | Function |
|---|---|
| CPU-bound work (computation, parsing, compression, images) on many independent items. | [`parallel_cpu()`](00_recipes_multiprocessing.py#L59) |
| you have MANY small tasks (thousands/millions of fast items). | [`parallel_cpu_many_small()`](00_recipes_multiprocessing.py#L71) |
| some computations may raise and you still want every result, split into successes and failures. | [`parallel_cpu_collect_errors()`](00_recipes_multiprocessing.py#L84) |
| you want to handle results as soon as they're ready without keeping them all in memory, and order doesn't matter. | [`parallel_cpu_streaming_results()`](00_recipes_multiprocessing.py#L103) |
| you need to aggregate lots of data (count words, sum statistics) in parallel. | [`map_reduce()`](00_recipes_multiprocessing.py#L117) |
| a computation might never finish (pathological input) and you want to really kill it after N seconds. | [`with_timeout()`](00_recipes_multiprocessing.py#L139) |

**2. RESOURCES AND STATE ACROSS PROCESSES**

| Use when… | Function |
|---|---|
| each process needs an expensive resource (ML model, connection, large dictionary) loaded ONCE, not per item. | [`expensive_resource_per_process()`](00_recipes_multiprocessing.py#L183) |
| you really need to share a number between processes (global counter). | [`shared_counter_across_processes()`](00_recipes_multiprocessing.py#L201) |
| several processes must write into a common data structure (dict, list). | [`shared_dict_across_processes()`](00_recipes_multiprocessing.py#L221) |
| a producer/consumer pipeline with heavy CPU work per item. | [`producer_consumer_processes()`](00_recipes_multiprocessing.py#L243) |
| you're not sure whether to use threads, processes or asyncio. | [`choose_threads_or_processes()`](00_recipes_multiprocessing.py#L265) |

**3. OTHER COMMON CASES**

| Use when… | Function |
|---|---|
| the function you parallelise takes SEVERAL arguments. | [`multiple_arguments()`](00_recipes_multiprocessing.py#L284) |
| work in processes that can fail transiently and should be retried. | [`parallel_cpu_with_retry()`](00_recipes_multiprocessing.py#L305) |
| "all or nothing": after the first error there is no point continuing. | [`parallel_cpu_fail_fast()`](00_recipes_multiprocessing.py#L318) |
| long computations in processes and you want to show progress. | [`parallel_cpu_with_progress()`](00_recipes_multiprocessing.py#L336) |
| a LARGE array must be read by several processes and copying it (pickle) to each one would be too expensive. | [`shared_memory_large_array()`](00_recipes_multiprocessing.py#L365) |

## Deep dives

Theory plus code in three levels: L1 basic, L2 variant, L3 production.

| File | Topic |
|---|---|
| [`01_gil_threads_vs_processes.py`](deep_dives/01_gil_threads_vs_processes.py) | GIL, CPU-bound vs I/O-bound |
| [`02_threads_vs_processes_vs_asyncio.py`](deep_dives/02_threads_vs_processes_vs_asyncio.py) | threads vs processes vs asyncio |
