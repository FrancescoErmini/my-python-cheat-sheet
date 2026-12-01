# OOP: the basics

Start here. Once this is clear, move on to [`00_recipes_oop.py`](00_recipes_oop.py).

## 1. The idea: the cookie cutter

- The **class** is the **cookie cutter**: it describes the shape, but it is not a cookie.
- Each **instance** is a **cookie** made with the cutter: they all have the same shape, but each has its own decoration (its own data).
- `__init__` is the moment you press the cutter: you decide that cookie's decoration.
- `self` is "**this** cookie": inside a method, the cookie you are working on.
- **Methods** are the things a cookie can do.

## 2. The operations

```python
class Account:                     # the cutter
    def __init__(self, name):      # constructor: called when you create an object
        self.name = name           # instance attribute
    def greet(self):               # method: always receives self first
        return f"hi {self.name}"

a = Account("ann")                 # create an instance (a cookie)
a.greet()                          # call a method
```

## 3. The skeleton, always the same

```python
from dataclasses import dataclass, field


# ---- OPTION 1: a "classic" class with behaviour and rules
class Account:
    rate = 0.02                           # CLASS attribute: the same for every account

    def __init__(self, owner: str, balance: float = 0):
        self.owner = owner                # INSTANCE attributes: different for each account
        self.balance = balance

    def deposit(self, amount: float) -> None:
        if amount <= 0:
            raise ValueError("invalid amount")
        self.balance += amount            # changes THIS account

    def __repr__(self) -> str:            # how it looks when printed
        return f"Account({self.owner}, {self.balance})"


# ---- OPTION 2: a dataclass when the class mostly holds data
@dataclass
class Order:
    id: int
    customer: str
    items: list[str] = field(default_factory=list)   # NEVER "= []"

    def item_count(self) -> int:
        return len(self.items)


# ---- USE
a = Account("ann", 100)
b = Account("bob")
a.deposit(50)
print(a, b)                     # Account(ann, 150) Account(bob, 0)
print(a.rate, b.rate)           # 0.02 0.02 (shared)

o = Order(1, "ann")
o.items.append("pizza")
print(o, o.item_count())        # Order(id=1, customer='ann', items=['pizza']) 1
```

## 4. What happens, step by step

1. `Account("ann", 100)` creates an empty object and calls `__init__(obj, "ann", 100)`: `self` is that object.
2. `__init__` stores `owner` and `balance` **inside** that object.
3. `a.deposit(50)` is really `Account.deposit(a, 50)`: that's why the method receives `self`.
4. `rate` is defined on the class: every instance reads it from the same place.
5. `@dataclass` writes `__init__`, `__repr__` and `__eq__` for you from the fields.

## The 3 questions that usually cause confusion

**"What is `self` and why do I have to write it?"** It is the instance you are working on. Python passes it automatically when you write `a.deposit(50)`; in the definition you declare it as the first parameter.

**"Class attribute or instance attribute?"** Instance (`self.x` in `__init__`) for each object's data. Class (written directly in the class body) for shared constants. Careful: a list as a class attribute is **shared** by every object.

**"When should I use inheritance?"** Only when "is a" really holds (a `SavingsAccount` **is an** `Account`). If a class **uses** another one ("has a" notifier, "has a" database), pass it into the constructor: that's composition, and it is almost always the better choice.
