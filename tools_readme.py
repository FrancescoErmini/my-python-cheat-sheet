import ast, pathlib, re, sys
root = pathlib.Path(sys.argv[1])
titles = {
 "01_threading": ("Threading", "Lock, RLock, Condition, races, deadlock, Queue, pools"),
 "02_multiprocessing": ("Multiprocessing & the GIL", "CPU-bound vs I/O-bound, ProcessPoolExecutor"),
 "03_asyncio": ("Asyncio", "gather, TaskGroup, timeout, Semaphore, Queue, to_thread"),
 "04_generators_iterators": ("Generators & iterators", "yield, yield from, send, iterator protocol, itertools"),
 "05_context_managers": ("Context managers", "with, __enter__/__exit__, contextmanager, ExitStack"),
 "06_decorators": ("Decorators", "wraps, decorators with args, class-based, async"),
 "07_typing": ("Typing", "Generic, TypeVar, Protocol, ABC, Any vs object, TypeGuard"),
 "08_oop": ("OOP", "dataclass, class/static methods, composition, SOLID, copy, mutable defaults"),
 "09_design_patterns": ("Design patterns", "Adapter, Strategy, Factory, DI, Decorator, Registry, Repository, Hexagonal"),
 "10_resilience": ("Resilience", "retry/backoff, circuit breaker, rate limiting, idempotency"),
 "11_caching": ("Caching", "LRU, TTL, singleflight"),
 "12_io_files": ("Files & I/O", "pathlib, JSON, CSV, streaming large files"),
 "14_funzioni_args_kwargs": ("Funzioni: *args / **kwargs", "raccogliere e spacchettare argomenti, /, *, keyword-only, inoltro nei wrapper"),
 "13_ai_llm_specific": ("AI / LLM specific", "only where AI is the point: gateway, structured output, tool calling"),
}
def parse(p):
    doc = ast.get_docstring(ast.parse(p.read_text()))
    topic = re.search(r"TOPIC:\s*(.+)", doc).group(1)
    sub = topic.split(">", 1)[1].strip() if ">" in topic else topic
    iq = re.search(r"INTERVIEW (Q\d+)(?: \(related\))?:\s*(.+)", doc)
    hook = re.search(r"HOOK:\s*(.+?)(?:\n\S|\Z)", doc, re.S)
    hook = " ".join(hook.group(1).split()) if hook else ""
    k = re.search(r"KEYWORDS:\s*(.+?)(?:\n\n|\Z)", doc, re.S)
    kws = [w.strip() for w in " ".join(k.group(1).split()).split(",")] if k else []
    return sub, iq, hook, kws
out = ["# My Python Cheat Sheet", "",
"Runnable Python examples organised **by topic**. Every file:", "",
"- starts with a docstring: **what it is, short answer, memory HOOK, KEYWORDS**",
"- has code in **3 levels: L1 basic → L2 variant → L3 production twist**",
"- runs on its own: `python 01_threading/00_ricette_threading.py`", "",
"Standard library only, Python 3.11+. Optional: `pip install pydantic` (08_oop/dataclass_vs_pydantic L3). Run everything: `python run_all.py`.", "",
"**Come usarlo in colloquio:** apri la cartella dell'argomento (es. `01_threading`). Se non ricordi le basi, apri prima `00_caso_base.md` (l'idea, lo scheletro, le 3 domande). Il README della cartella è un **menu di casi d'uso** (\"usa quando…\" → funzione). Ogni cartella ha un file `00_ricette_*.py` con una funzione per caso d'uso e, sotto ogni firma, **USA QUANDO / COSA FA / ATTENZIONE**. Teoria ed esempi a livelli L1/L2/L3 sono nella sottocartella `approfondimenti/`.", "",
"**Find fast:** on GitHub press `t` and type a word (`lock`, `semaphore`, `lru`, `retry`), or Ctrl+F the keyword index at the bottom.", "",
"## Esercizi progressivi (start here)", "",
"Un solo scenario per file, risolto **parte per parte** dal caso semplice al più complesso, con commenti in italiano su cosa cambia a ogni passo e i tempi stampati. Testo dell'esercizio in cima a ogni file.", "",
"| Esercizio | Parti | File |", "|---|---|---|"]
for f in sorted((root / "esercizi").glob("*.py")):
    d = ast.get_docstring(ast.parse(f.read_text()))
    title = d.splitlines()[0].split(" - ", 1)[-1]
    parts = re.findall(r"^\s*PARTE (\d+) - ([^(\n]+)", d, re.M)
    plist = " → ".join(f"{n}. {t.strip()}" for n, t in parts)
    out.append(f"| {title} | {plist} | [`{f.name}`](esercizi/{f.name}) |")
out += ["", "## Topics", ""]
for folder, (t, desc) in titles.items():
    out.append(f"- [{folder[:2]}. {t}](#{folder[:2]}-{re.sub(r'[^a-z0-9 -]', '', t.lower()).replace(' ', '-')}): {desc}")
kwindex, qmap = {}, []
for folder, (t, desc) in titles.items():
    out += ["", f"## {folder[:2]}. {t}", ""]
    if (root / folder / "00_caso_base.md").exists():
        out += [f"**Parti da qui:** [caso base]({folder}/00_caso_base.md) (spiegazione semplice + scheletro)", ""]
    for ric in sorted((root / folder).glob("00_ricette_*.py")):
        n = len(re.findall(r"^\s+USA QUANDO:", ric.read_text(), re.M))
        out += [f"**Menu casi d'uso:** [`{ric.name}`]({folder}/{ric.name}) ({n} casi, tabella in [{folder}/README.md]({folder}/README.md))", ""]
    out += ["Approfondimenti (`approfondimenti/`):", "", "| Subtopic | Memory hook | File |", "|---|---|---|"]
    for f in sorted([*(root / folder).glob("*.py"), *(root / folder / "approfondimenti").glob("*.py")]):
        if f.name.startswith("00_"):
            continue
        sub, iq, hook, kws = parse(f)
        rel = f.relative_to(root).as_posix()
        out.append(f"| {sub} | {hook} | [`{f.name}`]({rel}) |")
        for kw in kws:
            kwindex.setdefault(kw.lower(), []).append((f.stem, rel))
        if iq and "(related)" not in iq.group(0):
            qmap.append((int(iq.group(1)[1:]), iq.group(2), rel))
out += ["", "## Keyword index", ""]
for kw in sorted(kwindex):
    out.append(f"- **{kw}**: " + ", ".join(f"[{n}]({r})" for n, r in kwindex[kw]))
out += ["", "## Interview questions → file", "", "The 37 mock-interview questions ([full Q&A text](docs/interview_cheat_sheet_37_questions.md)) mapped to where the code lives.", "", "| # | Question | File |", "|---|---|---|"]
for n, q, rel in sorted(qmap):
    out.append(f"| Q{n:02d} | {q} | [`{rel}`]({rel}) |")
(root / "README.md").write_text("\n".join(out) + "\n")
print(len(qmap), "questions mapped")
