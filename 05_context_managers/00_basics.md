# Context manager: il caso base

Parti da qui. Quando hai capito questo, passa a [`00_recipes_context_managers.py`](00_recipes_context_managers.py).

## 1. L'idea: la chiave del bagno al bar

- Al bar chiedi la **chiave del bagno** (apri la risorsa).
- La usi (il blocco di codice).
- La **restituisci sempre** al bancone, anche se ti è caduto il telefono nel lavandino (anche se c'è un errore).
- Il `with` è il barista che te la dà e se la riprende **in ogni caso**: tu non devi ricordarti di restituirla.

Si usa per tutto ciò che va **aperto e poi chiuso**: file, lock, connessioni al DB, transazioni.

## 2. Le operazioni

```python
with open("file.txt") as f:     # apre, mette il file in f
    dati = f.read()             # usi la risorsa
# qui il file è GIÀ chiuso, anche se dentro c'era un errore

# per scriverne uno tuo, il modo più rapido:
from contextlib import contextmanager

@contextmanager
def risorsa():
    # prima di yield = apertura
    yield valore
    # dopo yield = chiusura (mettila in finally!)
```

## 3. Lo scheletro, sempre lo stesso

```python
from contextlib import contextmanager


# ---- MODO 1: funzione con @contextmanager (il più usato)
@contextmanager
def connessione(nome):
    print(f"apro {nome}")             # 1. acquisisci
    conn = {"nome": nome}
    try:
        yield conn                    # 2. consegna la risorsa al blocco with
    finally:
        print(f"chiudo {nome}")       # 3. rilascia SEMPRE, anche con errore


# ---- MODO 2: classe con __enter__ / __exit__ (stessa cosa)
class Connessione:
    def __init__(self, nome):
        self.nome = nome

    def __enter__(self):              # = prima di yield
        print(f"apro {self.nome}")
        return self                   # questo finisce in "as c"

    def __exit__(self, tipo, errore, traceback):   # = finally
        print(f"chiudo {self.nome}")
        return False                  # False: l'errore (se c'è) prosegue


# ---- USO
with connessione("db") as c:
    print("uso", c["nome"])

try:
    with Connessione("db2") as c:
        raise ValueError("qualcosa va storto")
except ValueError:
    print("errore gestito, ma la connessione è stata chiusa lo stesso")
```

## 4. Cosa succede, passo per passo

1. `with connessione("db") as c:` esegue il codice **fino a `yield`**: stampa "apro db".
2. Il valore di `yield` finisce in `c`.
3. Python esegue il blocco del `with` ("uso db").
4. Uscendo dal blocco riprende **dopo `yield`**: il `finally` stampa "chiudo db".
5. Nel secondo esempio il blocco solleva un errore: Python chiama **comunque** `__exit__` (stampa "chiudo db2") e poi l'errore prosegue fino all'`except`.

## Le 3 domande che di solito confondono

**"Perché non basta chiamare `close()` alla fine?"** Perché se prima di `close()` c'è un errore, quella riga non viene mai eseguita e la risorsa resta aperta. `with` garantisce la chiusura.

**"Cosa restituisce `__exit__`?"** Se restituisce `True` l'errore viene **nascosto**; con `False` (o niente) l'errore prosegue. Quasi sempre vuoi `False`.

**"Perché ci vuole il `try/finally` attorno a `yield`?"** Se il blocco `with` solleva, l'errore "esce" dal punto di `yield`: senza `finally` il codice di chiusura verrebbe saltato.
