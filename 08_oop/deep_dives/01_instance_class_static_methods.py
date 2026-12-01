"""
TOPIC: OOP > instance, class, static methods, property
QUESTION: Instance vs class vs static methods?

SUMMARY: instance method gets `self` -> reads/writes object state.
         @classmethod gets `cls` (the ACTUAL class, subclass-aware) -> alternative
         constructors (from_config, from_env), class-level state.
         @staticmethod gets neither -> utility namespaced in the class (a module
         function is often enough). Also: @property for computed attributes.
KEY IDEA: self = instance; cls = class; neither = static.
KEYWORDS: classmethod, staticmethod, instance method, self, cls, alternative
          constructor, factory method, property, class variable

LEVELS:
  L1 basic      - all three side by side
  L2 variant    - classmethod is subclass-aware (returns subclass), class counter
  L3 production - from_env constructor, @property with validation setter
"""
import os


class Client:
    instances = 0                                   # class variable (shared)

    def __init__(self, endpoint: str, timeout: float = 10) -> None:
        self.endpoint = endpoint                    # instance variable
        self._timeout = timeout
        Client.instances += 1                       # shared across subclasses too

    # instance method
    def describe(self) -> str:
        return f"{type(self).__name__}({self.endpoint})"

    # class method: alternative constructors
    @classmethod
    def from_config(cls, config: dict[str, str]) -> "Client":
        return cls(config["endpoint"])              # cls -> works for subclasses

    @classmethod
    def from_env(cls) -> "Client":
        return cls(os.environ.get("LLM_ENDPOINT", "https://default.example"),
                   float(os.environ.get("LLM_TIMEOUT", "10")))

    # static method: no self, no cls
    @staticmethod
    def valid_url(url: str) -> bool:
        return url.startswith("https://")

    # property with validation
    @property
    def timeout(self) -> float:
        return self._timeout

    @timeout.setter
    def timeout(self, value: float) -> None:
        if value <= 0:
            raise ValueError("timeout must be > 0")
        self._timeout = value


class AzureClient(Client):
    pass


if __name__ == "__main__":
    c = Client.from_config({"endpoint": "https://api.example"})
    print("L1:", c.describe(), Client.valid_url(c.endpoint))
    az = AzureClient.from_config({"endpoint": "https://azure.example"})
    print("L2 subclass-aware:", az.describe(), "| total instances:", Client.instances)
    e = Client.from_env()
    e.timeout = 5
    print("L3 from_env:", e.describe(), "timeout", e.timeout)
    try:
        e.timeout = -1
    except ValueError as err:
        print("L3 property setter:", err)
