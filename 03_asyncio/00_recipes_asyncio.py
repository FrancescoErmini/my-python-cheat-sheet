"""
RICETTE ASYNCIO - una funzione per ogni caso d'uso tipico
==========================================================
Trova il tuo caso nella tabella, vai alla funzione: sotto la firma trovi
USA QUANDO / COSA FA / ATTENZIONE. Demo: `python 03_asyncio/00_recipes_asyncio.py`

Asyncio = tante attese I/O (HTTP, DB, socket) in UN thread. Non accelera il lavoro CPU.
In Jupyter usa `await main()` invece di asyncio.run(main()).

<!-- INDEX -->
INDEX (use case -> function)

1. ESEGUIRE IN CONCORRENZA

  - async tutti_insieme()                  devi lanciare tante chiamate async insieme e nessuna dovrebbe fallire.
  - async ok_e_falliti()                   alcune chiamate possono fallire e vuoi tutti i risultati, con riusciti e falliti separati.
  - async man_mano_che_arrivano()          vuoi gestire ogni risultato appena è pronto (salvare, mostrare progresso, streaming verso il client).
  - async al_primo_errore_cancella_tutto() "tutto o niente": se una chiamata fallisce le altre sono inutili e vanno CANCELLATE (fail-fast, structured concurrency).
  - async primo_che_risponde()             chiedi la stessa cosa a più sorgenti e ti basta la PRIMA risposta valida (repliche, provider alternativi, hedging).

2. LIMITARE: CONCORRENZA, RATE, TEMPO

  - async con_limite_concorrenza()         hai migliaia di chiamate ma il server (o tu) ne regge solo N insieme.
  - async con_rate_limit()                 l'API accetta al massimo N richieste al secondo (altrimenti 429).
  - async con_timeout()                    una singola chiamata non deve durare più di N secondi.
  - async con_scadenza_totale()            hai un budget di tempo per TUTTO il batch e prendi ciò che arriva.
  - async con_retry()                      una chiamata può fallire in modo temporaneo e va riprovata.

3. CODE E WORKER

  - async worker_pool()                    tantissimi item, o item che arrivano nel tempo (producer/consumer); vuoi N worker fissi e memoria limitata.
  - async task_periodico()                 serve un'attività ripetuta in background (heartbeat, refresh token, polling) da fermare in modo pulito.
  - async stream_risultati()               vuoi esporre i risultati come stream (`async for`), es. risposta in streaming, paginazione di un'API.

4. CODICE SINCRONO E CPU DENTRO ASYNC

  - async chiama_funzione_bloccante()      devi usare una libreria SINCRONA (requests, SDK, file, time.sleep) dentro codice async.
  - async cpu_in_processi()                in un'app async devi fare calcoli pesanti (parsing, hashing, ML).

5. STATO CONDIVISO IN ASYNC

  - ContatoreAsync                         più coroutine aggiornano lo stesso stato e TRA lettura e scrittura c'è un await (es. leggi saldo, await chiamata, scrivi saldo).
  - async una_sola_volta_per_chiave()      molte coroutine chiedono la stessa cosa nello stesso momento (cache miss) e vuoi UNA sola chiamata reale (singleflight).

6. COMBINAZIONI TIPICHE DA COLLOQUIO

  - async parallelo_con_retry()            il caso classico: "scarica N URL in parallelo, massimo K insieme, riprova gli errori temporanei, dammi riusciti e falliti".
  - async limite_per_chiave()              vuoi limitare la concorrenza PER host/utente/tenant (es. max 2 richieste insieme verso lo stesso dominio), non globalmente.
  - async pipeline_a_stadi()               più fasi (scarica -> elabora -> salva) che devono lavorare in parallelo tra loro, ognuna con i suoi worker.
  - async avvia_tutti_insieme()            N coroutine devono partire tutte quando arriva un segnale (es. "via!" dopo il setup), o aspettare che qualcosa sia pronto.
  - lancia_in_background()                 "fire and forget": avviare un lavoro (log, notifica, metrica) senza aspettarlo.
  - chiama_async_da_codice_sync()          sei in codice SINCRONO (script, test, vecchia libreria) e devi usare una funzione async.
<!-- /INDEX -->
"""
import asyncio
import random
import time
from collections.abc import AsyncIterator, Awaitable, Callable, Iterable
from concurrent.futures import ProcessPoolExecutor
from typing import Any

