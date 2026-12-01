"""
RICETTE ASYNCIO - una funzione per ogni caso d'uso tipico
==========================================================
Trova il tuo caso nella tabella, vai alla funzione: sotto la firma trovi
USA QUANDO / COSA FA / ATTENZIONE. Demo: `python 03_asyncio/00_ricette_asyncio.py`

Asyncio = tante attese I/O (HTTP, DB, socket) in UN thread. Non accelera il lavoro CPU.
In Jupyter usa `await main()` invece di asyncio.run(main()).

<!-- INDICE -->
INDICE (caso d'uso -> funzione)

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
<!-- /INDICE -->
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
    USA QUANDO: devi lanciare tante chiamate async insieme e nessuna dovrebbe fallire.
    COSA FA:    asyncio.gather -> lista di risultati nello STESSO ORDINE degli input.
    ATTENZIONE: al primo errore gather lo rilancia e perdi gli altri risultati
                (le altre coroutine NON vengono cancellate). Con errori possibili
                usa ok_e_falliti o al_primo_errore_cancella_tutto.
    """
    return await asyncio.gather(*(fn(x) for x in items))


async def ok_e_falliti(fn: Callable[[Any], Awaitable], items: Iterable) -> tuple[dict, dict]:
    """
    USA QUANDO: alcune chiamate possono fallire e vuoi tutti i risultati, con
                riusciti e falliti separati.
    COSA FA:    gather(return_exceptions=True): le eccezioni diventano valori;
                poi separa con isinstance. Restituisce (ok, falliti) per item.
    ATTENZIONE: CancelledError non è Exception (è BaseException): non viene mescolata.
    """
    items = list(items)
    risultati = await asyncio.gather(*(fn(x) for x in items), return_exceptions=True)
    ok = {x: r for x, r in zip(items, risultati) if not isinstance(r, BaseException)}
    falliti = {x: r for x, r in zip(items, risultati) if isinstance(r, BaseException)}
    return ok, falliti


async def man_mano_che_arrivano(fn: Callable[[Any], Awaitable], items: Iterable,
                                on_result: Callable[[Any, Any], None]) -> None:
    """
    USA QUANDO: vuoi gestire ogni risultato appena è pronto (salvare, mostrare
                progresso, streaming verso il client).
    COSA FA:    asyncio.as_completed; un wrapper restituisce (item, risultato|errore)
                così sai a chi appartiene.
    ATTENZIONE: as_completed restituisce coroutine nell'ordine di FINE, non di input.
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
    USA QUANDO: "tutto o niente": se una chiamata fallisce le altre sono inutili
                e vanno CANCELLATE (fail-fast, structured concurrency).
    COSA FA:    asyncio.TaskGroup (3.11+): al primo errore cancella i task fratelli
                e solleva un ExceptionGroup. Se tutto ok -> risultati in ordine.
    ATTENZIONE: catturalo con `except* TipoErrore` oppure `except ExceptionGroup`.
    """
    async with asyncio.TaskGroup() as tg:
        tasks = [tg.create_task(fn(x)) for x in items]
    return [t.result() for t in tasks]


async def primo_che_risponde(*coros: Awaitable) -> Any:
    """
    USA QUANDO: chiedi la stessa cosa a più sorgenti e ti basta la PRIMA risposta
                valida (repliche, provider alternativi, hedging).
    COSA FA:    asyncio.wait(FIRST_COMPLETED) in ciclo; appena un task riesce
                cancella gli altri e restituisce il risultato.
    ATTENZIONE: se falliscono tutti rilancia l'ultimo errore.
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
    USA QUANDO: hai migliaia di chiamate ma il server (o tu) ne regge solo N insieme.
    COSA FA:    asyncio.Semaphore(N) attorno a ogni chiamata + ok_e_falliti.
    ATTENZIONE: crea comunque una coroutine per ogni item (memoria); per milioni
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
    USA QUANDO: l'API accetta al massimo N richieste al secondo (altrimenti 429).
    COSA FA:    ogni chiamata prenota il suo "turno" (un orario) distanziato di
                1/per_secondo dal precedente e dorme fino ad allora.
    ATTENZIONE: per burst controllati usa un token bucket (10_resilience).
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
    USA QUANDO: una singola chiamata non deve durare più di N secondi.
    COSA FA:    asyncio.timeout (3.11+) CANCELLA la coroutine allo scadere;
                restituisce default invece di sollevare TimeoutError.
    ATTENZIONE: equivalente pre-3.11: await asyncio.wait_for(coro, secondi).
    """
    try:
        async with asyncio.timeout(secondi):
            return await coro
    except TimeoutError:
        return default


