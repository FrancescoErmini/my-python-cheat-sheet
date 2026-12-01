# AI Solutions Architect — Python Interview Cheat Sheet

37 questions from the mock interview. Short answers and **memory hooks**. Question 37 was introduced but not answered during the interview; its answer is added for completeness.

## 1. Threading, design patterns and typing

### 01. How do you make a shared counter thread-safe?
Use `threading.Lock` around the entire increment (`with lock:`). Keep the critical section short.

**Mutual exclusion — one thread at a time.**

### 02. How do you reduce lock contention on a shared counter?
Count locally in each thread, then merge subtotals under a lock. The final count is exact, but intermediate totals may lag.

**Thread-local aggregation — count locally, merge globally.**

### 03. What is the difference between Lock and RLock?
`Lock` is non-reentrant. `RLock` lets the same thread acquire it repeatedly; each acquisition requires a release. Useful for nested calls that acquire the same lock.

**RLock = Reentrant Lock.**

### 04. How do you switch LLM providers without changing business logic?
Adapter normalizes APIs; Strategy selects behavior; Factory creates providers; Dependency Injection supplies them.

**Adapter adapts, Strategy selects, Factory creates, DI injects.**

### 05. ABC vs Protocol: when would you use each?
ABC uses explicit inheritance in typical usage and prevents instantiation of subclasses with unimplemented abstract methods. Protocol uses structural typing, usually checked statically, without requiring inheritance.

**ABC: what you inherit. Protocol: what you can do.**

### 06. Why do Protocol and Dependency Injection simplify testing?
Inject a fake provider implementing the same contract instead of calling a real API. Tests become fast, isolated and deterministic.

**Depend on contracts, not implementations.**

## 2. Concurrency, rate limiting and typing

### 07. Threads, processes or asyncio for concurrent HTTP requests?
Use `asyncio` with an async HTTP client; the event loop runs other tasks while requests await I/O. Threads also work for blocking I/O.

**I/O-bound: asyncio or threads. CPU-bound: processes.**

### 08. How do you limit 10,000 async requests to 10 concurrent calls?
Use `asyncio.Semaphore(10)` and `async with semaphore:` around each call. Waiting coroutines do not block the event loop.

**Semaphore — limit in-flight operations.**

### 09. How do you enforce 100 requests per minute?
Use a rate limiter: Token Bucket for controlled bursts or Sliding Window for a strict rolling limit.

**Concurrency limits simultaneous work; rate limiting limits work over time.**

### 10. How do you share a rate limit across five Kubernetes pods?
Store shared quota in Redis; atomically check and consume it using a Lua script or equivalent atomic operation.

**Shared state + atomic update = distributed rate limiter.**

### 11. What is the GIL and why does it matter?
The Global Interpreter Lock normally allows one thread per interpreter to execute Python bytecode at a time in GIL-enabled CPython. Blocking I/O often releases it; processes bypass it for CPU-heavy Python code.

**GIL — concurrency is not necessarily parallelism.**

### 12. How do you combine async downloads with CPU-intensive processing?
Download with `asyncio`, feed a bounded `asyncio.Queue`, and process through `ProcessPoolExecutor`.

**Producer–Consumer + backpressure: overlap I/O and CPU, bound memory.**

### 13. How do you implement a type-safe generic cache?
Define `T = TypeVar("T")` and `Cache(Generic[T])`. `set` accepts `T`; `get` returns `T | None`.

**Generics preserve type information; TypeVar links input and output types.**

### 14. What is the difference between Any and object?
`Any` relaxes static checks; `object` accepts any object but requires type narrowing for type-specific operations, e.g. `isinstance`.

**Any bypasses checks; object requires proof.**

## 3. Resilience and Python fundamentals

### 15. Should you retry timeouts, HTTP 429 and HTTP 401?
Retry transient failures when safe: timeouts and temporary 429s. Respect `Retry-After`; fail fast on invalid credentials. Use exponential backoff, jitter and bounded retries (e.g. Tenacity).

**Retry transient failures; fail fast on permanent failures.**

### 16. What pattern protects an application from a failing LLM provider?
Circuit Breaker: Closed = normal; Open = fail fast; Half-open = probe recovery. Optionally fall back to another provider.

**Closed → Open → Half-open. Stop retry storms.**

### 17. How do you avoid duplicate report generation after a retry?
Use a client-generated idempotency key, a unique database constraint, atomic job registration and stored status/result. External calls still need their own deduplication for exactly-once guarantees.

**Same key, same logical operation. Idempotency ≠ exactly-once execution.**

### 18. Adapter vs Decorator: what is the difference?
Adapter exposes a compatible interface (e.g. common LLM API). Decorator adds behavior while keeping that interface (e.g. caching, logging, retries).

