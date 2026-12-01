"""
Q06 - Why do Protocol and Dependency Injection simplify testing?

ANSWER: Business logic depends on a contract (Protocol) and receives the
        implementation via constructor (DI). In tests, inject a FAKE that
        implements the same contract: no network, no API key -> fast,
        isolated, deterministic tests.
        Fake = simplified working impl; Stub = canned answers; Mock = verifies calls.
HOOK:   Depend on contracts, not implementations.
KEYWORDS: dependency injection, fake, stub, mock, unittest.mock, pytest,
          test double, testability, constructor injection

LEVELS:
  L1 basic      - FakeLLM injected into Assistant
  L2 variant    - InMemoryLogger to assert interactions
  L3 production - unittest.mock.Mock with assert_called_once_with
"""
from typing import Protocol
from unittest.mock import Mock


class LLM(Protocol):
    def generate(self, prompt: str) -> str: ...


class Logger(Protocol):
    def info(self, msg: str) -> None: ...


class Assistant:
    def __init__(self, llm: LLM, logger: Logger) -> None:
        self.llm, self.logger = llm, logger

    def ask(self, question: str) -> str:
        self.logger.info(f"asking: {question}")
        return self.llm.generate(question).strip()


# ---- test doubles ----------------------------------------------------------
class FakeLLM:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def generate(self, prompt: str) -> str:
        self.calls.append(prompt)
        return "  deterministic  "


class InMemoryLogger:
    def __init__(self) -> None:
        self.lines: list[str] = []

    def info(self, msg: str) -> None:
        self.lines.append(msg)


# ---- tests (pytest-style; run with `pytest file.py` or directly) -----------
def test_ask_strips_and_logs() -> None:
    llm, log = FakeLLM(), InMemoryLogger()
    assert Assistant(llm, log).ask("hi") == "deterministic"
    assert llm.calls == ["hi"]
    assert log.lines == ["asking: hi"]


def test_with_mock() -> None:
    llm = Mock()
    llm.generate.return_value = "ok"
    assert Assistant(llm, Mock()).ask("q") == "ok"
    llm.generate.assert_called_once_with("q")


if __name__ == "__main__":
    test_ask_strips_and_logs()
    test_with_mock()
    print("all tests passed")