FALLISCONO = {3, 7}


async def scarica(id: int) -> str:
    """Coroutine finta per le demo: ~0.1s, alcuni id falliscono sempre."""
    await asyncio.sleep(0.1)
    if id in FALLISCONO:
        raise ConnectionError(f"id {id} non disponibile")
    return f"dati-{id}"


# =============================================================================
# 1. ESEGUIRE IN CONCORRENZA
# =============================================================================
async def tutti_insieme(fn: Callable[[Any], Awaitable], items: Iterable) -> list:
    """
    USE WHEN:   devi lanciare tante chiamate async insieme e nessuna dovrebbe fallire.
    WHAT IT DOES:asyncio.gather -> lista di risultati nello STESSO ORDINE degli input.
    WATCH OUT:  al primo errore gather lo rilancia e perdi gli altri risultati
                (le altre coroutine NON vengono cancellate). Con errori possibili
                usa ok_e_falliti o al_primo_errore_cancella_tutto.
    """
    return await asyncio.gather(*(fn(x) for x in items))


async def ok_e_falliti(fn: Callable[[Any], Awaitable], items: Iterable) -> tuple[dict, dict]:
    """
    USE WHEN:   alcune chiamate possono fallire e vuoi tutti i risultati, con
                riusciti e falliti separati.
    WHAT IT DOES:gather(return_exceptions=True): le eccezioni diventano valori;
                poi separa con isinstance. Restituisce (ok, falliti) per item.
    WATCH OUT:  CancelledError non è Exception (è BaseException): non viene mescolata.
    """
    items = list(items)
    risultati = await asyncio.gather(*(fn(x) for x in items), return_exceptions=True)
    ok = {x: r for x, r in zip(items, risultati) if not isinstance(r, BaseException)}
    falliti = {x: r for x, r in zip(items, risultati) if isinstance(r, BaseException)}
    return ok, falliti


async def man_mano_che_arrivano(fn: Callable[[Any], Awaitable], items: Iterable,
                                on_result: Callable[[Any, Any], None]) -> None:
    """
    USE WHEN:   vuoi gestire ogni risultato appena è pronto (salvare, mostrare
                progresso, streaming verso il client).
    WHAT IT DOES:asyncio.as_completed; un wrapper restituisce (item, risultato|errore)
                così sai a chi appartiene.
    WATCH OUT:  as_completed restituisce coroutine nell'ordine di FINE, non di input.
    """
    async def con_item(x):
        try:
            return x, await fn(x)
        except Exception as e:
            return x, e
    for coro in asyncio.as_completed([con_item(x) for x in items]):
        x, r = await coro
        on_result(x, r)


async def al_primo_errore_cancella_tutto(fn: Callable[[Any], Awaitable], items: Iterable) -> list:
    """
    USE WHEN:   "tutto o niente": se una chiamata fallisce le altre sono inutili
                e vanno CANCELLATE (fail-fast, structured concurrency).
    WHAT IT DOES:asyncio.TaskGroup (3.11+): al primo errore cancella i task fratelli
                e solleva un ExceptionGroup. Se tutto ok -> risultati in ordine.
    WATCH OUT:  catturalo con `except* TipoErrore` oppure `except ExceptionGroup`.
    """
    async with asyncio.TaskGroup() as tg:
        tasks = [tg.create_task(fn(x)) for x in items]
    return [t.result() for t in tasks]


async def primo_che_risponde(*coros: Awaitable) -> Any:
    """
    USE WHEN:   chiedi la stessa cosa a più sorgenti e ti basta la PRIMA risposta
                valida (repliche, provider alternativi, hedging).
    WHAT IT DOES:asyncio.wait(FIRST_COMPLETED) in ciclo; appena un task riesce
                cancella gli altri e restituisce il risultato.
    WATCH OUT:  se falliscono tutti rilancia l'ultimo errore.
    """
    pendenti = {asyncio.ensure_future(c) for c in coros}
    errore: BaseException | None = None
    try:
        while pendenti:
            finiti, pendenti = await asyncio.wait(pendenti, return_when=asyncio.FIRST_COMPLETED)
            for t in finiti:
                if t.exception() is None:
                    return t.result()
                errore = t.exception()
        raise errore  # type: ignore[misc]
    finally:
        for t in pendenti:
            t.cancel()


