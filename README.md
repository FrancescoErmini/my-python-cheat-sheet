# Python Cheat Sheet: AI Solutions Architect interview

37 interview questions + extras, **one runnable file per question**. Every file has:

- a top docstring: **question, short answer, memory HOOK, KEYWORDS, LEVELS**
- code in 3 levels: **L1 basic → L2 variant → L3 production twist** (the follow-up an interviewer usually asks)
- a demo under `if __name__ == "__main__":` → `python 03_resilience_fundamentals/q16_circuit_breaker.py`

Stdlib only, Python 3.11+ (TaskGroup, asyncio.timeout). Optional: `pip install pydantic` (Q24 L3), Redis (Q10, falls back to a fake).

**Find fast:** press `t` on GitHub and type a keyword from the file name (`semaphore`, `breaker`, `singleflight`), or search the repo for a KEYWORD below. Run all: `python run_all.py`. Original Q&A text: [docs/interview_cheat_sheet_37_questions.md](docs/interview_cheat_sheet_37_questions.md).

## Quick pick: "the interviewer asks me to code…"

| Ask | File |
|---|---|
| thread-safe counter / lock | [`q01_thread_safe_counter.py`](01_threading_patterns_typing/q01_thread_safe_counter.py) |
| limit N concurrent async calls | [`q08_async_semaphore_limit_concurrency.py`](02_concurrency_rate_limiting/q08_async_semaphore_limit_concurrency.py) |
| rate limiter (token bucket, sliding window, async wait) | [`q09_rate_limiter_token_bucket_sliding_window.py`](02_concurrency_rate_limiting/q09_rate_limiter_token_bucket_sliding_window.py) |
| retry with backoff + jitter / decorator | [`q15_retry_backoff_jitter.py`](03_resilience_fundamentals/q15_retry_backoff_jitter.py) |
| circuit breaker + fallback | [`q16_circuit_breaker.py`](03_resilience_fundamentals/q16_circuit_breaker.py) |
| LRU cache from scratch / TTL | [`q34_lru_ttl_cache.py`](05_concurrency_failures_caching/q34_lru_ttl_cache.py) |
| dedupe concurrent LLM calls (singleflight) | [`q33_singleflight_cache_stampede.py`](05_concurrency_failures_caching/q33_singleflight_cache_stampede.py) |
| producer-consumer (async + process pool) | [`q12_async_download_cpu_process_pool_pipeline.py`](02_concurrency_rate_limiting/q12_async_download_cpu_process_pool_pipeline.py) |
| producer-consumer (threads) | [`producer_consumer_threads.py`](06_extras/producer_consumer_threads.py) |
| connection pool | [`q23_thread_safe_connection_pool.py`](04_oop_architecture/q23_thread_safe_connection_pool.py) |
| multi-provider LLM (adapter/strategy/factory/DI) | [`q04_switch_llm_provider_patterns.py`](01_threading_patterns_typing/q04_switch_llm_provider_patterns.py) |
| full AI gateway, all patterns together | [`mini_ai_gateway.py`](06_extras/mini_ai_gateway.py) |
| call sync tool from async agent | [`q37_async_call_blocking_tool.py`](05_concurrency_failures_caching/q37_async_call_blocking_tool.py) |
| structured output / tool calling / agent loop | [`llm_structured_output_and_tools.py`](06_extras/llm_structured_output_and_tools.py) |
| hexagonal RAG | [`q36_hexagonal_architecture_rag.py`](05_concurrency_failures_caching/q36_hexagonal_architecture_rag.py) |
| stream a huge JSONL file | [`q20_stream_large_jsonl_file.py`](03_resilience_fundamentals/q20_stream_large_jsonl_file.py) |
| idempotency key | [`q17_idempotency_key.py`](03_resilience_fundamentals/q17_idempotency_key.py) |
| asyncio gather / TaskGroup / timeout / cancel | [`asyncio_basics.py`](06_extras/asyncio_basics.py) |

## 1. Threading, design patterns & typing

| # | Question | Memory hook | File |
|---|---|---|---|
| Q01 | How do you make a shared counter thread-safe? | Mutual exclusion - one thread at a time. | [`q01_thread_safe_counter.py`](01_threading_patterns_typing/q01_thread_safe_counter.py) |
| Q02 | How do you reduce lock contention on a shared counter? | Thread-local aggregation - count locally, merge globally. | [`q02_thread_local_aggregation.py`](01_threading_patterns_typing/q02_thread_local_aggregation.py) |
| Q03 | What is the difference between Lock and RLock? | RLock = Reentrant Lock. | [`q03_lock_vs_rlock.py`](01_threading_patterns_typing/q03_lock_vs_rlock.py) |
| Q04 | How do you switch LLM providers without changing business logic? | Adapter adapts, Strategy selects, Factory creates, DI injects. | [`q04_switch_llm_provider_patterns.py`](01_threading_patterns_typing/q04_switch_llm_provider_patterns.py) |
| Q05 | ABC vs Protocol: when would you use each? | ABC: what you inherit. Protocol: what you can do. | [`q05_abc_vs_protocol.py`](01_threading_patterns_typing/q05_abc_vs_protocol.py) |
| Q06 | Why do Protocol and Dependency Injection simplify testing? | Depend on contracts, not implementations. | [`q06_protocol_di_testing.py`](01_threading_patterns_typing/q06_protocol_di_testing.py) |

## 2. Concurrency, rate limiting & typing

| # | Question | Memory hook | File |
|---|---|---|---|
| Q07 | Threads, processes or asyncio for concurrent HTTP requests? | I/O-bound: asyncio or threads. CPU-bound: processes. | [`q07_threads_vs_processes_vs_asyncio.py`](02_concurrency_rate_limiting/q07_threads_vs_processes_vs_asyncio.py) |
| Q08 | How do you limit 10,000 async requests to 10 concurrent calls? | Semaphore - limit in-flight operations. | [`q08_async_semaphore_limit_concurrency.py`](02_concurrency_rate_limiting/q08_async_semaphore_limit_concurrency.py) |
| Q09 | How do you enforce 100 requests per minute? | Concurrency limits simultaneous work; rate limiting limits work over time. | [`q09_rate_limiter_token_bucket_sliding_window.py`](02_concurrency_rate_limiting/q09_rate_limiter_token_bucket_sliding_window.py) |
| Q10 | How do you share a rate limit across five Kubernetes pods? | Shared state + atomic update = distributed rate limiter. | [`q10_distributed_rate_limiter_redis.py`](02_concurrency_rate_limiting/q10_distributed_rate_limiter_redis.py) |
| Q11 | What is the GIL and why does it matter? | GIL - concurrency is not necessarily parallelism. | [`q11_gil.py`](02_concurrency_rate_limiting/q11_gil.py) |
| Q12 | How do you combine async downloads with CPU-intensive processing? | Producer-Consumer + backpressure: overlap I/O and CPU, bound memory. | [`q12_async_download_cpu_process_pool_pipeline.py`](02_concurrency_rate_limiting/q12_async_download_cpu_process_pool_pipeline.py) |
| Q13 | How do you implement a type-safe generic cache? | Generics preserve type information; TypeVar links input and output types. | [`q13_generic_cache_typevar.py`](02_concurrency_rate_limiting/q13_generic_cache_typevar.py) |
| Q14 | What is the difference between Any and object? | Any bypasses checks; object requires proof. | [`q14_any_vs_object.py`](02_concurrency_rate_limiting/q14_any_vs_object.py) |

