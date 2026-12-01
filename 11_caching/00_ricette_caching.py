"""
RICETTE CACHE - memoizzare, limitare, far scadere, evitare chiamate doppie
===========================================================================
Trova il tuo caso nella tabella, vai alla funzione: sotto la firma trovi
USA QUANDO / COSA FA / ATTENZIONE. Demo: `python 11_caching/00_ricette_caching.py`

<!-- INDICE -->
INDICE (caso d'uso -> funzione)

1. CACHE SEMPLICI

  - fibonacci()                            funzione PURA (stesso input -> stesso output) chiamata spesso con gli stessi argomenti, pochi input distinti (ricorsione, DP).
  - configurazione()                       memoizzare ma con un numero MASSIMO di elementi.
  - LRUCache                               ti chiedono di implementare una LRU cache "a mano" (classico da colloquio) o ti serve get/put espliciti.
  - TTLCache                               i dati diventano vecchi dopo un po' (prezzi, token, profili): serve scadenza + capacità massima, usata da più thread.
  - cache_con_ttl()                        vuoi un decoratore @cache_con_ttl(60) su una funzione.

2. CACHE STAMPEDE: TANTE RICHIESTE UGUALI INSIEME

  - SingleFlight                           alla scadenza della cache arrivano 100 richieste per la stessa chiave e partono 100 chiamate costose (cache stampede).
  - get_or_load()                          lo schema completo "cache-aside" thread-safe: leggi dalla cache, se manca carica UNA volta sola e salva.
  - SingleFlightAsync                      lo stesso problema di stampede ma in codice asyncio.
<!-- /INDICE -->
"""
import asyncio
import functools
import threading
import time
from collections import OrderedDict
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from typing import Any


# =============================================================================
# 1. CACHE SEMPLICI
# =============================================================================
@functools.cache
def fibonacci(n: int) -> int:
    """
    USA QUANDO: funzione PURA (stesso input -> stesso output) chiamata spesso
                con gli stessi argomenti, pochi input distinti (ricorsione, DP).
    COSA FA:    functools.cache (= lru_cache(maxsize=None)): memo illimitata.
    ATTENZIONE: cresce senza limiti; argomenti hashable; non usare su metodi
                (trattiene self) né su funzioni async (cacherebbe la coroutine).
    """
    return n if n < 2 else fibonacci(n - 1) + fibonacci(n - 2)


@functools.lru_cache(maxsize=256)
def configurazione(nome: str) -> dict:
    """
    USA QUANDO: memoizzare ma con un numero MASSIMO di elementi.
    COSA FA:    lru_cache(maxsize=N): quando è piena butta il meno usato di recente;
                .cache_info() per hit/miss, .cache_clear() per svuotare.
    ATTENZIONE: limita il NUMERO di voci, non i byte. Thread-safe per l'uso base.
    """
    time.sleep(0.05)
    return {"nome": nome}


class LRUCache:
    """
    USA QUANDO: ti chiedono di implementare una LRU cache "a mano" (classico da colloquio)
                o ti serve get/put espliciti.
    COSA FA:    OrderedDict: get sposta in fondo (move_to_end = usato ora);
                put oltre capacità toglie il primo (popitem(last=False)). O(1).
    ATTENZIONE: non thread-safe: aggiungi un lock se più thread la usano.
    """

    def __init__(self, capacita: int) -> None:
        self.capacita = capacita
        self.dati: OrderedDict = OrderedDict()

    def get(self, k, default=None):
        if k not in self.dati:
            return default
        self.dati.move_to_end(k)
        return self.dati[k]

    def put(self, k, v) -> None:
        self.dati[k] = v
        self.dati.move_to_end(k)
        if len(self.dati) > self.capacita:
            self.dati.popitem(last=False)


class TTLCache:
    """
    USA QUANDO: i dati diventano vecchi dopo un po' (prezzi, token, profili):
                serve scadenza + capacità massima, usata da più thread.
    COSA FA:    LRU + scadenza per voce (timestamp monotonic) + lock.
    ATTENZIONE: scadenza "pigra" (controllata alla lettura). Libreria: cachetools.TTLCache
                (non thread-safe da sola).
    """

    def __init__(self, capacita: int, ttl: float) -> None:
        self.capacita, self.ttl = capacita, ttl
        self.dati: OrderedDict = OrderedDict()
        self.lock = threading.Lock()

    def get(self, k, default=None):
        with self.lock:
            voce = self.dati.get(k)
            if voce is None:
                return default
            scade, v = voce
            if time.monotonic() >= scade:
                del self.dati[k]
                return default
            self.dati.move_to_end(k)
            return v

    def put(self, k, v) -> None:
        with self.lock:
            self.dati[k] = (time.monotonic() + self.ttl, v)
            self.dati.move_to_end(k)
            while len(self.dati) > self.capacita:
                self.dati.popitem(last=False)


