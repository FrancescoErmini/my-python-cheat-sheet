"""
DESIGN PATTERN RECIPES - which pattern for which problem
========================================================
Find your case in the index, jump to the class/function: under it you'll find
USE WHEN / WHAT IT DOES / WATCH OUT. Demo: `python 09_design_patterns/00_recipes_design_patterns.py`

One running example for the whole file: a service that sends notifications.

<!-- INDEX -->
INDEX (use case -> function)

1. CREATING OBJECTS

  - create_notifier()                      the implementation to use depends on a configuration string and you don't want an if/elif chain. -> FACTORY + REGISTRY
  - RequestBuilder                         an object has many optional parameters and you want to build it step by step, readably. -> BUILDER

2. CONNECTING AND SWAPPING COMPONENTS

  - OrderService                           a class uses an external service (DB, API, email) and you want to be able to swap it (tests, another provider). -> DEPENDENCY INJECTION
  - PushAdapter                            an external library does what you need but with a DIFFERENT interface from yours. -> ADAPTER
  - WithLogging                            adding cross-cutting behaviour (logging, retry, cache, metrics) without changing the original class. -> DECORATOR
  - ShopFacade                             an operation requires coordinating many subsystems and you want to expose ONE simple method. -> FACADE

3. CHOOSING AND REACTING

  - choose_channel()                       the same task can be done in different ways and the way is chosen at runtime (algorithm, channel, pricing, routing). -> STRATEGY
  - EventBus                               when something happens (order created) several independent parts must react, without the emitter knowing about them. -> OBSERVER / PUB-SUB
  - Order                                  an object has states with allowed transitions (draft -> paid -> shipped) and you want to forbid illegal ones. -> STATE MACHINE

4. DATA AND ARCHITECTURE

  - InMemoryRepository                     business logic must not know WHERE data is stored (SQL, NoSQL, files, memory). -> REPOSITORY
  - composition_root()                     you need to decide WHERE all dependencies are wired (main, app start-up). -> COMPOSITION ROOT / HEXAGONAL

5. PROCESSING FLOWS

  - middleware_chain()                     every request must go through several independent steps (auth, logging, rate limiting, validation) before the handler. -> MIDDLEWARE / CHAIN OF RESPONSIBILITY
  - Command                                actions to queue, record, replay or UNDO. -> COMMAND
<!-- /INDEX -->
"""
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Protocol


class Notifier(Protocol):
    def send(self, to: str, text: str) -> str: ...


class Email:
    def send(self, to: str, text: str) -> str:
        return f"email to {to}: {text}"


class Sms:
    def send(self, to: str, text: str) -> str:
        return f"sms to {to}: {text[:20]}"


# =============================================================================
# 1. CREATING OBJECTS
# =============================================================================
REGISTRY: dict[str, Callable[[], Notifier]] = {"email": Email, "sms": Sms}


def create_notifier(kind: str) -> Notifier:
    """
    USE WHEN:     the implementation to use depends on a configuration string
                  and you don't want an if/elif chain.            -> FACTORY + REGISTRY
    WHAT IT DOES: a dict name -> class; adding a kind = one line in the registry.
    WATCH OUT:    give a clear error if the name doesn't exist.
    """
    try:
        return REGISTRY[kind]()
    except KeyError:
        raise ValueError(f"unknown kind {kind!r}, available {sorted(REGISTRY)}") from None


@dataclass
class Request:
    url: str
    method: str = "GET"
    headers: dict = field(default_factory=dict)
    timeout: float = 10.0


class RequestBuilder:
    """
    USE WHEN:     an object has many optional parameters and you want to build it
                  step by step, readably.                            -> BUILDER
    WHAT IT DOES: methods that return self (fluent interface) and a final build().
    WATCH OUT:    in Python keyword arguments with defaults or a dataclass are often enough.
    """

    def __init__(self, url: str) -> None:
        self._r = Request(url)

    def post(self) -> "RequestBuilder":
        self._r.method = "POST"
        return self

    def with_header(self, k: str, v: str) -> "RequestBuilder":
        self._r.headers[k] = v
        return self

    def with_timeout(self, s: float) -> "RequestBuilder":
        self._r.timeout = s
        return self

    def build(self) -> Request:
        return self._r


