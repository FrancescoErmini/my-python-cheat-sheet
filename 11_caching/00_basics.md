# Cache: il caso base

Parti da qui. Quando hai capito questo, passa a [`00_recipes_caching.py`](00_recipes_caching.py).

## 1. L'idea: il post-it sul frigo

- Ti serve il numero della pizzeria. La prima volta lo **cerchi** su internet (lento).
- Lo scrivi su un **post-it** attaccato al frigo (la cache).
- Le volte dopo lo **leggi dal post-it** (velocissimo).
- Il frigo ha spazio per pochi post-it: quando è pieno **butti quello che usi meno** (LRU).
- Dopo un po' il numero può cambiare: il post-it ha una **data di scadenza** (TTL).

## 2. Le operazioni

```python
cache = {}
if chiave in cache:              # c'è il post-it? -> usa quello (HIT)
    return cache[chiave]
valore = calcolo_lento(chiave)   # no -> calcola (MISS)
cache[chiave] = valore           # e scrivi il post-it

from functools import lru_cache
@lru_cache(maxsize=128)          # tutto quanto sopra, già pronto, con limite di posti
def calcolo_lento(x): ...
```

## 3. Lo scheletro, sempre lo stesso

```python
import time
from functools import lru_cache

# ---- MODO 1: a mano con un dict (lo schema "cache-aside")
cache = {}


def profilo(user_id):
    if user_id in cache:                       # 1. HIT: già calcolato
        return cache[user_id]
    time.sleep(0.2)                            # 2. MISS: lavoro lento (DB, API)
    valore = {"id": user_id, "nome": f"utente{user_id}"}
    cache[user_id] = valore                    # 3. salva per la prossima volta
    return valore


# ---- MODO 2: lo stesso con lru_cache (e con un limite di elementi)
@lru_cache(maxsize=100)
def profilo_lru(user_id):
    time.sleep(0.2)
    return {"id": user_id, "nome": f"utente{user_id}"}


inizio = time.perf_counter()
for uid in [1, 2, 1, 1, 2, 3]:
    profilo(uid)
print(f"dict: {time.perf_counter() - inizio:.1f}s")      # ~0.6s (3 miss), non 1.2s

inizio = time.perf_counter()
for uid in [1, 2, 1, 1, 2, 3]:
    profilo_lru(uid)
print(f"lru:  {time.perf_counter() - inizio:.1f}s")      # ~0.6s
print(profilo_lru.cache_info())   # hits=3, misses=3
```

## 4. Cosa succede, passo per passo

1. `profilo(1)`: 1 non è nel dict (miss) → aspetta 0.2s → salva → restituisce.
2. `profilo(2)`: miss → 0.2s.
3. `profilo(1)` di nuovo: è nel dict (hit) → restituisce subito.
4. Altri due hit (1 e 2), poi `profilo(3)`: miss → 0.2s.
5. Totale: 3 calcoli lenti invece di 6. `lru_cache` fa lo stesso e tiene il conto in `cache_info()`.

## Le 3 domande che di solito confondono

**"LRU o TTL?"** LRU limita **quanti** elementi tieni (butta il meno usato di recente). TTL limita **per quanto tempo** (i dati scadono). Spesso si usano insieme (vedi `TTLCache` nelle ricette).

**"Cosa metto nella chiave?"** Tutto ciò che cambia il risultato: parametri, utente/tenant, lingua, versione. Se dimentichi l'utente nella chiave, rischi di mostrare i dati di un utente a un altro.

**"Se 100 richieste uguali arrivano insieme e la cache è vuota?"** Tutte vedono il miss e fanno 100 chiamate lente (cache stampede). La soluzione è far fare la chiamata a **una sola** e far aspettare le altre: singleflight (vedi `SingleFlight` e `get_or_load` nelle ricette).
