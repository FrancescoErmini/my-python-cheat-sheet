# Caching: the basics

Start here. Once this is clear, move on to [`00_recipes_caching.py`](00_recipes_caching.py).

## 1. The idea: the sticky note on the fridge

- You need the pizzeria's phone number. The first time you **look it up** online (slow).
- You write it on a **sticky note** on the fridge (the cache).
- The next times you **read it from the note** (instant).
- The fridge only has room for a few notes: when it's full you **throw away the one you use least** (LRU).
- After a while the number may change: the note has an **expiry date** (TTL).

## 2. The operations

```python
cache = {}
if key in cache:                 # is there a note? -> use it (HIT)
    return cache[key]
value = slow_computation(key)    # no -> compute it (MISS)
cache[key] = value               # and write the note

from functools import lru_cache
@lru_cache(maxsize=128)          # all of the above, ready-made, with a size limit
def slow_computation(x): ...
```

## 3. The skeleton, always the same

```python
import time
from functools import lru_cache

# ---- OPTION 1: by hand with a dict (the "cache-aside" pattern)
cache = {}


def profile(user_id):
    if user_id in cache:                       # 1. HIT: already computed
        return cache[user_id]
    time.sleep(0.2)                            # 2. MISS: slow work (DB, API)
    value = {"id": user_id, "name": f"user{user_id}"}
    cache[user_id] = value                     # 3. store it for next time
    return value


# ---- OPTION 2: the same with lru_cache (and a size limit)
@lru_cache(maxsize=100)
def profile_lru(user_id):
    time.sleep(0.2)
    return {"id": user_id, "name": f"user{user_id}"}


start = time.perf_counter()
for uid in [1, 2, 1, 1, 2, 3]:
    profile(uid)
print(f"dict: {time.perf_counter() - start:.1f}s")      # ~0.6s (3 misses), not 1.2s

start = time.perf_counter()
for uid in [1, 2, 1, 1, 2, 3]:
    profile_lru(uid)
print(f"lru:  {time.perf_counter() - start:.1f}s")      # ~0.6s
print(profile_lru.cache_info())   # hits=3, misses=3
```

## 4. What happens, step by step

1. `profile(1)`: 1 isn't in the dict (miss) → wait 0.2s → store → return.
2. `profile(2)`: miss → 0.2s.
3. `profile(1)` again: it's in the dict (hit) → return immediately.
4. Two more hits (1 and 2), then `profile(3)`: miss → 0.2s.
5. Total: 3 slow computations instead of 6. `lru_cache` does the same and keeps count in `cache_info()`.

## The 3 questions that usually cause confusion

**"LRU or TTL?"** LRU limits **how many** entries you keep (evicts the least recently used). TTL limits **for how long** (entries expire). They are often combined (see the TTL cache in the recipes).

**"What goes into the key?"** Everything that changes the result: parameters, user/tenant, language, version. If you forget the user in the key, you may show one user's data to another.

**"What if 100 identical requests arrive together and the cache is empty?"** They all see a miss and make 100 slow calls (cache stampede). The fix is to let **only one** make the call while the others wait: singleflight (see the recipes).
