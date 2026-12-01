# File e I/O: il caso base

Parti da qui. Quando hai capito questo, passa a [`00_recipes_files.py`](00_recipes_files.py).

## 1. L'idea: il quaderno in biblioteca

- Prendi un **quaderno** dallo scaffale (`open`), indicando se vuoi **leggerlo** (`"r"`), **riscriverlo da capo** (`"w"`) o **aggiungere in fondo** (`"a"`).
- Leggi o scrivi.
- Lo **rimetti a posto** (`close`). Il `with` lo rimette a posto da solo, anche se ti cade la penna (errore).
- Il quaderno è scritto in una certa **lingua/alfabeto** (l'encoding): dichiarala sempre, `utf-8`.
- Un quaderno di 10.000 pagine non lo leggi tutto d'un fiato: lo leggi **una pagina alla volta** (riga per riga).

## 2. Le operazioni

```python
from pathlib import Path

p = Path("cartella") / "dati.txt"                # percorsi con pathlib (funziona su ogni OS)
with p.open("w", encoding="utf-8") as f:          # "r" leggi, "w" sovrascrivi, "a" aggiungi
    f.write("ciao\n")
with p.open(encoding="utf-8") as f:
    for riga in f:                               # riga per riga: poca memoria
        print(riga.rstrip("\n"))

import json
json.dump(dati, f)                               # oggetto Python -> file JSON
dati = json.load(f)                              # file JSON -> oggetto Python
```

## 3. Lo scheletro, sempre lo stesso

```python
import json
import tempfile
from pathlib import Path

cartella = Path(tempfile.mkdtemp())              # nel tuo codice: Path("dati")
cartella.mkdir(parents=True, exist_ok=True)      # crea la cartella se non c'è

# ---- TESTO: scrivi e leggi riga per riga
testo = cartella / "note.txt"
with testo.open("w", encoding="utf-8") as f:
    f.write("prima riga\n")
    f.write("seconda riga\n")

with testo.open(encoding="utf-8") as f:
    for numero, riga in enumerate(f, 1):
        print(numero, riga.rstrip("\n"))

# ---- JSON: salva e ricarica strutture Python
config = {"host": "localhost", "porta": 8080, "debug": True}
file_json = cartella / "config.json"
with file_json.open("w", encoding="utf-8") as f:
    json.dump(config, f, indent=2)

with file_json.open(encoding="utf-8") as f:
    caricato = json.load(f)
print(caricato["porta"])                           # 8080

# ---- gestire il file mancante
try:
    with (cartella / "non_esiste.json").open(encoding="utf-8") as f:
        json.load(f)
except FileNotFoundError:
    print("file mancante: uso i valori di default")
```

## 4. Cosa succede, passo per passo

1. `Path(...) / "note.txt"` costruisce il percorso (senza toccare il disco).
2. `open("w")` crea il file (o lo **svuota** se esiste); `write` scrive; all'uscita dal `with` il file viene chiuso e salvato.
3. `open()` senza modalità legge; il `for` restituisce **una riga alla volta**, con `\n` in fondo (per questo `rstrip`).
4. `json.dump` trasforma il dict in testo JSON nel file; `json.load` fa il contrario.
5. Aprire un file che non c'è solleva `FileNotFoundError`: lo gestisci con try/except.

## Le 3 domande che di solito confondono

**"`json.load` o `json.loads`?"** `load`/`dump` lavorano su un **file** aperto; `loads`/`dumps` (con la "s" di *string*) lavorano su una **stringa**.

**"Perché `encoding="utf-8"` ogni volta?"** Senza, Python usa l'encoding del sistema operativo (su Windows spesso non è UTF-8) e le lettere accentate si rompono.

**"Come leggo un file enorme?"** Mai `f.read()` o `f.readlines()`: caricano tutto in memoria. Usa `for riga in f:` (riga per riga) o un generatore (vedi `04_generators_iterators`).
