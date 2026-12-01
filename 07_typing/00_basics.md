# Typing: the basics

Start here. Once this is clear, move on to [`00_recipes_typing.py`](00_recipes_typing.py).

## 1. The idea: labels on jars

- In the kitchen you put a **label** on each jar: "sugar", "salt".
- The label **doesn't physically stop** you from putting salt in it: Python **does not check** types at runtime.
- But there is an **inspector** (mypy, Pyright, your editor) that reads the labels **before** you cook and warns you: "you're putting salt in the sugar jar".
- The more labels you add, the more mistakes the inspector catches before the program runs.

## 2. The operations

```python
def f(name: str, age: int = 0) -> str: ...   # parameter types and return type
x: list[int] = []                            # containers: list[int], dict[str, float], tuple[int, str]
y: str | None = None                         # "a string or nothing"
from typing import Protocol                  # "any object that has these methods"
```

## 3. The skeleton, always the same

```python
from dataclasses import dataclass
from typing import Protocol


# ---- data: a dataclass with typed fields
@dataclass
class User:
    id: int
    name: str
    email: str | None = None          # optional


# ---- function: typed parameters and return value
def find(users: list[User], id: int) -> User | None:
    for u in users:
        if u.id == id:
            return u
    return None                       # the type tells the caller: "check for None!"


# ---- contract: Protocol = "all I need is this method"
class Notifier(Protocol):
    def send(self, to: str, text: str) -> None: ...


class Email:                          # does NOT inherit from Notifier, but has send(): that's enough
    def send(self, to: str, text: str) -> None:
        print(f"email to {to}: {text}")


def welcome(n: Notifier, u: User) -> None:
    n.send(u.name, "welcome!")


users = [User(1, "ann"), User(2, "bob", "bob@example.com")]
u = find(users, 2)
if u is not None:                     # "narrow" the type: from User | None to User
    welcome(Email(), u)
```

## 4. What happens, step by step

1. Python runs the code **ignoring** the types: `User("1", 2)` would run without errors.
2. If you run `mypy file.py`, mypy reads the labels and flags, for example, `User("1", 2)` or `find(users, "2")`.
3. After `u = find(...)` the checker knows `u` may be `None`: if you write `u.name` without the `if` it warns you.
4. Inside `if u is not None:` it knows `u` is a `User`: no warnings.
5. `Email` is accepted as a `Notifier` because it has a `send` method with the right signature, no inheritance needed.

## The 3 questions that usually cause confusion

**"If I get a type wrong, does Python raise an error?"** No. Annotations are just information: mypy / the editor finds the mistake. If you need **runtime** validation (API data, JSON) use Pydantic.

**"What's the difference between `Any` and `object`?"** `Any` turns checking off: you can do anything (and get it wrong). `object` accepts everything but forces you to check the type (`isinstance`) before using it.

**"Protocol or ABC?"** ABC: classes must **inherit** explicitly. Protocol: it's enough to **have** the right methods, handy for third-party libraries and fakes in tests.