# =============================================================================
# 2. CONNECTING AND SWAPPING COMPONENTS
# =============================================================================
class OrderService:
    """
    USE WHEN:     a class uses an external service (DB, API, email) and you want to be
                  able to swap it (tests, another provider).   -> DEPENDENCY INJECTION
    WHAT IT DOES: receives the dependency in the constructor, typed with a Protocol.
    WATCH OUT:    don't create the dependency inside the class (self.x = Email()):
                  it breaks Dependency Inversion and makes testing impossible.
    """

    def __init__(self, notifier: Notifier) -> None:
        self.notifier = notifier

    def confirm(self, customer: str, order: int) -> str:
        return self.notifier.send(customer, f"order {order} confirmed")


class ExternalPushLibrary:
    def send_push(self, device_token: str, payload: dict) -> dict:
        return {"status": "delivered", "to": device_token, "body": payload["body"]}


class PushAdapter:
    """
    USE WHEN:     an external library does what you need but with a DIFFERENT
                  interface from yours.                               -> ADAPTER
    WHAT IT DOES: implements your interface (send) by translating to theirs (send_push).
    WATCH OUT:    an adapter changes the interface; a decorator keeps it.
    """

    def __init__(self, lib: ExternalPushLibrary) -> None:
        self.lib = lib

    def send(self, to: str, text: str) -> str:
        r = self.lib.send_push(to, {"body": text})
        return f"push {r['status']} to {r['to']}"


class WithLogging:
    """
    USE WHEN:     adding cross-cutting behaviour (logging, retry, cache, metrics)
                  without changing the original class.               -> DECORATOR
    WHAT IT DOES: wraps an object with the SAME interface and delegates; they can be stacked.
    WATCH OUT:    not the same as Python's @decorator syntax (though it's the same idea).
    """

    def __init__(self, inner: Notifier) -> None:
        self.inner, self.log = inner, []

    def send(self, to: str, text: str) -> str:
        self.log.append(f"sending to {to}")
        return self.inner.send(to, text)


class ShopFacade:
    """
    USE WHEN:     an operation requires coordinating many subsystems and you want
                  to expose ONE simple method.                        -> FACADE
    WHAT IT DOES: an object with high-level methods that orchestrates the others.
    WATCH OUT:    it must not become a "god class": orchestration only.
    """

    def __init__(self, stock: dict, notifier: Notifier) -> None:
        self.stock, self.notifier = stock, notifier

    def buy(self, customer: str, item: str) -> str:
        if self.stock.get(item, 0) < 1:
            return "out of stock"
        self.stock[item] -= 1
        return self.notifier.send(customer, f"you bought {item}")


# =============================================================================
# 3. CHOOSING AND REACTING
# =============================================================================
def choose_channel(priority: str) -> Notifier:
    """
    USE WHEN:     the same task can be done in different ways and the way is chosen at
                  runtime (algorithm, channel, pricing, routing).    -> STRATEGY
    WHAT IT DOES: maps condition -> implementation; in Python strategies can simply
                  be functions passed as arguments.
    WATCH OUT:    adding a strategy should not require changes to the caller.
    """
    return {"high": Sms(), "normal": Email()}[priority]


class EventBus:
    """
    USE WHEN:     when something happens (order created) several independent parts must
                  react, without the emitter knowing about them.  -> OBSERVER / PUB-SUB
    WHAT IT DOES: subscribe(event, handler) registers; publish(event, data) calls them all.
    WATCH OUT:    a handler that raises must not block the others (errors are
                  collected here).
    """

    def __init__(self) -> None:
        self.handlers: dict[str, list[Callable]] = {}

    def subscribe(self, event: str, fn: Callable) -> None:
        self.handlers.setdefault(event, []).append(fn)

    def publish(self, event: str, data) -> list:
        results = []
        for fn in self.handlers.get(event, []):
            try:
                results.append(fn(data))
            except Exception as e:
                results.append(e)
        return results


class Order:
    """
    USE WHEN:     an object has states with allowed transitions (draft -> paid ->
                  shipped) and you want to forbid illegal ones.  -> STATE MACHINE
    WHAT IT DOES: a table of allowed transitions; go() checks and changes state.
    WATCH OUT:    keep the table in one place, not as ifs scattered through the code.
    """
    TRANSITIONS = {"draft": {"paid", "cancelled"}, "paid": {"shipped", "refunded"},
                   "shipped": set(), "cancelled": set(), "refunded": set()}

    def __init__(self) -> None:
        self.state = "draft"

    def go(self, new: str) -> None:
        if new not in self.TRANSITIONS[self.state]:
            raise ValueError(f"transition not allowed: {self.state} -> {new}")
        self.state = new


