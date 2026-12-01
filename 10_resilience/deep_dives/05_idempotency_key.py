"""
TOPIC: Resilience > idempotency keys
QUESTION: How do you avoid duplicate report generation after a retry?

SUMMARY: Client generates an IDEMPOTENCY KEY (UUID) per logical operation and
         resends the SAME key on retry. Server atomically registers the key
         (UNIQUE constraint / INSERT ... ON CONFLICT DO NOTHING), stores
         status (pending/completed) + result + payload hash.
         - new key       -> run the job
         - pending key   -> don't start a 2nd job (return 202/409)
         - completed key -> return stored result
         - same key, different payload -> 422
         An external call (email, LLM, payment) is still at-least-once: after a crash you may not
         know whether it ran. Scope key per tenant, add expiry.
KEY IDEA: Same key, same logical operation. Idempotency != exactly-once execution.
KEYWORDS: idempotency key, idempotent, deduplication, unique constraint,
          ON CONFLICT DO NOTHING, exactly-once, at-least-once, retry safe, sqlite

LEVELS:
  L1 basic      - in-memory dict + lock
  L2 variant    - SQLite unique PRIMARY KEY, atomic reserve
  L3 production - status + stored result + payload hash + tenant scope
"""
import hashlib
import json
import sqlite3
import threading
import uuid


# ---- L1 --------------------------------------------------------------------
class InMemoryIdempotency:
    def __init__(self) -> None:
        self._results: dict[str, str] = {}
        self._lock = threading.Lock()

    def run_once(self, key: str, job) -> str:
        with self._lock:                    # simple but holds lock during job!
            if key not in self._results:
                self._results[key] = job()
            return self._results[key]


# ---- L2 --------------------------------------------------------------------
def reserve(db: sqlite3.Connection, job_id: str) -> bool:
    with db:
        cur = db.execute(
            "INSERT INTO jobs(id, status) VALUES (?, 'pending') ON CONFLICT(id) DO NOTHING",
            (job_id,))
        return cur.rowcount == 1            # True only for the first caller


# ---- L3 --------------------------------------------------------------------
class ReportService:
    def __init__(self) -> None:
        self.db = sqlite3.connect(":memory:", check_same_thread=False)
        self.db.execute("""CREATE TABLE jobs (
            tenant TEXT, key TEXT, payload_hash TEXT, status TEXT, result TEXT,
            PRIMARY KEY (tenant, key))""")
        self.lock = threading.Lock()        # sqlite connection shared across threads
        self.generated = 0

    def create_report(self, tenant: str, key: str, payload: dict) -> tuple[int, str]:
        h = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
        with self.lock, self.db:
            inserted = self.db.execute(
                "INSERT INTO jobs VALUES (?, ?, ?, 'pending', NULL) ON CONFLICT DO NOTHING",
                (tenant, key, h)).rowcount == 1
            if not inserted:
                ph, status, result = self.db.execute(
                    "SELECT payload_hash, status, result FROM jobs WHERE tenant=? AND key=?",
                    (tenant, key)).fetchone()
                if ph != h:
                    return 422, "key reused with different payload"
                if status == "pending":
                    return 409, "already in progress"
                return 200, result                       # replay stored result
        result = self._generate(payload)                 # slow external call, outside lock
        with self.lock, self.db:
            self.db.execute("UPDATE jobs SET status='completed', result=? WHERE tenant=? AND key=?",
                            (result, tenant, key))
        return 201, result

    def _generate(self, payload: dict) -> str:
        self.generated += 1
        return f"report for {payload['month']}"


if __name__ == "__main__":
    mem = InMemoryIdempotency()
    print("L1:", mem.run_once("k1", lambda: "A"), mem.run_once("k1", lambda: "B"))

    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE jobs (id TEXT PRIMARY KEY, status TEXT)")
    print("L2:", reserve(db, "req-123"), reserve(db, "req-123"))

    svc = ReportService()
    key = str(uuid.uuid4())                               # client-generated
    print("L3 first:  ", svc.create_report("acme", key, {"month": "2026-11"}))
    print("L3 retry:  ", svc.create_report("acme", key, {"month": "2026-11"}))
    print("L3 misuse: ", svc.create_report("acme", key, {"month": "2026-10"}))
    print("L3 other tenant same key:", svc.create_report("globex", key, {"month": "2026-11"}))
    print("reports actually generated:", svc.generated)