## 3. Resilience & Python fundamentals

| # | Question | Memory hook | File |
|---|---|---|---|
| Q15 | Should you retry timeouts, HTTP 429 and HTTP 401? | Retry transient failures; fail fast on permanent failures. | [`q15_retry_backoff_jitter.py`](03_resilience_fundamentals/q15_retry_backoff_jitter.py) |
| Q16 | What pattern protects an application from a failing LLM provider? | Closed -> Open -> Half-open. Stop retry storms. | [`q16_circuit_breaker.py`](03_resilience_fundamentals/q16_circuit_breaker.py) |
| Q17 | How do you avoid duplicate report generation after a retry? | Same key, same logical operation. Idempotency != exactly-once execution. | [`q17_idempotency_key.py`](03_resilience_fundamentals/q17_idempotency_key.py) |
| Q18 | Adapter vs Decorator: what is the difference? | Adapter changes the interface; Decorator adds behavior. | [`q18_adapter_vs_decorator.py`](03_resilience_fundamentals/q18_adapter_vs_decorator.py) |
| Q19 | Shallow copy vs deep copy: what happens to nested lists? | Shallow shares; deep duplicates. | [`q19_shallow_vs_deep_copy.py`](03_resilience_fundamentals/q19_shallow_vs_deep_copy.py) |
| Q20 | How do you process a 20 GB JSON Lines file with 8 GB RAM? | Stream, don't load. Lazy evaluation. | [`q20_stream_large_jsonl_file.py`](03_resilience_fundamentals/q20_stream_large_jsonl_file.py) |
| Q21 | What is the difference between yield and return? | Return ends; yield pauses and resumes. | [`q21_yield_vs_return_generators.py`](03_resilience_fundamentals/q21_yield_vs_return_generators.py) |
| Q22 | How does a context manager work? | Acquire -> use -> release. Guaranteed cleanup. | [`q22_context_manager.py`](03_resilience_fundamentals/q22_context_manager.py) |

## 4. OOP & architecture

| # | Question | Memory hook | File |
|---|---|---|---|
| Q23 | How do you build a thread-safe database connection pool? | Borrow, use, return. Bounded pool + thread-safe queue. | [`q23_thread_safe_connection_pool.py`](04_oop_architecture/q23_thread_safe_connection_pool.py) |
| Q24 | Dataclass vs Pydantic model: when do you use each? | Pydantic at boundaries; dataclasses for internal data. | [`q24_dataclass_vs_pydantic.py`](04_oop_architecture/q24_dataclass_vs_pydantic.py) |
| Q25 | How do you implement a plugin architecture? | Open-Closed Principle: open for extension, closed for modification. | [`q25_plugin_architecture.py`](04_oop_architecture/q25_plugin_architecture.py) |
| Q26 | Composition vs inheritance: why prefer composition? | Inheritance = is-a. Composition = has-a. Favor composition over inheritance. | [`q26_composition_vs_inheritance.py`](04_oop_architecture/q26_composition_vs_inheritance.py) |
| Q27 | Which SOLID principle is affected by directly creating dependencies? | DIP is the principle; DI is a technique. | [`q27_solid_dependency_inversion.py`](04_oop_architecture/q27_solid_dependency_inversion.py) |
| Q28 | Instance vs class vs static methods? | self = instance; cls = class; neither = static. | [`q28_instance_class_static_methods.py`](04_oop_architecture/q28_instance_class_static_methods.py) |
| Q29 | Why are mutable default arguments dangerous? | Defaults are created at definition time, not call time. | [`q29_mutable_default_arguments.py`](04_oop_architecture/q29_mutable_default_arguments.py) |

## 5. Concurrency failures, caching & architecture

| # | Question | Memory hook | File |
|---|---|---|---|
| Q30 | Can a dictionary check-then-insert race occur despite the GIL? | The GIL is not a substitute for thread safety. | [`q30_check_then_act_race_gil.py`](05_concurrency_failures_caching/q30_check_then_act_race_gil.py) |
| Q31 | What is a deadlock and how do you prevent it? | Circular wait -> deadlock. Consistent lock ordering breaks the cycle. | [`q31_deadlock_lock_ordering.py`](05_concurrency_failures_caching/q31_deadlock_lock_ordering.py) |
| Q32 | Deadlock vs livelock vs starvation? | Deadlock: stopped. Livelock: moving nowhere. Starvation: left behind. | [`q32_deadlock_livelock_starvation.py`](05_concurrency_failures_caching/q32_deadlock_livelock_starvation.py) |
| Q33 | How do you prevent duplicate LLM calls on a cache miss? | Cache stampede -> request coalescing: one key, one in-flight call. | [`q33_singleflight_cache_stampede.py`](05_concurrency_failures_caching/q33_singleflight_cache_stampede.py) |
| Q34 | What is the difference between LRU and TTL caches? | LRU = capacity. TTL = freshness. | [`q34_lru_ttl_cache.py`](05_concurrency_failures_caching/q34_lru_ttl_cache.py) |
| Q35 | Repository vs DAO: what problem do they solve? | DAO speaks persistence; Repository speaks domain. | [`q35_repository_vs_dao.py`](05_concurrency_failures_caching/q35_repository_vs_dao.py) |
| Q36 | How do you apply Hexagonal Architecture to a RAG application? | Ports define contracts; adapters implement them. Dependencies point inward. | [`q36_hexagonal_architecture_rag.py`](05_concurrency_failures_caching/q36_hexagonal_architecture_rag.py) |
| Q37 | How do you call a blocking HTTP tool from an async AI agent? | Never block the event loop. Offload blocking I/O to threads. | [`q37_async_call_blocking_tool.py`](05_concurrency_failures_caching/q37_async_call_blocking_tool.py) |

## 6. Extras for live coding

