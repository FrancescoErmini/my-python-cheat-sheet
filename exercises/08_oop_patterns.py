"""
EXERCISE 8 - OOP and design patterns: a notification system that evolves
========================================================================
You need to send notifications to users. Start from a function with if/elif and
evolve it step by step into an extensible, testable design.

PART 1 - Naive version with if/elif
    Why does adding "push" require changing the function? (breaks Open/Closed)
PART 2 - A contract with ABC, then with Protocol
PART 3 - Dependency Injection + testing with a Fake
    The service receives the channel in its constructor: no network in tests.
PART 4 - Factory + registry from configuration
    Adding a channel = registering it, without touching anything else.
PART 5 - Adapter: integrate an external library with a different API
PART 6 - Decorator (pattern): add retry and logging without changing the channels
PART 7 - Strategy: choose the channel from the message priority
PART 8 - dataclass for the data, classmethod as an alternative constructor

KEYWORDS: OOP, ABC, Protocol, dependency injection, fake, test, factory,
          registry, adapter, decorator pattern, strategy, open closed, SOLID,
          dataclass, classmethod, composition vs inheritance
"""
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Protocol


# PART 8 (used everywhere) - dataclass: __init__/__repr__/__eq__ generated
@dataclass(frozen=True)
class Message:
    recipient: str
    text: str
    priority: str = "normal"
    tags: tuple[str, ...] = field(default_factory=tuple)

    @classmethod
    def from_dict(cls, d: dict) -> "Message":        # alternative constructor
        return cls(d["to"], d["text"], d.get("priority", "normal"))


# ---- PART 1: if/elif -----------------------------------------------------------
def send_v1(channel: str, msg: Message) -> str:
    if channel == "email":
        return f"EMAIL to {msg.recipient}: {msg.text}"
    elif channel == "sms":
        return f"SMS to {msg.recipient}: {msg.text[:20]}"
    raise ValueError(channel)                         # every new channel = a change here


# ---- PART 2: contract ----------------------------------------------------------
class ChannelBase(ABC):                               # ABC: explicit inheritance
    @abstractmethod
    def send(self, msg: Message) -> str: ...


class Email(ChannelBase):
    def send(self, msg: Message) -> str:
        return f"EMAIL to {msg.recipient}: {msg.text}"


class Channel(Protocol):                              # Protocol: having send() is enough
    def send(self, msg: Message) -> str: ...


class Sms:                                            # inherits from NOTHING
    def send(self, msg: Message) -> str:
        return f"SMS to {msg.recipient}: {msg.text[:20]}"


# ---- PART 3: DI + Fake -----------------------------------------------------------
class NotificationService:
    def __init__(self, channel: Channel) -> None:     # depends on the contract
        self.channel = channel

    def welcome(self, user: str) -> str:
        return self.channel.send(Message(user, f"Welcome {user}!"))


class FakeChannel:
    def __init__(self) -> None:
        self.sent: list[Message] = []

    def send(self, msg: Message) -> str:
        self.sent.append(msg)
        return "fake-ok"


def test_welcome() -> None:
    fake = FakeChannel()
    assert NotificationService(fake).welcome("ann") == "fake-ok"
    assert fake.sent[0].text == "Welcome ann!"


# ---- PART 4: Factory + registry --------------------------------------------------
REGISTRY: dict[str, Callable[[], Channel]] = {}


def register(name: str):
    def deco(cls):
        REGISTRY[name] = cls
        return cls
    return deco


register("email")(Email)
register("sms")(Sms)


@register("push")                                     # new channel: no changes anywhere else
class Push:
    def send(self, msg: Message) -> str:
        return f"PUSH to {msg.recipient}: {msg.text}"


def create_channel(name: str) -> Channel:
    if name not in REGISTRY:
        raise ValueError(f"unknown channel {name!r}, available: {sorted(REGISTRY)}")
    return REGISTRY[name]()


# ---- PART 5: Adapter -------------------------------------------------------------
class ExternalSlackLibrary:                           # different API, can't be changed
    def post_message(self, channel: str, payload: dict) -> dict:
        return {"ok": True, "ts": f"{channel}:{payload['text']}"}


@register("slack")
class SlackAdapter:
    def __init__(self, client: ExternalSlackLibrary | None = None) -> None:
        self.client = client or ExternalSlackLibrary()

    def send(self, msg: Message) -> str:              # translates OUR interface into theirs
        r = self.client.post_message(f"@{msg.recipient}", {"text": msg.text})
        return f"SLACK {r['ts']}"


# ---- PART 6: Decorator pattern (same interface, extra behaviour) -----------------
class WithLogging:
    def __init__(self, inner: Channel) -> None:
        self.inner = inner

    def send(self, msg: Message) -> str:
        print(f"   [log] sending to {msg.recipient} via {type(self.inner).__name__}")
        return self.inner.send(msg)


class WithRetry:
    def __init__(self, inner: Channel, attempts: int = 3) -> None:
        self.inner, self.attempts = inner, attempts

    def send(self, msg: Message) -> str:
        for i in range(self.attempts):
            try:
                return self.inner.send(msg)
            except ConnectionError:
                if i == self.attempts - 1:
                    raise
        raise AssertionError


class FlakySms:
    def __init__(self) -> None:
        self.n = 0

    def send(self, msg: Message) -> str:
        self.n += 1
        if self.n < 3:
            raise ConnectionError("sms gateway down")
        return f"SMS (attempt {self.n}) to {msg.recipient}"


# ---- PART 7: Strategy ------------------------------------------------------------
Strategy = Callable[[Message], str]


def by_priority(msg: Message) -> str:
    return {"high": "sms", "normal": "email", "low": "push"}[msg.priority]


class Router:
    def __init__(self, strategy: Strategy) -> None:   # interchangeable strategy
        self.strategy = strategy

    def send(self, msg: Message) -> str:
        return create_channel(self.strategy(msg)).send(msg)


if __name__ == "__main__":
    m = Message("ann", "Your order has shipped")
    print("PART 1:", send_v1("email", m))
    try:
        ChannelBase()
    except TypeError as e:
        print("PART 2 ABC cannot be instantiated:", e)
    print("PART 2 Protocol:", NotificationService(Sms()).welcome("bob"))
    test_welcome()
    print("PART 3 test with a fake: ok")
    print("PART 4 factory:", [create_channel(n).send(m) for n in ("email", "push")])
    print("PART 5 adapter:", create_channel("slack").send(m))
    print("PART 6 decorator:", WithLogging(WithRetry(FlakySms())).send(m))
    r = Router(by_priority)
    for p in ("high", "normal", "low"):
        print(f"PART 7 strategy [{p}]:", r.send(Message("ann", "hello", p)))
    print("PART 8 from_dict:", Message.from_dict({"to": "zoe", "text": "hey", "priority": "high"}))
