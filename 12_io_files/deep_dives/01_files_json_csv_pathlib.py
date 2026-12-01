"""
TOPIC: I/O > pathlib, reading/writing text, JSON, CSV safely

SUMMARY: Use pathlib.Path for paths; always pass encoding="utf-8"; open files
         with `with` so they close. json.load/json.dump for files,
         json.loads/json.dumps for strings. csv.DictReader/DictWriter
         (newline="" when writing). For atomic writes: write a temp file then
         os.replace (no half-written file on crash).
KEY IDEA: Path + with + utf-8. Write temp, then replace.
KEYWORDS: pathlib, Path, open, encoding, json.load, json.dump, json.loads,
          csv.DictReader, csv.DictWriter, glob, rglob, atomic write, os.replace,
          tempfile, read_text, write_text

LEVELS:
  L1 basic      - Path.write_text / read_text, json dumps/loads
  L2 variant    - csv DictWriter/DictReader, glob, mkdir(parents=True, exist_ok=True)
  L3 production - atomic JSON write (temp + os.replace), custom JSON encoder (datetime)
"""
import csv
import json
import os
import tempfile
from datetime import datetime
from pathlib import Path


def atomic_write_json(path: Path, data) -> None:
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, default=to_jsonable)
        os.replace(tmp, path)                   # atomic on the same filesystem
    except BaseException:
        os.unlink(tmp)
        raise


def to_jsonable(obj):
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError(f"not JSON serializable: {type(obj).__name__}")


if __name__ == "__main__":
    base = Path(tempfile.mkdtemp())

    # ---- L1 ----
    p = base / "notes.txt"
    p.write_text("hello\nworld\n", encoding="utf-8")
    print("L1 lines:", p.read_text(encoding="utf-8").splitlines(), "| suffix:", p.suffix, "stem:", p.stem)
    s = json.dumps({"a": 1, "b": [1, 2]})
    print("L1 json roundtrip:", json.loads(s))

    # ---- L2 ----
    out = base / "data" / "users.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["name", "age"])
        w.writeheader()
        w.writerows([{"name": "ann", "age": 31}, {"name": "bob", "age": 25}])
    with out.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))           # values come back as str!
    print("L2 csv:", rows)
    print("L2 glob:", sorted(x.name for x in base.rglob("*.*")))

    # ---- L3 ----
    cfg = base / "config.json"
    atomic_write_json(cfg, {"saved_at": datetime(2026, 12, 1, 12, 0), "retries": 3})
    with cfg.open(encoding="utf-8") as f:
        print("L3 atomic json:", json.load(f))
