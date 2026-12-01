# Resilience: the basics

Start here. Once this is clear, move on to [`00_recipes_resilience.py`](00_recipes_resilience.py).

## 1. The idea: calling a friend who doesn't answer

- You call a friend and **they don't answer** (timeout, network down). You don't give up immediately: you **try again**.
- But you don't call 100 times a second: you wait **1 minute**, then **2**, then **4** (exponential backoff).
- You add a few **random** seconds (jitter), so you and other friends don't all call back at the same instant.
- After 3-4 attempts you **stop** and report it (error).
- If instead you hear "this number does not exist" (wrong credentials, 401/400) **there is no point retrying**: stop at once.

## 2. The operations

```python
for attempt in range(N):                   # maximum number of attempts
    try:
        return call()                      # if it succeeds, return right away
    except TransientError:                 # retry ONLY transient errors
        time.sleep(base * 2 ** attempt)    # wait longer each time
raise                                      # out of attempts: re-raise the error
```

## 3. The skeleton, always the same

```python
import random
import time

ATTEMPTS = 4
BASE = 0.1                                   # seconds


class PermanentError(Exception):             # e.g. 401, 400: pointless to retry
    pass


def with_retry(call):
    for i in range(ATTEMPTS):
        try:
            return call()                                    # 1. try
        except (TimeoutError, ConnectionError) as e:        # 2. TRANSIENT errors only
            if i == ATTEMPTS - 1:
                raise                                        # 3. last attempt: give up
            delay = BASE * 2 ** i + random.uniform(0, 0.05)  # 4. backoff + jitter
            print(f"attempt {i + 1} failed ({e}), retrying in {delay:.2f}s")
            time.sleep(delay)
    # PermanentError is not caught: it escapes on the first attempt


# ---- a fake service that fails twice, then works
calls = 0

def flaky_service():
    global calls
    calls += 1
    if calls <= 2:
        raise TimeoutError("timeout")
    return "response"


print(with_retry(flaky_service))             # 2 retries, then "response"


def broken_service():
    raise PermanentError("401: bad credentials")

try:
    with_retry(broken_service)
except PermanentError as e:
    print("no retry:", e)                    # fails immediately
```

## 4. What happens, step by step

1. Attempt 1: `flaky_service` raises `TimeoutError`. It's transient: wait ~0.1s.
2. Attempt 2: timeout again. Wait ~0.2s (double).
3. Attempt 3: it works, `with_retry` returns "response".
4. With `broken_service` the error is `PermanentError`: it isn't in the `except` list, so it escapes immediately without waiting.
5. If all 4 attempts failed, the final `raise` would re-raise the error to the caller.

## The 3 questions that usually cause confusion

**"Why wait longer each time, with some randomness?"** If the service is overloaded, retrying immediately makes it worse. Backoff gives it room to recover; jitter stops thousands of clients from retrying at the same instant.

**"Which errors should I retry?"** Timeouts, network errors, HTTP 429 (too many requests: honour `Retry-After`) and 5xx. **Never** 400/401/403/404: retrying gives you the same error.

**"What if the service is down for minutes?"** Retry alone keeps hammering it. That's what a **circuit breaker** is for: after N failures it stops calling for a while and fails fast (see the circuit breaker in the recipes).
