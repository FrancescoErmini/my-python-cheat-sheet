"""
ESERCIZIO 4 - Generatori: elaborare un file enorme con poca memoria
====================================================================
Hai un file JSON Lines (una riga = un ordine JSON) troppo grande per la RAM.
Alcune righe sono corrotte. Calcola statistiche senza caricarlo tutto.

PARTE 1 - Versione ingenua (3')
    readlines() + lista di tutti i record. Perché è un problema con 20 GB?
PARTE 2 - Generatore che legge riga per riga (5')
    `yield` un record alla volta. Le righe corrotte non devono fermare tutto.
PARTE 3 - Pipeline di generatori (7')
    leggi -> filtra (solo paese "IT") -> trasforma (prezzo con IVA) -> somma.
    Tutto lazy: nessuna lista intermedia.
PARTE 4 - Batch (5')
    Raggruppa i record a blocchi da 1000 (es. per insert nel DB).
PARTE 5 - Aggregazione in streaming (5')
    Totale per paese e top 3 clienti con Counter, in una sola passata.
PARTE 6 - Generatore con stato: media mobile con send() (bonus)

KEYWORDS: generator, yield, lazy, streaming, json lines, jsonl, file grande,
          itertools.islice, batched, Counter, generator pipeline, send, memoria
"""
import itertools
import json
import random
import tempfile
import time
import tracemalloc
from collections import Counter
from collections.abc import Iterable, Iterator
from pathlib import Path


def crea_file(n: int = 200_000) -> Path:
    random.seed(0)
    p = Path(tempfile.mkdtemp()) / "ordini.jsonl"
    with p.open("w", encoding="utf-8") as f:
        for i in range(n):
            if i % 50_000 == 7:
                f.write("{riga corrotta\n")
                continue
            f.write(json.dumps({"id": i, "cliente": f"c{random.randint(1, 50)}",
                                "paese": random.choice(["IT", "FR", "DE"]),
                                "prezzo": round(random.uniform(1, 100), 2)}) + "\n")
    return p


def misura(etichetta: str, fn):
    tracemalloc.start()
    inizio = time.perf_counter()
    risultato = fn()
    _, picco = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print(f"{etichetta}: {risultato}  | {time.perf_counter() - inizio:.2f}s, picco memoria {picco / 1e6:.1f} MB")


# PARTE 1 - tutto in memoria: la RAM cresce con la dimensione del file.
def parte1(path: Path):
    righe = path.read_text(encoding="utf-8").splitlines()
    record = []
    for r in righe:
        try:
            record.append(json.loads(r))
        except json.JSONDecodeError:
            pass
    return len(record)


# PARTE 2 - generatore: il file è già un iteratore di righe; yield sospende
# la funzione e la riprende al prossimo next(). Memoria ~ una riga.
def leggi(path: Path, errori: list[int] | None = None) -> Iterator[dict]:
    with path.open(encoding="utf-8") as f:
        for n, riga in enumerate(f, 1):
            try:
                yield json.loads(riga)
            except json.JSONDecodeError:
                if errori is not None:
                    errori.append(n)        # logga e continua


def parte2(path: Path):
    errori: list[int] = []
    n = sum(1 for _ in leggi(path, errori))
    return f"{n} record, righe corrotte {errori}"


# PARTE 3 - pipeline: ogni stadio prende un iterabile e restituisce un generatore.
def solo_paese(records: Iterable[dict], paese: str) -> Iterator[dict]:
    return (r for r in records if r["paese"] == paese)


def con_iva(records: Iterable[dict], iva: float = 0.22) -> Iterator[float]:
    for r in records:
        yield r["prezzo"] * (1 + iva)


def parte3(path: Path):
    return round(sum(con_iva(solo_paese(leggi(path), "IT"))), 2)


# PARTE 4 - batch: islice prende i prossimi N elementi da un iteratore.
def a_blocchi(it: Iterable, n: int) -> Iterator[list]:
    it = iter(it)
    while blocco := list(itertools.islice(it, n)):     # Python 3.12+: itertools.batched
        yield blocco


def parte4(path: Path):
    n_blocchi = 0
    for blocco in a_blocchi(leggi(path), 1000):
        n_blocchi += 1                                  # es. db.insert_many(blocco)
    return f"{n_blocchi} blocchi"


# PARTE 5 - aggregazioni in una passata.
def parte5(path: Path):
    per_paese: Counter[str] = Counter()
    per_cliente: Counter[str] = Counter()
    for r in leggi(path):
        per_paese[r["paese"]] += r["prezzo"]
        per_cliente[r["cliente"]] += r["prezzo"]
    return {k: round(v) for k, v in per_paese.items()}, [c for c, _ in per_cliente.most_common(3)]


# PARTE 6 - send(): il generatore riceve valori e restituisce la media aggiornata.
def media_mobile() -> Iterator[float]:
    totale, n, media = 0.0, 0, 0.0
    while True:
        valore = yield media
        totale += valore
        n += 1
        media = totale / n


if __name__ == "__main__":
    path = crea_file()
    misura("PARTE 1 tutto in memoria", lambda: parte1(path))
    misura("PARTE 2 generatore      ", lambda: parte2(path))
    misura("PARTE 3 pipeline IT+IVA ", lambda: parte3(path))
    misura("PARTE 4 batch da 1000   ", lambda: parte4(path))
    misura("PARTE 5 aggregazioni    ", lambda: parte5(path))
    m = media_mobile()
    next(m)                                             # "innesca" il generatore
    print("PARTE 6 media mobile:", [m.send(x) for x in (10, 20, 60)])