# =============================================================================
# 2. LIMITARE: CONCORRENZA, RATE, TEMPO
# =============================================================================
async def con_limite_concorrenza(fn: Callable[[Any], Awaitable], items: Iterable,
                                 max_contemporanee: int = 10) -> tuple[dict, dict]:
    """
    USE WHEN:   hai migliaia di chiamate ma il server (o tu) ne regge solo N insieme.
    WHAT IT DOES:asyncio.Semaphore(N) attorno a ogni chiamata + ok_e_falliti.
    WATCH OUT:  crea comunque una coroutine per ogni item (memoria); per milioni
                di item usa worker_pool. Limita la concorrenza, NON le richieste/secondo.
    """
    sem = asyncio.Semaphore(max_contemporanee)

    async def limitata(x):
        async with sem:
            return await fn(x)
    return await ok_e_falliti(limitata, items)


async def con_rate_limit(fn: Callable[[Any], Awaitable], items: Iterable,
                         per_secondo: float) -> tuple[dict, dict]:
    """
    USE WHEN:   l'API accetta al massimo N richieste al secondo (altrimenti 429).
    WHAT IT DOES:ogni chiamata prenota il suo "turno" (un orario) distanziato di
                1/per_secondo dal precedente e dorme fino ad allora.
    WATCH OUT:  per burst controllati usa un token bucket (10_resilience).
                Si combina con con_limite_concorrenza.
    """
    prossimo = time.monotonic()
    intervallo = 1 / per_secondo

    async def limitata(x):
        nonlocal prossimo
        turno = max(time.monotonic(), prossimo)   # nessun await qui: atomico nel loop
        prossimo = turno + intervallo
        await asyncio.sleep(turno - time.monotonic())
        return await fn(x)
    return await ok_e_falliti(limitata, items)


async def con_timeout(coro: Awaitable, secondi: float, default: Any = None) -> Any:
    """
    USE WHEN:   una singola chiamata non deve durare più di N secondi.
    WHAT IT DOES:asyncio.timeout (3.11+) CANCELLA la coroutine allo scadere;
                restituisce default invece di sollevare TimeoutError.
    WATCH OUT:  equivalente pre-3.11: await asyncio.wait_for(coro, secondi).
    """
    try:
        async with asyncio.timeout(secondi):
            return await coro
    except TimeoutError:
        return default


async def con_scadenza_totale(fn: Callable[[Any], Awaitable], items: Iterable,
                              secondi: float) -> tuple[dict, list]:
    """
    USE WHEN:   hai un budget di tempo per TUTTO il batch e prendi ciò che arriva.
    WHAT IT DOES:asyncio.wait(tasks, timeout): restituisce (ok dei finiti, item non finiti);
                i non finiti vengono cancellati.
    WATCH OUT:  i finiti con errore sono esclusi da ok.
    """
    tasks = {asyncio.create_task(fn(x)): x for x in items}
    finiti, pendenti = await asyncio.wait(tasks, timeout=secondi)
    for t in pendenti:
        t.cancel()
    ok = {tasks[t]: t.result() for t in finiti if t.exception() is None}
    return ok, [tasks[t] for t in pendenti]


async def con_retry(fn: Callable[[], Awaitable], tentativi: int = 3, base: float = 0.05,
                    riprova_su: tuple = (TimeoutError, ConnectionError),
                    timeout_tentativo: float | None = None) -> Any:
    """
    USE WHEN:   una chiamata può fallire in modo temporaneo e va riprovata.
    WHAT IT DOES:retry con backoff esponenziale + jitter; opzionale timeout per tentativo.
    WATCH OUT:  fn è una FUNZIONE che crea la coroutine (lambda: scarica(1)):
                una coroutine si può awaitare una volta sola.
    """
    for i in range(tentativi):
        try:
            if timeout_tentativo:
                async with asyncio.timeout(timeout_tentativo):
                    return await fn()
            return await fn()
        except riprova_su:
            if i == tentativi - 1:
                raise
            await asyncio.sleep(random.uniform(0, base * 2 ** i))


