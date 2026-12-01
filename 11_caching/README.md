# 11_caching

## Start here: [the basics](00_basics.md)

The core idea through an everyday analogy, the essential operations, the minimal skeleton, a step-by-step walkthrough and the three questions that usually cause confusion.

## Recipes: [`00_recipes_caching.py`](00_recipes_caching.py)

One function per use case. Under each signature: **USE WHEN / WHAT IT DOES / WATCH OUT**.

**1. SIMPLE CACHES**

| Use when… | Function |
|---|---|
| a PURE function (same input -> same output) called often with the same arguments, few distinct inputs (recursion, DP). | [`fibonacci()`](00_recipes_caching.py#L48) |
| memoising, but with a MAXIMUM number of entries. | [`load_config()`](00_recipes_caching.py#L60) |
| you need to implement an LRU cache "by hand" (a classic exercise) or you need explicit get/put. | [`LRUCache`](00_recipes_caching.py#L71) |
| data goes stale after a while (prices, tokens, profiles): you need expiry + a maximum size, used by several threads. | [`TTLCache`](00_recipes_caching.py#L97) |
| you want a @ttl_cache(60) decorator on a function. | [`ttl_cache()`](00_recipes_caching.py#L131) |

**2. CACHE STAMPEDE: MANY IDENTICAL REQUESTS AT ONCE**

| Use when… | Function |
|---|---|
| when a cache entry expires, 100 requests arrive for the same key and fire 100 expensive calls (cache stampede). | [`SingleFlight`](00_recipes_caching.py#L158) |
| the complete thread-safe "cache-aside" pattern: read from the cache, on a miss load ONCE and store. | [`get_or_load()`](00_recipes_caching.py#L189) |
| the same stampede problem, but in asyncio code. | [`AsyncSingleFlight`](00_recipes_caching.py#L204) |

**3. OTHER COMMON CASES**

| Use when… | Function |
|---|---|
| building a cache key for calls with many parameters (user/tenant, model, prompt, temperature, language...). | [`cache_key()`](00_recipes_caching.py#L226) |
| you need to cache the result of a METHOD (per instance). | [`Repo`](00_recipes_caching.py#L241) |
| many requests for keys that DON'T exist (missing user) hammer the DB on every miss. | [`NegativeCache`](00_recipes_caching.py#L265) |
| some data changes and you must drop every related cache entry (e.g. all keys "user:42:*"). | [`invalidate_prefix()`](00_recipes_caching.py#L291) |
| memoising an ASYNC function (lru_cache doesn't work: it would cache the coroutine) with expiry and no duplicate concurrent calls. | [`async_ttl_cache()`](00_recipes_caching.py#L306) |
| expensive results to keep between runs (embeddings, API responses during development). | [`disk_cache()`](00_recipes_caching.py#L330) |

## Deep dives

Theory plus code in three levels: L1 basic, L2 variant, L3 production.

| File | Topic |
|---|---|
| [`01_lru_ttl_cache.py`](deep_dives/01_lru_ttl_cache.py) | LRU and TTL |
| [`02_singleflight_cache_stampede.py`](deep_dives/02_singleflight_cache_stampede.py) | cache stampede and singleflight |
