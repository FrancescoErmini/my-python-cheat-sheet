"""
RICETTE FILE E I/O - leggere, scrivere, cercare file in modo sicuro
====================================================================
Trova il tuo caso nella tabella, vai alla funzione: sotto la firma trovi
USA QUANDO / COSA FA / ATTENZIONE. Demo: `python 12_io_files/00_recipes_files.py`

Regole: pathlib.Path, encoding="utf-8", sempre `with open(...)`.
File enormi riga per riga -> 04_generators_iterators/00_recipes_generators.py

<!-- INDEX -->
INDEX (use case -> function)

1. LEGGERE E SCRIVERE

  - leggi_testo()                          file di testo piccolo da leggere tutto in una volta.
  - leggi_json()                           caricare un file di configurazione/dati JSON.
  - scrivi_json_atomico()                  scrivere un file che non deve MAI restare a metà (crash durante la scrittura, lettori concorrenti): config, stato, checkpoint.
  - scrivi_csv()                           esportare una lista di dict in CSV.
  - leggi_csv()                            leggere un CSV come dict per riga, convertendo le colonne numeriche.
  - aggiungi_riga_log()                    registrare eventi in append (audit log, JSON Lines).
  - scrivi_jsonl_streaming()               scrivere tantissimi record prodotti da un generatore senza tenerli in memoria (export, log, dataset).
  - LockFile                               due processi/script non devono girare insieme sullo stesso file o job (cron che si sovrappongono).

2. CERCARE E ELABORARE FILE

  - trova_file()                           elencare file per estensione/nome, anche nelle sottocartelle.
  - hash_file()                            verificare integrità o trovare file duplicati.
  - elabora_file_in_parallelo()            tanti file da leggere/elaborare (I/O su disco o rete).
  - config_da_ambiente()                   leggere la configurazione da variabili d'ambiente con default e tipi.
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
# 1. LEGGERE E SCRIVERE
# =============================================================================
def leggi_testo(path: Path) -> str:
    """
    USE WHEN:   file di testo piccolo da leggere tutto in una volta.
    WHAT IT DOES:Path.read_text(encoding="utf-8").
    WATCH OUT:  per file grandi leggi riga per riga (for riga in f).
    """
    return path.read_text(encoding="utf-8")


def leggi_json(path: Path, default: Any = None) -> Any:
    """
    USE WHEN:   caricare un file di configurazione/dati JSON.
    WHAT IT DOES:json.load con gestione di file mancante (default) e JSON non valido
                (ValueError con il nome del file).
    WATCH OUT:  json.load(f) legge da file; json.loads(s) da stringa.
    """
    try:
        with path.open(encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default
    except json.JSONDecodeError as e:
        raise ValueError(f"{path}: JSON non valido ({e})") from e


def _serializza(obj: Any) -> Any:
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    if hasattr(obj, "__dataclass_fields__"):
        return asdict(obj)
    if isinstance(obj, (set, tuple)):
        return list(obj)
    raise TypeError(f"non serializzabile: {type(obj).__name__}")


def scrivi_json_atomico(path: Path, dati: Any) -> None:
    """
    USE WHEN:   scrivere un file che non deve MAI restare a metà (crash durante
                la scrittura, lettori concorrenti): config, stato, checkpoint.
    WHAT IT DOES:scrive su un file temporaneo nella stessa cartella e poi os.replace
                (atomico); supporta datetime, dataclass e set.
    WATCH OUT:  il temporaneo deve stare sullo STESSO filesystem del file finale.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(dati, f, indent=2, ensure_ascii=False, default=_serializza)
        os.replace(tmp, path)
    except BaseException:
        os.unlink(tmp)
        raise


def scrivi_csv(path: Path, righe: list[dict]) -> None:
    """
    USE WHEN:   esportare una lista di dict in CSV.
    WHAT IT DOES:csv.DictWriter con intestazione dalle chiavi della prima riga.
    WATCH OUT:  newline="" all'apertura, altrimenti su Windows righe vuote extra.
    """
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(righe[0]))
        w.writeheader()
        w.writerows(righe)


def leggi_csv(path: Path, tipi: dict[str, type] | None = None) -> Iterator[dict]:
    """
    USE WHEN:   leggere un CSV come dict per riga, convertendo le colonne numeriche.
    WHAT IT DOES:csv.DictReader (lazy) + conversione con il dict `tipi` {colonna: tipo}.
    WATCH OUT:  DictReader restituisce SEMPRE stringhe: converti tu i numeri.
    """
    tipi = tipi or {}
    with path.open(newline="", encoding="utf-8") as f:
        for riga in csv.DictReader(f):
            yield {k: tipi.get(k, str)(v) for k, v in riga.items()}


def aggiungi_riga_log(path: Path, evento: dict) -> None:
    """
    USE WHEN:   registrare eventi in append (audit log, JSON Lines).
    WHAT IT DOES:apre in modalità "a" e scrive una riga JSON.
    WATCH OUT:  con più processi che scrivono insieme le righe possono mescolarsi:
                usa un lock o una coda verso un solo scrittore.
    """
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(evento, default=_serializza) + "\n")


