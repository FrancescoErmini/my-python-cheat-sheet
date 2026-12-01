"""
ESERCIZIO 9 - Cache: evitare chiamate lente ripetute
======================================================
`profilo(user_id)` è lenta (0.2s). Molte richieste chiedono gli stessi utenti.

PARTE 1 - dict come cache (3')
PARTE 2 - functools.lru_cache (3')
    cache_info(); perché non usarla su metodi o funzioni async?
PARTE 3 - LRU fatta a mano con OrderedDict, capacità massima (7')
PARTE 4 - TTL: i dati scadono dopo N secondi (5')
PARTE 5 - Thread-safe (5')
    10 thread chiedono lo stesso utente: quante chiamate reali?
PARTE 6 - Cache stampede: singleflight con thread (7')
    Una sola chiamata reale per chiave anche se 10 thread arrivano insieme.
PARTE 7 - Singleflight con asyncio (5')

KEYWORDS: cache, dict, lru_cache, LRU, OrderedDict, move_to_end, TTL, scadenza,
          thread-safe cache, cache stampede, singleflight, Future, asyncio.Task
"""
import asyncio
import threading
import time
from collections import OrderedDict
from concurrent.futures import Future, ThreadPoolExecutor
from functools import lru_cache

chiamate = 0
lock_chiamate = threading.Lock()


def profilo(user_id: int) -> dict:
    global chiamate
    with lock_chiamate:
        chiamate += 1
    time.sleep(0.2)
    return {"id": user_id, "nome": f"utente{user_id}"}


RICHIESTE = [1, 2, 1, 3, 1, 2, 4, 1]


def misura(nome: str, fn) -> None:
    global chiamate
    chiamate = 0
    inizio = time.perf_counter()
    fn()
    print(f"{nome}: {chiamate} chiamate reali in {time.perf_counter() - inizio:.2f}s")


# PARTE 1 - semplice; ma cresce all'infinito e i dati non scadono mai
cache_dict: dict[int, dict] = {}


def profilo_dict(uid: int) -> dict:
    if uid not in cache_dict:
        cache_dict[uid] = profilo(uid)
    return cache_dict[uid]


# PARTE 2 - lru_cache: argomenti hashable; su un metodo trattiene `self`;
# su una funzione async metterebbe in cache la COROUTINE (riusabile una volta sola).
@lru_cache(maxsize=2)
def profilo_lru(uid: int) -> dict:
    return profilo(uid)


# PARTE 3 - LRU: OrderedDict ricorda l'ordine; move_to_end = "usato ora";
# popitem(last=False) toglie il meno recente.
class LRU:
    def __init__(self, capacita: int) -> None:
        self.capacita = capacita
        self.dati: OrderedDict[int, dict] = OrderedDict()

    def get(self, k):
        if k not in self.dati:
            return None
        self.dati.move_to_end(k)
        return self.dati[k]

    def put(self, k, v) -> None:
        self.dati[k] = v
        self.dati.move_to_end(k)
        if len(self.dati) > self.capacita:
            self.dati.popitem(last=False)


# PARTE 4 + 5 - TTL + LRU + lock
class CacheTTL:
    def __init__(self, capacita: int, ttl: float) -> None:
        self.capacita, self.ttl = capacita, ttl
        self.dati: OrderedDict[int, tuple[float, dict]] = OrderedDict()
        self.lock = threading.Lock()

    def get(self, k):
        with self.lock:
            voce = self.dati.get(k)
            if voce is None:
                return None
            scadenza, v = voce
            if time.monotonic() > scadenza:       # scaduto: lo tolgo
                del self.dati[k]
                return None
            self.dati.move_to_end(k)
            return v

    def put(self, k, v) -> None:
        with self.lock:
            self.dati[k] = (time.monotonic() + self.ttl, v)
            self.dati.move_to_end(k)
            while len(self.dati) > self.capacita:
                self.dati.popitem(last=False)


def con_cache(cache: CacheTTL, uid: int) -> dict:
    v = cache.get(uid)
    if v is None:                     # NB: due thread possono arrivare qui insieme
        v = profilo(uid)              # -> chiamate doppie (cache stampede)
        cache.put(uid, v)
    return v


# PARTE 6 - singleflight: il primo thread per una chiave fa la chiamata,
# gli altri aspettano lo stesso Future.
class SingleFlight:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.in_volo: dict[int, Future] = {}

    def esegui(self, k, fn):
        with self.lock:
            fut = self.in_volo.get(k)
            leader = fut is None
            if leader:
                fut = Future()
                self.in_volo[k] = fut
        if leader:
            try:
                fut.set_result(fn())
            except Exception as e:
                fut.set_exception(e)
            finally:
                with self.lock:
                    del self.in_volo[k]
        return fut.result()


# PARTE 7 - asyncio: basta un dict chiave -> Task (nessun await tra controllo e inserimento)
async def profilo_async(uid: int) -> dict:
    global chiamate
    chiamate += 1
    await asyncio.sleep(0.2)
    return {"id": uid}


in_volo_async: dict[int, asyncio.Task] = {}


async def profilo_singleflight(uid: int) -> dict:
    if uid not in in_volo_async:
        task = asyncio.create_task(profilo_async(uid))
        in_volo_async[uid] = task
        task.add_done_callback(lambda _: in_volo_async.pop(uid, None))
    return await in_volo_async[uid]


if __name__ == "__main__":
    misura("PARTE 1 dict     ", lambda: [profilo_dict(u) for u in RICHIESTE])
    misura("PARTE 2 lru(2)   ", lambda: [profilo_lru(u) for u in RICHIESTE])
    print("   ", profilo_lru.cache_info())

    lru = LRU(2)
    lru.put(1, "a"); lru.put(2, "b"); lru.get(1); lru.put(3, "c")
    print("PARTE 3 LRU dopo put(3): chiavi", list(lru.dati), "(2 rimossa: meno recente)")

    c = CacheTTL(capacita=10, ttl=0.3)
    misura("PARTE 4 TTL prima ", lambda: [con_cache(c, u) for u in (1, 1, 2)])
    time.sleep(0.35)
    misura("PARTE 4 TTL scaduta", lambda: [con_cache(c, u) for u in (1, 2)])

    c = CacheTTL(capacita=10, ttl=10)
    with ThreadPoolExecutor(10) as pool:
        misura("PARTE 5 10 thread, solo cache (stampede)", lambda: list(pool.map(lambda _: con_cache(c, 7), range(10))))
        sf, c2 = SingleFlight(), CacheTTL(10, 10)

        def con_singleflight(uid: int) -> dict:
            v = c2.get(uid)
            if v is None:
                v = sf.esegui(uid, lambda: profilo(uid))
                c2.put(uid, v)
            return v
        misura("PARTE 6 10 thread + singleflight     ", lambda: list(pool.map(lambda _: con_singleflight(7), range(10))))

    async def main():
        await asyncio.gather(*(profilo_singleflight(9) for _ in range(10)))
    misura("PARTE 7 asyncio singleflight         ", lambda: asyncio.run(main()))
