"""
RICETTE CACHE - memoizzare, limitare, far scadere, evitare chiamate doppie
===========================================================================
Trova il tuo caso nella tabella, vai alla funzione: sotto la firma trovi
USA QUANDO / COSA FA / ATTENZIONE. Demo: `python 11_caching/00_recipes_caching.py`

<!-- INDEX -->
INDEX (use case -> function)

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

3. ALTRI CASI TIPICI

  - chiave_cache()                         costruire la chiave di cache per chiamate con molti parametri (utente/tenant, modello, prompt, temperatura, lingua...).
  - Repo                                   devi mettere in cache il risultato di un METODO (per istanza).
  - CacheConNegativi                       molte richieste per chiavi che NON esistono (utente inesistente) martellano il DB a ogni miss.
  - invalida_prefisso()                    un dato cambia e devi togliere dalla cache tutte le voci collegate (es. tutte le chiavi "utente:42:*").
  - cache_async_ttl()                      memoizzare una funzione ASYNC (lru_cache non funziona: cacherebbe la coroutine) con scadenza e senza chiamate doppie concorrenti.
  - cache_su_disco()                       risultati costosi da conservare tra un'esecuzione e l'altra (embedding, risposte API in sviluppo).
<!-- /INDEX -->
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
    USE WHEN:   funzione PURA (stesso input -> stesso output) chiamata spesso
                con gli stessi argomenti, pochi input distinti (ricorsione, DP).
    WHAT IT DOES:functools.cache (= lru_cache(maxsize=None)): memo illimitata.
    WATCH OUT:  cresce senza limiti; argomenti hashable; non usare su metodi
                (trattiene self) né su funzioni async (cacherebbe la coroutine).
    """
    return n if n < 2 else fibonacci(n - 1) + fibonacci(n - 2)


@functools.lru_cache(maxsize=256)
def configurazione(nome: str) -> dict:
    """
    USE WHEN:   memoizzare ma con un numero MASSIMO di elementi.
    WHAT IT DOES:lru_cache(maxsize=N): quando è piena butta il meno usato di recente;
                .cache_info() per hit/miss, .cache_clear() per svuotare.
    WATCH OUT:  limita il NUMERO di voci, non i byte. Thread-safe per l'uso base.
    """
    time.sleep(0.05)
    return {"nome": nome}


class LRUCache:
    """
    USE WHEN:   ti chiedono di implementare una LRU cache "a mano" (classico da colloquio)
                o ti serve get/put espliciti.
    WHAT IT DOES:OrderedDict: get sposta in fondo (move_to_end = usato ora);
                put oltre capacità toglie il primo (popitem(last=False)). O(1).
    WATCH OUT:  non thread-safe: aggiungi un lock se più thread la usano.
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
    USE WHEN:   i dati diventano vecchi dopo un po' (prezzi, token, profili):
                serve scadenza + capacità massima, usata da più thread.
    WHAT IT DOES:LRU + scadenza per voce (timestamp monotonic) + lock.
    WATCH OUT:  scadenza "pigra" (controllata alla lettura). Libreria: cachetools.TTLCache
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
    USE WHEN:   vuoi un decoratore @cache_con_ttl(60) su una funzione.
    WHAT IT DOES:usa TTLCache con chiave = (args, kwargs ordinati).
    WATCH OUT:  chiavi hashable; aggiungi utente/tenant alla chiave se i dati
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
    USE WHEN:   alla scadenza della cache arrivano 100 richieste per la stessa
                chiave e partono 100 chiamate costose (cache stampede).
    WHAT IT DOES:il primo thread per chiave esegue la chiamata; gli altri aspettano
                lo stesso Future e ricevono lo stesso risultato (o errore).
    WATCH OUT:  rimuovi la chiave a fine chiamata, anche in caso di errore.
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
    USE WHEN:   lo schema completo "cache-aside" thread-safe: leggi dalla cache,
                se manca carica UNA volta sola e salva.
    WHAT IT DOES:TTLCache.get -> se miss SingleFlight.esegui(carica) -> put.
    WATCH OUT:  questo è il pattern da scrivere se chiedono "cache per chiamate LLM/API".
    """
    mancante = object()
    v = cache.get(chiave, mancante)
    if v is mancante:
        v = sf.esegui(chiave, carica)
        cache.put(chiave, v)
    return v


