"""
Q04 - How do you switch LLM providers without changing business logic?

ANSWER: - Adapter: wraps each vendor SDK and normalizes it to ONE interface (generate()).
        - Strategy: picks which provider/behavior to use at runtime (routing).
        - Factory (+ registry): creates the provider from config by name.
        - Dependency Injection: the service receives the provider in __init__.
HOOK:   Adapter adapts, Strategy selects, Factory creates, DI injects.
KEYWORDS: multi-provider, LLM gateway, adapter pattern, strategy pattern,
          factory pattern, registry, dependency injection, OpenAI Gemini Anthropic

LEVELS:
  L1 basic      - Protocol + two Adapters
  L2 variant    - Factory + registry from config string
  L3 production - Strategy routing (cheap_first) choosing provider at runtime
  (full gateway with decorators: 06_extras/mini_ai_gateway.py)
"""
from collections.abc import Callable
from typing import Protocol


# ---- Contract (port) -------------------------------------------------------
class LLMProvider(Protocol):
    def generate(self, prompt: str) -> str: ...


# ---- Fake vendor SDKs with DIFFERENT APIs ----------------------------------
class OpenAISDK:
    def chat(self, messages: list[dict]) -> dict:
        return {"choices": [{"message": {"content": "openai: " + messages[-1]["content"]}}]}


class GeminiSDK:
    def generate_content(self, text: str) -> dict:
        return {"text": "gemini: " + text}


# ---- Adapters: normalize to generate(prompt) -> str -------------------------
class OpenAIAdapter:
    def __init__(self, sdk: OpenAISDK) -> None:
        self.sdk = sdk

    def generate(self, prompt: str) -> str:
        resp = self.sdk.chat([{"role": "user", "content": prompt}])
        return resp["choices"][0]["message"]["content"]


class GeminiAdapter:
    def __init__(self, sdk: GeminiSDK) -> None:
        self.sdk = sdk

    def generate(self, prompt: str) -> str:
        return self.sdk.generate_content(prompt)["text"]


# ---- Factory + registry ----------------------------------------------------
REGISTRY: dict[str, Callable[[], LLMProvider]] = {
    "openai": lambda: OpenAIAdapter(OpenAISDK()),
    "gemini": lambda: GeminiAdapter(GeminiSDK()),
}


def create_provider(name: str) -> LLMProvider:
    try:
        return REGISTRY[name]()
    except KeyError:
        raise ValueError(f"unknown provider {name!r}; known: {list(REGISTRY)}") from None


# ---- Strategy: routing policy chooses a provider name ------------------------
RoutingStrategy = Callable[[str], str]


def cheap_first(prompt: str) -> str:
    return "gemini" if len(prompt) < 50 else "openai"


# ---- Business logic: depends only on the contract (DI) ---------------------
class SummaryService:
    def __init__(self, provider: LLMProvider) -> None:   # injected
        self.provider = provider

    def summarize(self, text: str) -> str:
        return self.provider.generate(f"Summarize: {text}")


class RoutedService:
    def __init__(self, strategy: RoutingStrategy, factory=create_provider) -> None:
        self.strategy, self.factory = strategy, factory

    def ask(self, prompt: str) -> str:
        return self.factory(self.strategy(prompt)).generate(prompt)


if __name__ == "__main__":
    # composition root: config decides, business logic unchanged
    for name in ("openai", "gemini"):
        print(SummaryService(create_provider(name)).summarize("hello"))
    router = RoutedService(cheap_first)
    print(router.ask("short"))
    print(router.ask("x" * 60)[:20], "...")
