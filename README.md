# My Python Cheat Sheet

Runnable Python examples organised **by topic**. Every file:

- starts with a docstring: **what it is, short answer, memory HOOK, KEYWORDS**
- has code in **3 levels: L1 basic → L2 variant → L3 production twist**
- runs on its own: `python 01_threading/00_ricette_threading.py`

Standard library only, Python 3.11+. Optional: `pip install pydantic` (08_oop/dataclass_vs_pydantic L3). Run everything: `python run_all.py`.

**Come usarlo in colloquio:** apri la cartella dell'argomento (es. `01_threading`). Se non ricordi le basi, apri prima `00_caso_base.md` (l'idea, lo scheletro, le 3 domande). Il README della cartella è un **menu di casi d'uso** ("usa quando…" → funzione). Ogni cartella ha un file `00_ricette_*.py` con una funzione per caso d'uso e, sotto ogni firma, **USA QUANDO / COSA FA / ATTENZIONE**. Teoria ed esempi a livelli L1/L2/L3 sono nella sottocartella `approfondimenti/`.

**Find fast:** on GitHub press `t` and type a word (`lock`, `semaphore`, `lru`, `retry`), or Ctrl+F the keyword index at the bottom.

## Esercizi progressivi (start here)

Un solo scenario per file, risolto **parte per parte** dal caso semplice al più complesso, con commenti in italiano su cosa cambia a ogni passo e i tempi stampati. Testo dell'esercizio in cima a ogni file.

| Esercizio | Parti | File |
|---|---|---|
| Threading: scaricare tanti id con una funzione lenta | 1. In serie → 2. Pool con map → 3. Pool con submit + as_completed → 4. Contatore condiviso → 5. Producer / consumer → 6. timeout per singolo id con future.result → 7. retry dentro il worker per errori temporanei | [`01_threading_scarica.py`](esercizi/01_threading_scarica.py) |
| Asyncio: lo stesso scenario di scarica(id), versione async | 1. await in serie → 2. gather → 3. gather con return_exceptions=True → 4. as_completed / TaskGroup → 5. Semaphore: max 3 chiamate contemporanee → 6. Producer / consumer con asyncio.Queue → 7. Timeout e retry → 8. Chiamare codice BLOCCANTE da async | [`02_asyncio_scarica.py`](esercizi/02_asyncio_scarica.py) |
| Multiprocessing: lavoro CPU-bound | 1. In serie → 2. ThreadPoolExecutor → 3. ProcessPoolExecutor.map → 4. chunksize e overhead → 5. Errori nei processi + submit/as_completed → 6. Stato condiviso tra processi | [`03_multiprocessing_cpu.py`](esercizi/03_multiprocessing_cpu.py) |
| Generatori: elaborare un file enorme con poca memoria | 1. Versione ingenua → 2. Generatore che legge riga per riga → 3. Pipeline di generatori → 4. Batch → 5. Aggregazione in streaming → 6. Generatore con stato: media mobile con send | [`04_generatori_file_grandi.py`](esercizi/04_generatori_file_grandi.py) |
| Decoratori: aggiungere comportamento senza toccare la funzione | 1. @cronometro → 2. @log con argomenti e risultato → 3. @retry → 4. @cache fatta a mano, poi functools.lru_cache → 5. Ordine dei decoratori → 6. Decoratore a classe con stato: @conta_chiamate → 7. Decoratore che funziona anche con funzioni async | [`05_decoratori.py`](esercizi/05_decoratori.py) |
| Rate limiting: massimo N richieste nel tempo | 1. Sleep fisso → 2. Fixed window → 3. Sliding window → 4. Token bucket → 5. Thread-safe + attesa invece di rifiutare → 6. Versione asyncio + Semaphore | [`06_rate_limiter.py`](esercizi/06_rate_limiter.py) |
| Context manager: acquisire e rilasciare risorse in modo sicuro | 1. try/finally a mano → 2. Classe con __enter__ / __exit__ → 3. Transazione: commit se ok, rollback se eccezione → 4. @contextmanager con yield → 5. Sopprimere un'eccezione: __exit__ che restituisce True → 6. Pool di connessioni con queue.Queue + context manager → 7. Numero variabile di risorse con ExitStack; versione async | [`07_context_manager.py`](esercizi/07_context_manager.py) |
| OOP e design pattern: un sistema di notifiche che evolve | 1. Versione ingenua con if/elif → 2. Contratto con ABC, poi con Protocol → 3. Dependency Injection + test con un Fake → 4. Factory + registry da configurazione → 5. Adapter: integra una libreria esterna con un'API diversa → 6. Decorator → 7. Strategy: scegli il canale in base alla priorità del messaggio → 8. dataclass per i dati, classmethod come costruttore alternativo | [`08_oop_pattern.py`](esercizi/08_oop_pattern.py) |
| Cache: evitare chiamate lente ripetute | 1. dict come cache → 2. functools.lru_cache → 3. LRU fatta a mano con OrderedDict, capacità massima → 4. TTL: i dati scadono dopo N secondi → 5. Thread-safe → 6. Cache stampede: singleflight con thread → 7. Singleflight con asyncio | [`09_cache.py`](esercizi/09_cache.py) |

## Topics

