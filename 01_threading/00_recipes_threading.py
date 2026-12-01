"""
RICETTE THREADING - una funzione per ogni caso d'uso tipico
============================================================
Leggi la tabella, trova il tuo caso, vai alla funzione: sotto la firma
trovi USA QUANDO / COSA FA / ATTENZIONE. Ogni funzione è indipendente
e copiabile. Demo di tutte: `python 01_threading/00_recipes_threading.py`

I thread servono per lavoro I/O-bound (rete, disco, sleep). Per CPU-bound -> 02_multiprocessing.

<!-- INDEX -->
INDEX (use case -> function)

1. ESEGUIRE IN PARALLELO

  - parallelo_map()                        devi applicare la stessa funzione a tanti elementi e nessuno fallisce (o vuoi che il primo errore fermi tutto).
  - parallelo_ok_e_falliti()               alcune chiamate possono fallire e vuoi comunque TUTTI i risultati, con riusciti e falliti separati.
  - parallelo_con_progresso()              vuoi elaborare ogni risultato appena arriva (salvarlo, stampare l'avanzamento "7/20") invece di aspettare la fine.
  - parallelo_con_retry()                  chiamate in parallelo che possono fallire in modo TEMPORANEO (timeout, rete, 429) e vanno riprovate.
  - parallelo_con_timeout()                hai un tempo massimo TOTALE e vuoi i risultati arrivati entro quel tempo, scartando i lenti.
  - parallelo_stop_al_primo_errore()       se un elemento fallisce non ha senso continuare (fail-fast), es. validazione di un batch "tutto o niente".
  - primo_che_risponde()                   puoi chiedere la stessa cosa a più sorgenti (repliche, mirror, provider) e ti basta la PRIMA risposta valida (hedging / race).

2. STATO CONDIVISO TRA THREAD

  - ContatoreThreadSafe                    più thread incrementano un contatore globale (chiamate riuscite, errori, byte scaricati...).
  - conta_con_subtotali()                  il contatore condiviso è un collo di bottiglia (milioni di incrementi).
  - DizionarioThreadSafe                   più thread leggono/scrivono la stessa mappa e fanno "se non c'è, crealo" (check-then-act), es. cache, registro sessioni.
  - raccogli_risultati_da_thread()         usi threading.Thread "a mano" e devi raccogliere i risultati.
  - oggetto_per_thread()                   un oggetto NON è thread-safe (sessione HTTP, connessione sqlite, parser) e vuoi un'istanza separata per ogni thread.

3. CODE, WORKER, PRODUCER / CONSUMER

  - producer_consumer()                    gli elementi arrivano nel tempo (stream, file, altra coda) o sono troppi per creare un future ciascuno; vuoi N worker fissi.
  - pipeline_a_stadi()                     il lavoro ha più fasi (scarica -> elabora -> salva) e vuoi che le fasi lavorino in parallelo tra loro.
  - worker_in_background_fermabile()       serve un'attività periodica in background (heartbeat, flush metriche, polling) da fermare in modo pulito.

4. LIMITARE, COORDINARE, EVITARE DEADLOCK

  - limita_accesso_risorsa()               hai tanti thread ma una risorsa che regge solo N accessi insieme (API con limite di connessioni, licenze, GPU).
  - pool_con_rate_limit()                  chiamate in parallelo verso un'API con limite "N richieste al secondo".
  - avvia_tutti_insieme()                  vuoi che N thread partano nello STESSO istante (test di carico, riprodurre una race condition).
  - aspetta_condizione()                   un thread deve aspettare che un altro produca qualcosa (wait/notify), senza fare polling.
  - trasferisci_senza_deadlock()           un'operazione deve prendere DUE (o più) lock insieme, es. trasferimento tra due conti, aggiornare due risorse.
  - RisorsaConMetodiAnnidati               un metodo protetto da lock chiama un ALTRO metodo che prende lo stesso lock (es. deposita_due_volte -> deposita).
<!-- /INDEX -->
"""
import queue
import random
import threading
import time
from collections.abc import Callable, Iterable
from concurrent.futures import (FIRST_COMPLETED, FIRST_EXCEPTION, ThreadPoolExecutor,
                                as_completed, wait)