def cache_con_ttl(ttl: float, maxsize: int = 128):
    """
    USA QUANDO: vuoi un decoratore @cache_con_ttl(60) su una funzione.
    COSA FA:    usa TTLCache con chiave = (args, kwargs ordinati).
    ATTENZIONE: chiavi hashable; aggiungi utente/tenant alla chiave se i dati
                dipendono da chi chiama.
    """
    def deco(fn):
        c = TTLCache(maxsize, ttl)
        mancante = object()

        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            k = (args, tuple(sorted(kwargs.items())))
            v = c.get(k, mancante)
            if v is mancante:
                v = fn(*args, **kwargs)
                c.put(k, v)
            return v
        wrapper.cache = c
        return wrapper
    return deco


# =============================================================================
# 2. CACHE STAMPEDE: TANTE RICHIESTE UGUALI INSIEME
# =============================================================================
class SingleFlight:
    """
    USA QUANDO: alla scadenza della cache arrivano 100 richieste per la stessa
                chiave e partono 100 chiamate costose (cache stampede).
    COSA FA:    il primo thread per chiave esegue la chiamata; gli altri aspettano
                lo stesso Future e ricevono lo stesso risultato (o errore).
    ATTENZIONE: rimuovi la chiave a fine chiamata, anche in caso di errore.
                Tra più processi/pod serve un lock distribuito (Redis SET NX).
    """

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.in_volo: dict[Any, Future] = {}

    def esegui(self, chiave, fn: Callable[[], Any]) -> Any:
        with self.lock:
            fut = self.in_volo.get(chiave)
            leader = fut is None
            if leader:
                fut = self.in_volo[chiave] = Future()
        if leader:
            try:
                fut.set_result(fn())
            except Exception as e:
                fut.set_exception(e)
            finally:
                with self.lock:
                    del self.in_volo[chiave]
        return fut.result()


def get_or_load(cache: TTLCache, sf: SingleFlight, chiave, carica: Callable[[], Any]) -> Any:
    """
    USA QUANDO: lo schema completo "cache-aside" thread-safe: leggi dalla cache,
                se manca carica UNA volta sola e salva.
    COSA FA:    TTLCache.get -> se miss SingleFlight.esegui(carica) -> put.
    ATTENZIONE: questo è il pattern da scrivere se chiedono "cache per chiamate LLM/API".
    """
    mancante = object()
    v = cache.get(chiave, mancante)
    if v is mancante:
        v = sf.esegui(chiave, carica)
        cache.put(chiave, v)
    return v


class SingleFlightAsync:
    """
    USA QUANDO: lo stesso problema di stampede ma in codice asyncio.
    COSA FA:    dict chiave -> Task; gli altri fanno await dello stesso Task
                (asyncio.shield: se un chiamante viene cancellato, il lavoro continua).
    ATTENZIONE: nessun await tra il controllo e l'inserimento nel dict.
    """

    def __init__(self) -> None:
        self.in_volo: dict[Any, asyncio.Task] = {}

    async def esegui(self, chiave, fn: Callable[[], Any]) -> Any:
        if chiave not in self.in_volo:
            task = asyncio.create_task(fn())
            self.in_volo[chiave] = task
            task.add_done_callback(lambda _: self.in_volo.pop(chiave, None))
        return await asyncio.shield(self.in_volo[chiave])


# =============================================================================
# DEMO
# =============================================================================
if __name__ == "__main__":
    inizio = time.perf_counter()
    print(f"fibonacci(200) = {str(fibonacci(200))[:15]}... in {time.perf_counter() - inizio:.4f}s")
    [configurazione(n) for n in ("a", "b", "a", "a")]
    print("lru_cache:", configurazione.cache_info())
    lru = LRUCache(2)
    lru.put("a", 1); lru.put("b", 2); lru.get("a"); lru.put("c", 3)
    print("LRUCache chiavi:", list(lru.dati))
    tc = TTLCache(10, 0.1)
    tc.put("x", 1)
    print("TTLCache:", tc.get("x"), end=" -> ")
    time.sleep(0.12)
    print(tc.get("x", "scaduto"))

    n = {"c": 0}

    @cache_con_ttl(ttl=0.1)
    def prezzo(sku: str) -> float:
        n["c"] += 1
        return 9.99
    prezzo("a"); prezzo("a"); time.sleep(0.12); prezzo("a")
    print("cache_con_ttl: chiamate reali", n["c"])

    n["c"] = 0

    def lenta():
        n["c"] += 1
        time.sleep(0.1)
        return "v"
    cache, sf = TTLCache(100, 60), SingleFlight()
    with ThreadPoolExecutor(20) as pool:
        list(pool.map(lambda _: get_or_load(cache, sf, "k", lenta), range(20)))
    print("get_or_load: 20 thread ->", n["c"], "chiamata reale")

    async def demo_async():
        sfa, c = SingleFlightAsync(), {"n": 0}

        async def lenta_async():
            c["n"] += 1
            await asyncio.sleep(0.1)
            return "v"
        await asyncio.gather(*(sfa.esegui("k", lenta_async) for _ in range(20)))
        return c["n"]
    print("SingleFlightAsync: 20 coroutine ->", asyncio.run(demo_async()), "chiamata reale")