def scrivi_jsonl_streaming(path: Path, records: Iterable[dict]) -> int:
    """
    USE WHEN:   scrivere tantissimi record prodotti da un generatore senza tenerli
                in memoria (export, log, dataset).
    WHAT IT DOES:una riga JSON per record mentre li ricevi; restituisce quanti.
    WATCH OUT:  scrivi prima su .tmp e poi os.replace se il file non deve restare a metà.
    """
    n = 0
    with path.open("w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False, default=_serializza) + "\n")
            n += 1
    return n


class LockFile:
    """
    USE WHEN:   due processi/script non devono girare insieme sullo stesso file o
                job (cron che si sovrappongono).
    WHAT IT DOES:crea un file .lock in modo ATOMICO (O_CREAT | O_EXCL): se esiste già
                un altro processo lo tiene; lo rimuove all'uscita del `with`.
    WATCH OUT:  se il processo muore il lock resta: scrivi il PID e controlla l'età.
    """

    def __init__(self, path: Path) -> None:
        self.path = path

    def __enter__(self) -> "LockFile":
        try:
            fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            raise RuntimeError(f"già in uso: {self.path}") from None
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        return self

    def __exit__(self, *exc) -> bool:
        self.path.unlink(missing_ok=True)
        return False


# =============================================================================
# 2. CERCARE E ELABORARE FILE
# =============================================================================
def trova_file(cartella: Path, pattern: str = "*.py") -> list[Path]:
    """
    USE WHEN:   elencare file per estensione/nome, anche nelle sottocartelle.
    WHAT IT DOES:Path.rglob(pattern) (ricorsivo); glob(pattern) solo nella cartella.
    WATCH OUT:  rglob è lazy: list() per ottenere la lista.
    """
    return sorted(p for p in cartella.rglob(pattern) if p.is_file())


def hash_file(path: Path, chunk: int = 1 << 20) -> str:
    """
    USE WHEN:   verificare integrità o trovare file duplicati.
    WHAT IT DOES:sha256 letto a blocchi (memoria costante anche per file da GB).
    WATCH OUT:  Python 3.11+: hashlib.file_digest(f, "sha256").
    """
    h = hashlib.sha256()
    with path.open("rb") as f:
        for blocco in iter(lambda: f.read(chunk), b""):
            h.update(blocco)
    return h.hexdigest()


def elabora_file_in_parallelo(paths: Iterable[Path], workers: int = 4) -> dict[str, int]:
    """
    USE WHEN:   tanti file da leggere/elaborare (I/O su disco o rete).
    WHAT IT DOES:ThreadPoolExecutor.map su ogni file (qui conta le righe).
    WATCH OUT:  se l'elaborazione per file è CPU-pesante usa ProcessPoolExecutor.
    """
    def conta(p: Path) -> tuple[str, int]:
        with p.open(encoding="utf-8") as f:
            return p.name, sum(1 for _ in f)
    with ThreadPoolExecutor(workers) as pool:
        return dict(pool.map(conta, paths))


@dataclass
class Impostazioni:
    host: str = "localhost"
    porta: int = 8080
    debug: bool = False


def config_da_ambiente(prefisso: str = "APP_") -> Impostazioni:
    """
    USE WHEN:   leggere la configurazione da variabili d'ambiente con default e tipi.
    WHAT IT DOES:per ogni campo della dataclass legge PREFISSO_CAMPO e converte il tipo
                (bool: "1/true/yes").
    WATCH OUT:  in progetti veri: pydantic-settings.
    """
    valori = {}
    for nome, campo in Impostazioni.__dataclass_fields__.items():
        grezzo = os.environ.get(prefisso + nome.upper())
        if grezzo is None:
            continue
        valori[nome] = grezzo.lower() in ("1", "true", "yes") if campo.type in (bool, "bool") else \
            (int(grezzo) if campo.type in (int, "int") else grezzo)
    return Impostazioni(**valori)


# =============================================================================
# DEMO
# =============================================================================
if __name__ == "__main__":
    base = Path(tempfile.mkdtemp())
    (base / "nota.txt").write_text("ciao\nmondo\n", encoding="utf-8")
    print("leggi_testo:", repr(leggi_testo(base / "nota.txt")))
    print("leggi_json mancante:", leggi_json(base / "manca.json", default={}))
    scrivi_json_atomico(base / "conf" / "stato.json", {"quando": datetime(2026, 12, 1), "tag": {"a"}})
    print("scrivi_json_atomico ->", leggi_json(base / "conf" / "stato.json"))
    scrivi_csv(base / "u.csv", [{"nome": "ann", "eta": 31}, {"nome": "bob", "eta": 25}])
    print("leggi_csv:", list(leggi_csv(base / "u.csv", {"eta": int})))
    aggiungi_riga_log(base / "log.jsonl", {"evento": "login"})
    aggiungi_riga_log(base / "log.jsonl", {"evento": "logout"})
    print("aggiungi_riga_log:", (base / "log.jsonl").read_text().count("\n"), "righe")
    print("trova_file:", [p.name for p in trova_file(base, "*.*")])
    print("hash_file:", hash_file(base / "nota.txt")[:16])
    print("elabora_file_in_parallelo:", elabora_file_in_parallelo(trova_file(base, "*.txt")))
    os.environ["APP_PORTA"], os.environ["APP_DEBUG"] = "9000", "true"
    print("config_da_ambiente:", config_da_ambiente())
    print("scrivi_jsonl_streaming:", scrivi_jsonl_streaming(base / "out.jsonl", ({"i": i} for i in range(1000))), "righe")
    with LockFile(base / "job.lock"):
        try:
            with LockFile(base / "job.lock"):
                pass
        except RuntimeError as e:
            print("LockFile:", e.args[0].split("/")[-1])
