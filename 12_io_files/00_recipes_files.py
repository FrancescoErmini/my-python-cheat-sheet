"""
FILE AND I/O RECIPES - read, write and find files safely
========================================================
Find your case in the index, jump to the function: under the signature you'll find
USE WHEN / WHAT IT DOES / WATCH OUT. Demo: `python 12_io_files/00_recipes_files.py`

Rules: pathlib.Path, encoding="utf-8", always `with open(...)`.
Huge files line by line -> 04_generators_iterators/00_recipes_generators.py

<!-- INDEX -->
INDEX (use case -> function)

1. READING AND WRITING

  - read_text()                            a small text file to read in one go.
  - read_json()                            loading a JSON configuration/data file.
  - write_json_atomic()                    writing a file that must NEVER be left half-written (crash during the write, concurrent readers): config, state, checkpoints.
  - write_csv()                            exporting a list of dicts to CSV.
  - read_csv()                             reading a CSV as one dict per row, converting numeric columns.
  - append_log_line()                      recording events in append mode (audit log, JSON Lines).
  - write_jsonl_streaming()                writing a huge number of records produced by a generator without keeping them in memory (exports, logs, datasets).
  - LockFile                               two processes/scripts must not run at the same time on the same file or job (overlapping cron jobs).

2. FINDING AND PROCESSING FILES

  - find_files()                           listing files by extension/name, including subfolders.
  - hash_file()                            verifying integrity or finding duplicate files.
  - process_files_in_parallel()            many files to read/process (disk or network I/O).
  - config_from_env()                      reading configuration from environment variables with defaults and types.
<!-- /INDEX -->
"""
import csv
import hashlib
import json
import os
import tempfile
from collections.abc import Iterable, Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any


# =============================================================================
# 1. READING AND WRITING
# =============================================================================
def read_text(path: Path) -> str:
    """
    USE WHEN:     a small text file to read in one go.
    WHAT IT DOES: Path.read_text(encoding="utf-8").
    WATCH OUT:    for large files read line by line (for line in f).
    """
    return path.read_text(encoding="utf-8")