from typing import Any


# ---------------------------------------------------------------------------
# Funzione finta usata nelle demo: lenta (~0.1s), alcuni id falliscono sempre
# ---------------------------------------------------------------------------
FALLISCONO = {3, 7}


def scarica(id: int) -> str:
    time.sleep(0.1)
    if id in FALLISCONO:
        raise ConnectionError(f"id {id} non disponibile")
    return f"dati-{id}"


# =============================================================================
# 1. ESEGUIRE IN PARALLELO
# =============================================================================
def parallelo_map(fn: Callable, items: Iterable, workers: int = 5) -> list:
    """
    USE WHEN:   devi applicare la stessa funzione a tanti elementi e nessuno fallisce
                (o vuoi che il primo errore fermi tutto).
    WHAT IT DOES:ThreadPoolExecutor.map -> lista di risultati NELLO STESSO ORDINE degli input.
    WATCH OUT:  se una chiamata solleva, l'eccezione esce mentre iteri e perdi
                i risultati successivi. Se possono esserci errori usa parallelo_ok_e_falliti.
    """
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(fn, items))


def parallelo_ok_e_falliti(fn: Callable, items: Iterable, workers: int = 5) -> tuple[dict, dict]:
    """
    USE WHEN:   alcune chiamate possono fallire e vuoi comunque TUTTI i risultati,
                con riusciti e falliti separati.
    WHAT IT DOES:submit + as_completed; restituisce (ok: {item: risultato}, falliti: {item: eccezione}).
                I risultati arrivano in ordine di completamento.
    WATCH OUT:  serve la mappa future -> item per sapere chi è fallito.
    """
    ok, falliti = {}, {}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(fn, item): item for item in items}
        for fut in as_completed(futures):
            item = futures[fut]
            try:
                ok[item] = fut.result()
            except Exception as e:
                falliti[item] = e
    return ok, falliti


def parallelo_con_progresso(fn: Callable, items: list, workers: int = 5,
                            on_progress: Callable[[int, int], None] | None = None) -> dict:
    """
    USE WHEN:   vuoi elaborare ogni risultato appena arriva (salvarlo, stampare
                l'avanzamento "7/20") invece di aspettare la fine.
    WHAT IT DOES:as_completed + callback di progresso dal thread principale.
    WATCH OUT:  la callback gira nel thread principale: niente lock necessari lì.
    """
    risultati, fatti = {}, 0
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(fn, x): x for x in items}
        for fut in as_completed(futures):
            fatti += 1
            risultati[futures[fut]] = fut.exception() or fut.result()
            if on_progress:
                on_progress(fatti, len(items))
    return risultati


def parallelo_con_retry(fn: Callable, items: Iterable, workers: int = 5, tentativi: int = 3,
                        riprova_su: tuple = (TimeoutError, ConnectionError),
                        base: float = 0.05) -> tuple[dict, dict]:
    """
    USE WHEN:   chiamate in parallelo che possono fallire in modo TEMPORANEO
                (timeout, rete, 429) e vanno riprovate.
    WHAT IT DOES:ogni item gira in un thread con il suo ciclo di retry e backoff
                esponenziale + jitter; restituisce (ok, falliti) come sopra.
    WATCH OUT:  riprova solo errori temporanei (riprova_su); un 401/400 non va riprovato.
                Il retry sta DENTRO il thread: non blocca gli altri item.
    """
    def con_retry(item):
        for i in range(tentativi):
            try:
                return fn(item)
            except riprova_su:
                if i == tentativi - 1:
                    raise
                time.sleep(random.uniform(0, base * 2 ** i))
    return parallelo_ok_e_falliti(con_retry, items, workers)


