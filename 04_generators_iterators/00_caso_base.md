# Generatori: il caso base

Parti da qui. Quando hai capito questo, passa a [`00_ricette_generatori.py`](00_ricette_generatori.py).

## 1. L'idea: il nastro del sushi

- Una **lista** è un vassoio con tutti i 1.000 piatti già pronti: occupa un tavolo enorme (la memoria).
- Un **generatore** è il **nastro del sushi**: il cuoco prepara **un piatto alla volta**, solo quando qualcuno lo prende. Sul nastro c'è sempre poco.
- Il cuoco, dopo aver messo un piatto, **si ferma e si ricorda dov'era** (`yield`). Quando prendi il piatto successivo, riprende da lì.
- Quando i piatti finiscono, il nastro si ferma. E non si riavvolge: un generatore si usa **una volta sola**.

Si usa per dati **grandi** o **infiniti**: file da 20 GB, stream, pagine di un'API.

## 2. Le operazioni

```python
def numeri():
    yield 1        # "metti un piatto sul nastro e fermati qui"
    yield 2

g = numeri()       # NON esegue niente: crea il nastro
next(g)            # 1  -> esegue fino al primo yield
for x in g:        # 2  -> il for chiama next() finché il generatore finisce
    print(x)

quadrati = (x * x for x in range(10))   # generator expression: come una list comprehension ma lazy
```

## 3. Lo scheletro, sempre lo stesso

```python
import json
import tempfile
from pathlib import Path


# ---- SORGENTE: legge un record alla volta (mai tutto il file in memoria)
def leggi_record(path):
    with path.open(encoding="utf-8") as f:
        for riga in f:                       # anche il file si legge riga per riga
            yield json.loads(riga)           # consegna UN record e si ferma qui


# ---- TRASFORMAZIONE: prende un generatore, restituisce un generatore
def solo_italia(records):
    for r in records:
        if r["paese"] == "IT":
            yield r


# ---- USO: la pipeline si consuma con un for (o sum, max, ...)
path = Path(tempfile.mkdtemp()) / "ordini.jsonl"
path.write_text("\n".join(json.dumps({"id": i, "paese": "IT" if i % 2 else "FR", "euro": i})
                          for i in range(10)), encoding="utf-8")

totale = sum(r["euro"] for r in solo_italia(leggi_record(path)))
print(totale)            # 25  (1 + 3 + 5 + 7 + 9)
```

Le parti sono sempre tre: una **sorgente** che fa `yield`, zero o più **trasformazioni** che prendono e restituiscono generatori, e un **consumatore** finale (`for`, `sum`, `list`...).

## 4. Cosa succede, passo per passo

1. `leggi_record(path)` e `solo_italia(...)` **non leggono niente**: creano solo i generatori.
2. `sum` chiede il primo elemento a `solo_italia`, che lo chiede a `leggi_record`.
3. `leggi_record` legge **una riga**, la trasforma in dict, fa `yield` e si ferma.
4. `solo_italia` guarda il record: se è FR lo scarta e ne chiede un altro; se è IT lo passa a `sum`.
5. Si ripete finché il file finisce. In memoria c'è sempre **un solo record**.

## Le 3 domande che di solito confondono

**"Che differenza c'è tra `yield` e `return`?"** `return` termina la funzione e restituisce un valore. `yield` consegna un valore e **mette in pausa** la funzione, ricordando variabili e posizione; riprende al prossimo `next()`.

**"Perché la seconda volta il mio generatore è vuoto?"** Perché si consuma una volta sola, come il nastro che non si riavvolge. Se ti serve due volte, ricrealo (richiama la funzione) o salvalo in una lista (se è piccolo).

**"Quando uso una lista invece?"** Quando i dati sono pochi, ti servono più volte, o ti serve `len()` / l'accesso per indice `[3]`.