async def con_scadenza_totale(fn: Callable[[Any], Awaitable], items: Iterable,
                              secondi: float) -> tuple[dict, list]:
    """
    USA QUANDO: hai un budget di tempo per TUTTO il batch e prendi ciò che arriva.
    COSA FA:    asyncio.wait(tasks, timeout): restituisce (ok dei finiti, item non finiti);
                i non finiti vengono cancellati.
    ATTENZIONE: i finiti con errore sono esclusi da ok.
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
    USA QUANDO: una chiamata può fallire in modo temporaneo e va riprovata.
    COSA FA:    retry con backoff esponenziale + jitter; opzionale timeout per tentativo.
    ATTENZIONE: fn è una FUNZIONE che crea la coroutine (lambda: scarica(1)):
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
    USA QUANDO: tantissimi item, o item che arrivano nel tempo (producer/consumer);
                vuoi N worker fissi e memoria limitata.
    COSA FA:    asyncio.Queue limitata + producer + N worker; sentinel None per worker.
    ATTENZIONE: gestisci gli errori nel worker; un sentinel per ogni worker.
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
    USA QUANDO: serve un'attività ripetuta in background (heartbeat, refresh token,
                polling) da fermare in modo pulito.
    COSA FA:    crea un Task con un ciclo infinito; lo cancella dopo `durata`;
                il task intercetta CancelledError, fa cleanup e la rilancia.
    ATTENZIONE: tieni un riferimento al task (altrimenti può essere garbage-collected)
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
    USA QUANDO: vuoi esporre i risultati come stream (`async for`), es. risposta
                in streaming, paginazione di un'API.
    COSA FA:    async generator: yield di ogni risultato appena pronto.
    ATTENZIONE: si consuma con `async for x in stream_risultati(...)`.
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
    USA QUANDO: devi usare una libreria SINCRONA (requests, SDK, file, time.sleep)
                dentro codice async.
    COSA FA:    asyncio.to_thread(fn, *args): la esegue in un thread, il loop resta libero.
    ATTENZIONE: chiamarla direttamente BLOCCA l'event loop e tutte le altre task.
                Cancellare l'await non ferma il thread.
    """
    return await asyncio.to_thread(fn, *args)


async def cpu_in_processi(fn: Callable, items: list, workers: int = 2) -> list:
    """
    USA QUANDO: in un'app async devi fare calcoli pesanti (parsing, hashing, ML).
    COSA FA:    loop.run_in_executor(ProcessPoolExecutor, fn, x) per ogni item + gather.
    ATTENZIONE: fn deve essere a livello di modulo (pickle); serve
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
    USA QUANDO: più coroutine aggiornano lo stesso stato e TRA lettura e scrittura
                c'è un await (es. leggi saldo, await chiamata, scrivi saldo).
    COSA FA:    asyncio.Lock attorno alla sezione critica.
    ATTENZIONE: senza await nella sezione critica il lock NON serve (un solo thread,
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
    USA QUANDO: molte coroutine chiedono la stessa cosa nello stesso momento
                (cache miss) e vuoi UNA sola chiamata reale (singleflight).
    COSA FA:    salva il Task in un dict per chiave; gli altri fanno await dello stesso Task.
    ATTENZIONE: nessun await tra controllo e inserimento. In produzione rimuovi
                i task falliti, così la prossima richiesta riprova.
    """
    if chiave not in cache:
        cache[chiave] = asyncio.create_task(fn())
    return await cache[chiave]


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


async def _riassumi(coro):
    ok, ko = await coro
    return f"ok={len(ok)} falliti={sorted(ko)}"


if __name__ == "__main__":
    asyncio.run(demo())
