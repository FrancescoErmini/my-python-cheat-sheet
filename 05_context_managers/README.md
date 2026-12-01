# 05_context_managers

## Start here: [the basics](00_basics.md)

The core idea through an everyday analogy, the essential operations, the minimal skeleton, a step-by-step walkthrough and the three questions that usually cause confusion.

## Recipes: [`00_recipes_context_managers.py`](00_recipes_context_managers.py)

One function per use case. Under each signature: **USE WHEN / WHAT IT DOES / WATCH OUT**.

**1. WRITING A CONTEXT MANAGER**

| Use when… | Function |
|---|---|
| you need a class-based context manager (with __enter__/__exit__), here to measure how long a block of code takes. | [`Timer`](00_recipes_context_managers.py#L51) |
| you want to write a context manager in a few lines (the quickest way). | [`resource()`](00_recipes_context_managers.py#L74) |

**2. COMMON USE CASES**

| Use when… | Function |
|---|---|
| several DB writes must all succeed or none of them. | [`transaction()`](00_recipes_context_managers.py#L92) |
| acquiring a lock without risking waiting forever (deadlock). | [`lock_with_timeout()`](00_recipes_context_managers.py#L107) |
| temporary files that must disappear at the end (tests, intermediate processing). | [`temporary_folder()`](00_recipes_context_managers.py#L122) |
| a piece of code must run in a different working directory. | [`working_directory()`](00_recipes_context_managers.py#L133) |
| a test or block temporarily needs an environment variable (or, in general, a temporary change to global state). | [`env_var()`](00_recipes_context_managers.py#L149) |
| an error is expected and should simply be ignored (file already deleted, missing key). | [`ignore_expected_error()`](00_recipes_context_managers.py#L167) |
| you must open a number of resources decided at runtime (N files, N connections) and close them all. | [`many_resources()`](00_recipes_context_managers.py#L179) |
| an async resource (async HTTP client, async DB connection) to open/close with `async with`. | [`async async_session()`](00_recipes_context_managers.py#L192) |

**3. OTHER COMMON CASES**

| Use when… | Function |
|---|---|
| N expensive resources (connections) shared between threads: take, use, ALWAYS give back. | [`ResourcePool`](00_recipes_context_managers.py#L210) |
| capturing what a function prints (tests, noisy libraries). | [`capture_output()`](00_recipes_context_managers.py#L239) |
| sometimes you need a context manager and sometimes you don't (optional lock, optional transaction) and you don't want to duplicate code. | [`optional_lock()`](00_recipes_context_managers.py#L253) |
| you write a class that owns a resource (client, file, socket) and want it usable with both `with` and `async with`. | [`FakeHttpClient`](00_recipes_context_managers.py#L264) |

## Deep dives

Theory plus code in three levels: L1 basic, L2 variant, L3 production.

| File | Topic |
|---|---|
| [`01_context_managers.py`](deep_dives/01_context_managers.py) | __enter__/__exit__, contextmanager, ExitStack |