| # | Question | Memory hook | File |
|---|---|---|---|
| EXTRA | asyncio essentials for live coding | Asyncio overlaps waiting, not CPU work. | [`asyncio_basics.py`](06_extras/asyncio_basics.py) |
| EXTRA | LLM structured output, tool calling & validation loop (stdlib-first) | Never trust LLM output: parse, validate, bound the retries. | [`llm_structured_output_and_tools.py`](06_extras/llm_structured_output_and_tools.py) |
| EXTRA | Mini async AI Gateway: all patterns together (likely live-coding task) | Adapter adapts, Strategy selects, Factory creates, DI injects, Decorators add cross-cutting behavior. | [`mini_ai_gateway.py`](06_extras/mini_ai_gateway.py) |
| EXTRA | Producer-Consumer with threads and backpressure | Decouple production from consumption; bound the buffer. | [`producer_consumer_threads.py`](06_extras/producer_consumer_threads.py) |

## Keyword index

Ctrl+F here, then click.

- **401**: [Q15](03_resilience_fundamentals/q15_retry_backoff_jitter.py)
- **429**: [Q09](02_concurrency_rate_limiting/q09_rate_limiter_token_bucket_sliding_window.py), [Q15](03_resilience_fundamentals/q15_retry_backoff_jitter.py)
- **[[0]*3]*3 trap**: [Q19](03_resilience_fundamentals/q19_shallow_vs_deep_copy.py)
- **__deepcopy__**: [Q19](03_resilience_fundamentals/q19_shallow_vs_deep_copy.py)
- **__defaults__**: [Q29](04_oop_architecture/q29_mutable_default_arguments.py)
- **__enter__**: [Q22](03_resilience_fundamentals/q22_context_manager.py)
- **__exit__**: [Q22](03_resilience_fundamentals/q22_context_manager.py)
- **__init_subclass__**: [Q25](04_oop_architecture/q25_plugin_architecture.py)
- **__post_init__**: [Q24](04_oop_architecture/q24_dataclass_vs_pydantic.py)
- **abc.abc**: [Q05](01_threading_patterns_typing/q05_abc_vs_protocol.py)
- **abstractmethod**: [Q05](01_threading_patterns_typing/q05_abc_vs_protocol.py)
- **acquire timeout**: [Q31](05_concurrency_failures_caching/q31_deadlock_lock_ordering.py)
- **adapter pattern**: [Q04](01_threading_patterns_typing/q04_switch_llm_provider_patterns.py), [Q18](03_resilience_fundamentals/q18_adapter_vs_decorator.py)
- **agent loop**: [EXTRA](06_extras/llm_structured_output_and_tools.py)
- **ai agent tool**: [Q37](05_concurrency_failures_caching/q37_async_call_blocking_tool.py)
- **ai gateway**: [EXTRA](06_extras/mini_ai_gateway.py)
- **aiohttp**: [Q07](02_concurrency_rate_limiting/q07_threads_vs_processes_vs_asyncio.py)
- **aliasing**: [Q19](03_resilience_fundamentals/q19_shallow_vs_deep_copy.py)
- **alternative constructor**: [Q28](04_oop_architecture/q28_instance_class_static_methods.py)
- **as_completed**: [EXTRA](06_extras/asyncio_basics.py)
- **async decorator**: [EXTRA](06_extras/mini_ai_gateway.py)
- **async generator**: [Q21](03_resilience_fundamentals/q21_yield_vs_return_generators.py)
- **async rate limiter**: [Q09](02_concurrency_rate_limiting/q09_rate_limiter_token_bucket_sliding_window.py)
- **asynccontextmanager**: [Q22](03_resilience_fundamentals/q22_context_manager.py)
- **asyncio**: [EXTRA](06_extras/asyncio_basics.py)
- **asyncio vs threading vs multiprocessing**: [Q07](02_concurrency_rate_limiting/q07_threads_vs_processes_vs_asyncio.py)
- **asyncio.gather**: [Q07](02_concurrency_rate_limiting/q07_threads_vs_processes_vs_asyncio.py)
- **asyncio.queue**: [Q08](02_concurrency_rate_limiting/q08_async_semaphore_limit_concurrency.py)
- **asyncio.queue maxsize**: [Q12](02_concurrency_rate_limiting/q12_async_download_cpu_process_pool_pipeline.py)
- **asyncio.run**: [EXTRA](06_extras/asyncio_basics.py)
- **asyncio.semaphore**: [Q08](02_concurrency_rate_limiting/q08_async_semaphore_limit_concurrency.py)
- **asyncio.shield**: [Q33](05_concurrency_failures_caching/q33_singleflight_cache_stampede.py)
- **asyncio.timeout**: [Q15](03_resilience_fundamentals/q15_retry_backoff_jitter.py), [EXTRA](06_extras/asyncio_basics.py)
- **asyncio.to_thread**: [Q37](05_concurrency_failures_caching/q37_async_call_blocking_tool.py)
- **asyncpg**: [Q23](04_oop_architecture/q23_thread_safe_connection_pool.py)
- **at-least-once**: [Q17](03_resilience_fundamentals/q17_idempotency_key.py)
- **atomic**: [Q10](02_concurrency_rate_limiting/q10_distributed_rate_limiter_redis.py), [Q30](05_concurrency_failures_caching/q30_check_then_act_race_gil.py)
- **backpressure**: [Q12](02_concurrency_rate_limiting/q12_async_download_cpu_process_pool_pipeline.py), [EXTRA](06_extras/producer_consumer_threads.py)
- **bank transfer**: [Q31](05_concurrency_failures_caching/q31_deadlock_lock_ordering.py)
- **basemodel**: [Q24](04_oop_architecture/q24_dataclass_vs_pydantic.py)
- **batched**: [Q20](03_resilience_fundamentals/q20_stream_large_jsonl_file.py)
- **blocking call**: [Q37](05_concurrency_failures_caching/q37_async_call_blocking_tool.py)
- **bounded buffer**: [EXTRA](06_extras/producer_consumer_threads.py)
- **bounded concurrency**: [Q08](02_concurrency_rate_limiting/q08_async_semaphore_limit_concurrency.py)
- **bounded typevar**: [Q13](02_concurrency_rate_limiting/q13_generic_cache_typevar.py)
- **cache**: [EXTRA](06_extras/mini_ai_gateway.py)
- **cache key**: [Q33](05_concurrency_failures_caching/q33_singleflight_cache_stampede.py)
- **cache stampede**: [Q33](05_concurrency_failures_caching/q33_singleflight_cache_stampede.py)
- **cache_info**: [Q34](05_concurrency_failures_caching/q34_lru_ttl_cache.py)
- **cachetools**: [Q34](05_concurrency_failures_caching/q34_lru_ttl_cache.py)
- **caching decorator**: [Q18](03_resilience_fundamentals/q18_adapter_vs_decorator.py)
- **cancel**: [EXTRA](06_extras/asyncio_basics.py)
- **cancellederror**: [EXTRA](06_extras/asyncio_basics.py)
- **check-then-act**: [Q30](05_concurrency_failures_caching/q30_check_then_act_race_gil.py)
- **chunk**: [Q20](03_resilience_fundamentals/q20_stream_large_jsonl_file.py)
- **circuit breaker**: [Q16](03_resilience_fundamentals/q16_circuit_breaker.py), [EXTRA](06_extras/mini_ai_gateway.py)
- **circular wait**: [Q31](05_concurrency_failures_caching/q31_deadlock_lock_ordering.py)
- **class explosion**: [Q26](04_oop_architecture/q26_composition_vs_inheritance.py)
- **class variable**: [Q28](04_oop_architecture/q28_instance_class_static_methods.py)
- **classmethod**: [Q28](04_oop_architecture/q28_instance_class_static_methods.py)
- **clean architecture**: [Q36](05_concurrency_failures_caching/q36_hexagonal_architecture_rag.py)
- **cleanup**: [Q22](03_resilience_fundamentals/q22_context_manager.py)
- **closed open half-open**: [Q16](03_resilience_fundamentals/q16_circuit_breaker.py)
- **cls**: [Q28](04_oop_architecture/q28_instance_class_static_methods.py)
- **coffman conditions**: [Q31](05_concurrency_failures_caching/q31_deadlock_lock_ordering.py)
- **composition over inheritance**: [Q26](04_oop_architecture/q26_composition_vs_inheritance.py)
- **composition root**: [Q27](04_oop_architecture/q27_solid_dependency_inversion.py), [Q36](05_concurrency_failures_caching/q36_hexagonal_architecture_rag.py), [EXTRA](06_extras/mini_ai_gateway.py)
- **connection pool**: [Q23](04_oop_architecture/q23_thread_safe_connection_pool.py)
- **constructor injection**: [Q06](01_threading_patterns_typing/q06_protocol_di_testing.py), [Q27](04_oop_architecture/q27_solid_dependency_inversion.py)
- **context manager**: [Q22](03_resilience_fundamentals/q22_context_manager.py), [Q23](04_oop_architecture/q23_thread_safe_connection_pool.py)
- **contextlib**: [Q22](03_resilience_fundamentals/q22_context_manager.py)
- **contextmanager**: [Q22](03_resilience_fundamentals/q22_context_manager.py)
- **cooldown**: [Q16](03_resilience_fundamentals/q16_circuit_breaker.py)
- **copy.copy**: [Q19](03_resilience_fundamentals/q19_shallow_vs_deep_copy.py)
- **copy.deepcopy**: [Q19](03_resilience_fundamentals/q19_shallow_vs_deep_copy.py)
- **coroutine**: [EXTRA](06_extras/asyncio_basics.py)
- **count += 1 not atomic**: [Q01](01_threading_patterns_typing/q01_thread_safe_counter.py)
- **cpu-bound**: [Q07](02_concurrency_rate_limiting/q07_threads_vs_processes_vs_asyncio.py), [Q11](02_concurrency_rate_limiting/q11_gil.py)
- **cpython**: [Q11](02_concurrency_rate_limiting/q11_gil.py)
- **create_task**: [EXTRA](06_extras/asyncio_basics.py)
- **critical section**: [Q01](01_threading_patterns_typing/q01_thread_safe_counter.py)
- **dao**: [Q35](05_concurrency_failures_caching/q35_repository_vs_dao.py)
- **data access object**: [Q35](05_concurrency_failures_caching/q35_repository_vs_dao.py)
- **dataclass**: [Q24](04_oop_architecture/q24_dataclass_vs_pydantic.py)
- **deadline**: [Q15](03_resilience_fundamentals/q15_retry_backoff_jitter.py)
- **deadlock**: [Q31](05_concurrency_failures_caching/q31_deadlock_lock_ordering.py), [Q32](05_concurrency_failures_caching/q32_deadlock_livelock_starvation.py)
- **decorator pattern**: [Q18](03_resilience_fundamentals/q18_adapter_vs_decorator.py)
- **deduplication**: [Q17](03_resilience_fundamentals/q17_idempotency_key.py)
- **deep copy**: [Q19](03_resilience_fundamentals/q19_shallow_vs_deep_copy.py)
- **default list**: [Q29](04_oop_architecture/q29_mutable_default_arguments.py)
- **default_factory**: [Q24](04_oop_architecture/q24_dataclass_vs_pydantic.py), [Q29](04_oop_architecture/q29_mutable_default_arguments.py)
- **delegation**: [Q26](04_oop_architecture/q26_composition_vs_inheritance.py)
- **dependency injection**: [Q04](01_threading_patterns_typing/q04_switch_llm_provider_patterns.py), [Q06](01_threading_patterns_typing/q06_protocol_di_testing.py), [Q27](04_oop_architecture/q27_solid_dependency_inversion.py)
- **dependency inversion**: [Q27](04_oop_architecture/q27_solid_dependency_inversion.py)
- **design patterns together**: [EXTRA](06_extras/mini_ai_gateway.py)
- **dining philosophers**: [Q31](05_concurrency_failures_caching/q31_deadlock_lock_ordering.py)
- **dip**: [Q27](04_oop_architecture/q27_solid_dependency_inversion.py)
- **distributed rate limiting**: [Q10](02_concurrency_rate_limiting/q10_distributed_rate_limiter_redis.py)
- **dogpile**: [Q33](05_concurrency_failures_caching/q33_singleflight_cache_stampede.py)
- **domain model**: [Q35](05_concurrency_failures_caching/q35_repository_vs_dao.py)
- **double-checked locking**: [Q30](05_concurrency_failures_caching/q30_check_then_act_race_gil.py)
- **driven adapter**: [Q36](05_concurrency_failures_caching/q36_hexagonal_architecture_rag.py)
- **driving adapter**: [Q36](05_concurrency_failures_caching/q36_hexagonal_architecture_rag.py)
- **duck typing**: [Q05](01_threading_patterns_typing/q05_abc_vs_protocol.py)
- **dynamic loading**: [Q25](04_oop_architecture/q25_plugin_architecture.py)
- **entry_points**: [Q25](04_oop_architecture/q25_plugin_architecture.py)
- **escape hatch**: [Q14](02_concurrency_rate_limiting/q14_any_vs_object.py)
- **eval**: [Q10](02_concurrency_rate_limiting/q10_distributed_rate_limiter_redis.py)
- **event loop**: [EXTRA](06_extras/asyncio_basics.py)
- **event loop blocked**: [Q37](05_concurrency_failures_caching/q37_async_call_blocking_tool.py)
- **eviction**: [Q34](05_concurrency_failures_caching/q34_lru_ttl_cache.py)
- **exactly-once**: [Q17](03_resilience_fundamentals/q17_idempotency_key.py)
- **exitstack**: [Q22](03_resilience_fundamentals/q22_context_manager.py)
- **expiry**: [Q34](05_concurrency_failures_caching/q34_lru_ttl_cache.py)
- **exponential backoff**: [Q15](03_resilience_fundamentals/q15_retry_backoff_jitter.py)
- **factory**: [Q25](04_oop_architecture/q25_plugin_architecture.py)
- **factory method**: [Q28](04_oop_architecture/q28_instance_class_static_methods.py)
- **factory pattern**: [Q04](01_threading_patterns_typing/q04_switch_llm_provider_patterns.py)
- **fail fast**: [Q16](03_resilience_fundamentals/q16_circuit_breaker.py)
- **fail open fail closed**: [Q10](02_concurrency_rate_limiting/q10_distributed_rate_limiter_redis.py)
- **failure threshold**: [Q16](03_resilience_fundamentals/q16_circuit_breaker.py)
- **fair lock**: [Q32](05_concurrency_failures_caching/q32_deadlock_livelock_starvation.py)
- **fairness**: [Q32](05_concurrency_failures_caching/q32_deadlock_livelock_starvation.py)
- **fake**: [Q06](01_threading_patterns_typing/q06_protocol_di_testing.py)
- **fallback**: [Q16](03_resilience_fundamentals/q16_circuit_breaker.py), [EXTRA](06_extras/mini_ai_gateway.py)
- **field**: [Q24](04_oop_architecture/q24_dataclass_vs_pydantic.py)
- **field_validator**: [Q24](04_oop_architecture/q24_dataclass_vs_pydantic.py)
- **fifo queue**: [Q32](05_concurrency_failures_caching/q32_deadlock_livelock_starvation.py)
- **free-threaded**: [Q11](02_concurrency_rate_limiting/q11_gil.py)
- **frozen**: [Q24](04_oop_architecture/q24_dataclass_vs_pydantic.py)
- **full jitter**: [Q15](03_resilience_fundamentals/q15_retry_backoff_jitter.py)
- **function calling**: [EXTRA](06_extras/llm_structured_output_and_tools.py)
- **functools.cache**: [Q34](05_concurrency_failures_caching/q34_lru_ttl_cache.py)
- **functools.lru_cache**: [Q34](05_concurrency_failures_caching/q34_lru_ttl_cache.py)
- **functools.wraps**: [Q18](03_resilience_fundamentals/q18_adapter_vs_decorator.py)
- **future**: [Q33](05_concurrency_failures_caching/q33_singleflight_cache_stampede.py), [EXTRA](06_extras/asyncio_basics.py)
- **gather**: [Q08](02_concurrency_rate_limiting/q08_async_semaphore_limit_concurrency.py), [EXTRA](06_extras/asyncio_basics.py)
- **generator**: [Q20](03_resilience_fundamentals/q20_stream_large_jsonl_file.py), [Q21](03_resilience_fundamentals/q21_yield_vs_return_generators.py)
- **generator expression**: [Q21](03_resilience_fundamentals/q21_yield_vs_return_generators.py)
- **generic**: [Q13](02_concurrency_rate_limiting/q13_generic_cache_typevar.py)
- **generic class**: [Q13](02_concurrency_rate_limiting/q13_generic_cache_typevar.py)
- **gil**: [Q11](02_concurrency_rate_limiting/q11_gil.py), [Q30](05_concurrency_failures_caching/q30_check_then_act_race_gil.py)
- **global interpreter lock**: [Q11](02_concurrency_rate_limiting/q11_gil.py)
- **gof**: [Q18](03_resilience_fundamentals/q18_adapter_vs_decorator.py)
- **has-a**: [Q26](04_oop_architecture/q26_composition_vs_inheritance.py)
- **health check**: [Q23](04_oop_architecture/q23_thread_safe_connection_pool.py)
- **hexagonal architecture**: [Q36](05_concurrency_failures_caching/q36_hexagonal_architecture_rag.py)
- **httpx**: [Q07](02_concurrency_rate_limiting/q07_threads_vs_processes_vs_asyncio.py), [Q37](05_concurrency_failures_caching/q37_async_call_blocking_tool.py)
- **hybrid pipeline**: [Q12](02_concurrency_rate_limiting/q12_async_download_cpu_process_pool_pipeline.py)
- **i/o-bound**: [Q07](02_concurrency_rate_limiting/q07_threads_vs_processes_vs_asyncio.py), [Q11](02_concurrency_rate_limiting/q11_gil.py)
- **idempotency key**: [Q17](03_resilience_fundamentals/q17_idempotency_key.py)
- **idempotent**: [Q17](03_resilience_fundamentals/q17_idempotency_key.py)
- **ijson**: [Q20](03_resilience_fundamentals/q20_stream_large_jsonl_file.py)
- **importlib.import_module**: [Q25](04_oop_architecture/q25_plugin_architecture.py)
- **importlib.metadata**: [Q25](04_oop_architecture/q25_plugin_architecture.py)
- **in-flight dedup**: [Q33](05_concurrency_failures_caching/q33_singleflight_cache_stampede.py)
- **in-memory repository**: [Q35](05_concurrency_failures_caching/q35_repository_vs_dao.py)
- **incr expire**: [Q10](02_concurrency_rate_limiting/q10_distributed_rate_limiter_redis.py)
- **instance method**: [Q28](04_oop_architecture/q28_instance_class_static_methods.py)
- **interface**: [Q05](01_threading_patterns_typing/q05_abc_vs_protocol.py)
- **interface segregation**: [Q27](04_oop_architecture/q27_solid_dependency_inversion.py)
- **is-a**: [Q26](04_oop_architecture/q26_composition_vs_inheritance.py)
- **isinstance**: [Q14](02_concurrency_rate_limiting/q14_any_vs_object.py)
- **iterator**: [Q21](03_resilience_fundamentals/q21_yield_vs_return_generators.py)
- **itertools.islice**: [Q20](03_resilience_fundamentals/q20_stream_large_jsonl_file.py)
- **jitter**: [Q15](03_resilience_fundamentals/q15_retry_backoff_jitter.py), [Q32](05_concurrency_failures_caching/q32_deadlock_livelock_starvation.py)
- **join**: [EXTRA](06_extras/producer_consumer_threads.py)
- **json lines**: [Q20](03_resilience_fundamentals/q20_stream_large_jsonl_file.py)
- **json mode**: [EXTRA](06_extras/llm_structured_output_and_tools.py)
- **json schema**: [Q24](04_oop_architecture/q24_dataclass_vs_pydantic.py)
- **json.loads**: [EXTRA](06_extras/llm_structured_output_and_tools.py)
- **jsondecodeerror**: [EXTRA](06_extras/llm_structured_output_and_tools.py)
- **jsonl**: [Q20](03_resilience_fundamentals/q20_stream_large_jsonl_file.py)
- **jupyter await**: [EXTRA](06_extras/asyncio_basics.py)
- **kubernetes pods**: [Q10](02_concurrency_rate_limiting/q10_distributed_rate_limiter_redis.py)
- **large file**: [Q20](03_resilience_fundamentals/q20_stream_large_jsonl_file.py)
- **late binding closure**: [Q29](04_oop_architecture/q29_mutable_default_arguments.py)
- **lazy**: [Q20](03_resilience_fundamentals/q20_stream_large_jsonl_file.py), [Q21](03_resilience_fundamentals/q21_yield_vs_return_generators.py)
- **lazy initialization**: [Q30](05_concurrency_failures_caching/q30_check_then_act_race_gil.py)
- **leaky bucket**: [Q09](02_concurrency_rate_limiting/q09_rate_limiter_token_bucket_sliding_window.py)
- **limit parallel calls**: [Q08](02_concurrency_rate_limiting/q08_async_semaphore_limit_concurrency.py)
- **liskov**: [Q27](04_oop_architecture/q27_solid_dependency_inversion.py)
- **liskov substitution**: [Q26](04_oop_architecture/q26_composition_vs_inheritance.py)
- **livelock**: [Q32](05_concurrency_failures_caching/q32_deadlock_livelock_starvation.py)
- **llm gateway**: [Q04](01_threading_patterns_typing/q04_switch_llm_provider_patterns.py), [EXTRA](06_extras/mini_ai_gateway.py)
- **local subtotal**: [Q02](01_threading_patterns_typing/q02_thread_local_aggregation.py)
- **lock contention**: [Q02](01_threading_patterns_typing/q02_thread_local_aggregation.py)
- **lock ordering**: [Q31](05_concurrency_failures_caching/q31_deadlock_lock_ordering.py)
- **lock vs rlock**: [Q03](01_threading_patterns_typing/q03_lock_vs_rlock.py)
- **logging decorator**: [Q18](03_resilience_fundamentals/q18_adapter_vs_decorator.py)
- **lru cache**: [Q34](05_concurrency_failures_caching/q34_lru_ttl_cache.py)
- **lua script**: [Q10](02_concurrency_rate_limiting/q10_distributed_rate_limiter_redis.py)
- **max concurrent requests**: [Q08](02_concurrency_rate_limiting/q08_async_semaphore_limit_concurrency.py)
- **maxsize**: [EXTRA](06_extras/producer_consumer_threads.py)
- **memory efficient**: [Q20](03_resilience_fundamentals/q20_stream_large_jsonl_file.py)
- **merge**: [Q02](01_threading_patterns_typing/q02_thread_local_aggregation.py)
- **mixin**: [Q26](04_oop_architecture/q26_composition_vs_inheritance.py)
- **mock**: [Q06](01_threading_patterns_typing/q06_protocol_di_testing.py)
- **model_dump**: [Q24](04_oop_architecture/q24_dataclass_vs_pydantic.py)
- **model_validate_json**: [Q24](04_oop_architecture/q24_dataclass_vs_pydantic.py)
- **monotonic**: [Q09](02_concurrency_rate_limiting/q09_rate_limiter_token_bucket_sliding_window.py)
- **move_to_end**: [Q34](05_concurrency_failures_caching/q34_lru_ttl_cache.py)
- **multi-provider**: [Q04](01_threading_patterns_typing/q04_switch_llm_provider_patterns.py), [EXTRA](06_extras/mini_ai_gateway.py)
- **mutable**: [Q19](03_resilience_fundamentals/q19_shallow_vs_deep_copy.py)
- **mutable default argument**: [Q29](04_oop_architecture/q29_mutable_default_arguments.py)
- **mutex**: [Q01](01_threading_patterns_typing/q01_thread_safe_counter.py)
- **mypy**: [Q13](02_concurrency_rate_limiting/q13_generic_cache_typevar.py), [Q14](02_concurrency_rate_limiting/q14_any_vs_object.py)
- **neo4j**: [Q36](05_concurrency_failures_caching/q36_hexagonal_architecture_rag.py)
- **nested acquire**: [Q03](01_threading_patterns_typing/q03_lock_vs_rlock.py)
- **nested list**: [Q19](03_resilience_fundamentals/q19_shallow_vs_deep_copy.py)
- **nested locks**: [Q31](05_concurrency_failures_caching/q31_deadlock_lock_ordering.py)
- **next**: [Q21](03_resilience_fundamentals/q21_yield_vs_return_generators.py)
- **nogil**: [Q11](02_concurrency_rate_limiting/q11_gil.py)
- **nominal typing**: [Q05](01_threading_patterns_typing/q05_abc_vs_protocol.py)
- **none sentinel**: [Q29](04_oop_architecture/q29_mutable_default_arguments.py)
- **object**: [Q14](02_concurrency_rate_limiting/q14_any_vs_object.py)
- **on conflict do nothing**: [Q17](03_resilience_fundamentals/q17_idempotency_key.py)
- **open closed**: [Q27](04_oop_architecture/q27_solid_dependency_inversion.py)
- **open closed principle**: [Q25](04_oop_architecture/q25_plugin_architecture.py)
- **openai gemini anthropic**: [Q04](01_threading_patterns_typing/q04_switch_llm_provider_patterns.py)
- **ordereddict**: [Q34](05_concurrency_failures_caching/q34_lru_ttl_cache.py)
- **orm**: [Q35](05_concurrency_failures_caching/q35_repository_vs_dao.py)
- **owner thread**: [Q03](01_threading_patterns_typing/q03_lock_vs_rlock.py)
- **parallelism vs concurrency**: [Q11](02_concurrency_rate_limiting/q11_gil.py)
- **pep 695**: [Q13](02_concurrency_rate_limiting/q13_generic_cache_typevar.py)
- **pep 703**: [Q11](02_concurrency_rate_limiting/q11_gil.py)
- **per-key lock**: [Q30](05_concurrency_failures_caching/q30_check_then_act_race_gil.py)
- **persistence**: [Q35](05_concurrency_failures_caching/q35_repository_vs_dao.py)
- **pgvector**: [Q36](05_concurrency_failures_caching/q36_hexagonal_architecture_rag.py)
- **plugin**: [Q25](04_oop_architecture/q25_plugin_architecture.py)
- **poison pill**: [EXTRA](06_extras/producer_consumer_threads.py)
- **ports and adapters**: [Q36](05_concurrency_failures_caching/q36_hexagonal_architecture_rag.py)
- **priority inversion**: [Q32](05_concurrency_failures_caching/q32_deadlock_livelock_starvation.py)
- **processpoolexecutor**: [Q07](02_concurrency_rate_limiting/q07_threads_vs_processes_vs_asyncio.py), [Q12](02_concurrency_rate_limiting/q12_async_download_cpu_process_pool_pipeline.py)
- **producer consumer**: [Q12](02_concurrency_rate_limiting/q12_async_download_cpu_process_pool_pipeline.py), [EXTRA](06_extras/producer_consumer_threads.py)
- **property**: [Q28](04_oop_architecture/q28_instance_class_static_methods.py)
- **psycopg_pool**: [Q23](04_oop_architecture/q23_thread_safe_connection_pool.py)
- **pybreaker**: [Q16](03_resilience_fundamentals/q16_circuit_breaker.py)
- **pydantic**: [Q24](04_oop_architecture/q24_dataclass_vs_pydantic.py), [EXTRA](06_extras/llm_structured_output_and_tools.py)
- **pydantic-settings**: [Q24](04_oop_architecture/q24_dataclass_vs_pydantic.py)
- **pyright**: [Q13](02_concurrency_rate_limiting/q13_generic_cache_typevar.py)
- **pytest**: [Q06](01_threading_patterns_typing/q06_protocol_di_testing.py)
- **queue.empty**: [Q23](04_oop_architecture/q23_thread_safe_connection_pool.py)
- **queue.queue**: [Q23](04_oop_architecture/q23_thread_safe_connection_pool.py), [EXTRA](06_extras/producer_consumer_threads.py)
- **race condition**: [Q01](01_threading_patterns_typing/q01_thread_safe_counter.py), [Q30](05_concurrency_failures_caching/q30_check_then_act_race_gil.py)
- **rag**: [Q36](05_concurrency_failures_caching/q36_hexagonal_architecture_rag.py)
- **raii**: [Q22](03_resilience_fundamentals/q22_context_manager.py)
- **randomized backoff**: [Q32](05_concurrency_failures_caching/q32_deadlock_livelock_starvation.py)
- **rate limiter**: [Q09](02_concurrency_rate_limiting/q09_rate_limiter_token_bucket_sliding_window.py)
- **react**: [EXTRA](06_extras/llm_structured_output_and_tools.py)
- **readline**: [Q20](03_resilience_fundamentals/q20_stream_large_jsonl_file.py)
- **recursive lock**: [Q03](01_threading_patterns_typing/q03_lock_vs_rlock.py)
- **redis**: [Q10](02_concurrency_rate_limiting/q10_distributed_rate_limiter_redis.py)
- **reduce locking**: [Q02](01_threading_patterns_typing/q02_thread_local_aggregation.py)
- **reentrant**: [Q03](01_threading_patterns_typing/q03_lock_vs_rlock.py)
- **reference**: [Q19](03_resilience_fundamentals/q19_shallow_vs_deep_copy.py)
- **register decorator**: [Q25](04_oop_architecture/q25_plugin_architecture.py)
- **registry**: [Q04](01_threading_patterns_typing/q04_switch_llm_provider_patterns.py), [Q25](04_oop_architecture/q25_plugin_architecture.py)
- **repair loop**: [EXTRA](06_extras/llm_structured_output_and_tools.py)
- **repository pattern**: [Q35](05_concurrency_failures_caching/q35_repository_vs_dao.py)
- **repository[t]**: [Q13](02_concurrency_rate_limiting/q13_generic_cache_typevar.py)
- **request coalescing**: [Q33](05_concurrency_failures_caching/q33_singleflight_cache_stampede.py)
- **requests in async**: [Q37](05_concurrency_failures_caching/q37_async_call_blocking_tool.py)
- **requests per minute**: [Q09](02_concurrency_rate_limiting/q09_rate_limiter_token_bucket_sliding_window.py)
- **resilience**: [Q16](03_resilience_fundamentals/q16_circuit_breaker.py)
- **retrieval augmented generation**: [Q36](05_concurrency_failures_caching/q36_hexagonal_architecture_rag.py)
- **retry**: [Q15](03_resilience_fundamentals/q15_retry_backoff_jitter.py), [EXTRA](06_extras/mini_ai_gateway.py)
- **retry decorator**: [Q15](03_resilience_fundamentals/q15_retry_backoff_jitter.py)
- **retry safe**: [Q17](03_resilience_fundamentals/q17_idempotency_key.py)
- **retry storm**: [Q16](03_resilience_fundamentals/q16_circuit_breaker.py)
- **retry-after**: [Q15](03_resilience_fundamentals/q15_retry_backoff_jitter.py)
- **return**: [Q21](03_resilience_fundamentals/q21_yield_vs_return_generators.py)
- **return_exceptions**: [EXTRA](06_extras/asyncio_basics.py)
- **rollback**: [Q23](04_oop_architecture/q23_thread_safe_connection_pool.py)
- **routing**: [EXTRA](06_extras/mini_ai_gateway.py)
- **rpm**: [Q09](02_concurrency_rate_limiting/q09_rate_limiter_token_bucket_sliding_window.py)
- **run_in_executor**: [Q12](02_concurrency_rate_limiting/q12_async_download_cpu_process_pool_pipeline.py), [Q37](05_concurrency_failures_caching/q37_async_call_blocking_tool.py)
- **runtime_checkable**: [Q05](01_threading_patterns_typing/q05_abc_vs_protocol.py)
- **self**: [Q28](04_oop_architecture/q28_instance_class_static_methods.py)
- **self-deadlock**: [Q03](01_threading_patterns_typing/q03_lock_vs_rlock.py)
- **semaphore**: [EXTRA](06_extras/mini_ai_gateway.py)
- **send**: [Q21](03_resilience_fundamentals/q21_yield_vs_return_generators.py)
- **sentinel**: [Q12](02_concurrency_rate_limiting/q12_async_download_cpu_process_pool_pipeline.py), [EXTRA](06_extras/producer_consumer_threads.py)
- **setdefault**: [Q30](05_concurrency_failures_caching/q30_check_then_act_race_gil.py)
- **shallow copy**: [Q19](03_resilience_fundamentals/q19_shallow_vs_deep_copy.py)
- **sharding**: [Q02](01_threading_patterns_typing/q02_thread_local_aggregation.py)
- **shared state bug**: [Q29](04_oop_architecture/q29_mutable_default_arguments.py)
- **single responsibility**: [Q27](04_oop_architecture/q27_solid_dependency_inversion.py)
- **singleflight**: [Q33](05_concurrency_failures_caching/q33_singleflight_cache_stampede.py), [EXTRA](06_extras/mini_ai_gateway.py)
- **sliding window**: [Q09](02_concurrency_rate_limiting/q09_rate_limiter_token_bucket_sliding_window.py)
- **solid**: [Q27](04_oop_architecture/q27_solid_dependency_inversion.py)
- **sorted set**: [Q10](02_concurrency_rate_limiting/q10_distributed_rate_limiter_redis.py)
- **sqlalchemy**: [Q35](05_concurrency_failures_caching/q35_repository_vs_dao.py)
- **sqlite**: [Q17](03_resilience_fundamentals/q17_idempotency_key.py), [Q35](05_concurrency_failures_caching/q35_repository_vs_dao.py)
- **starvation**: [Q32](05_concurrency_failures_caching/q32_deadlock_livelock_starvation.py)
- **static typing**: [Q14](02_concurrency_rate_limiting/q14_any_vs_object.py)
- **staticmethod**: [Q28](04_oop_architecture/q28_instance_class_static_methods.py)
- **stopiteration**: [Q21](03_resilience_fundamentals/q21_yield_vs_return_generators.py)
- **strategy pattern**: [Q04](01_threading_patterns_typing/q04_switch_llm_provider_patterns.py)
- **streaming**: [Q20](03_resilience_fundamentals/q20_stream_large_jsonl_file.py)
- **structural typing**: [Q05](01_threading_patterns_typing/q05_abc_vs_protocol.py)
- **structured output**: [Q24](04_oop_architecture/q24_dataclass_vs_pydantic.py), [EXTRA](06_extras/llm_structured_output_and_tools.py)
- **stub**: [Q06](01_threading_patterns_typing/q06_protocol_di_testing.py)
- **super()**: [Q26](04_oop_architecture/q26_composition_vs_inheritance.py)
- **suppress**: [Q22](03_resilience_fundamentals/q22_context_manager.py)
- **sync in async**: [Q37](05_concurrency_failures_caching/q37_async_call_blocking_tool.py)
- **task**: [EXTRA](06_extras/asyncio_basics.py)
- **task_done**: [EXTRA](06_extras/producer_consumer_threads.py)
- **taskgroup**: [Q12](02_concurrency_rate_limiting/q12_async_download_cpu_process_pool_pipeline.py), [EXTRA](06_extras/asyncio_basics.py)
- **tenacity**: [Q15](03_resilience_fundamentals/q15_retry_backoff_jitter.py)
- **tenant**: [Q33](05_concurrency_failures_caching/q33_singleflight_cache_stampede.py)
- **test double**: [Q06](01_threading_patterns_typing/q06_protocol_di_testing.py)
- **testability**: [Q06](01_threading_patterns_typing/q06_protocol_di_testing.py)
- **thread-local**: [Q02](01_threading_patterns_typing/q02_thread_local_aggregation.py)
- **thread-safe counter**: [Q01](01_threading_patterns_typing/q01_thread_safe_counter.py)
- **thread-safe pool**: [Q23](04_oop_architecture/q23_thread_safe_connection_pool.py)
- **threading**: [EXTRA](06_extras/producer_consumer_threads.py)
- **threading.local**: [Q02](01_threading_patterns_typing/q02_thread_local_aggregation.py)
- **threading.lock**: [Q01](01_threading_patterns_typing/q01_thread_safe_counter.py)
- **threadpoolexecutor**: [Q07](02_concurrency_rate_limiting/q07_threads_vs_processes_vs_asyncio.py)
- **throttling**: [Q09](02_concurrency_rate_limiting/q09_rate_limiter_token_bucket_sliding_window.py)
- **thundering herd**: [Q33](05_concurrency_failures_caching/q33_singleflight_cache_stampede.py)
- **timeout**: [Q23](04_oop_architecture/q23_thread_safe_connection_pool.py), [Q37](05_concurrency_failures_caching/q37_async_call_blocking_tool.py)
- **timing decorator**: [Q18](03_resilience_fundamentals/q18_adapter_vs_decorator.py)
- **toctou**: [Q30](05_concurrency_failures_caching/q30_check_then_act_race_gil.py)
- **token bucket**: [Q09](02_concurrency_rate_limiting/q09_rate_limiter_token_bucket_sliding_window.py)
- **tool calling**: [EXTRA](06_extras/llm_structured_output_and_tools.py)
- **tool registry**: [EXTRA](06_extras/llm_structured_output_and_tools.py)
- **transient error**: [Q15](03_resilience_fundamentals/q15_retry_backoff_jitter.py)
- **ttl cache**: [Q34](05_concurrency_failures_caching/q34_lru_ttl_cache.py)
- **ttlcache**: [Q34](05_concurrency_failures_caching/q34_lru_ttl_cache.py)
- **type narrowing**: [Q14](02_concurrency_rate_limiting/q14_any_vs_object.py)
- **type-safe cache**: [Q13](02_concurrency_rate_limiting/q13_generic_cache_typevar.py)
- **typeguard**: [Q14](02_concurrency_rate_limiting/q14_any_vs_object.py)
- **typevar**: [Q13](02_concurrency_rate_limiting/q13_generic_cache_typevar.py)
- **typing.any**: [Q14](02_concurrency_rate_limiting/q14_any_vs_object.py)
- **typing.protocol**: [Q05](01_threading_patterns_typing/q05_abc_vs_protocol.py)
- **unique constraint**: [Q17](03_resilience_fundamentals/q17_idempotency_key.py)
- **unit of work**: [Q35](05_concurrency_failures_caching/q35_repository_vs_dao.py)
- **unittest.mock**: [Q06](01_threading_patterns_typing/q06_protocol_di_testing.py)
- **use case**: [Q36](05_concurrency_failures_caching/q36_hexagonal_architecture_rag.py)
- **validation**: [Q24](04_oop_architecture/q24_dataclass_vs_pydantic.py), [EXTRA](06_extras/llm_structured_output_and_tools.py)
- **vector store**: [Q36](05_concurrency_failures_caching/q36_hexagonal_architecture_rag.py)
- **wait_for**: [EXTRA](06_extras/asyncio_basics.py)
- **with statement**: [Q22](03_resilience_fundamentals/q22_context_manager.py)
- **worker pool**: [Q08](02_concurrency_rate_limiting/q08_async_semaphore_limit_concurrency.py)
- **worker threads**: [EXTRA](06_extras/producer_consumer_threads.py)
- **wrapper**: [Q18](03_resilience_fundamentals/q18_adapter_vs_decorator.py)
- **yield**: [Q21](03_resilience_fundamentals/q21_yield_vs_return_generators.py)
- **yield from**: [Q21](03_resilience_fundamentals/q21_yield_vs_return_generators.py)
- **zadd**: [Q10](02_concurrency_rate_limiting/q10_distributed_rate_limiter_redis.py)

## 30-second answer template

Problem → approach → trade-off → failure mode. Don't just name the pattern: say what breaks without it and what it costs.