# =============================================================================
# 3. CODE E WORKER
# =============================================================================
async def worker_pool(fn: Callable[[Any], Awaitable], items: Iterable,
                      n_worker: int = 5, maxsize: int = 100) -> tuple[dict, dict]:
    """
    USE WHEN:   tantissimi item, o item che arrivano nel tempo (producer/consumer);
                vuoi N worker fissi e memoria limitata.
    WHAT IT DOES:asyncio.Queue limitata + producer + N worker; sentinel None per worker.
    WATCH OUT:  gestisci gli errori nel worker; un sentinel per ogni worker.
    """
    coda: asyncio.Queue = asyncio.Queue(maxsize=maxsize)
    ok, falliti = {}, {}

    async def producer():
        for x in items:
            await coda.put(x)
        for _ in range(n_worker):
            await coda.put(None)

    async def worker():
        while (x := await coda.get()) is not None:
            try:
                ok[x] = await fn(x)          # niente lock: un solo thread
            except Exception as e:
                falliti[x] = e

    await asyncio.gather(producer(), *(worker() for _ in range(n_worker)))
    return ok, falliti


async def task_periodico(lavoro: Callable[[], Awaitable], intervallo: float,
                         durata: float) -> int:
    """
    USE WHEN:   serve un'attività ripetuta in background (heartbeat, refresh token,
                polling) da fermare in modo pulito.
    WHAT IT DOES:crea un Task con un ciclo infinito; lo cancella dopo `durata`;
                il task intercetta CancelledError, fa cleanup e la rilancia.
    WATCH OUT:  tieni un riferimento al task (altrimenti può essere garbage-collected)
                e RILANCIA sempre CancelledError.
    """
    giri = 0

    async def ciclo():
        nonlocal giri
        try:
            while True:
                await lavoro()
                giri += 1
                await asyncio.sleep(intervallo)
        except asyncio.CancelledError:
            # cleanup qui (chiudi connessioni, flush)
            raise
    task = asyncio.create_task(ciclo())
    await asyncio.sleep(durata)
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass
    return giri


async def stream_risultati(fn: Callable[[Any], Awaitable], items: Iterable) -> AsyncIterator:
    """
    USE WHEN:   vuoi esporre i risultati come stream (`async for`), es. risposta
                in streaming, paginazione di un'API.
    WHAT IT DOES:async generator: yield di ogni risultato appena pronto.
    WATCH OUT:  si consuma con `async for x in stream_risultati(...)`.
    """
    for coro in asyncio.as_completed([fn(x) for x in items]):
        try:
            yield await coro
        except Exception as e:
            yield e


# =============================================================================
# 4. CODICE SINCRONO E CPU DENTRO ASYNC
# =============================================================================
async def chiama_funzione_bloccante(fn: Callable, *args) -> Any:
    """
    USE WHEN:   devi usare una libreria SINCRONA (requests, SDK, file, time.sleep)
                dentro codice async.
    WHAT IT DOES:asyncio.to_thread(fn, *args): la esegue in un thread, il loop resta libero.
    WATCH OUT:  chiamarla direttamente BLOCCA l'event loop e tutte le altre task.
                Cancellare l'await non ferma il thread.
    """
    return await asyncio.to_thread(fn, *args)


async def cpu_in_processi(fn: Callable, items: list, workers: int = 2) -> list:
    """
    USE WHEN:   in un'app async devi fare calcoli pesanti (parsing, hashing, ML).
    WHAT IT DOES:loop.run_in_executor(ProcessPoolExecutor, fn, x) per ogni item + gather.
    WATCH OUT:  fn deve essere a livello di modulo (pickle); serve
                `if __name__ == "__main__":` nello script.
    """
    loop = asyncio.get_running_loop()
    with ProcessPoolExecutor(workers) as pool:
        return await asyncio.gather(*(loop.run_in_executor(pool, fn, x) for x in items))


