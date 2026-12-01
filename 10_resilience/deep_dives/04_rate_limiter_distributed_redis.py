"""
TOPIC: Resilience > distributed rate limiting with Redis
QUESTION: How do you share a rate limit across five Kubernetes pods?

SUMMARY: Local limiters don't work (each pod has its own counter -> 5x quota).
         Store the quota in shared state (Redis) and check-and-consume ATOMICALLY
         with a Lua script (EVAL runs without interleaving) or INCR + EXPIRE.
         Fixed window = simple, but allows bursts at window edges; for a strict
         rolling limit use a sorted set (ZADD/ZREMRANGEBYSCORE/ZCARD) in Lua.
         Decide fail-open vs fail-closed if Redis is down.
KEY IDEA: Shared state + atomic update = distributed rate limiter.
KEYWORDS: distributed rate limiting, Redis, Lua script, EVAL, INCR EXPIRE,
          sorted set, ZADD, kubernetes pods, atomic, fail open fail closed

LEVELS:
  L1 basic      - fixed-window Lua script (GET/INCR/EXPIRE)
  L2 variant    - sliding-window Lua with sorted set
  L3 production - 5 'pods' sharing one quota, fail-closed on Redis errors
"""
import threading
import time

# ---- Fixed window (Lua): atomic GET/INCR/EXPIRE ------------------------------
FIXED_WINDOW_LUA = """
local n = tonumber(redis.call('GET', KEYS[1]) or '0')
if n >= tonumber(ARGV[1]) then return 0 end
n = redis.call('INCR', KEYS[1])
if n == 1 then redis.call('EXPIRE', KEYS[1], ARGV[2]) end
return 1
"""

# ---- Sliding window (Lua + sorted set) --------------------------------------
# KEYS[1]=key ARGV[1]=limit ARGV[2]=window_ms ARGV[3]=now_ms ARGV[4]=unique member
SLIDING_WINDOW_LUA = """
redis.call('ZREMRANGEBYSCORE', KEYS[1], 0, tonumber(ARGV[3]) - tonumber(ARGV[2]))
if redis.call('ZCARD', KEYS[1]) >= tonumber(ARGV[1]) then return 0 end
redis.call('ZADD', KEYS[1], ARGV[3], ARGV[4])
redis.call('PEXPIRE', KEYS[1], ARGV[2])
return 1
"""


def redis_allow(r, key: str = "quota:llm", limit: int = 100, window_s: int = 60) -> bool:
    """Real usage:  import redis; r = redis.Redis(); redis_allow(r)"""
    try:
        return bool(r.eval(FIXED_WINDOW_LUA, 1, key, limit, window_s))
    except Exception:
        return False          # fail-closed (choose fail-open if availability > quota)


# ---- In-process stand-in so the demo runs without Redis ---------------------
class FakeRedis:
    """Mimics atomic EVAL of FIXED_WINDOW_LUA with a lock (Redis is single-threaded)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._data: dict[str, tuple[int, float]] = {}

    def eval(self, script: str, numkeys: int, key: str, limit: int, window_s: int) -> int:
        with self._lock:
            n, expires = self._data.get(key, (0, 0.0))
            if time.monotonic() >= expires:
                n = 0
            if n >= int(limit):
                return 0
            if n == 0:
                expires = time.monotonic() + int(window_s)
            self._data[key] = (n + 1, expires)
            return 1


if __name__ == "__main__":
    try:
        import redis  # type: ignore
        r = redis.Redis()
        r.ping()
        print("using real Redis")
    except Exception:
        r = FakeRedis()
        print("Redis not available -> using FakeRedis")

    allowed = 0
    lock = threading.Lock()

    def pod(n_requests: int) -> None:
        global allowed
        for _ in range(n_requests):
            if redis_allow(r, key=f"quota:demo:{int(time.time())//60}", limit=100):
                with lock:
                    allowed += 1

    pods = [threading.Thread(target=pod, args=(50,)) for _ in range(5)]   # 5 pods x 50 = 250
    for p in pods:
        p.start()
    for p in pods:
        p.join()
    print("allowed across 5 pods:", allowed, "(limit 100)")
    assert allowed <= 100