- [01. Threading](#01-threading): Lock, RLock, Condition, races, deadlock, Queue, pools
- [02. Multiprocessing & the GIL](#02-multiprocessing--the-gil): CPU-bound vs I/O-bound, ProcessPoolExecutor
- [03. Asyncio](#03-asyncio): gather, TaskGroup, timeout, Semaphore, Queue, to_thread
- [04. Generators & iterators](#04-generators--iterators): yield, yield from, send, iterator protocol, itertools
- [05. Context managers](#05-context-managers): with, __enter__/__exit__, contextmanager, ExitStack
- [06. Decorators](#06-decorators): wraps, decorators with args, class-based, async
- [07. Typing](#07-typing): Generic, TypeVar, Protocol, ABC, Any vs object, TypeGuard
- [08. OOP](#08-oop): dataclass, class/static methods, composition, SOLID, copy, mutable defaults
- [09. Design patterns](#09-design-patterns): Adapter, Strategy, Factory, DI, Decorator, Registry, Repository, Hexagonal
- [10. Resilience](#10-resilience): retry/backoff, circuit breaker, rate limiting, idempotency
- [11. Caching](#11-caching): LRU, TTL, singleflight
- [12. Files & I/O](#12-files--io): pathlib, JSON, CSV, streaming large files
- [14. Funzioni: *args / **kwargs](#14-funzioni-args--kwargs): raccogliere e spacchettare argomenti, /, *, keyword-only, inoltro nei wrapper
- [13. AI / LLM specific](#13-ai--llm-specific): only where AI is the point: gateway, structured output, tool calling

## 01. Threading

**Parti da qui:** [caso base](01_threading/00_caso_base.md) (spiegazione semplice + scheletro)

**Menu casi d'uso:** [`00_ricette_threading.py`](01_threading/00_ricette_threading.py) (21 casi, tabella in [01_threading/README.md](01_threading/README.md))

Approfondimenti (`approfondimenti/`):

| Subtopic | Memory hook | File |
|---|---|---|
| Lock: thread-safe shared counter | Mutual exclusion - one thread at a time. | [`01_lock_thread_safe_counter.py`](01_threading/approfondimenti/01_lock_thread_safe_counter.py) |
| Lock vs RLock, Condition | RLock = Reentrant Lock. | [`02_lock_vs_rlock_condition.py`](01_threading/approfondimenti/02_lock_vs_rlock_condition.py) |
| race conditions (check-then-act) | The GIL is not a substitute for thread safety. | [`03_race_condition_check_then_act.py`](01_threading/approfondimenti/03_race_condition_check_then_act.py) |
| reduce lock contention (thread-local, map-reduce) | Thread-local aggregation - count locally, merge globally. | [`04_thread_local_aggregation.py`](01_threading/approfondimenti/04_thread_local_aggregation.py) |
| queue.Queue producer-consumer | Decouple production from consumption; bound the buffer. | [`05_queue_producer_consumer.py`](01_threading/approfondimenti/05_queue_producer_consumer.py) |
| queue.Queue resource / connection pool | Borrow, use, return. Bounded pool + thread-safe queue. | [`06_queue_resource_pool.py`](01_threading/approfondimenti/06_queue_resource_pool.py) |
| deadlock and lock ordering | Circular wait -> deadlock. Consistent lock ordering breaks the cycle. | [`07_deadlock_lock_ordering.py`](01_threading/approfondimenti/07_deadlock_lock_ordering.py) |
| deadlock vs livelock vs starvation | Deadlock: stopped. Livelock: moving nowhere. Starvation: left behind. | [`08_deadlock_livelock_starvation.py`](01_threading/approfondimenti/08_deadlock_livelock_starvation.py) |

## 02. Multiprocessing & the GIL

**Parti da qui:** [caso base](02_multiprocessing/00_caso_base.md) (spiegazione semplice + scheletro)

**Menu casi d'uso:** [`00_ricette_multiprocessing.py`](02_multiprocessing/00_ricette_multiprocessing.py) (16 casi, tabella in [02_multiprocessing/README.md](02_multiprocessing/README.md))

Approfondimenti (`approfondimenti/`):

| Subtopic | Memory hook | File |
|---|---|---|
| GIL, CPU-bound vs I/O-bound | GIL - concurrency is not necessarily parallelism. | [`01_gil_threads_vs_processes.py`](02_multiprocessing/approfondimenti/01_gil_threads_vs_processes.py) |
| threads vs processes vs asyncio | I/O-bound: asyncio or threads. CPU-bound: processes. | [`02_threads_vs_processes_vs_asyncio.py`](02_multiprocessing/approfondimenti/02_threads_vs_processes_vs_asyncio.py) |

## 03. Asyncio

**Parti da qui:** [caso base](03_asyncio/00_caso_base.md) (spiegazione semplice + scheletro)

**Menu casi d'uso:** [`00_ricette_asyncio.py`](03_asyncio/00_ricette_asyncio.py) (23 casi, tabella in [03_asyncio/README.md](03_asyncio/README.md))

Approfondimenti (`approfondimenti/`):

| Subtopic | Memory hook | File |
|---|---|---|
| basics: gather, Task, TaskGroup, timeout, cancel | Asyncio overlaps waiting, not CPU work. | [`01_asyncio_basics.py`](03_asyncio/approfondimenti/01_asyncio_basics.py) |
| Semaphore and worker pool | Semaphore - limit in-flight operations. | [`02_semaphore_limit_concurrency.py`](03_asyncio/approfondimenti/02_semaphore_limit_concurrency.py) |
| blocking calls: to_thread / run_in_executor | Never block the event loop. Offload blocking I/O to threads. | [`03_to_thread_blocking_calls.py`](03_asyncio/approfondimenti/03_to_thread_blocking_calls.py) |
| Queue pipeline + ProcessPoolExecutor | Producer-Consumer + backpressure: overlap I/O and CPU, bound memory. | [`04_queue_pipeline_process_pool.py`](03_asyncio/approfondimenti/04_queue_pipeline_process_pool.py) |

## 04. Generators & iterators

**Parti da qui:** [caso base](04_generators_iterators/00_caso_base.md) (spiegazione semplice + scheletro)

**Menu casi d'uso:** [`00_ricette_generatori.py`](04_generators_iterators/00_ricette_generatori.py) (15 casi, tabella in [04_generators_iterators/README.md](04_generators_iterators/README.md))

Approfondimenti (`approfondimenti/`):

| Subtopic | Memory hook | File |
|---|---|---|
| yield vs return, yield from, send, async generators | Return ends; yield pauses and resumes. | [`01_yield_generators.py`](04_generators_iterators/approfondimenti/01_yield_generators.py) |
| iterator protocol, iterable vs iterator, itertools | Iterable gives an iterator; iterator gives values once. | [`02_iterators_itertools.py`](04_generators_iterators/approfondimenti/02_iterators_itertools.py) |

## 05. Context managers

**Parti da qui:** [caso base](05_context_managers/00_caso_base.md) (spiegazione semplice + scheletro)

**Menu casi d'uso:** [`00_ricette_context_manager.py`](05_context_managers/00_ricette_context_manager.py) (14 casi, tabella in [05_context_managers/README.md](05_context_managers/README.md))

Approfondimenti (`approfondimenti/`):

| Subtopic | Memory hook | File |
|---|---|---|
| __enter__/__exit__, contextmanager, ExitStack | Acquire -> use -> release. Guaranteed cleanup. | [`01_context_managers.py`](05_context_managers/approfondimenti/01_context_managers.py) |

## 06. Decorators

**Parti da qui:** [caso base](06_decorators/00_caso_base.md) (spiegazione semplice + scheletro)

**Menu casi d'uso:** [`00_ricette_decoratori.py`](06_decorators/00_ricette_decoratori.py) (17 casi, tabella in [06_decorators/README.md](06_decorators/README.md))

Approfondimenti (`approfondimenti/`):

| Subtopic | Memory hook | File |
|---|---|---|
| function decorators, with arguments, class-based, async-aware | @deco means f = deco(f). Arguments? Add one more layer. | [`01_function_decorators.py`](06_decorators/approfondimenti/01_function_decorators.py) |

## 07. Typing

**Parti da qui:** [caso base](07_typing/00_caso_base.md) (spiegazione semplice + scheletro)

**Menu casi d'uso:** [`00_ricette_typing.py`](07_typing/00_ricette_typing.py) (14 casi, tabella in [07_typing/README.md](07_typing/README.md))

Approfondimenti (`approfondimenti/`):

| Subtopic | Memory hook | File |
|---|---|---|
| Any vs object, narrowing, TypeGuard | Any bypasses checks; object requires proof. | [`01_any_vs_object_narrowing.py`](07_typing/approfondimenti/01_any_vs_object_narrowing.py) |
| Generic and TypeVar | Generics preserve type information; TypeVar links input and output types. | [`02_generics_typevar.py`](07_typing/approfondimenti/02_generics_typevar.py) |
| ABC vs Protocol | ABC: what you inherit. Protocol: what you can do. | [`03_abc_vs_protocol.py`](07_typing/approfondimenti/03_abc_vs_protocol.py) |

## 08. OOP

**Parti da qui:** [caso base](08_oop/00_caso_base.md) (spiegazione semplice + scheletro)

**Menu casi d'uso:** [`00_ricette_oop.py`](08_oop/00_ricette_oop.py) (12 casi, tabella in [08_oop/README.md](08_oop/README.md))

Approfondimenti (`approfondimenti/`):

| Subtopic | Memory hook | File |
|---|---|---|
| instance, class, static methods, property | self = instance; cls = class; neither = static. | [`01_instance_class_static_methods.py`](08_oop/approfondimenti/01_instance_class_static_methods.py) |
| dataclass vs Pydantic | Pydantic at boundaries; dataclasses for internal data. | [`02_dataclass_vs_pydantic.py`](08_oop/approfondimenti/02_dataclass_vs_pydantic.py) |
| mutable default arguments, late binding | Defaults are created at definition time, not call time. | [`03_mutable_default_arguments.py`](08_oop/approfondimenti/03_mutable_default_arguments.py) |
| shallow vs deep copy | Shallow shares; deep duplicates. | [`04_copy_shallow_vs_deep.py`](08_oop/approfondimenti/04_copy_shallow_vs_deep.py) |
| composition vs inheritance, mixins | Inheritance = is-a. Composition = has-a. Favor composition over inheritance. | [`05_composition_vs_inheritance.py`](08_oop/approfondimenti/05_composition_vs_inheritance.py) |
| SOLID principles | DIP is the principle; DI is a technique. | [`06_solid_principles.py`](08_oop/approfondimenti/06_solid_principles.py) |

## 09. Design patterns

**Parti da qui:** [caso base](09_design_patterns/00_caso_base.md) (spiegazione semplice + scheletro)

**Menu casi d'uso:** [`00_ricette_pattern.py`](09_design_patterns/00_ricette_pattern.py) (13 casi, tabella in [09_design_patterns/README.md](09_design_patterns/README.md))

Approfondimenti (`approfondimenti/`):

| Subtopic | Memory hook | File |
|---|---|---|
| Adapter, Strategy, Factory, DI | Adapter adapts, Strategy selects, Factory creates, DI injects. | [`01_adapter_strategy_factory.py`](09_design_patterns/approfondimenti/01_adapter_strategy_factory.py) |
| Adapter vs Decorator | Adapter changes the interface; Decorator adds behavior. | [`02_adapter_vs_decorator.py`](09_design_patterns/approfondimenti/02_adapter_vs_decorator.py) |
| Dependency Injection and testing with fakes | Depend on contracts, not implementations. | [`03_dependency_injection_testing.py`](09_design_patterns/approfondimenti/03_dependency_injection_testing.py) |
| Registry / plugin architecture | Open-Closed Principle: open for extension, closed for modification. | [`04_plugin_registry.py`](09_design_patterns/approfondimenti/04_plugin_registry.py) |
| Repository vs DAO | DAO speaks persistence; Repository speaks domain. | [`05_repository_vs_dao.py`](09_design_patterns/approfondimenti/05_repository_vs_dao.py) |
| Hexagonal architecture (ports and adapters) | Ports define contracts; adapters implement them. Dependencies point inward. | [`06_hexagonal_ports_adapters.py`](09_design_patterns/approfondimenti/06_hexagonal_ports_adapters.py) |

## 10. Resilience

**Parti da qui:** [caso base](10_resilience/00_caso_base.md) (spiegazione semplice + scheletro)

**Menu casi d'uso:** [`00_ricette_resilience.py`](10_resilience/00_ricette_resilience.py) (17 casi, tabella in [10_resilience/README.md](10_resilience/README.md))

Approfondimenti (`approfondimenti/`):

| Subtopic | Memory hook | File |
|---|---|---|
| retry, exponential backoff, jitter | Retry transient failures; fail fast on permanent failures. | [`01_retry_backoff_jitter.py`](10_resilience/approfondimenti/01_retry_backoff_jitter.py) |
| circuit breaker | Closed -> Open -> Half-open. Stop retry storms. | [`02_circuit_breaker.py`](10_resilience/approfondimenti/02_circuit_breaker.py) |
| rate limiting: token bucket, sliding window | Concurrency limits simultaneous work; rate limiting limits work over time. | [`03_rate_limiter_token_bucket.py`](10_resilience/approfondimenti/03_rate_limiter_token_bucket.py) |
| distributed rate limiting with Redis | Shared state + atomic update = distributed rate limiter. | [`04_rate_limiter_distributed_redis.py`](10_resilience/approfondimenti/04_rate_limiter_distributed_redis.py) |
| idempotency keys | Same key, same logical operation. Idempotency != exactly-once execution. | [`05_idempotency_key.py`](10_resilience/approfondimenti/05_idempotency_key.py) |

## 11. Caching

**Parti da qui:** [caso base](11_caching/00_caso_base.md) (spiegazione semplice + scheletro)

**Menu casi d'uso:** [`00_ricette_caching.py`](11_caching/00_ricette_caching.py) (15 casi, tabella in [11_caching/README.md](11_caching/README.md))

Approfondimenti (`approfondimenti/`):

| Subtopic | Memory hook | File |
|---|---|---|
| LRU and TTL | LRU = capacity. TTL = freshness. | [`01_lru_ttl_cache.py`](11_caching/approfondimenti/01_lru_ttl_cache.py) |
| cache stampede and singleflight | Cache stampede -> request coalescing: one key, one in-flight call. | [`02_singleflight_cache_stampede.py`](11_caching/approfondimenti/02_singleflight_cache_stampede.py) |

## 12. Files & I/O

**Parti da qui:** [caso base](12_io_files/00_caso_base.md) (spiegazione semplice + scheletro)

**Menu casi d'uso:** [`00_ricette_file.py`](12_io_files/00_ricette_file.py) (12 casi, tabella in [12_io_files/README.md](12_io_files/README.md))

Approfondimenti (`approfondimenti/`):

| Subtopic | Memory hook | File |
|---|---|---|
| pathlib, reading/writing text, JSON, CSV safely | Path + with + utf-8. Write temp, then replace. | [`01_files_json_csv_pathlib.py`](12_io_files/approfondimenti/01_files_json_csv_pathlib.py) |
| streaming large files (JSON Lines) | Stream, don't load. Lazy evaluation. | [`02_stream_large_files.py`](12_io_files/approfondimenti/02_stream_large_files.py) |

## 14. Funzioni: *args / **kwargs

**Parti da qui:** [caso base](14_funzioni_args_kwargs/00_caso_base.md) (spiegazione semplice + scheletro)

**Menu casi d'uso:** [`00_ricette_funzioni.py`](14_funzioni_args_kwargs/00_ricette_funzioni.py) (12 casi, tabella in [14_funzioni_args_kwargs/README.md](14_funzioni_args_kwargs/README.md))

Approfondimenti (`approfondimenti/`):

| Subtopic | Memory hook | File |
|---|---|---|

## 13. AI / LLM specific

Approfondimenti (`approfondimenti/`):

| Subtopic | Memory hook | File |
|---|---|---|
| structured output, tool calling, agent loop | Never trust LLM output: parse, validate, bound the retries. | [`01_structured_output_tool_calling.py`](13_ai_llm_specific/01_structured_output_tool_calling.py) |
| async LLM gateway, all patterns together | Adapter adapts, Strategy selects, Factory creates, DI injects, Decorators add cross-cutting behavior. | [`02_mini_ai_gateway.py`](13_ai_llm_specific/02_mini_ai_gateway.py) |

## Keyword index

- **401**: [01_retry_backoff_jitter](10_resilience/approfondimenti/01_retry_backoff_jitter.py)
- **429**: [01_retry_backoff_jitter](10_resilience/approfondimenti/01_retry_backoff_jitter.py), [03_rate_limiter_token_bucket](10_resilience/approfondimenti/03_rate_limiter_token_bucket.py)
- **[[0]*3]*3 trap**: [04_copy_shallow_vs_deep](08_oop/approfondimenti/04_copy_shallow_vs_deep.py)
- **__call__**: [01_function_decorators](06_decorators/approfondimenti/01_function_decorators.py)
- **__deepcopy__**: [04_copy_shallow_vs_deep](08_oop/approfondimenti/04_copy_shallow_vs_deep.py)
- **__defaults__**: [03_mutable_default_arguments](08_oop/approfondimenti/03_mutable_default_arguments.py)
- **__enter__**: [01_context_managers](05_context_managers/approfondimenti/01_context_managers.py)
- **__exit__**: [01_context_managers](05_context_managers/approfondimenti/01_context_managers.py)
- **__init_subclass__**: [04_plugin_registry](09_design_patterns/approfondimenti/04_plugin_registry.py)
- **__iter__**: [02_iterators_itertools](04_generators_iterators/approfondimenti/02_iterators_itertools.py)
- **__next__**: [02_iterators_itertools](04_generators_iterators/approfondimenti/02_iterators_itertools.py)
- **__post_init__**: [02_dataclass_vs_pydantic](08_oop/approfondimenti/02_dataclass_vs_pydantic.py)
- **abc.abc**: [03_abc_vs_protocol](07_typing/approfondimenti/03_abc_vs_protocol.py)
- **abstractmethod**: [03_abc_vs_protocol](07_typing/approfondimenti/03_abc_vs_protocol.py)
- **accumulate**: [02_iterators_itertools](04_generators_iterators/approfondimenti/02_iterators_itertools.py)
- **acquire timeout**: [07_deadlock_lock_ordering](01_threading/approfondimenti/07_deadlock_lock_ordering.py)
- **adapter pattern**: [01_adapter_strategy_factory](09_design_patterns/approfondimenti/01_adapter_strategy_factory.py), [02_adapter_vs_decorator](09_design_patterns/approfondimenti/02_adapter_vs_decorator.py)
- **agent loop**: [01_structured_output_tool_calling](13_ai_llm_specific/01_structured_output_tool_calling.py)
- **ai agent tool**: [03_to_thread_blocking_calls](03_asyncio/approfondimenti/03_to_thread_blocking_calls.py)
- **ai gateway**: [02_mini_ai_gateway](13_ai_llm_specific/02_mini_ai_gateway.py)
- **aiohttp**: [02_threads_vs_processes_vs_asyncio](02_multiprocessing/approfondimenti/02_threads_vs_processes_vs_asyncio.py)
- **aliasing**: [04_copy_shallow_vs_deep](08_oop/approfondimenti/04_copy_shallow_vs_deep.py)
- **alternative constructor**: [01_instance_class_static_methods](08_oop/approfondimenti/01_instance_class_static_methods.py)
- **as_completed**: [01_asyncio_basics](03_asyncio/approfondimenti/01_asyncio_basics.py)
- **async decorator**: [01_function_decorators](06_decorators/approfondimenti/01_function_decorators.py), [02_mini_ai_gateway](13_ai_llm_specific/02_mini_ai_gateway.py)
- **async generator**: [01_yield_generators](04_generators_iterators/approfondimenti/01_yield_generators.py)
- **async rate limiter**: [03_rate_limiter_token_bucket](10_resilience/approfondimenti/03_rate_limiter_token_bucket.py)
- **asynccontextmanager**: [01_context_managers](05_context_managers/approfondimenti/01_context_managers.py)
- **asyncio**: [01_asyncio_basics](03_asyncio/approfondimenti/01_asyncio_basics.py)
- **asyncio vs threading vs multiprocessing**: [02_threads_vs_processes_vs_asyncio](02_multiprocessing/approfondimenti/02_threads_vs_processes_vs_asyncio.py)
- **asyncio.gather**: [02_threads_vs_processes_vs_asyncio](02_multiprocessing/approfondimenti/02_threads_vs_processes_vs_asyncio.py)
- **asyncio.queue**: [02_semaphore_limit_concurrency](03_asyncio/approfondimenti/02_semaphore_limit_concurrency.py)
- **asyncio.queue maxsize**: [04_queue_pipeline_process_pool](03_asyncio/approfondimenti/04_queue_pipeline_process_pool.py)
- **asyncio.run**: [01_asyncio_basics](03_asyncio/approfondimenti/01_asyncio_basics.py)
- **asyncio.semaphore**: [02_semaphore_limit_concurrency](03_asyncio/approfondimenti/02_semaphore_limit_concurrency.py)
- **asyncio.shield**: [02_singleflight_cache_stampede](11_caching/approfondimenti/02_singleflight_cache_stampede.py)
- **asyncio.timeout**: [01_asyncio_basics](03_asyncio/approfondimenti/01_asyncio_basics.py), [01_retry_backoff_jitter](10_resilience/approfondimenti/01_retry_backoff_jitter.py)
- **asyncio.to_thread**: [03_to_thread_blocking_calls](03_asyncio/approfondimenti/03_to_thread_blocking_calls.py)
- **asyncpg**: [06_queue_resource_pool](01_threading/approfondimenti/06_queue_resource_pool.py)
- **at-least-once**: [05_idempotency_key](10_resilience/approfondimenti/05_idempotency_key.py)
- **atomic**: [03_race_condition_check_then_act](01_threading/approfondimenti/03_race_condition_check_then_act.py), [04_rate_limiter_distributed_redis](10_resilience/approfondimenti/04_rate_limiter_distributed_redis.py)
- **atomic write**: [01_files_json_csv_pathlib](12_io_files/approfondimenti/01_files_json_csv_pathlib.py)
- **backpressure**: [05_queue_producer_consumer](01_threading/approfondimenti/05_queue_producer_consumer.py), [04_queue_pipeline_process_pool](03_asyncio/approfondimenti/04_queue_pipeline_process_pool.py)
- **bank transfer**: [07_deadlock_lock_ordering](01_threading/approfondimenti/07_deadlock_lock_ordering.py)
- **basemodel**: [02_dataclass_vs_pydantic](08_oop/approfondimenti/02_dataclass_vs_pydantic.py)
- **batched**: [02_iterators_itertools](04_generators_iterators/approfondimenti/02_iterators_itertools.py), [02_stream_large_files](12_io_files/approfondimenti/02_stream_large_files.py)
- **blocking call**: [03_to_thread_blocking_calls](03_asyncio/approfondimenti/03_to_thread_blocking_calls.py)
- **bounded buffer**: [05_queue_producer_consumer](01_threading/approfondimenti/05_queue_producer_consumer.py)
- **bounded concurrency**: [02_semaphore_limit_concurrency](03_asyncio/approfondimenti/02_semaphore_limit_concurrency.py)
- **bounded typevar**: [02_generics_typevar](07_typing/approfondimenti/02_generics_typevar.py)
- **cache**: [02_mini_ai_gateway](13_ai_llm_specific/02_mini_ai_gateway.py)
- **cache key**: [02_singleflight_cache_stampede](11_caching/approfondimenti/02_singleflight_cache_stampede.py)
- **cache stampede**: [02_singleflight_cache_stampede](11_caching/approfondimenti/02_singleflight_cache_stampede.py)
- **cache_info**: [01_lru_ttl_cache](11_caching/approfondimenti/01_lru_ttl_cache.py)
- **cachetools**: [01_lru_ttl_cache](11_caching/approfondimenti/01_lru_ttl_cache.py)
- **caching decorator**: [02_adapter_vs_decorator](09_design_patterns/approfondimenti/02_adapter_vs_decorator.py)
- **cancel**: [01_asyncio_basics](03_asyncio/approfondimenti/01_asyncio_basics.py)
- **cancellederror**: [01_asyncio_basics](03_asyncio/approfondimenti/01_asyncio_basics.py)
- **chain**: [02_iterators_itertools](04_generators_iterators/approfondimenti/02_iterators_itertools.py)
- **check-then-act**: [03_race_condition_check_then_act](01_threading/approfondimenti/03_race_condition_check_then_act.py)
- **chunk**: [02_stream_large_files](12_io_files/approfondimenti/02_stream_large_files.py)
- **circuit breaker**: [02_circuit_breaker](10_resilience/approfondimenti/02_circuit_breaker.py), [02_mini_ai_gateway](13_ai_llm_specific/02_mini_ai_gateway.py)
- **circular wait**: [07_deadlock_lock_ordering](01_threading/approfondimenti/07_deadlock_lock_ordering.py)
- **class decorator**: [01_function_decorators](06_decorators/approfondimenti/01_function_decorators.py)
- **class explosion**: [05_composition_vs_inheritance](08_oop/approfondimenti/05_composition_vs_inheritance.py)
- **class variable**: [01_instance_class_static_methods](08_oop/approfondimenti/01_instance_class_static_methods.py)
- **classmethod**: [01_instance_class_static_methods](08_oop/approfondimenti/01_instance_class_static_methods.py)
- **clean architecture**: [06_hexagonal_ports_adapters](09_design_patterns/approfondimenti/06_hexagonal_ports_adapters.py)
- **cleanup**: [01_context_managers](05_context_managers/approfondimenti/01_context_managers.py)
- **closed open half-open**: [02_circuit_breaker](10_resilience/approfondimenti/02_circuit_breaker.py)
- **closure**: [01_function_decorators](06_decorators/approfondimenti/01_function_decorators.py)
- **cls**: [01_instance_class_static_methods](08_oop/approfondimenti/01_instance_class_static_methods.py)
- **coffman conditions**: [07_deadlock_lock_ordering](01_threading/approfondimenti/07_deadlock_lock_ordering.py)
- **composition over inheritance**: [05_composition_vs_inheritance](08_oop/approfondimenti/05_composition_vs_inheritance.py)
- **composition root**: [06_solid_principles](08_oop/approfondimenti/06_solid_principles.py), [06_hexagonal_ports_adapters](09_design_patterns/approfondimenti/06_hexagonal_ports_adapters.py), [02_mini_ai_gateway](13_ai_llm_specific/02_mini_ai_gateway.py)
- **connection pool**: [06_queue_resource_pool](01_threading/approfondimenti/06_queue_resource_pool.py)
- **constructor injection**: [06_solid_principles](08_oop/approfondimenti/06_solid_principles.py), [03_dependency_injection_testing](09_design_patterns/approfondimenti/03_dependency_injection_testing.py)
- **context manager**: [06_queue_resource_pool](01_threading/approfondimenti/06_queue_resource_pool.py), [01_context_managers](05_context_managers/approfondimenti/01_context_managers.py)
- **contextlib**: [01_context_managers](05_context_managers/approfondimenti/01_context_managers.py)
- **contextmanager**: [01_context_managers](05_context_managers/approfondimenti/01_context_managers.py)
- **cooldown**: [02_circuit_breaker](10_resilience/approfondimenti/02_circuit_breaker.py)
- **copy.copy**: [04_copy_shallow_vs_deep](08_oop/approfondimenti/04_copy_shallow_vs_deep.py)
- **copy.deepcopy**: [04_copy_shallow_vs_deep](08_oop/approfondimenti/04_copy_shallow_vs_deep.py)
- **coroutine**: [01_asyncio_basics](03_asyncio/approfondimenti/01_asyncio_basics.py)
- **count += 1 not atomic**: [01_lock_thread_safe_counter](01_threading/approfondimenti/01_lock_thread_safe_counter.py)
- **cpu-bound**: [01_gil_threads_vs_processes](02_multiprocessing/approfondimenti/01_gil_threads_vs_processes.py), [02_threads_vs_processes_vs_asyncio](02_multiprocessing/approfondimenti/02_threads_vs_processes_vs_asyncio.py)
- **cpython**: [01_gil_threads_vs_processes](02_multiprocessing/approfondimenti/01_gil_threads_vs_processes.py)
- **create_task**: [01_asyncio_basics](03_asyncio/approfondimenti/01_asyncio_basics.py)
- **critical section**: [01_lock_thread_safe_counter](01_threading/approfondimenti/01_lock_thread_safe_counter.py)
- **csv.dictreader**: [01_files_json_csv_pathlib](12_io_files/approfondimenti/01_files_json_csv_pathlib.py)
- **csv.dictwriter**: [01_files_json_csv_pathlib](12_io_files/approfondimenti/01_files_json_csv_pathlib.py)
- **dao**: [05_repository_vs_dao](09_design_patterns/approfondimenti/05_repository_vs_dao.py)
- **data access object**: [05_repository_vs_dao](09_design_patterns/approfondimenti/05_repository_vs_dao.py)
- **dataclass**: [02_dataclass_vs_pydantic](08_oop/approfondimenti/02_dataclass_vs_pydantic.py)
- **deadline**: [01_retry_backoff_jitter](10_resilience/approfondimenti/01_retry_backoff_jitter.py)
- **deadlock**: [07_deadlock_lock_ordering](01_threading/approfondimenti/07_deadlock_lock_ordering.py), [08_deadlock_livelock_starvation](01_threading/approfondimenti/08_deadlock_livelock_starvation.py)
- **decorator**: [01_function_decorators](06_decorators/approfondimenti/01_function_decorators.py)
- **decorator pattern**: [02_adapter_vs_decorator](09_design_patterns/approfondimenti/02_adapter_vs_decorator.py)
- **decorator with arguments**: [01_function_decorators](06_decorators/approfondimenti/01_function_decorators.py)
- **deduplication**: [05_idempotency_key](10_resilience/approfondimenti/05_idempotency_key.py)
- **deep copy**: [04_copy_shallow_vs_deep](08_oop/approfondimenti/04_copy_shallow_vs_deep.py)
- **default list**: [03_mutable_default_arguments](08_oop/approfondimenti/03_mutable_default_arguments.py)
- **default_factory**: [02_dataclass_vs_pydantic](08_oop/approfondimenti/02_dataclass_vs_pydantic.py), [03_mutable_default_arguments](08_oop/approfondimenti/03_mutable_default_arguments.py)
- **delegation**: [05_composition_vs_inheritance](08_oop/approfondimenti/05_composition_vs_inheritance.py)
- **dependency injection**: [06_solid_principles](08_oop/approfondimenti/06_solid_principles.py), [01_adapter_strategy_factory](09_design_patterns/approfondimenti/01_adapter_strategy_factory.py), [03_dependency_injection_testing](09_design_patterns/approfondimenti/03_dependency_injection_testing.py)
- **dependency inversion**: [06_solid_principles](08_oop/approfondimenti/06_solid_principles.py)
- **design patterns together**: [02_mini_ai_gateway](13_ai_llm_specific/02_mini_ai_gateway.py)
- **dining philosophers**: [07_deadlock_lock_ordering](01_threading/approfondimenti/07_deadlock_lock_ordering.py)
- **dip**: [06_solid_principles](08_oop/approfondimenti/06_solid_principles.py)
- **distributed rate limiting**: [04_rate_limiter_distributed_redis](10_resilience/approfondimenti/04_rate_limiter_distributed_redis.py)
- **dogpile**: [02_singleflight_cache_stampede](11_caching/approfondimenti/02_singleflight_cache_stampede.py)
- **domain model**: [05_repository_vs_dao](09_design_patterns/approfondimenti/05_repository_vs_dao.py)
- **double-checked locking**: [03_race_condition_check_then_act](01_threading/approfondimenti/03_race_condition_check_then_act.py)
- **driven adapter**: [06_hexagonal_ports_adapters](09_design_patterns/approfondimenti/06_hexagonal_ports_adapters.py)
- **driving adapter**: [06_hexagonal_ports_adapters](09_design_patterns/approfondimenti/06_hexagonal_ports_adapters.py)
- **duck typing**: [03_abc_vs_protocol](07_typing/approfondimenti/03_abc_vs_protocol.py)
- **dynamic loading**: [04_plugin_registry](09_design_patterns/approfondimenti/04_plugin_registry.py)
- **encoding**: [01_files_json_csv_pathlib](12_io_files/approfondimenti/01_files_json_csv_pathlib.py)
- **entry_points**: [04_plugin_registry](09_design_patterns/approfondimenti/04_plugin_registry.py)
- **escape hatch**: [01_any_vs_object_narrowing](07_typing/approfondimenti/01_any_vs_object_narrowing.py)
- **eval**: [04_rate_limiter_distributed_redis](10_resilience/approfondimenti/04_rate_limiter_distributed_redis.py)
- **event loop**: [01_asyncio_basics](03_asyncio/approfondimenti/01_asyncio_basics.py)
- **event loop blocked**: [03_to_thread_blocking_calls](03_asyncio/approfondimenti/03_to_thread_blocking_calls.py)
- **eviction**: [01_lru_ttl_cache](11_caching/approfondimenti/01_lru_ttl_cache.py)
- **exactly-once**: [05_idempotency_key](10_resilience/approfondimenti/05_idempotency_key.py)
- **exitstack**: [01_context_managers](05_context_managers/approfondimenti/01_context_managers.py)
- **expiry**: [01_lru_ttl_cache](11_caching/approfondimenti/01_lru_ttl_cache.py)
- **exponential backoff**: [01_retry_backoff_jitter](10_resilience/approfondimenti/01_retry_backoff_jitter.py)
- **factory**: [04_plugin_registry](09_design_patterns/approfondimenti/04_plugin_registry.py)
- **factory method**: [01_instance_class_static_methods](08_oop/approfondimenti/01_instance_class_static_methods.py)
- **factory pattern**: [01_adapter_strategy_factory](09_design_patterns/approfondimenti/01_adapter_strategy_factory.py)
- **fail fast**: [02_circuit_breaker](10_resilience/approfondimenti/02_circuit_breaker.py)
- **fail open fail closed**: [04_rate_limiter_distributed_redis](10_resilience/approfondimenti/04_rate_limiter_distributed_redis.py)
- **failure threshold**: [02_circuit_breaker](10_resilience/approfondimenti/02_circuit_breaker.py)
- **fair lock**: [08_deadlock_livelock_starvation](01_threading/approfondimenti/08_deadlock_livelock_starvation.py)
- **fairness**: [08_deadlock_livelock_starvation](01_threading/approfondimenti/08_deadlock_livelock_starvation.py)
- **fake**: [03_dependency_injection_testing](09_design_patterns/approfondimenti/03_dependency_injection_testing.py)
- **fallback**: [02_circuit_breaker](10_resilience/approfondimenti/02_circuit_breaker.py), [02_mini_ai_gateway](13_ai_llm_specific/02_mini_ai_gateway.py)
- **field**: [02_dataclass_vs_pydantic](08_oop/approfondimenti/02_dataclass_vs_pydantic.py)
- **field_validator**: [02_dataclass_vs_pydantic](08_oop/approfondimenti/02_dataclass_vs_pydantic.py)
- **fifo queue**: [08_deadlock_livelock_starvation](01_threading/approfondimenti/08_deadlock_livelock_starvation.py)
- **free-threaded**: [01_gil_threads_vs_processes](02_multiprocessing/approfondimenti/01_gil_threads_vs_processes.py)
- **frozen**: [02_dataclass_vs_pydantic](08_oop/approfondimenti/02_dataclass_vs_pydantic.py)
- **full jitter**: [01_retry_backoff_jitter](10_resilience/approfondimenti/01_retry_backoff_jitter.py)
- **function calling**: [01_structured_output_tool_calling](13_ai_llm_specific/01_structured_output_tool_calling.py)
- **functools.cache**: [01_lru_ttl_cache](11_caching/approfondimenti/01_lru_ttl_cache.py)
- **functools.lru_cache**: [01_lru_ttl_cache](11_caching/approfondimenti/01_lru_ttl_cache.py)
- **functools.wraps**: [01_function_decorators](06_decorators/approfondimenti/01_function_decorators.py), [02_adapter_vs_decorator](09_design_patterns/approfondimenti/02_adapter_vs_decorator.py)
- **future**: [01_asyncio_basics](03_asyncio/approfondimenti/01_asyncio_basics.py), [02_singleflight_cache_stampede](11_caching/approfondimenti/02_singleflight_cache_stampede.py)
- **gather**: [01_asyncio_basics](03_asyncio/approfondimenti/01_asyncio_basics.py), [02_semaphore_limit_concurrency](03_asyncio/approfondimenti/02_semaphore_limit_concurrency.py)
- **generator**: [01_yield_generators](04_generators_iterators/approfondimenti/01_yield_generators.py), [02_stream_large_files](12_io_files/approfondimenti/02_stream_large_files.py)
- **generator expression**: [01_yield_generators](04_generators_iterators/approfondimenti/01_yield_generators.py)
- **generic**: [02_generics_typevar](07_typing/approfondimenti/02_generics_typevar.py)
- **generic class**: [02_generics_typevar](07_typing/approfondimenti/02_generics_typevar.py)
- **gil**: [03_race_condition_check_then_act](01_threading/approfondimenti/03_race_condition_check_then_act.py), [01_gil_threads_vs_processes](02_multiprocessing/approfondimenti/01_gil_threads_vs_processes.py)
- **glob**: [01_files_json_csv_pathlib](12_io_files/approfondimenti/01_files_json_csv_pathlib.py)
- **global interpreter lock**: [01_gil_threads_vs_processes](02_multiprocessing/approfondimenti/01_gil_threads_vs_processes.py)
- **gof**: [02_adapter_vs_decorator](09_design_patterns/approfondimenti/02_adapter_vs_decorator.py)
- **groupby**: [02_iterators_itertools](04_generators_iterators/approfondimenti/02_iterators_itertools.py)
- **has-a**: [05_composition_vs_inheritance](08_oop/approfondimenti/05_composition_vs_inheritance.py)
- **health check**: [06_queue_resource_pool](01_threading/approfondimenti/06_queue_resource_pool.py)
- **hexagonal architecture**: [06_hexagonal_ports_adapters](09_design_patterns/approfondimenti/06_hexagonal_ports_adapters.py)
- **httpx**: [02_threads_vs_processes_vs_asyncio](02_multiprocessing/approfondimenti/02_threads_vs_processes_vs_asyncio.py), [03_to_thread_blocking_calls](03_asyncio/approfondimenti/03_to_thread_blocking_calls.py)
- **hybrid pipeline**: [04_queue_pipeline_process_pool](03_asyncio/approfondimenti/04_queue_pipeline_process_pool.py)
- **i/o-bound**: [01_gil_threads_vs_processes](02_multiprocessing/approfondimenti/01_gil_threads_vs_processes.py), [02_threads_vs_processes_vs_asyncio](02_multiprocessing/approfondimenti/02_threads_vs_processes_vs_asyncio.py)
- **idempotency key**: [05_idempotency_key](10_resilience/approfondimenti/05_idempotency_key.py)
- **idempotent**: [05_idempotency_key](10_resilience/approfondimenti/05_idempotency_key.py)
- **ijson**: [02_stream_large_files](12_io_files/approfondimenti/02_stream_large_files.py)
- **importlib.import_module**: [04_plugin_registry](09_design_patterns/approfondimenti/04_plugin_registry.py)
- **importlib.metadata**: [04_plugin_registry](09_design_patterns/approfondimenti/04_plugin_registry.py)
- **in-flight dedup**: [02_singleflight_cache_stampede](11_caching/approfondimenti/02_singleflight_cache_stampede.py)
- **in-memory repository**: [05_repository_vs_dao](09_design_patterns/approfondimenti/05_repository_vs_dao.py)
- **incr expire**: [04_rate_limiter_distributed_redis](10_resilience/approfondimenti/04_rate_limiter_distributed_redis.py)
- **instance method**: [01_instance_class_static_methods](08_oop/approfondimenti/01_instance_class_static_methods.py)
- **interface**: [03_abc_vs_protocol](07_typing/approfondimenti/03_abc_vs_protocol.py)
- **interface segregation**: [06_solid_principles](08_oop/approfondimenti/06_solid_principles.py)
- **is-a**: [05_composition_vs_inheritance](08_oop/approfondimenti/05_composition_vs_inheritance.py)
- **isinstance**: [01_any_vs_object_narrowing](07_typing/approfondimenti/01_any_vs_object_narrowing.py)
- **islice**: [02_iterators_itertools](04_generators_iterators/approfondimenti/02_iterators_itertools.py)
- **iter**: [02_iterators_itertools](04_generators_iterators/approfondimenti/02_iterators_itertools.py)
- **iterable**: [02_iterators_itertools](04_generators_iterators/approfondimenti/02_iterators_itertools.py)
- **iterator**: [01_yield_generators](04_generators_iterators/approfondimenti/01_yield_generators.py), [02_iterators_itertools](04_generators_iterators/approfondimenti/02_iterators_itertools.py)
- **itertools**: [02_iterators_itertools](04_generators_iterators/approfondimenti/02_iterators_itertools.py)
- **itertools.islice**: [02_stream_large_files](12_io_files/approfondimenti/02_stream_large_files.py)
- **jitter**: [08_deadlock_livelock_starvation](01_threading/approfondimenti/08_deadlock_livelock_starvation.py), [01_retry_backoff_jitter](10_resilience/approfondimenti/01_retry_backoff_jitter.py)
- **join**: [05_queue_producer_consumer](01_threading/approfondimenti/05_queue_producer_consumer.py)
- **json lines**: [02_stream_large_files](12_io_files/approfondimenti/02_stream_large_files.py)
- **json mode**: [01_structured_output_tool_calling](13_ai_llm_specific/01_structured_output_tool_calling.py)
- **json schema**: [02_dataclass_vs_pydantic](08_oop/approfondimenti/02_dataclass_vs_pydantic.py)
- **json.dump**: [01_files_json_csv_pathlib](12_io_files/approfondimenti/01_files_json_csv_pathlib.py)
- **json.load**: [01_files_json_csv_pathlib](12_io_files/approfondimenti/01_files_json_csv_pathlib.py)
- **json.loads**: [01_files_json_csv_pathlib](12_io_files/approfondimenti/01_files_json_csv_pathlib.py), [01_structured_output_tool_calling](13_ai_llm_specific/01_structured_output_tool_calling.py)
- **jsondecodeerror**: [01_structured_output_tool_calling](13_ai_llm_specific/01_structured_output_tool_calling.py)
- **jsonl**: [02_stream_large_files](12_io_files/approfondimenti/02_stream_large_files.py)
- **jupyter await**: [01_asyncio_basics](03_asyncio/approfondimenti/01_asyncio_basics.py)
- **kubernetes pods**: [04_rate_limiter_distributed_redis](10_resilience/approfondimenti/04_rate_limiter_distributed_redis.py)
- **large file**: [02_stream_large_files](12_io_files/approfondimenti/02_stream_large_files.py)
- **late binding closure**: [03_mutable_default_arguments](08_oop/approfondimenti/03_mutable_default_arguments.py)
- **lazy**: [01_yield_generators](04_generators_iterators/approfondimenti/01_yield_generators.py), [02_iterators_itertools](04_generators_iterators/approfondimenti/02_iterators_itertools.py), [02_stream_large_files](12_io_files/approfondimenti/02_stream_large_files.py)
- **lazy initialization**: [03_race_condition_check_then_act](01_threading/approfondimenti/03_race_condition_check_then_act.py)
- **leaky bucket**: [03_rate_limiter_token_bucket](10_resilience/approfondimenti/03_rate_limiter_token_bucket.py)
- **limit parallel calls**: [02_semaphore_limit_concurrency](03_asyncio/approfondimenti/02_semaphore_limit_concurrency.py)
- **liskov**: [06_solid_principles](08_oop/approfondimenti/06_solid_principles.py)
- **liskov substitution**: [05_composition_vs_inheritance](08_oop/approfondimenti/05_composition_vs_inheritance.py)
- **livelock**: [08_deadlock_livelock_starvation](01_threading/approfondimenti/08_deadlock_livelock_starvation.py)
- **llm gateway**: [02_mini_ai_gateway](13_ai_llm_specific/02_mini_ai_gateway.py)
- **local subtotal**: [04_thread_local_aggregation](01_threading/approfondimenti/04_thread_local_aggregation.py)
- **lock contention**: [04_thread_local_aggregation](01_threading/approfondimenti/04_thread_local_aggregation.py)
- **lock ordering**: [07_deadlock_lock_ordering](01_threading/approfondimenti/07_deadlock_lock_ordering.py)
- **lock vs rlock**: [02_lock_vs_rlock_condition](01_threading/approfondimenti/02_lock_vs_rlock_condition.py)
- **logging decorator**: [02_adapter_vs_decorator](09_design_patterns/approfondimenti/02_adapter_vs_decorator.py)
- **lru cache**: [01_lru_ttl_cache](11_caching/approfondimenti/01_lru_ttl_cache.py)
- **lua script**: [04_rate_limiter_distributed_redis](10_resilience/approfondimenti/04_rate_limiter_distributed_redis.py)
- **max concurrent requests**: [02_semaphore_limit_concurrency](03_asyncio/approfondimenti/02_semaphore_limit_concurrency.py)
- **maxsize**: [05_queue_producer_consumer](01_threading/approfondimenti/05_queue_producer_consumer.py)
- **memoize**: [01_function_decorators](06_decorators/approfondimenti/01_function_decorators.py)
- **memory efficient**: [02_stream_large_files](12_io_files/approfondimenti/02_stream_large_files.py)
- **merge**: [04_thread_local_aggregation](01_threading/approfondimenti/04_thread_local_aggregation.py)
- **mixin**: [05_composition_vs_inheritance](08_oop/approfondimenti/05_composition_vs_inheritance.py)
- **mock**: [03_dependency_injection_testing](09_design_patterns/approfondimenti/03_dependency_injection_testing.py)
- **model_dump**: [02_dataclass_vs_pydantic](08_oop/approfondimenti/02_dataclass_vs_pydantic.py)
- **model_validate_json**: [02_dataclass_vs_pydantic](08_oop/approfondimenti/02_dataclass_vs_pydantic.py)
- **monkeypatch**: [03_dependency_injection_testing](09_design_patterns/approfondimenti/03_dependency_injection_testing.py)
- **monotonic**: [03_rate_limiter_token_bucket](10_resilience/approfondimenti/03_rate_limiter_token_bucket.py)
- **move_to_end**: [01_lru_ttl_cache](11_caching/approfondimenti/01_lru_ttl_cache.py)
- **multi-provider**: [01_adapter_strategy_factory](09_design_patterns/approfondimenti/01_adapter_strategy_factory.py), [02_mini_ai_gateway](13_ai_llm_specific/02_mini_ai_gateway.py)
- **mutable**: [04_copy_shallow_vs_deep](08_oop/approfondimenti/04_copy_shallow_vs_deep.py)
- **mutable default argument**: [03_mutable_default_arguments](08_oop/approfondimenti/03_mutable_default_arguments.py)
- **mutex**: [01_lock_thread_safe_counter](01_threading/approfondimenti/01_lock_thread_safe_counter.py)
- **mypy**: [01_any_vs_object_narrowing](07_typing/approfondimenti/01_any_vs_object_narrowing.py), [02_generics_typevar](07_typing/approfondimenti/02_generics_typevar.py)
- **nested acquire**: [02_lock_vs_rlock_condition](01_threading/approfondimenti/02_lock_vs_rlock_condition.py)
- **nested list**: [04_copy_shallow_vs_deep](08_oop/approfondimenti/04_copy_shallow_vs_deep.py)
- **nested locks**: [07_deadlock_lock_ordering](01_threading/approfondimenti/07_deadlock_lock_ordering.py)
- **next**: [01_yield_generators](04_generators_iterators/approfondimenti/01_yield_generators.py), [02_iterators_itertools](04_generators_iterators/approfondimenti/02_iterators_itertools.py)
- **nogil**: [01_gil_threads_vs_processes](02_multiprocessing/approfondimenti/01_gil_threads_vs_processes.py)
- **nominal typing**: [03_abc_vs_protocol](07_typing/approfondimenti/03_abc_vs_protocol.py)
- **none sentinel**: [03_mutable_default_arguments](08_oop/approfondimenti/03_mutable_default_arguments.py)
- **object**: [01_any_vs_object_narrowing](07_typing/approfondimenti/01_any_vs_object_narrowing.py)
- **on conflict do nothing**: [05_idempotency_key](10_resilience/approfondimenti/05_idempotency_key.py)
- **open**: [01_files_json_csv_pathlib](12_io_files/approfondimenti/01_files_json_csv_pathlib.py)
- **open closed**: [06_solid_principles](08_oop/approfondimenti/06_solid_principles.py)
- **open closed principle**: [04_plugin_registry](09_design_patterns/approfondimenti/04_plugin_registry.py)
- **ordereddict**: [01_lru_ttl_cache](11_caching/approfondimenti/01_lru_ttl_cache.py)
- **orm**: [05_repository_vs_dao](09_design_patterns/approfondimenti/05_repository_vs_dao.py)
- **os.replace**: [01_files_json_csv_pathlib](12_io_files/approfondimenti/01_files_json_csv_pathlib.py)
- **owner thread**: [02_lock_vs_rlock_condition](01_threading/approfondimenti/02_lock_vs_rlock_condition.py)
- **pairwise**: [02_iterators_itertools](04_generators_iterators/approfondimenti/02_iterators_itertools.py)
- **parallelism vs concurrency**: [01_gil_threads_vs_processes](02_multiprocessing/approfondimenti/01_gil_threads_vs_processes.py)
- **path**: [01_files_json_csv_pathlib](12_io_files/approfondimenti/01_files_json_csv_pathlib.py)
- **pathlib**: [01_files_json_csv_pathlib](12_io_files/approfondimenti/01_files_json_csv_pathlib.py)
- **pep 695**: [02_generics_typevar](07_typing/approfondimenti/02_generics_typevar.py)
- **pep 703**: [01_gil_threads_vs_processes](02_multiprocessing/approfondimenti/01_gil_threads_vs_processes.py)
- **per-key lock**: [03_race_condition_check_then_act](01_threading/approfondimenti/03_race_condition_check_then_act.py)
- **persistence**: [05_repository_vs_dao](09_design_patterns/approfondimenti/05_repository_vs_dao.py)
- **plugin**: [04_plugin_registry](09_design_patterns/approfondimenti/04_plugin_registry.py)
- **poison pill**: [05_queue_producer_consumer](01_threading/approfondimenti/05_queue_producer_consumer.py)
- **ports and adapters**: [06_hexagonal_ports_adapters](09_design_patterns/approfondimenti/06_hexagonal_ports_adapters.py)
- **priority inversion**: [08_deadlock_livelock_starvation](01_threading/approfondimenti/08_deadlock_livelock_starvation.py)
- **processpoolexecutor**: [02_threads_vs_processes_vs_asyncio](02_multiprocessing/approfondimenti/02_threads_vs_processes_vs_asyncio.py), [04_queue_pipeline_process_pool](03_asyncio/approfondimenti/04_queue_pipeline_process_pool.py)
- **producer consumer**: [05_queue_producer_consumer](01_threading/approfondimenti/05_queue_producer_consumer.py), [04_queue_pipeline_process_pool](03_asyncio/approfondimenti/04_queue_pipeline_process_pool.py)
- **property**: [01_instance_class_static_methods](08_oop/approfondimenti/01_instance_class_static_methods.py)
- **protocol**: [01_adapter_strategy_factory](09_design_patterns/approfondimenti/01_adapter_strategy_factory.py)
- **psycopg_pool**: [06_queue_resource_pool](01_threading/approfondimenti/06_queue_resource_pool.py)
- **pybreaker**: [02_circuit_breaker](10_resilience/approfondimenti/02_circuit_breaker.py)
- **pydantic**: [02_dataclass_vs_pydantic](08_oop/approfondimenti/02_dataclass_vs_pydantic.py), [01_structured_output_tool_calling](13_ai_llm_specific/01_structured_output_tool_calling.py)
- **pydantic-settings**: [02_dataclass_vs_pydantic](08_oop/approfondimenti/02_dataclass_vs_pydantic.py)
- **pyright**: [02_generics_typevar](07_typing/approfondimenti/02_generics_typevar.py)
- **pytest**: [03_dependency_injection_testing](09_design_patterns/approfondimenti/03_dependency_injection_testing.py)
- **queue.empty**: [06_queue_resource_pool](01_threading/approfondimenti/06_queue_resource_pool.py)
- **queue.queue**: [05_queue_producer_consumer](01_threading/approfondimenti/05_queue_producer_consumer.py), [06_queue_resource_pool](01_threading/approfondimenti/06_queue_resource_pool.py)
- **race condition**: [01_lock_thread_safe_counter](01_threading/approfondimenti/01_lock_thread_safe_counter.py), [03_race_condition_check_then_act](01_threading/approfondimenti/03_race_condition_check_then_act.py)
- **rag**: [06_hexagonal_ports_adapters](09_design_patterns/approfondimenti/06_hexagonal_ports_adapters.py)
- **raii**: [01_context_managers](05_context_managers/approfondimenti/01_context_managers.py)
- **randomized backoff**: [08_deadlock_livelock_starvation](01_threading/approfondimenti/08_deadlock_livelock_starvation.py)
- **rate limiter**: [03_rate_limiter_token_bucket](10_resilience/approfondimenti/03_rate_limiter_token_bucket.py)
- **react**: [01_structured_output_tool_calling](13_ai_llm_specific/01_structured_output_tool_calling.py)
- **read_text**: [01_files_json_csv_pathlib](12_io_files/approfondimenti/01_files_json_csv_pathlib.py)
- **readline**: [02_stream_large_files](12_io_files/approfondimenti/02_stream_large_files.py)
- **recursive lock**: [02_lock_vs_rlock_condition](01_threading/approfondimenti/02_lock_vs_rlock_condition.py)
- **redis**: [04_rate_limiter_distributed_redis](10_resilience/approfondimenti/04_rate_limiter_distributed_redis.py)
- **reduce locking**: [04_thread_local_aggregation](01_threading/approfondimenti/04_thread_local_aggregation.py)
- **reentrant**: [02_lock_vs_rlock_condition](01_threading/approfondimenti/02_lock_vs_rlock_condition.py)
- **reference**: [04_copy_shallow_vs_deep](08_oop/approfondimenti/04_copy_shallow_vs_deep.py)
- **register decorator**: [04_plugin_registry](09_design_patterns/approfondimenti/04_plugin_registry.py)
- **registry**: [01_adapter_strategy_factory](09_design_patterns/approfondimenti/01_adapter_strategy_factory.py), [04_plugin_registry](09_design_patterns/approfondimenti/04_plugin_registry.py)
- **repair loop**: [01_structured_output_tool_calling](13_ai_llm_specific/01_structured_output_tool_calling.py)
- **repository pattern**: [05_repository_vs_dao](09_design_patterns/approfondimenti/05_repository_vs_dao.py)
- **repository[t]**: [02_generics_typevar](07_typing/approfondimenti/02_generics_typevar.py)
- **request coalescing**: [02_singleflight_cache_stampede](11_caching/approfondimenti/02_singleflight_cache_stampede.py)
- **requests in async**: [03_to_thread_blocking_calls](03_asyncio/approfondimenti/03_to_thread_blocking_calls.py)
- **requests per minute**: [03_rate_limiter_token_bucket](10_resilience/approfondimenti/03_rate_limiter_token_bucket.py)
- **resilience**: [02_circuit_breaker](10_resilience/approfondimenti/02_circuit_breaker.py)
- **retry**: [01_retry_backoff_jitter](10_resilience/approfondimenti/01_retry_backoff_jitter.py), [02_mini_ai_gateway](13_ai_llm_specific/02_mini_ai_gateway.py)
- **retry decorator**: [01_function_decorators](06_decorators/approfondimenti/01_function_decorators.py), [01_retry_backoff_jitter](10_resilience/approfondimenti/01_retry_backoff_jitter.py)
- **retry safe**: [05_idempotency_key](10_resilience/approfondimenti/05_idempotency_key.py)
- **retry storm**: [02_circuit_breaker](10_resilience/approfondimenti/02_circuit_breaker.py)
- **retry-after**: [01_retry_backoff_jitter](10_resilience/approfondimenti/01_retry_backoff_jitter.py)
- **return**: [01_yield_generators](04_generators_iterators/approfondimenti/01_yield_generators.py)
- **return_exceptions**: [01_asyncio_basics](03_asyncio/approfondimenti/01_asyncio_basics.py)
- **rglob**: [01_files_json_csv_pathlib](12_io_files/approfondimenti/01_files_json_csv_pathlib.py)
- **rollback**: [06_queue_resource_pool](01_threading/approfondimenti/06_queue_resource_pool.py)
- **routing**: [02_mini_ai_gateway](13_ai_llm_specific/02_mini_ai_gateway.py)
- **rpm**: [03_rate_limiter_token_bucket](10_resilience/approfondimenti/03_rate_limiter_token_bucket.py)
- **run_in_executor**: [03_to_thread_blocking_calls](03_asyncio/approfondimenti/03_to_thread_blocking_calls.py), [04_queue_pipeline_process_pool](03_asyncio/approfondimenti/04_queue_pipeline_process_pool.py)
- **runtime_checkable**: [03_abc_vs_protocol](07_typing/approfondimenti/03_abc_vs_protocol.py)
- **self**: [01_instance_class_static_methods](08_oop/approfondimenti/01_instance_class_static_methods.py)
- **self-deadlock**: [02_lock_vs_rlock_condition](01_threading/approfondimenti/02_lock_vs_rlock_condition.py)
- **semaphore**: [02_mini_ai_gateway](13_ai_llm_specific/02_mini_ai_gateway.py)
- **send**: [01_yield_generators](04_generators_iterators/approfondimenti/01_yield_generators.py)
- **sentinel**: [05_queue_producer_consumer](01_threading/approfondimenti/05_queue_producer_consumer.py), [04_queue_pipeline_process_pool](03_asyncio/approfondimenti/04_queue_pipeline_process_pool.py)
- **setdefault**: [03_race_condition_check_then_act](01_threading/approfondimenti/03_race_condition_check_then_act.py)
- **shallow copy**: [04_copy_shallow_vs_deep](08_oop/approfondimenti/04_copy_shallow_vs_deep.py)
- **sharding**: [04_thread_local_aggregation](01_threading/approfondimenti/04_thread_local_aggregation.py)
- **shared state bug**: [03_mutable_default_arguments](08_oop/approfondimenti/03_mutable_default_arguments.py)
- **single responsibility**: [06_solid_principles](08_oop/approfondimenti/06_solid_principles.py)
- **singleflight**: [02_singleflight_cache_stampede](11_caching/approfondimenti/02_singleflight_cache_stampede.py), [02_mini_ai_gateway](13_ai_llm_specific/02_mini_ai_gateway.py)
- **sliding window**: [03_rate_limiter_token_bucket](10_resilience/approfondimenti/03_rate_limiter_token_bucket.py)
- **solid**: [06_solid_principles](08_oop/approfondimenti/06_solid_principles.py)
- **sorted set**: [04_rate_limiter_distributed_redis](10_resilience/approfondimenti/04_rate_limiter_distributed_redis.py)
- **sqlalchemy**: [05_repository_vs_dao](09_design_patterns/approfondimenti/05_repository_vs_dao.py)
- **sqlite**: [05_repository_vs_dao](09_design_patterns/approfondimenti/05_repository_vs_dao.py), [05_idempotency_key](10_resilience/approfondimenti/05_idempotency_key.py)
- **stacking decorators**: [01_function_decorators](06_decorators/approfondimenti/01_function_decorators.py)
- **starvation**: [08_deadlock_livelock_starvation](01_threading/approfondimenti/08_deadlock_livelock_starvation.py)
- **static typing**: [01_any_vs_object_narrowing](07_typing/approfondimenti/01_any_vs_object_narrowing.py)
- **staticmethod**: [01_instance_class_static_methods](08_oop/approfondimenti/01_instance_class_static_methods.py)
- **stopiteration**: [01_yield_generators](04_generators_iterators/approfondimenti/01_yield_generators.py), [02_iterators_itertools](04_generators_iterators/approfondimenti/02_iterators_itertools.py)
- **strategy pattern**: [01_adapter_strategy_factory](09_design_patterns/approfondimenti/01_adapter_strategy_factory.py)
- **streaming**: [02_stream_large_files](12_io_files/approfondimenti/02_stream_large_files.py)
- **structural typing**: [03_abc_vs_protocol](07_typing/approfondimenti/03_abc_vs_protocol.py)
- **structured output**: [02_dataclass_vs_pydantic](08_oop/approfondimenti/02_dataclass_vs_pydantic.py), [01_structured_output_tool_calling](13_ai_llm_specific/01_structured_output_tool_calling.py)
- **stub**: [03_dependency_injection_testing](09_design_patterns/approfondimenti/03_dependency_injection_testing.py)
- **super()**: [05_composition_vs_inheritance](08_oop/approfondimenti/05_composition_vs_inheritance.py)
- **suppress**: [01_context_managers](05_context_managers/approfondimenti/01_context_managers.py)
- **swap implementation**: [01_adapter_strategy_factory](09_design_patterns/approfondimenti/01_adapter_strategy_factory.py)
- **sync in async**: [03_to_thread_blocking_calls](03_asyncio/approfondimenti/03_to_thread_blocking_calls.py)
- **task**: [01_asyncio_basics](03_asyncio/approfondimenti/01_asyncio_basics.py)
- **task_done**: [05_queue_producer_consumer](01_threading/approfondimenti/05_queue_producer_consumer.py)
- **taskgroup**: [01_asyncio_basics](03_asyncio/approfondimenti/01_asyncio_basics.py), [04_queue_pipeline_process_pool](03_asyncio/approfondimenti/04_queue_pipeline_process_pool.py)
- **tempfile**: [01_files_json_csv_pathlib](12_io_files/approfondimenti/01_files_json_csv_pathlib.py)
- **tenacity**: [01_retry_backoff_jitter](10_resilience/approfondimenti/01_retry_backoff_jitter.py)
- **tenant**: [02_singleflight_cache_stampede](11_caching/approfondimenti/02_singleflight_cache_stampede.py)
- **test double**: [03_dependency_injection_testing](09_design_patterns/approfondimenti/03_dependency_injection_testing.py)
- **testability**: [03_dependency_injection_testing](09_design_patterns/approfondimenti/03_dependency_injection_testing.py)
- **thread-local**: [04_thread_local_aggregation](01_threading/approfondimenti/04_thread_local_aggregation.py)
- **thread-safe counter**: [01_lock_thread_safe_counter](01_threading/approfondimenti/01_lock_thread_safe_counter.py)
- **thread-safe pool**: [06_queue_resource_pool](01_threading/approfondimenti/06_queue_resource_pool.py)
- **threading**: [05_queue_producer_consumer](01_threading/approfondimenti/05_queue_producer_consumer.py)
- **threading.local**: [04_thread_local_aggregation](01_threading/approfondimenti/04_thread_local_aggregation.py)
- **threading.lock**: [01_lock_thread_safe_counter](01_threading/approfondimenti/01_lock_thread_safe_counter.py)
- **threadpoolexecutor**: [02_threads_vs_processes_vs_asyncio](02_multiprocessing/approfondimenti/02_threads_vs_processes_vs_asyncio.py)
- **throttling**: [03_rate_limiter_token_bucket](10_resilience/approfondimenti/03_rate_limiter_token_bucket.py)
- **thundering herd**: [02_singleflight_cache_stampede](11_caching/approfondimenti/02_singleflight_cache_stampede.py)
- **timeout**: [06_queue_resource_pool](01_threading/approfondimenti/06_queue_resource_pool.py), [03_to_thread_blocking_calls](03_asyncio/approfondimenti/03_to_thread_blocking_calls.py)
- **timing decorator**: [01_function_decorators](06_decorators/approfondimenti/01_function_decorators.py), [02_adapter_vs_decorator](09_design_patterns/approfondimenti/02_adapter_vs_decorator.py)
- **toctou**: [03_race_condition_check_then_act](01_threading/approfondimenti/03_race_condition_check_then_act.py)
- **token bucket**: [03_rate_limiter_token_bucket](10_resilience/approfondimenti/03_rate_limiter_token_bucket.py)
- **tool calling**: [01_structured_output_tool_calling](13_ai_llm_specific/01_structured_output_tool_calling.py)
- **tool registry**: [01_structured_output_tool_calling](13_ai_llm_specific/01_structured_output_tool_calling.py)
- **transient error**: [01_retry_backoff_jitter](10_resilience/approfondimenti/01_retry_backoff_jitter.py)
- **ttl cache**: [01_lru_ttl_cache](11_caching/approfondimenti/01_lru_ttl_cache.py)
- **ttlcache**: [01_lru_ttl_cache](11_caching/approfondimenti/01_lru_ttl_cache.py)
- **type narrowing**: [01_any_vs_object_narrowing](07_typing/approfondimenti/01_any_vs_object_narrowing.py)
- **type-safe cache**: [02_generics_typevar](07_typing/approfondimenti/02_generics_typevar.py)
- **typeguard**: [01_any_vs_object_narrowing](07_typing/approfondimenti/01_any_vs_object_narrowing.py)
- **typevar**: [02_generics_typevar](07_typing/approfondimenti/02_generics_typevar.py)
- **typing.any**: [01_any_vs_object_narrowing](07_typing/approfondimenti/01_any_vs_object_narrowing.py)
- **typing.protocol**: [03_abc_vs_protocol](07_typing/approfondimenti/03_abc_vs_protocol.py)
- **unique constraint**: [05_idempotency_key](10_resilience/approfondimenti/05_idempotency_key.py)
- **unit of work**: [05_repository_vs_dao](09_design_patterns/approfondimenti/05_repository_vs_dao.py)
- **unittest.mock**: [03_dependency_injection_testing](09_design_patterns/approfondimenti/03_dependency_injection_testing.py)
- **use case**: [06_hexagonal_ports_adapters](09_design_patterns/approfondimenti/06_hexagonal_ports_adapters.py)
- **validation**: [02_dataclass_vs_pydantic](08_oop/approfondimenti/02_dataclass_vs_pydantic.py), [01_structured_output_tool_calling](13_ai_llm_specific/01_structured_output_tool_calling.py)
- **wait_for**: [01_asyncio_basics](03_asyncio/approfondimenti/01_asyncio_basics.py)
- **with statement**: [01_context_managers](05_context_managers/approfondimenti/01_context_managers.py)
- **worker pool**: [02_semaphore_limit_concurrency](03_asyncio/approfondimenti/02_semaphore_limit_concurrency.py)
- **worker threads**: [05_queue_producer_consumer](01_threading/approfondimenti/05_queue_producer_consumer.py)
- **wrapper**: [02_adapter_vs_decorator](09_design_patterns/approfondimenti/02_adapter_vs_decorator.py)
- **write_text**: [01_files_json_csv_pathlib](12_io_files/approfondimenti/01_files_json_csv_pathlib.py)
- **yield**: [01_yield_generators](04_generators_iterators/approfondimenti/01_yield_generators.py)
- **yield from**: [01_yield_generators](04_generators_iterators/approfondimenti/01_yield_generators.py)
- **zadd**: [04_rate_limiter_distributed_redis](10_resilience/approfondimenti/04_rate_limiter_distributed_redis.py)

## Interview questions → file

The 37 mock-interview questions ([full Q&A text](docs/interview_cheat_sheet_37_questions.md)) mapped to where the code lives.

| # | Question | File |
|---|---|---|
| Q01 | How do you make a shared counter thread-safe? | [`01_threading/approfondimenti/01_lock_thread_safe_counter.py`](01_threading/approfondimenti/01_lock_thread_safe_counter.py) |
| Q02 | How do you reduce lock contention on a shared counter? | [`01_threading/approfondimenti/04_thread_local_aggregation.py`](01_threading/approfondimenti/04_thread_local_aggregation.py) |
| Q03 | What is the difference between Lock and RLock? | [`01_threading/approfondimenti/02_lock_vs_rlock_condition.py`](01_threading/approfondimenti/02_lock_vs_rlock_condition.py) |
| Q04 | How do you switch providers (e.g. LLM vendors) without changing business logic? | [`09_design_patterns/approfondimenti/01_adapter_strategy_factory.py`](09_design_patterns/approfondimenti/01_adapter_strategy_factory.py) |
| Q05 | ABC vs Protocol: when would you use each? | [`07_typing/approfondimenti/03_abc_vs_protocol.py`](07_typing/approfondimenti/03_abc_vs_protocol.py) |
| Q06 | Why do Protocol and Dependency Injection simplify testing? | [`09_design_patterns/approfondimenti/03_dependency_injection_testing.py`](09_design_patterns/approfondimenti/03_dependency_injection_testing.py) |
| Q07 | Threads, processes or asyncio for concurrent HTTP requests? | [`02_multiprocessing/approfondimenti/02_threads_vs_processes_vs_asyncio.py`](02_multiprocessing/approfondimenti/02_threads_vs_processes_vs_asyncio.py) |
| Q08 | How do you limit 10,000 async requests to 10 concurrent calls? | [`03_asyncio/approfondimenti/02_semaphore_limit_concurrency.py`](03_asyncio/approfondimenti/02_semaphore_limit_concurrency.py) |
| Q09 | How do you enforce 100 requests per minute? | [`10_resilience/approfondimenti/03_rate_limiter_token_bucket.py`](10_resilience/approfondimenti/03_rate_limiter_token_bucket.py) |
| Q10 | How do you share a rate limit across five Kubernetes pods? | [`10_resilience/approfondimenti/04_rate_limiter_distributed_redis.py`](10_resilience/approfondimenti/04_rate_limiter_distributed_redis.py) |
| Q11 | What is the GIL and why does it matter? | [`02_multiprocessing/approfondimenti/01_gil_threads_vs_processes.py`](02_multiprocessing/approfondimenti/01_gil_threads_vs_processes.py) |
| Q12 | How do you combine async downloads with CPU-intensive processing? | [`03_asyncio/approfondimenti/04_queue_pipeline_process_pool.py`](03_asyncio/approfondimenti/04_queue_pipeline_process_pool.py) |
| Q13 | How do you implement a type-safe generic cache? | [`07_typing/approfondimenti/02_generics_typevar.py`](07_typing/approfondimenti/02_generics_typevar.py) |
| Q14 | What is the difference between Any and object? | [`07_typing/approfondimenti/01_any_vs_object_narrowing.py`](07_typing/approfondimenti/01_any_vs_object_narrowing.py) |
| Q15 | Should you retry timeouts, HTTP 429 and HTTP 401? | [`10_resilience/approfondimenti/01_retry_backoff_jitter.py`](10_resilience/approfondimenti/01_retry_backoff_jitter.py) |
| Q16 | What pattern protects an application from a failing LLM provider? | [`10_resilience/approfondimenti/02_circuit_breaker.py`](10_resilience/approfondimenti/02_circuit_breaker.py) |
| Q17 | How do you avoid duplicate report generation after a retry? | [`10_resilience/approfondimenti/05_idempotency_key.py`](10_resilience/approfondimenti/05_idempotency_key.py) |
| Q18 | Adapter vs Decorator: what is the difference? | [`09_design_patterns/approfondimenti/02_adapter_vs_decorator.py`](09_design_patterns/approfondimenti/02_adapter_vs_decorator.py) |
| Q19 | Shallow copy vs deep copy: what happens to nested lists? | [`08_oop/approfondimenti/04_copy_shallow_vs_deep.py`](08_oop/approfondimenti/04_copy_shallow_vs_deep.py) |
| Q20 | How do you process a 20 GB JSON Lines file with 8 GB RAM? | [`12_io_files/approfondimenti/02_stream_large_files.py`](12_io_files/approfondimenti/02_stream_large_files.py) |
| Q21 | What is the difference between yield and return? | [`04_generators_iterators/approfondimenti/01_yield_generators.py`](04_generators_iterators/approfondimenti/01_yield_generators.py) |
| Q22 | How does a context manager work? | [`05_context_managers/approfondimenti/01_context_managers.py`](05_context_managers/approfondimenti/01_context_managers.py) |
| Q23 | How do you build a thread-safe database connection pool? | [`01_threading/approfondimenti/06_queue_resource_pool.py`](01_threading/approfondimenti/06_queue_resource_pool.py) |
| Q24 | Dataclass vs Pydantic model: when do you use each? | [`08_oop/approfondimenti/02_dataclass_vs_pydantic.py`](08_oop/approfondimenti/02_dataclass_vs_pydantic.py) |
| Q25 | How do you implement a plugin architecture? | [`09_design_patterns/approfondimenti/04_plugin_registry.py`](09_design_patterns/approfondimenti/04_plugin_registry.py) |
| Q26 | Composition vs inheritance: why prefer composition? | [`08_oop/approfondimenti/05_composition_vs_inheritance.py`](08_oop/approfondimenti/05_composition_vs_inheritance.py) |
| Q27 | Which SOLID principle is affected by directly creating dependencies? | [`08_oop/approfondimenti/06_solid_principles.py`](08_oop/approfondimenti/06_solid_principles.py) |
| Q28 | Instance vs class vs static methods? | [`08_oop/approfondimenti/01_instance_class_static_methods.py`](08_oop/approfondimenti/01_instance_class_static_methods.py) |
| Q29 | Why are mutable default arguments dangerous? | [`08_oop/approfondimenti/03_mutable_default_arguments.py`](08_oop/approfondimenti/03_mutable_default_arguments.py) |
| Q30 | Can a dictionary check-then-insert race occur despite the GIL? | [`01_threading/approfondimenti/03_race_condition_check_then_act.py`](01_threading/approfondimenti/03_race_condition_check_then_act.py) |
| Q31 | What is a deadlock and how do you prevent it? | [`01_threading/approfondimenti/07_deadlock_lock_ordering.py`](01_threading/approfondimenti/07_deadlock_lock_ordering.py) |
| Q32 | Deadlock vs livelock vs starvation? | [`01_threading/approfondimenti/08_deadlock_livelock_starvation.py`](01_threading/approfondimenti/08_deadlock_livelock_starvation.py) |
| Q33 | How do you prevent duplicate LLM calls on a cache miss? | [`11_caching/approfondimenti/02_singleflight_cache_stampede.py`](11_caching/approfondimenti/02_singleflight_cache_stampede.py) |
| Q34 | What is the difference between LRU and TTL caches? | [`11_caching/approfondimenti/01_lru_ttl_cache.py`](11_caching/approfondimenti/01_lru_ttl_cache.py) |
| Q35 | Repository vs DAO: what problem do they solve? | [`09_design_patterns/approfondimenti/05_repository_vs_dao.py`](09_design_patterns/approfondimenti/05_repository_vs_dao.py) |
| Q36 | How do you apply Hexagonal Architecture (e.g. to a RAG application)? | [`09_design_patterns/approfondimenti/06_hexagonal_ports_adapters.py`](09_design_patterns/approfondimenti/06_hexagonal_ports_adapters.py) |
| Q37 | How do you call a blocking HTTP tool from an async AI agent? | [`03_asyncio/approfondimenti/03_to_thread_blocking_calls.py`](03_asyncio/approfondimenti/03_to_thread_blocking_calls.py) |