def cpu_pesante(n: int) -> int:
    return sum(i * i for i in range(n))


# =============================================================================
# 5. STATO CONDIVISO IN ASYNC
# =============================================================================
class ContatoreAsync:
    """
    USE WHEN:   più coroutine aggiornano lo stesso stato e TRA lettura e scrittura
                c'è un await (es. leggi saldo, await chiamata, scrivi saldo).
    WHAT IT DOES:asyncio.Lock attorno alla sezione critica.
    WATCH OUT:  senza await nella sezione critica il lock NON serve (un solo thread,
                nessuna interruzione). asyncio.Lock non è thread-safe.
    """

    def __init__(self) -> None:
        self.valore = 0
        self._lock = asyncio.Lock()

    async def incrementa_con_io(self) -> None:
        async with self._lock:
            letto = self.valore
            await asyncio.sleep(0)            # punto di sospensione
            self.valore = letto + 1


async def una_sola_volta_per_chiave(cache: dict, chiave, fn: Callable[[], Awaitable]):
    """
    USE WHEN:   molte coroutine chiedono la stessa cosa nello stesso momento
                (cache miss) e vuoi UNA sola chiamata reale (singleflight).
    WHAT IT DOES:salva il Task in un dict per chiave; gli altri fanno await dello stesso Task.
    WATCH OUT:  nessun await tra controllo e inserimento. In produzione rimuovi
                i task falliti, così la prossima richiesta riprova.
    """
    if chiave not in cache:
        cache[chiave] = asyncio.create_task(fn())
    return await cache[chiave]


# =============================================================================
# 6. COMBINAZIONI TIPICHE DA COLLOQUIO
# =============================================================================
async def parallelo_con_retry(fn: Callable[[Any], Awaitable], items: Iterable,
                              max_contemporanee: int = 10, tentativi: int = 3,
                              riprova_su: tuple = (TimeoutError, ConnectionError),
                              base: float = 0.05) -> tuple[dict, dict]:
    """
    USE WHEN:   il caso classico: "scarica N URL in parallelo, massimo K insieme,
                riprova gli errori temporanei, dammi riusciti e falliti".
    WHAT IT DOES:Semaphore(K) + ciclo di retry con backoff/jitter per ogni item +
                gather(return_exceptions=True) -> (ok, falliti).
    WATCH OUT:  l'attesa del backoff avviene FUORI dal semaforo, così non occupa
                uno slot mentre dorme.
    """
    sem = asyncio.Semaphore(max_contemporanee)

    async def uno(x):
        for i in range(tentativi):
            try:
                async with sem:
                    return await fn(x)
            except riprova_su:
                if i == tentativi - 1:
                    raise
            await asyncio.sleep(random.uniform(0, base * 2 ** i))
    return await ok_e_falliti(uno, items)


async def limite_per_chiave(fn: Callable[[Any], Awaitable], items: Iterable,
                            chiave: Callable[[Any], str], max_per_chiave: int = 2) -> tuple[dict, dict]:
    """
    USE WHEN:   vuoi limitare la concorrenza PER host/utente/tenant (es. max 2
                richieste insieme verso lo stesso dominio), non globalmente.
    WHAT IT DOES:dict chiave -> Semaphore creato al primo uso.
    WATCH OUT:  creazione del semaforo senza await in mezzo: sicura nel loop.
    """
    semafori: dict[str, asyncio.Semaphore] = {}

    async def uno(x):
        sem = semafori.setdefault(chiave(x), asyncio.Semaphore(max_per_chiave))
        async with sem:
            return await fn(x)
    return await ok_e_falliti(uno, items)


