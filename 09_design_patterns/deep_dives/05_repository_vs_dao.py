"""
TOPIC: Design patterns > Repository vs DAO
QUESTION: Repository vs DAO: what problem do they solve?

SUMMARY: Both decouple business logic from storage.
         DAO (Data Access Object): TABLE/persistence-oriented CRUD
         (insert_row, select_by_id, update_status) - speaks the database.
         Repository: DOMAIN-oriented collection of aggregates
         (add(conversation), get(id), find_by_user(user)) - speaks the domain,
         hides SQL/ORM; may use one or more DAOs inside. Swap with in-memory
         version in tests. Often paired with Unit of Work.
KEY IDEA: DAO speaks persistence; Repository speaks domain.
KEYWORDS: repository pattern, DAO, data access object, persistence, domain model,
          unit of work, in-memory repository, sqlite, ORM, SQLAlchemy

LEVELS:
  L1 basic      - Repository Protocol + in-memory implementation
  L2 variant    - DAO (row-level SQL) + SQL Repository built on top of it
  L3 production - service depends on Repository; same tests run on both impls; Unit of Work sketch
"""
import sqlite3
from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class Conversation:                                   # domain object
    id: str
    user: str
    messages: list[str] = field(default_factory=list)


# ---- L1 --------------------------------------------------------------------
class ConversationRepository(Protocol):
    def add(self, conv: Conversation) -> None: ...
    def get(self, conv_id: str) -> Conversation | None: ...
    def find_by_user(self, user: str) -> list[Conversation]: ...


class InMemoryConversationRepository:
    def __init__(self) -> None:
        self._items: dict[str, Conversation] = {}

    def add(self, conv: Conversation) -> None:
        self._items[conv.id] = conv

    def get(self, conv_id: str) -> Conversation | None:
        return self._items.get(conv_id)

    def find_by_user(self, user: str) -> list[Conversation]:
        return [c for c in self._items.values() if c.user == user]


# ---- L2: DAO = table operations ----------------------------------------------
class MessageDAO:
    def __init__(self, db: sqlite3.Connection) -> None:
        self.db = db
        db.execute("CREATE TABLE IF NOT EXISTS conv (id TEXT PRIMARY KEY, user TEXT)")
        db.execute("CREATE TABLE IF NOT EXISTS msg (conv_id TEXT, pos INT, body TEXT)")

    def upsert_conv(self, conv_id: str, user: str) -> None:
        self.db.execute("INSERT OR REPLACE INTO conv VALUES (?, ?)", (conv_id, user))

    def replace_messages(self, conv_id: str, bodies: list[str]) -> None:
        self.db.execute("DELETE FROM msg WHERE conv_id=?", (conv_id,))
        self.db.executemany("INSERT INTO msg VALUES (?, ?, ?)",
                            [(conv_id, i, b) for i, b in enumerate(bodies)])

    def select_conv(self, conv_id: str):
        return self.db.execute("SELECT id, user FROM conv WHERE id=?", (conv_id,)).fetchone()

    def select_conv_ids_by_user(self, user: str) -> list[str]:
        return [r[0] for r in self.db.execute("SELECT id FROM conv WHERE user=?", (user,))]

    def select_messages(self, conv_id: str) -> list[str]:
        return [r[0] for r in self.db.execute(
            "SELECT body FROM msg WHERE conv_id=? ORDER BY pos", (conv_id,))]


class SqlConversationRepository:                       # domain API, uses DAO inside
    def __init__(self, dao: MessageDAO) -> None:
        self.dao = dao

    def add(self, conv: Conversation) -> None:
        with self.dao.db:                               # one transaction
            self.dao.upsert_conv(conv.id, conv.user)
            self.dao.replace_messages(conv.id, conv.messages)

    def get(self, conv_id: str) -> Conversation | None:
        row = self.dao.select_conv(conv_id)
        if row is None:
            return None
        return Conversation(row[0], row[1], self.dao.select_messages(conv_id))

    def find_by_user(self, user: str) -> list[Conversation]:
        return [c for i in self.dao.select_conv_ids_by_user(user) if (c := self.get(i))]


# ---- L3 --------------------------------------------------------------------
class ChatService:
    def __init__(self, repo: ConversationRepository) -> None:
        self.repo = repo

    def post(self, conv_id: str, user: str, text: str) -> Conversation:
        conv = self.repo.get(conv_id) or Conversation(conv_id, user)
        conv.messages.append(text)
        self.repo.add(conv)
        return conv


def contract_test(repo: ConversationRepository) -> None:   # same test, any implementation
    svc = ChatService(repo)
    svc.post("c1", "ann", "hi")
    svc.post("c1", "ann", "how are you?")
    assert repo.get("c1").messages == ["hi", "how are you?"]
    assert [c.id for c in repo.find_by_user("ann")] == ["c1"]


if __name__ == "__main__":
    contract_test(InMemoryConversationRepository())
    print("L1 in-memory repo: contract ok")
    contract_test(SqlConversationRepository(MessageDAO(sqlite3.connect(":memory:"))))
    print("L2/L3 sqlite repo via DAO: contract ok")
