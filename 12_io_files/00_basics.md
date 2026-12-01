# Files and I/O: the basics

Start here. Once this is clear, move on to [`00_recipes_files.py`](00_recipes_files.py).

## 1. The idea: a library notebook

- You take a **notebook** off the shelf (`open`), saying whether you want to **read** it (`"r"`), **rewrite it from scratch** (`"w"`) or **add to the end** (`"a"`).
- You read or write.
- You **put it back** (`close`). `with` puts it back for you, even if you drop your pen (an error).
- The notebook is written in a certain **alphabet** (the encoding): always state it, `utf-8`.
- You don't read a 10,000-page notebook in one go: you read it **one page at a time** (line by line).

## 2. The operations

```python
from pathlib import Path

p = Path("folder") / "data.txt"                  # paths with pathlib (works on every OS)
with p.open("w", encoding="utf-8") as f:          # "r" read, "w" overwrite, "a" append
    f.write("hello\n")
with p.open(encoding="utf-8") as f:
    for line in f:                               # line by line: little memory
        print(line.rstrip("\n"))

import json
json.dump(data, f)                               # Python object -> JSON file
data = json.load(f)                              # JSON file -> Python object
```

## 3. The skeleton, always the same

```python
import json
import tempfile
from pathlib import Path

folder = Path(tempfile.mkdtemp())                # in your code: Path("data")
folder.mkdir(parents=True, exist_ok=True)        # create the folder if missing

# ---- TEXT: write, then read line by line
notes = folder / "notes.txt"
with notes.open("w", encoding="utf-8") as f:
    f.write("first line\n")
    f.write("second line\n")

with notes.open(encoding="utf-8") as f:
    for number, line in enumerate(f, 1):
        print(number, line.rstrip("\n"))

# ---- JSON: save and reload Python structures
config = {"host": "localhost", "port": 8080, "debug": True}
json_file = folder / "config.json"
with json_file.open("w", encoding="utf-8") as f:
    json.dump(config, f, indent=2)

with json_file.open(encoding="utf-8") as f:
    loaded = json.load(f)
print(loaded["port"])                            # 8080

# ---- handling a missing file
try:
    with (folder / "missing.json").open(encoding="utf-8") as f:
        json.load(f)
except FileNotFoundError:
    print("file missing: using defaults")
```

## 4. What happens, step by step

1. `Path(...) / "notes.txt"` builds the path (without touching the disk).
2. `open("w")` creates the file (or **empties** it if it exists); `write` writes; leaving the `with` block closes and saves the file.
3. `open()` with no mode reads; the `for` loop yields **one line at a time**, with `\n` at the end (hence `rstrip`).
4. `json.dump` turns the dict into JSON text in the file; `json.load` does the reverse.
5. Opening a file that doesn't exist raises `FileNotFoundError`: handle it with try/except.

## The 3 questions that usually cause confusion

**"`json.load` or `json.loads`?"** `load`/`dump` work on an open **file**; `loads`/`dumps` (the "s" stands for *string*) work on a **string**.

**"Why `encoding="utf-8"` every time?"** Without it Python uses the OS default encoding (often not UTF-8 on Windows) and accented characters break.

**"How do I read a huge file?"** Never `f.read()` or `f.readlines()`: they load everything into memory. Use `for line in f:` (line by line) or a generator (see `04_generators_iterators`).
