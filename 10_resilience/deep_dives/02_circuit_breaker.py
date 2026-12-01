"""
TOPIC: Resilience > circuit breaker
QUESTION: What pattern protects an application from a failing LLM provider?

SUMMARY: Circuit Breaker. CLOSED = calls pass, count failures. After N failures
         -> OPEN = fail fast without calling the provider (stops retry storms,
         gives it time to recover). After a cool-down -> HALF-OPEN = allow a
         probe; success -> CLOSED, failure -> OPEN again. Optionally FALLBACK
         to another provider.
KEY IDEA: Closed -> Open -> Half-open. Stop retry storms.
KEYWORDS: circuit breaker, closed open half-open, fail fast, fallback,
          resilience, retry storm, pybreaker, failure threshold, cooldown

LEVELS:
  L1 basic      - minimal breaker (failures counter + opened timestamp)
  L2 variant    - explicit state machine with HALF_OPEN, thread-safe
  L3 production - breaker + fallback provider chain (+ retry goes INSIDE the breaker)
"""
import threading
import time
from enum import Enum


class CircuitOpenError(RuntimeError):
    pass


# ---- L1 --------------------------------------------------------------------
class SimpleBreaker:
    def __init__(self, threshold: int = 3, cooldown: float = 5.0) -> None:
        self.threshold, self.cooldown = threshold, cooldown
        self.failures, self.opened_at = 0, None

    def call(self, fn):
        if self.opened_at is not None and time.monotonic() - self.opened_at < self.cooldown:
            raise CircuitOpenError("circuit open")
        try:
            result = fn()
        except Exception:
            self.failures += 1
            if self.failures >= self.threshold:
                self.opened_at = time.monotonic()
            raise
        self.failures, self.opened_at = 0, None
        return result


# ---- L2 --------------------------------------------------------------------
class State(Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class CircuitBreaker:
    def __init__(self, threshold: int = 3, cooldown: float = 1.0,
                 expected=(TimeoutError, ConnectionError)) -> None:
        self.threshold, self.cooldown, self.expected = threshold, cooldown, expected
        self.state = State.CLOSED
        self.failures = 0
        self.opened_at = 0.0
        self._lock = threading.Lock()
        self._probe_in_flight = False

    def _before_call(self) -> None:
        with self._lock:
            if self.state is State.OPEN:
                if time.monotonic() - self.opened_at < self.cooldown:
                    raise CircuitOpenError("open: failing fast")
                self.state = State.HALF_OPEN
            if self.state is State.HALF_OPEN:
                if self._probe_in_flight:            # only ONE probe at a time
                    raise CircuitOpenError("half-open: probe in progress")
                self._probe_in_flight = True

    def _on_success(self) -> None:
        with self._lock:
            self.state, self.failures, self._probe_in_flight = State.CLOSED, 0, False

    def _on_failure(self) -> None:
        with self._lock:
            self._probe_in_flight = False
            self.failures += 1
            if self.state is State.HALF_OPEN or self.failures >= self.threshold:
                self.state, self.opened_at = State.OPEN, time.monotonic()

    def call(self, fn, *args, **kwargs):
        self._before_call()
        try:
            result = fn(*args, **kwargs)
        except self.expected:                        # only infra errors trip it
            self._on_failure()
            raise
        except Exception:
            with self._lock:
                self._probe_in_flight = False
            raise
        self._on_success()
        return result


# ---- L3: fallback chain ------------------------------------------------------
class ResilientClient:
    def __init__(self, providers: list[tuple[str, object, CircuitBreaker]]) -> None:
        self.providers = providers                   # ordered by preference

    def fetch(self, request: str) -> str:
        errors = []
        for name, provider, breaker in self.providers:
            try:
                return breaker.call(provider.fetch, request)   # retry(...) could wrap this
            except (CircuitOpenError, TimeoutError, ConnectionError) as e:
                errors.append(f"{name}: {e}")
        raise RuntimeError("all providers failed: " + "; ".join(errors))


class Down:
    calls = 0

    def fetch(self, request: str) -> str:
        Down.calls += 1
        raise TimeoutError("provider timeout")


class Up:
    def fetch(self, request: str) -> str:
        return "backup: " + request


if __name__ == "__main__":
    cb = CircuitBreaker(threshold=3, cooldown=0.2)
    for i in range(5):
        try:
            cb.call(Down().fetch, "x")
        except Exception as e:
            print(f"call {i}: {type(e).__name__} -> state={cb.state.value}")
    print("provider actually called:", Down.calls, "times (not 5)")
    time.sleep(0.25)
    print("after cooldown, probe with healthy fn:", cb.call(lambda: "ok"), "->", cb.state.value)

    client = ResilientClient([("primary", Down(), CircuitBreaker(threshold=1)),
                        ("backup", Up(), CircuitBreaker())])
    print("L3 fallback:", client.fetch("hello"))
