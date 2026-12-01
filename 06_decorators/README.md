# 06_decorators

## Start here: [the basics](00_basics.md)

The core idea through an everyday analogy, the essential operations, the minimal skeleton, a step-by-step walkthrough and the three questions that usually cause confusion.

## Recipes: [`00_recipes_decorators.py`](00_recipes_decorators.py)

One function per use case. Under each signature: **USE WHEN / WHAT IT DOES / WATCH OUT**.

**1. OBSERVE**

| Use when… | Function |
|---|---|
| you want to know how long a function takes (the most common decorator). | [`timed()`](00_recipes_decorators.py#L56) |
| tracing calls: arguments, result, exceptions. | [`logged()`](00_recipes_decorators.py#L72) |
| the decorator needs STATE accessible from outside (counter, metrics). | [`count_calls`](00_recipes_decorators.py#L91) |

**2. MAKE IT ROBUST**

| Use when… | Function |
|---|---|
| @retry(attempts=3, exceptions=(TimeoutError,)) on flaky calls. | [`retry()`](00_recipes_decorators.py#L113) |
| a function must not be called more than N times per second (external API with a rate limit). | [`rate_limited()`](00_recipes_decorators.py#L134) |
| you need to write a cache "by hand" as a decorator. | [`memoize()`](00_recipes_decorators.py#L158) |
| you want to check at RUNTIME that arguments match the annotations. | [`check_types()`](00_recipes_decorators.py#L174) |
| a function is about to be removed and you want to warn its callers. | [`deprecated()`](00_recipes_decorators.py#L193) |

**3. ADVANCED CASES**

| Use when… | Function |
|---|---|
| the same decorator must work on normal functions AND async def. | [`timed_sync_and_async()`](00_recipes_decorators.py#L211) |
| you want to allow both @deco and @deco(prefix="..."). | [`with_or_without_parens()`](00_recipes_decorators.py#L231) |
| plugins, commands, event handlers or routes: you want to register functions by name and call them from configuration/input. | [`register()`](00_recipes_decorators.py#L249) |
| a class must have ONE instance only (config, pool, shared client). | [`singleton()`](00_recipes_decorators.py#L262) |

**4. OTHER COMMON CASES**

| Use when… | Function |
|---|---|
| a SYNCHRONOUS function must not block the caller for more than N seconds. | [`with_timeout()`](00_recipes_decorators.py#L284) |
| permission/authentication checks before running a function (like route decorators in web frameworks). | [`requires_role()`](00_recipes_decorators.py#L309) |
| many functions need the same resource (DB connection, client) opened and closed correctly around the call. | [`inject_connection()`](00_recipes_decorators.py#L328) |
| applying the same decorator to ALL methods of a class. | [`time_all_methods()`](00_recipes_decorators.py#L347) |
| the question is "in which order are stacked decorators applied/run?". | [`decorator_order()`](00_recipes_decorators.py#L360) |

## Deep dives

Theory plus code in three levels: L1 basic, L2 variant, L3 production.

| File | Topic |
|---|---|
| [`01_function_decorators.py`](deep_dives/01_function_decorators.py) | function decorators, with arguments, class-based, async-aware |
