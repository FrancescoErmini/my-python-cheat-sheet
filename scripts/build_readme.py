"""Regenerate the root README.md from the files' docstrings.

Usage: python scripts/build_readme.py
"""
import ast
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOPICS = {
    "01_threading": ("Threading", "Lock, RLock, Condition, races, deadlock, Queue, thread pools"),
    "02_multiprocessing": ("Multiprocessing and the GIL", "CPU-bound vs I/O-bound, ProcessPoolExecutor, shared state"),
    "03_asyncio": ("Asyncio", "gather, TaskGroup, timeouts, Semaphore, Queue, to_thread"),
    "04_generators_iterators": ("Generators and iterators", "yield, yield from, send, iterator protocol, itertools"),
    "05_context_managers": ("Context managers", "`with`, `__enter__`/`__exit__`, `@contextmanager`, `ExitStack`"),
    "06_decorators": ("Decorators", "wraps, decorators with arguments, class-based, async-aware"),
    "07_typing": ("Typing", "Generic, TypeVar, Protocol, ABC, TypedDict, TypeGuard"),
    "08_oop": ("OOP", "dataclasses, class/static methods, composition, SOLID"),
    "09_design_patterns": ("Design patterns", "Adapter, Strategy, Factory, DI, Registry, Repository, Hexagonal"),
    "10_resilience": ("Resilience", "retry with backoff, circuit breaker, rate limiting, idempotency"),
    "11_caching": ("Caching", "LRU, TTL, singleflight, invalidation"),
    "12_io_files": ("Files and I/O", "pathlib, JSON, CSV, atomic writes, streaming large files"),
    "13_ai_llm_specific": ("AI / LLM integration", "structured output, tool calling, a small AI gateway"),
    "14_functions_args_kwargs": ("Functions: `*args` and `**kwargs`", "collecting and unpacking arguments, keyword-only, forwarding"),
}


def anchor(text: str) -> str:
    return re.sub(r"[^a-z0-9 -]", "", text.lower()).replace(" ", "-")


def meta(path: pathlib.Path):
    doc = ast.get_docstring(ast.parse(path.read_text(encoding="utf-8"))) or ""
    topic = re.search(r"TOPIC:\s*(.+)", doc)
    sub = topic.group(1).split(">", 1)[-1].strip() if topic else path.stem
    q = re.search(r"^QUESTION:\s*(.+)", doc, re.M)
    idea = re.search(r"KEY IDEA:\s*(.+?)(?:\n\S|\Z)", doc, re.S)
    kw = re.search(r"KEYWORDS:\s*(.+?)(?:\n\n|\Z)", doc, re.S)
    kws = [w.strip() for w in " ".join(kw.group(1).split()).split(",")] if kw else []
    return sub, (q.group(1).strip() if q else None), (" ".join(idea.group(1).split()) if idea else ""), kws


out = [
    "# Python Patterns Cookbook", "",
    "A collection of small, runnable Python examples organised by topic: concurrency, async, "
    "generators, decorators, typing, OOP, design patterns, resilience, caching and file I/O. "
    "Each example is self-contained, uses only the standard library and runs with `python <file>`.", "",
    "## How it is organised", "",
    "Every topic folder has the same layout:", "",
    "| File | What it is |", "|---|---|",
    "| `00_basics.md` | The core idea through an everyday analogy, the minimal skeleton, a step-by-step walkthrough and common pitfalls. |",
    "| `00_recipes_<topic>.py` | One function per use case. Each docstring says **USE WHEN / WHAT IT DOES / WATCH OUT**, and an index at the top of the file lists them all. |",
    "| `deep_dives/` | One file per concept, with code in three levels: **L1** basic, **L2** variant, **L3** production-ready. |",
    "| `README.md` | Clickable table of every use case and deep dive in the folder. |", "",
    "The [`exercises/`](exercises/) folder holds end-to-end problems solved step by step, from the simplest version to a production-ready one, with timings printed at each step.", "",
    "## Running", "",
    "Python 3.11+, standard library only (`pydantic` is optional for one deep dive).", "",
    "```bash",
    "python 01_threading/00_recipes_threading.py   # run one file",
    "python scripts/run_all.py                      # run every example",
    "python scripts/build_index.py && python scripts/build_readme.py   # regenerate the indexes",
    "```", "",
    "## Topics", "",
    "| # | Topic | Covers | Start here | Recipes |", "|---|---|---|---|---|",
]
for folder, (title, desc) in TOPICS.items():
    if not (ROOT / folder).is_dir():
        continue
    basics = f"[basics]({folder}/00_basics.md)" if (ROOT / folder / "00_basics.md").exists() else ""
    recipes = ""
    for r in sorted((ROOT / folder).glob("00_recipes_*.py")):
        n = len(re.findall(r"^\s+USE WHEN:", r.read_text(encoding="utf-8"), re.M))
        recipes = f"[{n} use cases]({folder}/README.md)"
    out.append(f"| {folder[:2]} | [{title}](#{anchor(folder[:2] + ' ' + title)}) | {desc} | {basics} | {recipes} |")

out += ["", "## Exercises", "", "| Exercise | Steps | File |", "|---|---|---|"]
for f in sorted((ROOT / "exercises").glob("*.py")):
    d = ast.get_docstring(ast.parse(f.read_text(encoding="utf-8"))) or ""
    title = d.splitlines()[0].split(" - ", 1)[-1] if d else f.stem
    parts = re.findall(r"^\s*PART (\d+) - ([^(\n]+)", d, re.M)
    out.append(f"| {title} | " + " → ".join(f"{n}. {t.strip()}" for n, t in parts).replace("__", r"\_\_") + f" | [`{f.name}`](exercises/{f.name}) |")

keywords, faq = {}, []
for folder, (title, _) in TOPICS.items():
    if not (ROOT / folder).is_dir():
        continue
    out += ["", f"## {folder[:2]} {title}", ""]
    if (ROOT / folder / "00_basics.md").exists():
        out += [f"Start with [the basics]({folder}/00_basics.md), then browse the [use-case table]({folder}/README.md).", ""]
    files = [*sorted((ROOT / folder / "deep_dives").glob("*.py")), *[f for f in sorted((ROOT / folder).glob("*.py")) if not f.name.startswith("00_")]]
    if files:
        out += ["| Deep dive | Key idea | File |", "|---|---|---|"]
    for f in files:
        sub, q, idea, kws = meta(f)
        rel = f.relative_to(ROOT).as_posix()
        out.append(f"| {sub} | {idea} | [`{f.name}`]({rel}) |")
        for k in kws:
            keywords.setdefault(k.lower(), []).append((f.stem, rel))
        if q:
            faq.append((q, rel))

out += ["", "## Common questions", "", "| Question | Example |", "|---|---|"]
out += [f"| {q} | [`{rel.split('/')[-1]}`]({rel}) |" for q, rel in faq]
out += ["", "## Keyword index", ""]
out += [f"- **{k}**: " + ", ".join(f"[{n}]({r})" for n, r in keywords[k]) for k in sorted(keywords)]
(ROOT / "README.md").write_text("\n".join(out) + "\n", encoding="utf-8")
print(f"README written: {len(faq)} questions, {len(keywords)} keywords")
