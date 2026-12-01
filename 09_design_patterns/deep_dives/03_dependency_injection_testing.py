"""
TOPIC: Design patterns > Dependency Injection and testing with fakes
QUESTION: Why do Protocol and Dependency Injection simplify testing?

SUMMARY: Business logic depends on a contract (Protocol) and receives the
         implementation via constructor (DI). In tests, inject a FAKE with the
         same contract: no network, no API key -> fast, isolated, deterministic.
         Fake = simplified working impl; Stub = canned answers; Mock = verifies calls.
KEY IDEA: Depend on contracts, not implementations.
KEYWORDS: dependency injection, fake, stub, mock, unittest.mock, pytest,
          test double, testability, constructor injection, monkeypatch

LEVELS:
  L1 basic      - FakeClient injected into the service
  L2 variant    - in-memory logger to assert interactions
  L3 production - unittest.mock.Mock / assert_called_once_with, side_effect for errors
"""
from typing import Protocol
from unittest.mock import Mock


class WeatherClient(Protocol):
    def temperature(self, city: str) -> float: ...


class Logger(Protocol):
    def info(self, msg: str) -> None: ...


class TravelAdvisor:
    def __init__(self, client: WeatherClient, logger: Logger) -> None:
        self.client, self.logger = client, logger

    def advice(self, city: str) -> str:
        self.logger.info(f"checking {city}")
        try:
            t = self.client.temperature(city)
        except ConnectionError:
            return "unknown, try later"
        return "bring a coat" if t < 15 else "t-shirt weather"


# ---- test doubles ----------------------------------------------------------
class FakeWeather:
    def __init__(self, temps: dict[str, float]) -> None:
        self.temps, self.calls = temps, []

    def temperature(self, city: str) -> float:
        self.calls.append(city)
        return self.temps[city]


class InMemoryLogger:
    def __init__(self) -> None:
        self.lines: list[str] = []

    def info(self, msg: str) -> None:
        self.lines.append(msg)


# ---- tests (pytest-style; run with `pytest file.py` or directly) -----------
def test_fake() -> None:
    weather, log = FakeWeather({"Oslo": 3, "Rome": 25}), InMemoryLogger()
    advisor = TravelAdvisor(weather, log)
    assert advisor.advice("Oslo") == "bring a coat"
    assert advisor.advice("Rome") == "t-shirt weather"
    assert weather.calls == ["Oslo", "Rome"]
    assert log.lines == ["checking Oslo", "checking Rome"]


def test_mock() -> None:
    client = Mock()
    client.temperature.return_value = 10
    assert TravelAdvisor(client, Mock()).advice("Paris") == "bring a coat"
    client.temperature.assert_called_once_with("Paris")


def test_error_path() -> None:
    client = Mock()
    client.temperature.side_effect = ConnectionError("down")
    assert TravelAdvisor(client, Mock()).advice("Paris") == "unknown, try later"


if __name__ == "__main__":
    test_fake()
    test_mock()
    test_error_path()
    print("all tests passed")