async def pipeline_a_stadi(items: Iterable, stadio1: Callable[[Any], Awaitable],
                           stadio2: Callable[[Any], Awaitable], n_worker: int = 3) -> list:
    """
    USE WHEN:   più fasi (scarica -> elabora -> salva) che devono lavorare in
                parallelo tra loro, ognuna con i suoi worker.
    WHAT IT DOES:due asyncio.Queue in catena; N worker per stadio; i sentinel None
                si propagano: quando tutti i worker dello stadio 1 finiscono,
                lo stadio 2 riceve un sentinel per worker.
    WATCH OUT:  code limitate (maxsize) = backpressure tra gli stadi.
    """
    q1: asyncio.Queue = asyncio.Queue(maxsize=10)
    q2: asyncio.Queue = asyncio.Queue(maxsize=10)
    out: list = []

    async def produttore():
        for x in items:
            await q1.put(x)
        for _ in range(n_worker):
            await q1.put(None)

    async def worker1():
        while (x := await q1.get()) is not None:
            await q2.put(await stadio1(x))

    async def worker2():
        while (x := await q2.get()) is not None:
            out.append(await stadio2(x))

    async def stadio1_completo():
        await asyncio.gather(*(worker1() for _ in range(n_worker)))
        for _ in range(n_worker):
            await q2.put(None)

    await asyncio.gather(produttore(), stadio1_completo(), *(worker2() for _ in range(n_worker)))
    return out


async def avvia_tutti_insieme(fn: Callable[[int], Awaitable], n: int) -> list:
    """
    USE WHEN:   N coroutine devono partire tutte quando arriva un segnale
                (es. "via!" dopo il setup), o aspettare che qualcosa sia pronto.
    WHAT IT DOES:asyncio.Event: le coroutine fanno await evento.wait(); evento.set()
                le sblocca tutte.
    WATCH OUT:  Event resta "set" finché non chiami clear().
    """
    via = asyncio.Event()

    async def uno(i):
        await via.wait()
        return await fn(i)
    tasks = [asyncio.create_task(uno(i)) for i in range(n)]
    await asyncio.sleep(0.01)       # setup...
    via.set()
    return await asyncio.gather(*tasks)


_TASK_IN_BACKGROUND: set[asyncio.Task] = set()


def lancia_in_background(coro: Awaitable) -> asyncio.Task:
    """
    USE WHEN:   "fire and forget": avviare un lavoro (log, notifica, metrica)
                senza aspettarlo.
    WHAT IT DOES:create_task + conserva un riferimento forte in un set e lo rimuove
                a fine task; logga l'eccezione se il task fallisce.
    WATCH OUT:  senza riferimento il task può essere garbage-collected a metà;
                un'eccezione non osservata finisce solo in un warning.
    """
    task = asyncio.ensure_future(coro)
    _TASK_IN_BACKGROUND.add(task)

    def fine(t: asyncio.Task):
        _TASK_IN_BACKGROUND.discard(t)
        if not t.cancelled() and t.exception():
            print(f"   [background] errore: {t.exception()!r}")
    task.add_done_callback(fine)
    return task


def chiama_async_da_codice_sync(coro_fn: Callable[[], Awaitable]) -> Any:
    """
    USE WHEN:   sei in codice SINCRONO (script, test, vecchia libreria) e devi
                usare una funzione async.
    WHAT IT DOES:asyncio.run(coro_fn()): crea un loop, esegue, lo chiude.
    WATCH OUT:  non funziona se un loop è già in esecuzione nello stesso thread
                (Jupyter, dentro async def): lì usa await. Da un ALTRO thread verso
                un loop esistente: asyncio.run_coroutine_threadsafe(coro, loop).result().
    """
    return asyncio.run(coro_fn())