def read_json(path: Path, default: Any = None) -> Any:
    """
    USE WHEN:     loading a JSON configuration/data file.
    WHAT IT DOES: json.load handling a missing file (default) and invalid JSON
                  (ValueError naming the file).
    WATCH OUT:    json.load(f) reads from a file; json.loads(s) from a string.
    """
    try:
        with path.open(encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default
    except json.JSONDecodeError as e:
        raise ValueError(f"{path}: invalid JSON ({e})") from e


def _to_jsonable(obj: Any) -> Any:
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    if hasattr(obj, "__dataclass_fields__"):
        return asdict(obj)
    if isinstance(obj, (set, tuple)):
        return list(obj)
    raise TypeError(f"not serialisable: {type(obj).__name__}")


def write_json_atomic(path: Path, data: Any) -> None:
    """
    USE WHEN:     writing a file that must NEVER be left half-written (crash during
                  the write, concurrent readers): config, state, checkpoints.
    WHAT IT DOES: writes to a temporary file in the same folder, then os.replace
                  (atomic); supports datetime, dataclasses and sets.
    WATCH OUT:    the temporary file must be on the SAME filesystem as the target.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False, default=_to_jsonable)
        os.replace(tmp, path)
    except BaseException:
        os.unlink(tmp)
        raise


def write_csv(path: Path, rows: list[dict]) -> None:
    """
    USE WHEN:     exporting a list of dicts to CSV.
    WHAT IT DOES: csv.DictWriter with the header taken from the first row's keys.
    WATCH OUT:    open with newline="", otherwise Windows gets extra blank lines.
    """
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def read_csv(path: Path, types: dict[str, type] | None = None) -> Iterator[dict]:
    """
    USE WHEN:     reading a CSV as one dict per row, converting numeric columns.
    WHAT IT DOES: csv.DictReader (lazy) + conversion with the `types` dict {column: type}.
    WATCH OUT:    DictReader ALWAYS returns strings: convert numbers yourself.
    """
    types = types or {}
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            yield {k: types.get(k, str)(v) for k, v in row.items()}


def append_log_line(path: Path, event: dict) -> None:
    """
    USE WHEN:     recording events in append mode (audit log, JSON Lines).
    WHAT IT DOES: opens in "a" mode and writes one JSON line.
    WATCH OUT:    with several processes writing at once lines can interleave:
                  use a lock or a queue to a single writer.
    """
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(event, default=_to_jsonable) + "\n")


def write_jsonl_streaming(path: Path, records: Iterable[dict]) -> int:
    """
    USE WHEN:     writing a huge number of records produced by a generator without keeping
                  them in memory (exports, logs, datasets).
    WHAT IT DOES: one JSON line per record as they arrive; returns how many.
    WATCH OUT:    write to a .tmp first and os.replace it if the file must never be half-written.
    """
    n = 0
    with path.open("w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False, default=_to_jsonable) + "\n")
            n += 1
    return n


class LockFile:
    """
    USE WHEN:     two processes/scripts must not run at the same time on the same file
                  or job (overlapping cron jobs).
    WHAT IT DOES: creates a .lock file ATOMICALLY (O_CREAT | O_EXCL): if it already exists
                  another process holds it; removes it when the `with` exits.
    WATCH OUT:    if the process dies the lock stays: write the PID and check its age.
    """

    def __init__(self, path: Path) -> None:
        self.path = path

    def __enter__(self) -> "LockFile":
        try:
            fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            raise RuntimeError(f"already in use: {self.path}") from None
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        return self

    def __exit__(self, *exc) -> bool:
        self.path.unlink(missing_ok=True)
        return False


# =============================================================================
# 2. FINDING AND PROCESSING FILES
# =============================================================================
def find_files(folder: Path, pattern: str = "*.py") -> list[Path]:
    """
    USE WHEN:     listing files by extension/name, including subfolders.
    WHAT IT DOES: Path.rglob(pattern) (recursive); glob(pattern) for the folder only.
    WATCH OUT:    rglob is lazy: wrap it in list() to get a list.
    """
    return sorted(p for p in folder.rglob(pattern) if p.is_file())


def hash_file(path: Path, chunk: int = 1 << 20) -> str:
    """
    USE WHEN:     verifying integrity or finding duplicate files.
    WHAT IT DOES: sha256 read in blocks (constant memory even for multi-GB files).
    WATCH OUT:    Python 3.11+: hashlib.file_digest(f, "sha256").
    """
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def process_files_in_parallel(paths: Iterable[Path], workers: int = 4) -> dict[str, int]:
    """
    USE WHEN:     many files to read/process (disk or network I/O).
    WHAT IT DOES: ThreadPoolExecutor.map over each file (here: counting lines).
    WATCH OUT:    if per-file processing is CPU-heavy use ProcessPoolExecutor.
    """
    def count(p: Path) -> tuple[str, int]:
        with p.open(encoding="utf-8") as f:
            return p.name, sum(1 for _ in f)
    with ThreadPoolExecutor(workers) as pool:
        return dict(pool.map(count, paths))


@dataclass
class Settings:
    host: str = "localhost"
    port: int = 8080
    debug: bool = False


def config_from_env(prefix: str = "APP_") -> Settings:
    """
    USE WHEN:     reading configuration from environment variables with defaults and types.
    WHAT IT DOES: for each dataclass field reads PREFIX_FIELD and converts the type
                  (bool: "1/true/yes").
    WATCH OUT:    in real projects: pydantic-settings.
    """
    values = {}
    for name, f in Settings.__dataclass_fields__.items():
        raw = os.environ.get(prefix + name.upper())
        if raw is None:
            continue
        values[name] = raw.lower() in ("1", "true", "yes") if f.type in (bool, "bool") else \
            (int(raw) if f.type in (int, "int") else raw)
    return Settings(**values)


# =============================================================================
# DEMO
# =============================================================================
if __name__ == "__main__":
    base = Path(tempfile.mkdtemp())
    (base / "note.txt").write_text("hello\nworld\n", encoding="utf-8")
    print("read_text:", repr(read_text(base / "note.txt")))
    print("read_json missing:", read_json(base / "missing.json", default={}))
    write_json_atomic(base / "conf" / "state.json", {"when": datetime(2026, 12, 1), "tags": {"a"}})
    print("write_json_atomic ->", read_json(base / "conf" / "state.json"))
    write_csv(base / "u.csv", [{"name": "ann", "age": 31}, {"name": "bob", "age": 25}])
    print("read_csv:", list(read_csv(base / "u.csv", {"age": int})))
    append_log_line(base / "log.jsonl", {"event": "login"})
    append_log_line(base / "log.jsonl", {"event": "logout"})
    print("append_log_line:", (base / "log.jsonl").read_text().count("\n"), "lines")
    print("find_files:", [p.name for p in find_files(base, "*.*")])
    print("hash_file:", hash_file(base / "note.txt")[:16])
    print("process_files_in_parallel:", process_files_in_parallel(find_files(base, "*.txt")))
    os.environ["APP_PORT"], os.environ["APP_DEBUG"] = "9000", "true"
    print("config_from_env:", config_from_env())
    print("write_jsonl_streaming:", write_jsonl_streaming(base / "out.jsonl", ({"i": i} for i in range(1000))), "lines")
    with LockFile(base / "job.lock"):
        try:
            with LockFile(base / "job.lock"):
                pass
        except RuntimeError as e:
            print("LockFile:", e.args[0].split("/")[-1])