class SingleFlightAsync:
    """
    USE WHEN:   lo stesso problema di stampede ma in codice asyncio.
    WHAT IT DOES:dict chiave -> Task; gli altri fanno await dello stesso Task
                (asyncio.shield: se un chiamante viene cancellato, il lavoro continua).
    WATCH OUT:  nessun await tra il controllo e l'inserimento nel dict.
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
# 3. ALTRI CASI TIPICI
# =============================================================================
def chiave_cache(*parti: Any, **parametri: Any) -> str:
    """
    USE WHEN:   costruire la chiave di cache per chiamate con molti parametri
                (utente/tenant, modello, prompt, temperatura, lingua...).
    WHAT IT DOES:JSON con chiavi ordinate -> sha256: stessa richiesta = stessa chiave,
                lunghezza fissa.
    WATCH OUT:  includi TUTTO ciò che cambia il risultato (tenant e permessi
                compresi) o rischi di mostrare dati di un utente a un altro.
    """
    import hashlib
    import json
    grezzo = json.dumps({"p": parti, "k": parametri}, sort_keys=True, default=str)
    return hashlib.sha256(grezzo.encode()).hexdigest()


class Repo:
    """
    USE WHEN:   devi mettere in cache il risultato di un METODO (per istanza).
    WHAT IT DOES:@functools.cached_property per attributi costosi senza argomenti;
                un dict self._cache per metodi con argomenti (vedi cerca()).
    WATCH OUT:  @lru_cache sui metodi tiene vive le istanze (self nella chiave):
                memory leak.
    """

    def __init__(self, nome: str) -> None:
        self.nome = nome
        self._cache: dict = {}

    @functools.cached_property
    def statistiche(self) -> dict:
        """
        USE WHEN:   un attributo costoso da calcolare, una volta per ISTANZA.
        WHAT IT DOES:functools.cached_property: calcolato al primo accesso, poi salvato
                    nell'istanza.
        WATCH OUT:  non usare @lru_cache sui metodi: tiene vive le istanze (self è
                    nella chiave) -> memory leak. Per metodi con argomenti usa un dict
                    nell'istanza (vedi cerca()).
        """
        time.sleep(0.05)
        return {"righe": 42}

    def cerca(self, q: str) -> str:
        if q not in self._cache:              # cache per istanza, muore con l'oggetto
            self._cache[q] = f"{self.nome}:{q}"
        return self._cache[q]


class CacheConNegativi(TTLCache):
    """
    USE WHEN:   molte richieste per chiavi che NON esistono (utente inesistente)
                martellano il DB a ogni miss.
    WHAT IT DOES:salva anche il "non trovato" (un sentinel) con TTL più breve.
    WATCH OUT:  TTL corto per i negativi: l'elemento potrebbe essere creato a breve.
    """
    NON_TROVATO = object()

    def __init__(self, capacita: int, ttl: float, ttl_negativi: float) -> None:
        super().__init__(capacita, ttl)
        self.negativi = TTLCache(capacita, ttl_negativi)

    def get_or_load(self, k, carica: Callable[[], Any]) -> Any:
        if (v := self.get(k)) is not None:
            return v
        if self.negativi.get(k) is self.NON_TROVATO:
            return None
        v = carica()
        if v is None:
            self.negativi.put(k, self.NON_TROVATO)
        else:
            self.put(k, v)
        return v


def invalida_prefisso(cache: TTLCache, prefisso: str) -> int:
    """
    USE WHEN:   un dato cambia e devi togliere dalla cache tutte le voci collegate
                (es. tutte le chiavi "utente:42:*").
    WHAT IT DOES:rimuove le chiavi stringa che iniziano con il prefisso; restituisce quante.
    WATCH OUT:  O(n) sulle chiavi; con Redis usa SCAN + DEL o tag/versioni nella chiave.
                Alternativa: "versione" nella chiave (utente:42:v7) e incrementarla.
    """
    with cache.lock:
        da_togliere = [k for k in cache.dati if isinstance(k, str) and k.startswith(prefisso)]
        for k in da_togliere:
            del cache.dati[k]
    return len(da_togliere)


def cache_async_ttl(ttl: float):
    """
    USE WHEN:   memoizzare una funzione ASYNC (lru_cache non funziona: cacherebbe
                la coroutine) con scadenza e senza chiamate doppie concorrenti.
    WHAT IT DOES:dict chiave -> (scadenza, Task): le richieste concorrenti aspettano
                lo stesso Task; dopo il TTL si ricalcola; i Task falliti vengono rimossi.
    WATCH OUT:  vive in un solo event loop.
    """
    def deco(fn):
        voci: dict = {}

        @functools.wraps(fn)
        async def wrapper(*args):
            ora = time.monotonic()
            voce = voci.get(args)
            if voce is None or voce[0] < ora:
                task = asyncio.ensure_future(fn(*args))
                voci[args] = (ora + ttl, task)
                task.add_done_callback(lambda t: voci.pop(args, None) if t.exception() else None)
            return await asyncio.shield(voci[args][1])
        return wrapper
    return deco


def cache_su_disco(path: str, chiave: str, calcola: Callable[[], Any]) -> Any:
    """
    USE WHEN:   risultati costosi da conservare tra un'esecuzione e l'altra
                (embedding, risposte API in sviluppo).
    WHAT IT DOES:shelve (dict persistente su file, valori pickle): legge se c'è,
                altrimenti calcola e salva.
    WATCH OUT:  non thread/process-safe; per condividere tra processi usa SQLite o Redis.
    """
    import shelve
    with shelve.open(path) as db:
        if chiave not in db:
            db[chiave] = calcola()
        return db[chiave]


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

    print("chiave_cache:", chiave_cache("tenant-a", "riassumi", modello="m1", temperatura=0)[:16],
          "== stessa?", chiave_cache("tenant-a", "riassumi", temperatura=0, modello="m1") ==
          chiave_cache("tenant-a", "riassumi", modello="m1", temperatura=0))
    r = Repo("r1")
    inizio = time.perf_counter()
    r.statistiche; r.statistiche
    print(f"cached_property: 2 accessi in {time.perf_counter() - inizio:.2f}s, cerca: {r.cerca('x')}")
    n["c"] = 0

    def utente_inesistente():
        n["c"] += 1
        return None
    cn = CacheConNegativi(10, 60, 1)
    [cn.get_or_load("utente:999", utente_inesistente) for _ in range(5)]
    print("CacheConNegativi: 5 richieste per chiave inesistente ->", n["c"], "query al DB")
    tc2 = TTLCache(10, 60)
    for k in ("utente:42:profilo", "utente:42:ordini", "utente:7:profilo"):
        tc2.put(k, 1)
    print("invalida_prefisso:", invalida_prefisso(tc2, "utente:42:"), "rimosse, restano", list(tc2.dati))

    async def demo_cache_async():
        conta = {"n": 0}

        @cache_async_ttl(ttl=0.1)
        async def meteo(citta: str) -> str:
            conta["n"] += 1
            await asyncio.sleep(0.05)
            return f"sole a {citta}"
        await asyncio.gather(*(meteo("Roma") for _ in range(10)))
        await meteo("Roma")
        await asyncio.sleep(0.15)
        await meteo("Roma")
        return conta["n"]
    print("cache_async_ttl: 12 chiamate (1 dopo TTL) ->", asyncio.run(demo_cache_async()), "reali")
    import tempfile
    import os
    db_path = os.path.join(tempfile.mkdtemp(), "cache")
    cache_su_disco(db_path, "k", lambda: "calcolato")
    print("cache_su_disco:", cache_su_disco(db_path, "k", lambda: "NON ricalcolato"))
