# 10_resilience

## Start here: [the basics](00_basics.md)

The core idea through an everyday analogy, the essential operations, the minimal skeleton, a step-by-step walkthrough and the three questions that usually cause confusion.

## Recipes: [`00_recipes_resilience.py`](00_recipes_resilience.py)

One function per use case. Under each signature: **USE WHEN / WHAT IT DOES / WATCH OUT**.

**1. RETRYING**

| Use when… | Function |
|---|---|
| you need the simplest possible retry, written in 30 seconds. | [`simple_retry()`](00_recipes_resilience.py#L63) |
| deciding WHETHER an error should be retried. | [`is_transient()`](00_recipes_resilience.py#L78) |
| you want to add retry to several functions with @retry_decorator(...). | [`retry_decorator()`](00_recipes_resilience.py#L90) |
| retry in asyncio code, with an overall time limit. | [`async retry_async()`](00_recipes_resilience.py#L115) |

**2. PROTECTING YOURSELF FROM A FAILING SERVICE**

| Use when… | Function |
|---|---|
| an external service is down and you don't want to keep hammering it (or make users wait on every request). | [`CircuitBreaker`](00_recipes_resilience.py#L136) |
| you have alternatives (secondary provider, cache, default value) if the main source fails. | [`with_fallback()`](00_recipes_resilience.py#L169) |
| a synchronous function with no timeout parameter might hang. | [`sync_timeout()`](00_recipes_resilience.py#L185) |
| one slow service must not consume ALL of the application's threads/connections (resource isolation). | [`Bulkhead`](00_recipes_resilience.py#L201) |

**3. RATE LIMITING**

| Use when… | Function |
|---|---|
| an "N requests per second/minute" limit that allows bursts. | [`TokenBucket`](00_recipes_resilience.py#L225) |
| a STRICT limit: "never more than N requests in any T-second window". | [`SlidingWindow`](00_recipes_resilience.py#L262) |
| each user / API key / tenant has its own separate limit. | [`PerUserRateLimiter`](00_recipes_resilience.py#L285) |

**4. NEVER DO THE SAME OPERATION TWICE**

| Use when… | Function |
|---|---|
| the client may repeat a request (retry, double click) and the operation must not run twice (payment, report). | [`Idempotency`](00_recipes_resilience.py#L307) |

**5. COMBINATIONS AND ADVANCED PATTERNS**

| Use when… | Function |
|---|---|
| the full package for an external call: retry on transient errors, a circuit breaker so a dead service isn't hammered, a fallback if nothing works. | [`resilient_call()`](00_recipes_resilience.py#L339) |
| high tail latency (p99): every now and then a request is very slow and you want to cut the worst cases. | [`hedged_request()`](00_recipes_resilience.py#L365) |
| a request goes through several steps/services and the TOTAL time is limited (e.g. 2s for the whole HTTP request). | [`Deadline`](00_recipes_resilience.py#L391) |
| stale data is better than an error (recommendations, indicative prices). | [`degrade_gracefully()`](00_recipes_resilience.py#L411) |
| a /health or readiness endpoint: check in parallel that the DB, cache and external APIs respond. | [`health_check()`](00_recipes_resilience.py#L428) |

## Deep dives

Theory plus code in three levels: L1 basic, L2 variant, L3 production.

| File | Topic |
|---|---|
| [`01_retry_backoff_jitter.py`](deep_dives/01_retry_backoff_jitter.py) | retry, exponential backoff, jitter |
| [`02_circuit_breaker.py`](deep_dives/02_circuit_breaker.py) | circuit breaker |
| [`03_rate_limiter_token_bucket.py`](deep_dives/03_rate_limiter_token_bucket.py) | rate limiting: token bucket, sliding window |
| [`04_rate_limiter_distributed_redis.py`](deep_dives/04_rate_limiter_distributed_redis.py) | distributed rate limiting with Redis |
| [`05_idempotency_key.py`](deep_dives/05_idempotency_key.py) | idempotency keys |
