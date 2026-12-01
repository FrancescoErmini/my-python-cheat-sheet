# Design patterns: the basics

Start here. Once this is clear, move on to [`00_recipes_design_patterns.py`](00_recipes_design_patterns.py).

Most common design patterns grow out of **one idea**: depend on an interface, not on a concrete class. This is the base case.

## 1. The idea: the power socket

- Your lamp doesn't know **who** produces the electricity (power plant, solar panels, generator). It only knows it plugs into a standard **socket**.
- The socket is the **interface** (in Python, a `Protocol`): "anything that supplies power in this format".
- You can switch supplier without touching the lamp, as long as it respects the socket.
- If a device has a foreign plug, you use an **adapter** (Adapter).
- Whoever plugs the lamp into the socket is the electrician, not the lamp: that's **Dependency Injection**.

## 2. The operations

```python
class Socket(Protocol):                 # 1. the interface: what is needed, not who provides it
    def power(self) -> int: ...

class Lamp:
    def __init__(self, source: Socket): # 2. the dependency comes from OUTSIDE (injection)
        self.source = source

Lamp(PowerPlant())                      # 3. whoever builds the object picks the implementation
```

## 3. The skeleton, always the same

```python
from typing import Protocol


# ---- 1. THE INTERFACE: what I need
class Notifier(Protocol):
    def send(self, to: str, text: str) -> str: ...


# ---- 2. THE IMPLEMENTATIONS: who does it (interchangeable)
class Email:
    def send(self, to: str, text: str) -> str:
        return f"email to {to}: {text}"


class Sms:
    def send(self, to: str, text: str) -> str:
        return f"sms to {to}: {text}"


class FakeNotifier:                            # for tests: no network
    def __init__(self):
        self.sent = []

    def send(self, to: str, text: str) -> str:
        self.sent.append((to, text))
        return "ok"


# ---- 3. THE LOGIC: uses the interface, receives the implementation from outside
class OrderService:
    def __init__(self, notifier: Notifier):    # dependency injection
        self.notifier = notifier

    def confirm(self, customer: str, order: int) -> str:
        return self.notifier.send(customer, f"order {order} confirmed")


# ---- 4. THE WIRING: one single place decides which implementation to use
CHANNELS = {"email": Email, "sms": Sms}         # factory / registry

def build_service(channel: str) -> OrderService:
    return OrderService(CHANNELS[channel]())


print(build_service("email").confirm("ann", 1))
print(build_service("sms").confirm("bob", 2))

fake = FakeNotifier()
OrderService(fake).confirm("zoe", 3)           # test without sending anything
print(fake.sent)                               # [('zoe', 'order 3 confirmed')]
```

## 4. What happens, step by step

1. `Notifier` only says "a `send(to, text)` method is required".
2. `Email`, `Sms` and `FakeNotifier` implement it, each in its own way.
3. `OrderService` **does not create** the notifier: it receives it in the constructor and only calls `send`.
4. `build_service` reads the configuration ("email" or "sms") and plugs in the right piece.
5. In a test you pass `FakeNotifier`: same logic, no real message, and you can check what was "sent".

## The 3 questions that usually cause confusion

**"What's wrong with creating `Email()` inside `OrderService`?"** The service stays tied to Email forever: to use SMS or to test it you have to modify it. Receiving it from outside, you swap the piece without touching the logic.

**"Is this Strategy, Adapter, Factory or DI?"** All of them together. **DI**: the notifier comes from outside. **Strategy**: email or SMS are interchangeable strategies. **Factory**: `build_service` chooses and creates. **Adapter**: if a library had `send_message()` instead of `send()`, you'd write a small class that translates.

**"Do I need a framework for Dependency Injection?"** No. Passing the object into the constructor **is** dependency injection.