def parallelo_con_timeout(fn: Callable, items: Iterable, timeout: float,
                          workers: int = 5) -> tuple[dict, list]:
    """
    USE WHEN:   hai un tempo massimo TOTALE e vuoi i risultati arrivati entro
                quel tempo, scartando i lenti.
    WHAT IT DOES:wait(futures, timeout) -> (finiti, non_finiti); restituisce
                ({item: risultato} dei finiti senza errore, [item non finiti in tempo]).
    WATCH OUT:  i thread lenti NON si possono uccidere: continuano in background.
                Con shutdown(wait=False, cancel_futures=True) non li aspetti.
    """
    pool = ThreadPoolExecutor(max_workers=workers)
    futures = {pool.submit(fn, x): x for x in items}
    finiti, non_finiti = wait(futures, timeout=timeout)
    pool.shutdown(wait=False, cancel_futures=True)
    ok = {futures[f]: f.result() for f in finiti if f.exception() is None}
    return ok, [futures[f] for f in non_finiti]


def parallelo_stop_al_primo_errore(fn: Callable, items: Iterable, workers: int = 5) -> list:
    """
    USE WHEN:   se un elemento fallisce non ha senso continuare (fail-fast),
                es. validazione di un batch "tutto o niente".
    WHAT IT DOES:wait(..., FIRST_EXCEPTION); al primo errore cancella i task non
                ancora partiti e rilancia l'eccezione. Se tutto ok -> risultati in ordine.
    WATCH OUT:  i task GIÀ in esecuzione finiscono comunque (cancel non li ferma).
    """
    items = list(items)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(fn, x) for x in items]
        finiti, pendenti = wait(futures, return_when=FIRST_EXCEPTION)
        for f in finiti:
            if f.exception():
                for p in pendenti:
                    p.cancel()
                raise f.exception()
        return [f.result() for f in futures]


def primo_che_risponde(fns: list[Callable[[], Any]]) -> Any:
    """
    USE WHEN:   puoi chiedere la stessa cosa a più sorgenti (repliche, mirror,
                provider) e ti basta la PRIMA risposta valida (hedging / race).
    WHAT IT DOES:lancia tutte le funzioni; restituisce il primo risultato senza
                errore; se falliscono tutte rilancia l'ultimo errore.
    WATCH OUT:  le altre chiamate continuano in background (spreco di risorse).
    """
    pool = ThreadPoolExecutor(max_workers=len(fns))
    pendenti = {pool.submit(f) for f in fns}
    ultimo_errore: BaseException | None = None
    try:
        while pendenti:
            finiti, pendenti = wait(pendenti, return_when=FIRST_COMPLETED)
            for f in finiti:
                if f.exception() is None:
                    return f.result()
                ultimo_errore = f.exception()
        raise ultimo_errore  # type: ignore[misc]
    finally:
        pool.shutdown(wait=False, cancel_futures=True)


# =============================================================================
# 2. STATO CONDIVISO TRA THREAD
# =============================================================================
class ContatoreThreadSafe:
    """
    USE WHEN:   più thread incrementano un contatore globale (chiamate riuscite,
                errori, byte scaricati...).
    WHAT IT DOES:incremento protetto da Lock: leggi+somma+scrivi diventano atomici.
    WATCH OUT:  `x += 1` NON è atomico nemmeno con il GIL. Tieni la sezione critica
                corta: mai chiamate di rete dentro il lock.
    """

    def __init__(self) -> None:
        self._valore = 0
        self._lock = threading.Lock()

    def incrementa(self, n: int = 1) -> None:
        with self._lock:
            self._valore += n

    @property
    def valore(self) -> int:
        with self._lock:
            return self._valore