# =============================================================================
# DEMO
# =============================================================================
async def demo() -> None:
    ids = list(range(1, 11))

    async def t(nome, coro):
        inizio = time.perf_counter()
        r = await coro
        print(f"{nome:<30} {time.perf_counter() - inizio:5.2f}s  {r}")

    await t("tutti_insieme", tutti_insieme(scarica, [1, 2, 4]))
    await t("ok_e_falliti", _riassumi(ok_e_falliti(scarica, ids)))
    arrivati = []
    await t("man_mano_che_arrivano", man_mano_che_arrivano(scarica, ids, lambda x, r: arrivati.append(x)))
    try:
        await al_primo_errore_cancella_tutto(scarica, ids)
    except* ConnectionError as eg:
        print(f"{'al_primo_errore_cancella_tutto':<30} cancellato: {[str(e) for e in eg.exceptions]}")

    async def lento(v, s, errore=False):
        await asyncio.sleep(s)
        if errore:
            raise RuntimeError("ko")
        return v
    await t("primo_che_risponde", primo_che_risponde(lento("A", 0.3), lento("B", 0.05), lento("C", 0.01, True)))

    await t("con_limite_concorrenza(3)", _riassumi(con_limite_concorrenza(scarica, ids, 3)))
    await t("con_rate_limit(20/s)", _riassumi(con_rate_limit(scarica, ids, 20)))
    await t("con_timeout", con_timeout(lento("x", 1), 0.1, default="TIMEOUT"))
    await t("con_scadenza_totale", con_scadenza_totale(lambda x: lento(x, 0.5 if x > 8 else 0.05), ids, 0.2))
    n = {"c": 0}

    async def instabile():
        n["c"] += 1
        if n["c"] < 3:
            raise TimeoutError
        return "ok al tentativo 3"
    await t("con_retry", con_retry(instabile, tentativi=4))

    await t("worker_pool(3)", _riassumi(worker_pool(scarica, ids, 3)))

    async def battito():
        pass
    await t("task_periodico", task_periodico(battito, 0.05, 0.27))
    out = [r async for r in stream_risultati(scarica, [1, 2, 3])]
    print(f"{'stream_risultati':<30} {out}")
    await t("chiama_funzione_bloccante x5", asyncio.gather(*(chiama_funzione_bloccante(time.sleep, 0.2) for _ in range(5))))
    await t("cpu_in_processi", cpu_in_processi(cpu_pesante, [1_000_000] * 4))
    c = ContatoreAsync()
    await asyncio.gather(*(c.incrementa_con_io() for _ in range(100)))
    print(f"{'ContatoreAsync':<30} {c.valore}")
    chiamate = {"n": 0}

    async def costosa():
        chiamate["n"] += 1
        await asyncio.sleep(0.1)
        return "v"
    cache: dict = {}
    await asyncio.gather(*(una_sola_volta_per_chiave(cache, "k", costosa) for _ in range(10)))
    print(f"{'una_sola_volta_per_chiave':<30} 10 richieste -> {chiamate['n']} chiamata")


async def demo_extra() -> None:
    random.seed(2)
    ids = list(range(1, 11))

    async def instabile(x):
        await asyncio.sleep(0.05)
        if x in FALLISCONO:
            raise ConnectionError("giù")
        if random.random() < 0.4:
            raise TimeoutError("temporaneo")
        return x
    inizio = time.perf_counter()
    r = await _riassumi(parallelo_con_retry(instabile, ids, max_contemporanee=3, tentativi=4))
    print(f"{'parallelo_con_retry':<30} {time.perf_counter() - inizio:5.2f}s  {r}")
    urls = [f"https://{h}/p{i}" for h in ("a.com", "b.com") for i in range(4)]
    inizio = time.perf_counter()
    r = await _riassumi(limite_per_chiave(lambda u: asyncio.sleep(0.1, u), urls, lambda u: u.split("/")[2], 2))
    print(f"{'limite_per_chiave (2/host)':<30} {time.perf_counter() - inizio:5.2f}s  {r}")

    async def raddoppia(x):
        await asyncio.sleep(0.02)
        return x * 2

    async def piu_uno(x):
        await asyncio.sleep(0.02)
        return x + 1
    print(f"{'pipeline_a_stadi':<30} {sorted(await pipeline_a_stadi(range(6), raddoppia, piu_uno))}")
    print(f"{'avvia_tutti_insieme':<30} {await avvia_tutti_insieme(raddoppia, 4)}")

    async def fallisce():
        raise ValueError("ops")
    lancia_in_background(raddoppia(1))
    lancia_in_background(fallisce())
    await asyncio.sleep(0.05)
    print(f"{'lancia_in_background':<30} task ancora vivi: {len(_TASK_IN_BACKGROUND)}")


async def _riassumi(coro):
    ok, ko = await coro
    return f"ok={len(ok)} falliti={sorted(ko)}"


if __name__ == "__main__":
    asyncio.run(demo())
    asyncio.run(demo_extra())
    print(f"{'chiama_async_da_codice_sync':<30} {chiama_async_da_codice_sync(lambda: scarica(1))}")