**Adapter changes the interface; Decorator adds behavior.**

### 19. Shallow copy vs deep copy: what happens to nested lists?
`copy.copy()` copies the outer object but shares nested references. `copy.deepcopy()` recursively copies nested mutable structures in ordinary cases.

**Shallow shares; deep duplicates.**

### 20. How do you process a 20 GB JSON Lines file with 8 GB RAM?
Iterate line by line, parse with `json.loads`, yield or process each record, and avoid accumulating results.

**Stream, don't load. Lazy evaluation.**

### 21. What is the difference between yield and return?
`return` terminates execution; `yield` suspends a generator, preserving local state until the next iteration.

**Return ends; yield pauses and resumes.**

### 22. How does a context manager work?
`with` invokes `__enter__` and, after a successful entry, `__exit__` on leaving the block, including exceptions. Useful for files, locks and database resources.

**Acquire → use → release. Guaranteed cleanup.**

## 4. Object-oriented programming and architecture

### 23. How do you build a thread-safe database connection pool?
Preload ten connections into `queue.Queue`. Acquire with `get()`, release with `put()` via a context manager. Add timeouts, health checks and transaction cleanup.

**Borrow, use, return. Bounded pool + thread-safe queue.**

### 24. Dataclass vs Pydantic model: when do you use each?
Dataclass generates boilerplate but does not validate annotations by default. Pydantic validates and serializes external data and generates JSON Schema.

**Pydantic at boundaries; dataclasses for internal data.**

### 25. How do you implement a plugin architecture?
Define a Protocol, register plugins by name, instantiate via Factory, select via Strategy. Use `importlib.metadata.entry_points` for package discovery.

**Open–Closed Principle: open for extension, closed for modification.**

### 26. Composition vs inheritance: why prefer composition?
Inheritance models an is-a relationship. Composition assembles objects from independent components and allows replacing dependencies.

**Inheritance = is-a. Composition = has-a. Favor composition over inheritance.**

### 27. Which SOLID principle is affected by directly creating dependencies?
Dependency Inversion Principle (DIP): high-level and low-level modules should depend on abstractions. Refactor with Protocols and constructor injection.

**DIP is the principle; DI is a technique.**

### 28. Instance vs class vs static methods?
Instance methods receive `self` (object state). Class methods receive `cls` (e.g. alternative constructors). Static methods receive neither (independent utility).

**self = instance; cls = class; neither = static.**

### 29. Why are mutable default arguments dangerous?
Defaults are evaluated once at function definition. A default list is shared across calls. Use `None` and create a fresh list inside the function.

**Defaults are created at definition time, not call time.**

## 5. Concurrency failures, caching and architecture

### 30. Can a dictionary check-then-insert race occur despite the GIL?
Yes. Checking and inserting are separate operations. Protect the entire check-and-act sequence with a lock.

**The GIL is not a substitute for thread safety.**

### 31. What is a deadlock and how do you prevent it?
Threads hold resources and wait for each other indefinitely. Acquire locks in a consistent global order; minimize nested locks.

**Circular wait → deadlock. Consistent lock ordering breaks the cycle.**

### 32. Deadlock vs livelock vs starvation?
Deadlock: threads are blocked. Livelock: threads are active but make no progress. Starvation: one thread is repeatedly denied resources while others progress.

**Deadlock: stopped. Livelock: moving nowhere. Starvation: left behind.**

### 33. How do you prevent duplicate LLM calls on a cache miss?
Singleflight: one in-flight task per cache key; other callers await it. Protect the task registry, clean up completed tasks and isolate tenant/context keys.

**Cache stampede → request coalescing: one key, one in-flight call.**

### 34. What is the difference between LRU and TTL caches?
LRU evicts the least recently used entry when capacity is reached. TTL expires entries after a defined duration. They can be combined.

**LRU = capacity. TTL = freshness.**

### 35. Repository vs DAO: what problem do they solve?
DAO (Data Access Object) encapsulates data-access operations. Repository exposes a domain-oriented collection or persistence contract, hiding infrastructure details.

**DAO speaks persistence; Repository speaks domain.**

### 36. How do you apply Hexagonal Architecture to a RAG application?
Keep retrieval and generation logic in the application core; define ports as contracts and implement adapters for PostgreSQL, Neo4j and vector storage. Inject adapters.

**Ports define contracts; adapters implement them. Dependencies point inward.**

### 37. How do you call a blocking HTTP tool from an async AI agent?
Calling it directly blocks the event loop. Offload it with `await asyncio.to_thread(tool, ...)`; prefer a native async client when available. Use processes for CPU-heavy Python work.

**Never block the event loop. Offload blocking I/O to threads.**
