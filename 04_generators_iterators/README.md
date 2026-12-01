# 04_generators_iterators

## Start here: [the basics](00_basics.md)

The core idea through an everyday analogy, the essential operations, the minimal skeleton, a step-by-step walkthrough and the three questions that usually cause confusion.

## Recipes: [`00_recipes_generators.py`](00_recipes_generators.py)

One function per use case. Under each signature: **USE WHEN / WHAT IT DOES / WATCH OUT**.

**1. READ LARGE DATA WITHOUT LOADING IT INTO MEMORY**

| Use when… | Function |
|---|---|
| a huge text/log file to process line by line. | [`read_lines()`](00_recipes_generators.py#L47) |
| a large JSON Lines file (one JSON per line), possibly with corrupt lines. | [`read_jsonl()`](00_recipes_generators.py#L58) |
| a large binary file (upload, hashing, copying) to read in pieces. | [`read_binary_chunks()`](00_recipes_generators.py#L76) |
| an API returns paginated data and you want to iterate over ALL items as if they were one list. | [`api_pages()`](00_recipes_generators.py#L86) |

**2. TRANSFORM AS A PIPELINE**

| Use when… | Function |
|---|---|
| filter -> transform -> aggregate over lots of data, with no intermediate lists. | [`pipeline()`](00_recipes_generators.py#L103) |
| you must process in groups of N (DB inserts, batched API calls). | [`in_batches()`](00_recipes_generators.py#L114) |
| moving averages, n-grams, comparing consecutive items. | [`sliding_window()`](00_recipes_generators.py#L125) |
| removing duplicates from a stream while keeping the order. | [`unique()`](00_recipes_generators.py#L138) |
| a list of lists (possibly several levels deep) to flatten. | [`flatten()`](00_recipes_generators.py#L152) |
| you have several ALREADY sorted sequences (daily log files, shards) and want one sorted stream. | [`merge_sorted()`](00_recipes_generators.py#L165) |
| grouping by key (e.g. orders by customer). | [`group_by_key()`](00_recipes_generators.py#L175) |
| taking the first N items of a generator (even an infinite one). | [`take()`](00_recipes_generators.py#L185) |

**3. STATEFUL ITERATORS AND GENERATORS**

| Use when… | Function |
|---|---|
| you need to write a custom iterable (iterator protocol). | [`Span`](00_recipes_generators.py#L197) |
| a generator must RECEIVE values over time and keep state (accumulator, "classic" generator-based coroutine). | [`running_average()`](00_recipes_generators.py#L215) |
| an infinite sequence (incremental ids, endless retries, round-robin). | [`id_generator()`](00_recipes_generators.py#L230) |

## Deep dives

Theory plus code in three levels: L1 basic, L2 variant, L3 production.

| File | Topic |
|---|---|
| [`01_yield_generators.py`](deep_dives/01_yield_generators.py) | yield vs return, yield from, send, async generators |
| [`02_iterators_itertools.py`](deep_dives/02_iterators_itertools.py) | iterator protocol, iterable vs iterator, itertools |
