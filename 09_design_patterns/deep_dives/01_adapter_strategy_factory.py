"""
TOPIC: Design patterns > Adapter, Strategy, Factory, DI
QUESTION: How do you switch providers (e.g. LLM vendors) without changing business logic?

SUMMARY: - Adapter: wraps each third-party SDK and normalizes it to ONE interface.
         - Strategy: picks interchangeable behavior at runtime (e.g. routing).
         - Factory (+ registry): creates the implementation from config by name.
         - Dependency Injection: the service receives the implementation in __init__.
KEY IDEA: Adapter adapts, Strategy selects, Factory creates, DI injects.
KEYWORDS: adapter pattern, strategy pattern, factory pattern, registry,
          dependency injection, multi-provider, swap implementation, Protocol

LEVELS:
  L1 basic      - Protocol + two Adapters around incompatible SDKs
  L2 variant    - Factory + registry from a config string (no if/elif chain)
  L3 production - Strategy chooses the provider at runtime (cheapest by amount)
Example domain: payment providers. Same code works for LLM vendors, storage, email...
"""
from collections.abc import Callable
from typing import Protocol


# ---- Contract --------------------------------------------------------------
class PaymentProvider(Protocol):
    def pay(self, amount_cents: int, customer: str) -> str: ...


# ---- Third-party SDKs with DIFFERENT APIs ----------------------------------
class CardSDK:
    def create_charge(self, payload: dict) -> dict:
        return {"charge": {"id": f"card_{payload['cents']}_{payload['who']}"}}


class BankSDK:
    def transfer(self, euros: float, iban_owner: str) -> str:
        return f"bank_{euros:.2f}_{iban_owner}"


# ---- L1: Adapters normalize to pay(amount_cents, customer) -> str ----------
class CardAdapter:
    def __init__(self, sdk: CardSDK) -> None:
        self.sdk = sdk

    def pay(self, amount_cents: int, customer: str) -> str:
        return self.sdk.create_charge({"cents": amount_cents, "who": customer})["charge"]["id"]


class BankAdapter:
    def __init__(self, sdk: BankSDK) -> None:
        self.sdk = sdk

    def pay(self, amount_cents: int, customer: str) -> str:
        return self.sdk.transfer(amount_cents / 100, customer)     # unit conversion lives here


# ---- L2: Factory + registry ------------------------------------------------
REGISTRY: dict[str, Callable[[], PaymentProvider]] = {
    "card": lambda: CardAdapter(CardSDK()),
    "bank": lambda: BankAdapter(BankSDK()),
}


def create_provider(name: str) -> PaymentProvider:
    try:
        return REGISTRY[name]()
    except KeyError:
        raise ValueError(f"unknown provider {name!r}; known: {list(REGISTRY)}") from None


# ---- Business logic depends only on the contract (DI) ----------------------
class CheckoutService:
    def __init__(self, provider: PaymentProvider) -> None:   # injected
        self.provider = provider

    def checkout(self, cart: list[int], customer: str) -> str:
        return self.provider.pay(sum(cart), customer)


# ---- L3: Strategy = interchangeable selection policy -----------------------
Strategy = Callable[[int], str]


def cheapest(amount_cents: int) -> str:
    return "bank" if amount_cents > 10_000 else "card"   # big amounts -> lower fees


class RoutedCheckout:
    def __init__(self, strategy: Strategy, factory=create_provider) -> None:
        self.strategy, self.factory = strategy, factory

    def checkout(self, cart: list[int], customer: str) -> str:
        total = sum(cart)
        return self.factory(self.strategy(total)).pay(total, customer)


if __name__ == "__main__":
    for name in ("card", "bank"):                         # config decides, logic unchanged
        print("L1/L2:", CheckoutService(create_provider(name)).checkout([500, 1500], "ann"))
    r = RoutedCheckout(cheapest)
    print("L3 small:", r.checkout([999], "bob"))
    print("L3 large:", r.checkout([20_000], "bob"))