def conta_con_subtotali(fn: Callable[[Any], bool], items: list, n_thread: int = 4) -> int:
    """
    USE WHEN:   il contatore condiviso è un collo di bottiglia (milioni di incrementi).
    WHAT IT DOES:ogni thread conta in una variabile LOCALE e somma al totale UNA
                volta sola alla fine (oppure fa return del subtotale: map-reduce).
    WATCH OUT:  il totale è esatto solo alla fine; i valori intermedi sono in ritardo.
    """
    def subtotale(fetta: list) -> int:
        return sum(1 for x in fetta if fn(x))
    with ThreadPoolExecutor(n_thread) as pool:
        return sum(pool.map(subtotale, [items[i::n_thread] for i in range(n_thread)]))


class DizionarioThreadSafe:
    """
    USE WHEN:   più thread leggono/scrivono la stessa mappa e fanno
                "se non c'è, crealo" (check-then-act), es. cache, registro sessioni.
    WHAT IT DOES:get_or_create sotto lock: la creazione avviene una sola volta per chiave.
    WATCH OUT:  se la creazione è lenta, il lock globale blocca tutti: in quel caso
                usa un lock per chiave (vedi deep_dives/03_race_condition_check_then_act.py L3)
                o singleflight (11_caching).
    """

    def __init__(self) -> None:
        self._dati: dict = {}
        self._lock = threading.Lock()

    def get_or_create(self, chiave, crea: Callable[[], Any]):
        with self._lock:
            if chiave not in self._dati:
                self._dati[chiave] = crea()
            return self._dati[chiave]

    def snapshot(self) -> dict:
        with self._lock:
            return dict(self._dati)          # copia: iterare il dict originale non è sicuro