# =============================================================================
# 4. DATA AND ARCHITECTURE
# =============================================================================
class OrderRepository(Protocol):
    def save(self, id: int, data: dict) -> None: ...
    def find(self, id: int) -> dict | None: ...


class InMemoryRepository:
    """
    USE WHEN:     business logic must not know WHERE data is stored
                  (SQL, NoSQL, files, memory).                     -> REPOSITORY
    WHAT IT DOES: a domain-oriented interface (save/find); the in-memory implementation
                  is for tests, the SQL one for production.
    WATCH OUT:    a Repository speaks the domain's language; a DAO speaks tables/rows.
    """

    def __init__(self) -> None:
        self._data: dict[int, dict] = {}

    def save(self, id: int, data: dict) -> None:
        self._data[id] = data

    def find(self, id: int) -> dict | None:
        return self._data.get(id)


def composition_root(config: dict) -> OrderService:
    """
    USE WHEN:     you need to decide WHERE all dependencies are wired (main, app start-up).
                                                     -> COMPOSITION ROOT / HEXAGONAL
    WHAT IT DOES: one single place builds the concrete adapters from config and injects them into the core.
    WATCH OUT:    the core (logic) never imports infrastructure libraries;
                  dependencies point inwards.
    """
    notifier = WithLogging(create_notifier(config["channel"]))
    return OrderService(notifier)


# =============================================================================
# 5. PROCESSING FLOWS
# =============================================================================
Handler = Callable[[dict], dict]
Middleware = Callable[[dict, Handler], dict]


def middleware_chain(handler: Handler, *middleware: Middleware) -> Handler:
    """
    USE WHEN:     every request must go through several independent steps (auth, logging,
                  rate limiting, validation) before the handler.  -> MIDDLEWARE / CHAIN OF RESPONSIBILITY
    WHAT IT DOES: wraps the handler with the middleware: each one receives (request, next)
                  and can modify, stop or pass it on.
    WATCH OUT:    order matters: the first in the list is the outermost.
    """
    for mw in reversed(middleware):
        handler = (lambda m, h: lambda req: m(req, h))(mw, handler)
    return handler


class Command:
    """
    USE WHEN:     actions to queue, record, replay or UNDO.
                                                                     -> COMMAND
    WHAT IT DOES: each action is an object with execute() and undo(); a stack keeps the history.
    WATCH OUT:    undo() must restore exactly the previous state.
    """

    def __init__(self, balance: dict, amount: int) -> None:
        self.balance, self.amount = balance, amount

    def execute(self) -> None:
        self.balance["value"] += self.amount

    def undo(self) -> None:
        self.balance["value"] -= self.amount


# =============================================================================
# DEMO
# =============================================================================
if __name__ == "__main__":
    print("Factory:", create_notifier("sms").send("ann", "hello"))
    print("Builder:", RequestBuilder("https://x").post().with_header("Auth", "t").with_timeout(3).build())
    print("DI:", OrderService(Email()).confirm("ann", 7))
    print("Adapter:", PushAdapter(ExternalPushLibrary()).send("device-1", "hello"))
    d = WithLogging(Email())
    d.send("bob", "x")
    print("Decorator log:", d.log)
    print("Facade:", ShopFacade({"book": 1}, Sms()).buy("ann", "book"))
    print("Strategy:", choose_channel("high").send("ann", "urgent"))
    bus = EventBus()
    bus.subscribe("order_created", lambda o: f"email for {o}")
    bus.subscribe("order_created", lambda o: 1 / 0)
    bus.subscribe("order_created", lambda o: f"stock updated for {o}")
    print("Observer:", bus.publish("order_created", 42))
    o = Order()
    o.go("paid")
    try:
        o.go("draft")
    except ValueError as e:
        print("State machine:", e)
    repo = InMemoryRepository()
    repo.save(1, {"total": 10})
    print("Repository:", repo.find(1))
    print("Composition root:", composition_root({"channel": "email"}).confirm("zoe", 3))

    def auth(req, next_handler):
        if not req.get("token"):
            return {"status": 401}
        return next_handler(req)

    def log(req, next_handler):
        response = next_handler(req)
        return {**response, "log": f"{req['path']} -> {response['status']}"}
    app = middleware_chain(lambda req: {"status": 200}, log, auth)
    print("Middleware:", app({"path": "/a", "token": "t"}), app({"path": "/b"}))
    account, history = {"value": 0}, []
    for amt in (10, 5):
        cmd = Command(account, amt)
        cmd.execute()
        history.append(cmd)
    history.pop().undo()
    print("Command with undo:", account)
