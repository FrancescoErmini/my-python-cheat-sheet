"""
TOPIC: Design patterns > Hexagonal architecture (ports and adapters)
QUESTION: How do you apply Hexagonal Architecture (e.g. to a RAG application)?

SUMMARY: CORE (domain + use cases) imports no infrastructure. PORTS = Protocols
         the core needs (repository, notifier, search index, LLM...). ADAPTERS
         implement ports (PostgreSQL, SMTP, Neo4j, vector DB, OpenAI...).
         Driving adapters (HTTP, CLI) call the use case. The COMPOSITION ROOT
         wires adapters into the core. For RAG: retrieval/generation logic in the
         core; separate ports for vector store, graph, documents, LLM.
KEY IDEA: Ports define contracts; adapters implement them. Dependencies point inward.
KEYWORDS: hexagonal architecture, ports and adapters, clean architecture,
          composition root, use case, driving adapter, driven adapter, RAG

LEVELS:
  L1 basic      - core use case + ports + in-memory adapters
  L2 variant    - swap an adapter (console vs list notifier) without touching the core
  L3 production - driving adapter (HTTP handler sketch) + config-based composition root
Example domain: placing an order. RAG mapping in the comment at the bottom.
"""
from dataclasses import dataclass
from typing import Protocol


# ========================= CORE (core.py) =======================================
@dataclass
class Order:
    id: int
    item: str
    qty: int


class OrderRepository(Protocol):          # driven port
    def save(self, order: Order) -> None: ...
    def next_id(self) -> int: ...


class Inventory(Protocol):                # driven port
    def reserve(self, item: str, qty: int) -> bool: ...


class Notifier(Protocol):                 # driven port
    def send(self, msg: str) -> None: ...


class PlaceOrder:                         # use case: pure logic, no DB/SMTP imports
    def __init__(self, repo: OrderRepository, stock: Inventory, notifier: Notifier) -> None:
        self.repo, self.stock, self.notifier = repo, stock, notifier

    def execute(self, item: str, qty: int) -> Order:
        if qty <= 0:
            raise ValueError("qty must be positive")
        if not self.stock.reserve(item, qty):
            raise RuntimeError(f"{item} out of stock")
        order = Order(self.repo.next_id(), item, qty)
        self.repo.save(order)
        self.notifier.send(f"order {order.id} placed: {qty} x {item}")
        return order


# ========================= ADAPTERS (adapters/*.py) ================================
class InMemoryOrders:                     # prod: PostgresOrderRepository
    def __init__(self) -> None:
        self.rows: dict[int, Order] = {}

    def save(self, order: Order) -> None:
        self.rows[order.id] = order

    def next_id(self) -> int:
        return len(self.rows) + 1


class DictInventory:                      # prod: HTTP client to the warehouse service
    def __init__(self, stock: dict[str, int]) -> None:
        self.stock = stock

    def reserve(self, item: str, qty: int) -> bool:
        if self.stock.get(item, 0) < qty:
            return False
        self.stock[item] -= qty
        return True


class ConsoleNotifier:                    # prod: SmtpNotifier / SlackNotifier
    def send(self, msg: str) -> None:
        print("  notify:", msg)


class ListNotifier:                       # test adapter
    def __init__(self) -> None:
        self.sent: list[str] = []

    def send(self, msg: str) -> None:
        self.sent.append(msg)


# ========================= COMPOSITION ROOT (main.py) ==============================
def build(config: dict) -> PlaceOrder:
    notifier = {"console": ConsoleNotifier, "list": ListNotifier}[config["notifier"]]()
    return PlaceOrder(InMemoryOrders(), DictInventory({"book": 3}), notifier)


# ========================= DRIVING ADAPTER (api.py) ================================
def http_post_orders(body: dict, use_case: PlaceOrder) -> tuple[int, dict]:
    # FastAPI: @app.post("/orders") def create(req: OrderIn, uc = Depends(get_use_case)): ...
    try:
        order = use_case.execute(body["item"], body["qty"])
        return 201, {"id": order.id}
    except (ValueError, RuntimeError) as e:
        return 400, {"error": str(e)}


# RAG version of the same shape:
#   core:  class Ask: __init__(retriever: Retriever, llm: Generator); execute(q) ->
#          context = retriever.retrieve(q); return llm.generate(context + q)
#   ports: Retriever / VectorStore, GraphRepository, DocumentRepository, Generator
#   adapters: PgVectorStore, Neo4jGraph, PostgresDocs, OpenAIGenerator, FakeLLM (tests)

if __name__ == "__main__":
    uc = build({"notifier": "console"})
    print("L1:", http_post_orders({"item": "book", "qty": 2}, uc))
    print("L1 error:", http_post_orders({"item": "book", "qty": 5}, uc))
    test_uc = build({"notifier": "list"})
    test_uc.execute("book", 1)
    print("L2 swapped notifier, captured:", test_uc.notifier.sent)