def raccogli_risultati_da_thread(fn: Callable, items: list, n_thread: int = 3) -> list:
    """
    USE WHEN:   usi threading.Thread "a mano" e devi raccogliere i risultati.
    WHAT IT DOES:i thread mettono i risultati in una queue.Queue (già thread-safe),
                il main li legge dopo join().
    WATCH OUT:  Thread non restituisce valori: target non ha return utilizzabile.
                Con ThreadPoolExecutor non serve tutto questo.
    """
    out: queue.Queue = queue.Queue()

    def worker(fetta):
        for x in fetta:
            try:
                out.put((x, fn(x), None))
            except Exception as e:
                out.put((x, None, e))
    ts = [threading.Thread(target=worker, args=(items[i::n_thread],)) for i in range(n_thread)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    return list(out.queue)


def oggetto_per_thread(crea: Callable[[], Any]) -> Callable[[], Any]:
    """
    USE WHEN:   un oggetto NON è thread-safe (sessione HTTP, connessione sqlite,
                parser) e vuoi un'istanza separata per ogni thread.
    WHAT IT DOES:threading.local(): restituisce una funzione get() che crea l'oggetto
                al primo uso in ogni thread e poi lo riusa.
    WATCH OUT:  con un pool i thread vengono riusati, quindi l'oggetto vive quanto il pool.
    """
    locale = threading.local()

    def get():
        if not hasattr(locale, "obj"):
            locale.obj = crea()
        return locale.obj
    return get


# =============================================================================
# 3. CODE, WORKER, PRODUCER / CONSUMER
# =============================================================================
def producer_consumer(fn: Callable, items: Iterable, n_worker: int = 3,
                      maxsize: int = 10) -> tuple[dict, dict]:
    """
    USE WHEN:   gli elementi arrivano nel tempo (stream, file, altra coda) o sono
                troppi per creare un future ciascuno; vuoi N worker fissi.
    WHAT IT DOES:producer mette in una Queue limitata (backpressure); N worker
                prendono, elaborano, salvano in ok/falliti; un sentinel None per
                worker li fa terminare; il main aspetta con join().
    WATCH OUT:  un sentinel PER OGNI worker. Gestisci le eccezioni dentro il worker,
                altrimenti muore e la coda resta bloccata.
    """
    coda: queue.Queue = queue.Queue(maxsize=maxsize)
    ok, falliti = {}, {}
    lock = threading.Lock()

    def producer():
        for x in items:
            coda.put(x)                     # si blocca se la coda è piena
        for _ in range(n_worker):
            coda.put(None)

    def worker():
        while (x := coda.get()) is not None:
            try:
                r = fn(x)
                with lock:
                    ok[x] = r
            except Exception as e:
                with lock:
                    falliti[x] = e

    ts = [threading.Thread(target=producer)] + [threading.Thread(target=worker) for _ in range(n_worker)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    return ok, falliti


def pipeline_a_stadi(items: Iterable, stadio1: Callable, stadio2: Callable) -> list:
    """
    USE WHEN:   il lavoro ha più fasi (scarica -> elabora -> salva) e vuoi che
                le fasi lavorino in parallelo tra loro.
    WHAT IT DOES:due code in catena: thread stadio1 -> coda -> thread stadio2 -> risultati.
                Il sentinel si propaga da uno stadio al successivo.
    WATCH OUT:  con più worker per stadio serve un sentinel per ognuno.
    """
    q1: queue.Queue = queue.Queue(maxsize=5)
    q2: queue.Queue = queue.Queue(maxsize=5)
    out: list = []

    def fase1():
        for x in items:
            q1.put(stadio1(x))
        q1.put(None)

    def fase2():
        while (x := q1.get()) is not None:
            q2.put(stadio2(x))
        q2.put(None)

    def raccogli():
        while (x := q2.get()) is not None:
            out.append(x)
    ts = [threading.Thread(target=f) for f in (fase1, fase2, raccogli)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    return out


def worker_in_background_fermabile(lavoro: Callable[[], None], intervallo: float) -> Callable[[], None]:
    """
    USE WHEN:   serve un'attività periodica in background (heartbeat, flush
                metriche, polling) da fermare in modo pulito.
    WHAT IT DOES:avvia un thread che esegue lavoro() ogni `intervallo` secondi;
                restituisce stop() che lo ferma e aspetta la fine.
    WATCH OUT:  usa Event.wait(intervallo) invece di sleep: si sveglia subito allo stop.
                daemon=True non esegue cleanup alla chiusura del programma.
    """
    stop_evento = threading.Event()

    def loop():
        while not stop_evento.wait(intervallo):
            lavoro()
    t = threading.Thread(target=loop, daemon=True)
    t.start()

    def stop():
        stop_evento.set()
        t.join()
    return stop


# =============================================================================
# 4. LIMITARE, COORDINARE, EVITARE DEADLOCK
# =============================================================================
def limita_accesso_risorsa(fn: Callable, items: list, max_contemporanei: int,
                           n_thread: int = 10) -> int:
    """
    USE WHEN:   hai tanti thread ma una risorsa che regge solo N accessi insieme
                (API con limite di connessioni, licenze, GPU).
    WHAT IT DOES:threading.BoundedSemaphore(N) attorno alla chiamata; restituisce
                il picco di concorrenza osservato.
    WATCH OUT:  limita la CONCORRENZA, non le richieste al secondo (-> rate limiter).
    """
    sem = threading.BoundedSemaphore(max_contemporanei)
    attivi = picco = 0
    lock = threading.Lock()

    def protetta(x):
        nonlocal attivi, picco
        with sem:
            with lock:
                attivi += 1
                picco = max(picco, attivi)
            try:
                return fn(x)
            finally:
                with lock:
                    attivi -= 1
    parallelo_ok_e_falliti(protetta, items, workers=n_thread)
    return picco


def pool_con_rate_limit(fn: Callable, items: list, per_secondo: float,
                        workers: int = 5) -> tuple[dict, dict]:
    """
    USE WHEN:   chiamate in parallelo verso un'API con limite "N richieste al secondo".
    WHAT IT DOES:i thread condividono un token bucket con lock; ognuno aspetta il
                proprio turno prima di chiamare fn.
    WATCH OUT:  dormi FUORI dal lock. Su più processi/pod serve Redis (10_resilience).
    """
    lock = threading.Lock()
    prossimo = [time.monotonic()]
    intervallo = 1 / per_secondo

    def attendi_turno():
        with lock:
            ora = time.monotonic()
            turno = max(ora, prossimo[0])
            prossimo[0] = turno + intervallo
        time.sleep(max(0.0, turno - ora))

    def limitata(x):
        attendi_turno()
        return fn(x)
    return parallelo_ok_e_falliti(limitata, items, workers)


def avvia_tutti_insieme(fn: Callable[[int], Any], n_thread: int) -> list:
    """
    USE WHEN:   vuoi che N thread partano nello STESSO istante (test di carico,
                riprodurre una race condition).
    WHAT IT DOES:threading.Barrier(n): ogni thread aspetta che tutti siano pronti.
    WATCH OUT:  se un thread non arriva alla barriera gli altri aspettano per sempre
                (usa Barrier(n, timeout=...)).
    """
    barriera = threading.Barrier(n_thread)
    out: list = []
    lock = threading.Lock()

    def w(i):
        barriera.wait()
        r = fn(i)
        with lock:
            out.append(r)
    ts = [threading.Thread(target=w, args=(i,)) for i in range(n_thread)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    return out


def aspetta_condizione() -> list:
    """
    USE WHEN:   un thread deve aspettare che un altro produca qualcosa
                (wait/notify), senza fare polling.
    WHAT IT DOES:threading.Condition: il consumer fa wait_for(predicato), il producer
                modifica i dati e chiama notify().
    WATCH OUT:  nella maggior parte dei casi una queue.Queue è più semplice e basta.
    """
    cond = threading.Condition()
    dati: list = []
    ricevuti: list = []

    def consumer():
        with cond:
            cond.wait_for(lambda: len(dati) >= 3)   # rilascia il lock mentre aspetta
            ricevuti.extend(dati)
    t = threading.Thread(target=consumer)
    t.start()
    for i in range(3):
        with cond:
            dati.append(i)
            cond.notify()
    t.join()
    return ricevuti


def trasferisci_senza_deadlock(a: dict, b: dict, importo: int) -> None:
    """
    USE WHEN:   un'operazione deve prendere DUE (o più) lock insieme, es. trasferimento
                tra due conti, aggiornare due risorse.
    WHAT IT DOES:acquisisce i lock sempre nello stesso ordine globale (per id):
                elimina l'attesa circolare -> niente deadlock.
    WATCH OUT:  tutti i punti del codice devono rispettare lo stesso ordine.
                Alternativa: lock.acquire(timeout=...) e riprova con backoff.
    """
    primo, secondo = sorted((a, b), key=id)
    with primo["lock"], secondo["lock"]:
        a["saldo"] -= importo
        b["saldo"] += importo


class RisorsaConMetodiAnnidati:
    """
    USE WHEN:   un metodo protetto da lock chiama un ALTRO metodo che prende lo
                stesso lock (es. deposita_due_volte -> deposita).
    WHAT IT DOES:usa threading.RLock (rientrante): lo stesso thread può riacquisirlo.
    WATCH OUT:  con Lock normale il thread si bloccherebbe da solo (self-deadlock).
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self.saldo = 0

    def deposita(self, x: int) -> None:
        with self._lock:
            self.saldo += x

    def deposita_due_volte(self, x: int) -> None:
        with self._lock:
            self.deposita(x)
            self.deposita(x)


# =============================================================================
# DEMO
# =============================================================================
if __name__ == "__main__":
    ids = list(range(1, 11))

    def t(nome, fn):
        inizio = time.perf_counter()
        r = fn()
        print(f"{nome:<32} {time.perf_counter() - inizio:5.2f}s  {r}")

    t("parallelo_map", lambda: parallelo_map(scarica, [1, 2, 4, 5]))
    t("parallelo_ok_e_falliti", lambda: (lambda ok, ko: (len(ok), sorted(ko)))(*parallelo_ok_e_falliti(scarica, ids)))
    t("parallelo_con_progresso", lambda: len(parallelo_con_progresso(
        scarica, ids, on_progress=lambda f, n: print(f"   avanzamento {f}/{n}") if f in (1, n) else None)))

    n_chiamate = {"n": 0}

    def instabile(x):
        n_chiamate["n"] += 1
        if random.random() < 0.5:
            raise TimeoutError("temporaneo")
        return x
    random.seed(1)
    t("parallelo_con_retry", lambda: (lambda ok, ko: f"ok={len(ok)} falliti={len(ko)} chiamate={n_chiamate['n']}")(
        *parallelo_con_retry(instabile, ids, tentativi=5)))
    t("parallelo_con_timeout", lambda: (lambda ok, lenti: f"ok={len(ok)} lenti={lenti}")(
        *parallelo_con_timeout(lambda x: time.sleep(0.5 if x == 9 else 0.05) or x, ids, timeout=0.3)))
    try:
        parallelo_stop_al_primo_errore(scarica, ids)
    except ConnectionError as e:
        print(f"{'parallelo_stop_al_primo_errore':<32} fermato: {e}")
    t("primo_che_risponde", lambda: primo_che_risponde([
        lambda: time.sleep(0.3) or "lento", lambda: time.sleep(0.05) or "veloce", lambda: 1 / 0]))

    c = ContatoreThreadSafe()
    parallelo_map(lambda _: c.incrementa(), range(1000), workers=8)
    print(f"{'ContatoreThreadSafe':<32} {c.valore}")
    t("conta_con_subtotali", lambda: conta_con_subtotali(lambda x: x % 2 == 0, list(range(100_000))))
    d = DizionarioThreadSafe()
    creati = ContatoreThreadSafe()
    parallelo_map(lambda _: d.get_or_create("k", lambda: creati.incrementa() or "v"), range(20))
    print(f"{'DizionarioThreadSafe':<32} creazioni={creati.valore}")
    t("raccogli_risultati_da_thread", lambda: len(raccogli_risultati_da_thread(scarica, ids)))
    get_sessione = oggetto_per_thread(lambda: object())
    print(f"{'oggetto_per_thread':<32} sessioni distinte={len(set(parallelo_map(lambda _: id(get_sessione()), range(20), workers=4)))}")

    t("producer_consumer", lambda: (lambda ok, ko: (len(ok), sorted(ko)))(*producer_consumer(scarica, ids)))
    t("pipeline_a_stadi", lambda: pipeline_a_stadi(range(5), lambda x: x * 10, lambda x: x + 1))
    battiti = ContatoreThreadSafe()
    stop = worker_in_background_fermabile(battiti.incrementa, 0.05)
    time.sleep(0.28)
    stop()
    print(f"{'worker_in_background_fermabile':<32} battiti={battiti.valore}")

    t("limita_accesso_risorsa", lambda: f"picco={limita_accesso_risorsa(lambda x: time.sleep(0.05), list(range(20)), 3)}")
    t("pool_con_rate_limit (10/s)", lambda: len(pool_con_rate_limit(lambda x: x, list(range(10)), per_secondo=10)[0]))
    t("avvia_tutti_insieme", lambda: len(avvia_tutti_insieme(lambda i: time.perf_counter(), 5)))
    t("aspetta_condizione", aspetta_condizione)
    a, b = {"saldo": 100, "lock": threading.Lock()}, {"saldo": 100, "lock": threading.Lock()}
    th = [threading.Thread(target=trasferisci_senza_deadlock, args=(a, b, 10)),
          threading.Thread(target=trasferisci_senza_deadlock, args=(b, a, 20))]
    for x in th:
        x.start()
    for x in th:
        x.join()
    print(f"{'trasferisci_senza_deadlock':<32} totale={a['saldo'] + b['saldo']}")
    r = RisorsaConMetodiAnnidati()
    r.deposita_due_volte(5)
    print(f"{'RisorsaConMetodiAnnidati':<32} saldo={r.saldo}")
