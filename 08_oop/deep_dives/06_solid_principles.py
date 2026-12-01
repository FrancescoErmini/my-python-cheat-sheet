"""
TOPIC: OOP > SOLID principles
QUESTION: Which SOLID principle is affected by directly creating dependencies?

SUMMARY: Dependency Inversion Principle (the D): high-level policy and low-level
         details should both depend on ABSTRACTIONS. `self.db = PostgresClient()`
         inside a service hard-wires a detail. Refactor: define a Protocol,
         inject via constructor, wire everything in the composition root.
         DIP is the principle; DI is the technique.
         All SOLID: S single responsibility, O open/closed, L Liskov
         substitution, I interface segregation, D dependency inversion.
KEY IDEA: DIP is the principle; DI is a technique.
KEYWORDS: SOLID, dependency inversion, DIP, dependency injection, single
          responsibility, open closed, liskov, interface segregation,
          composition root, constructor injection

LEVELS:
  L1 basic      - BAD: service creates its dependency -> GOOD: injected Protocol
  L2 variant    - Interface Segregation (Generator vs Embedder) + SRP split
  L3 production - composition root built from config; Liskov violation example
"""
from typing import Protocol


# ---- L1 BAD ----------------------------------------------------------------
class PostgresClient:
    def save(self, row: dict) -> None:
        print("  INSERT", row)


class BadReportService:
    def __init__(self) -> None:
        self.db = PostgresClient()           # hard-wired: can't test without Postgres


# ---- L1 GOOD ---------------------------------------------------------------
class Storage(Protocol):
    def save(self, row: dict) -> None: ...


class ReportService:
    def __init__(self, storage: Storage) -> None:   # depends on abstraction
        self.storage = storage

    def create(self, title: str) -> None:
        self.storage.save({"title": title})


class InMemoryStorage:
    def __init__(self) -> None:
        self.rows: list[dict] = []

    def save(self, row: dict) -> None:
        self.rows.append(row)


# ---- L2: ISP + SRP -----------------------------------------------------------
class Generator(Protocol):
    def generate(self, text: str) -> str: ...


class Embedder(Protocol):
    def embed(self, text: str) -> list[float]: ...


class EmbeddingOnlyModel:                    # implements ONLY what it can do
    def embed(self, text: str) -> list[float]:
        return [float(len(text))]


class Indexer:                               # SRP: only indexing
    def __init__(self, embedder: Embedder) -> None:
        self.embedder = embedder

    def index(self, doc: str) -> list[float]:
        return self.embedder.embed(doc)


# ---- L3: Liskov violation + composition root -------------------------------------
class ReadOnlyStorage(InMemoryStorage):
    def save(self, row: dict) -> None:       # LSP VIOLATION: breaks the contract
        raise NotImplementedError("read only")


def build_app(config: dict) -> ReportService:          # composition root
    storages = {"memory": InMemoryStorage, "postgres": PostgresClient}
    return ReportService(storages[config["storage"]]())


if __name__ == "__main__":
    mem = InMemoryStorage()
    ReportService(mem).create("Q4")
    print("L1 injected fake:", mem.rows)
    print("L2 ISP:", Indexer(EmbeddingOnlyModel()).index("hello"))
    build_app({"storage": "postgres"}).create("Q4")
    try:
        ReportService(ReadOnlyStorage()).create("x")
    except NotImplementedError:
        print("L3 Liskov: subtype not substitutable -> don't inherit, use another contract")
