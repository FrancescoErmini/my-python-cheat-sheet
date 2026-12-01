"""
ESERCIZIO 2 - Asyncio: lo stesso scenario di scarica(id), versione async
==========================================================================
`scarica(id)` è ora una coroutine (async def) che impiega ~0.2s.
Alcuni id falliscono sempre. Scarica tutti gli id in IDS, stampa i tempi.

PARTE 1 - await in serie (3')
    Un await dopo l'altro. Errori gestiti senza fermarsi. (~3s: async NON è magia)
PARTE 2 - gather (5')
    Tutte insieme con asyncio.gather. Cosa succede al primo errore?
PARTE 3 - gather con return_exceptions=True (5')
    Separa riusciti e falliti.
PARTE 4 - as_completed / TaskGroup (7')
    Gestisci i risultati man mano che arrivano; poi TaskGroup (3.11+).
PARTE 5 - Semaphore: max 3 chiamate contemporanee (5')
    Misura il picco di concorrenza.
PARTE 6 - Producer / consumer con asyncio.Queue (10')
    3 worker; si fermano da soli quando gli id finiscono.
PARTE 7 - Timeout e retry (7')
    asyncio.timeout per id lento, retry con backoff per errori temporanei.
PARTE 8 - Chiamare codice BLOCCANTE da async (5')
    time.sleep / requests dentro async blocca tutto: usa asyncio.to_thread.

KEYWORDS: asyncio, gather, return_exceptions, as_completed, TaskGroup,
          Semaphore, asyncio.Queue, sentinel, asyncio.timeout, wait_for,
          retry, to_thread, event loop bloccato
"""
import asyncio
import time

IDS = list(range(1, 16))
FALLISCONO = {4, 9, 13}


async def scarica(id: int) -> str:
    await asyncio.sleep(0.2)          # I/O asincrono: il loop intanto fa altro
    if id in FALLISCONO:
        raise ConnectionError(f"id {id} non disponibile")
    return f"dati-{id}"


# =============================================================================
# PARTE 1 - await in serie
# Ogni await aspetta la fine prima di passare al prossimo -> ~3s come il for
# sincrono. Async diventa veloce solo quando lanci più coroutine INSIEME.
# =============================================================================
async def parte1() -> None:
    inizio = time.perf_counter()
    ok, falliti = {}, []
    for id in IDS:
        try:
            ok[id] = await scarica(id)
        except ConnectionError:
            falliti.append(id)
    print(f"PARTE 1 serie: {len(ok)} ok, falliti {falliti} in {time.perf_counter() - inizio:.2f}s")


# =============================================================================
# PARTE 2 - gather
# Lancia tutte le coroutine insieme -> ~0.2s totali.
# Al primo errore gather RILANCIA l'eccezione e perdi tutti i risultati
# (le altre coroutine continuano a girare in background).
# =============================================================================
async def parte2() -> None:
    inizio = time.perf_counter()
    try:
        await asyncio.gather(*(scarica(id) for id in IDS))
    except ConnectionError as e:
        print(f"   gather si ferma: {e} -> nessun risultato")
    print(f"PARTE 2 gather: {time.perf_counter() - inizio:.2f}s")


# =============================================================================
# PARTE 3 - gather(return_exceptions=True)
# Le eccezioni diventano VALORI nella lista risultati (stesso ordine di IDS).
# Poi separi con isinstance(r, Exception).
# =============================================================================
async def parte3() -> None:
    inizio = time.perf_counter()
    risultati = await asyncio.gather(*(scarica(id) for id in IDS), return_exceptions=True)
    ok = {id: r for id, r in zip(IDS, risultati) if not isinstance(r, Exception)}
    falliti = [id for id, r in zip(IDS, risultati) if isinstance(r, Exception)]
    print(f"PARTE 3 return_exceptions: {len(ok)} ok, falliti {falliti} in {time.perf_counter() - inizio:.2f}s")


# =============================================================================
# PARTE 4 - as_completed e TaskGroup
# as_completed: risultati in ordine di ARRIVO. Per sapere l'id, la coroutine
# restituisce (id, risultato) tramite un piccolo wrapper.
# TaskGroup (3.11+): "structured concurrency"; se un task fallisce, cancella
# gli altri e solleva un ExceptionGroup -> gestisci gli errori DENTRO il task.
# =============================================================================
async def scarica_con_id(id: int) -> tuple[int, str | None, Exception | None]:
    try:
        return id, await scarica(id), None
    except ConnectionError as e:
        return id, None, e


async def parte4() -> None:
    inizio = time.perf_counter()
    ok, falliti = {}, []
    for coro in asyncio.as_completed([scarica_con_id(id) for id in IDS]):
        id, dati, err = await coro
        if err:
            falliti.append(id)
        else:
            ok[id] = dati
    print(f"PARTE 4a as_completed: {len(ok)} ok, falliti {sorted(falliti)} in {time.perf_counter() - inizio:.2f}s")

    inizio = time.perf_counter()
    async with asyncio.TaskGroup() as tg:
        tasks = [tg.create_task(scarica_con_id(id)) for id in IDS]
    # qui tutti i task sono finiti
    falliti = [t.result()[0] for t in tasks if t.result()[2]]
    print(f"PARTE 4b TaskGroup: falliti {falliti} in {time.perf_counter() - inizio:.2f}s")


# =============================================================================
# PARTE 5 - Semaphore
# Semaphore(3): al massimo 3 coroutine dentro `async with sem`. Le altre
# ASPETTANO senza bloccare il loop. 15 id / 3 = 5 turni x 0.2 = ~1s.
# NB: limita la concorrenza, NON le richieste al minuto (quello è un rate limiter).
# =============================================================================
async def parte5() -> None:
    inizio = time.perf_counter()
    sem = asyncio.Semaphore(3)
    in_corso = picco = 0

    async def limitata(id: int):
        nonlocal in_corso, picco
        async with sem:
            in_corso += 1
            picco = max(picco, in_corso)
            try:
                return await scarica_con_id(id)
            finally:
                in_corso -= 1

    risultati = await asyncio.gather(*(limitata(id) for id in IDS))
    falliti = [id for id, _, err in risultati if err]
    print(f"PARTE 5 Semaphore(3): picco={picco}, falliti {falliti} in {time.perf_counter() - inizio:.2f}s")


# =============================================================================
# PARTE 6 - Producer / consumer con asyncio.Queue
# Come la versione con thread, ma con await. Sentinel None per ogni worker.
# Niente lock: tra due await il codice non viene interrotto (un solo thread).
# Vantaggio rispetto a gather+Semaphore: non crei 10.000 task in memoria.
# =============================================================================
async def parte6() -> None:
    inizio = time.perf_counter()
    coda: asyncio.Queue[int | None] = asyncio.Queue(maxsize=5)
    ok, falliti = {}, []

    async def producer() -> None:
        for id in IDS:
            await coda.put(id)               # aspetta se la coda è piena
        for _ in range(3):
            await coda.put(None)

    async def worker(nome: str) -> None:
        while (id := await coda.get()) is not None:
            try:
                ok[id] = await scarica(id)
            except ConnectionError:
                falliti.append(id)
        print(f"   {nome} si ferma")

    await asyncio.gather(producer(), *(worker(f"worker-{i}") for i in range(3)))
    print(f"PARTE 6 Queue: {len(ok)} ok, falliti {sorted(falliti)} in {time.perf_counter() - inizio:.2f}s")


# =============================================================================
# PARTE 7 - Timeout e retry
# asyncio.timeout(s) (3.11+, oppure asyncio.wait_for) CANCELLA davvero la
# coroutine lenta (a differenza dei thread). Il retry riprova solo errori
# temporanei (TimeoutError), con backoff esponenziale e massimo tentativi.
# =============================================================================
tentativi: dict[int, int] = {}


async def scarica_instabile(id: int) -> str:
    tentativi[id] = tentativi.get(id, 0) + 1
    lento = id == 7 and tentativi[id] == 1       # id 7 lentissimo solo la prima volta
    await asyncio.sleep(2 if lento else 0.1)
    if id in FALLISCONO:
        raise ConnectionError(f"id {id} non disponibile")
    return f"dati-{id}"


async def con_timeout_e_retry(id: int, max_tentativi: int = 3) -> str:
    for i in range(max_tentativi):
        try:
            async with asyncio.timeout(0.5):
                return await scarica_instabile(id)
        except TimeoutError:
            if i == max_tentativi - 1:
                raise
            await asyncio.sleep(0.05 * 2 ** i)   # backoff
    raise AssertionError("non raggiungibile")


async def parte7() -> None:
    inizio = time.perf_counter()
    risultati = await asyncio.gather(*(con_timeout_e_retry(id) for id in IDS), return_exceptions=True)
    falliti = {id: type(r).__name__ for id, r in zip(IDS, risultati) if isinstance(r, Exception)}
    print(f"PARTE 7 timeout+retry: id 7 tentativi={tentativi[7]}, falliti {falliti} "
          f"in {time.perf_counter() - inizio:.2f}s")


# =============================================================================
# PARTE 8 - Codice bloccante dentro async
# time.sleep (o requests.get, o un SDK sincrono) dentro una coroutine BLOCCA
# l'event loop: nessun'altra coroutine avanza -> torni a ~3s.
# Soluzione: asyncio.to_thread(funzione_bloccante, args) la esegue in un thread.
# =============================================================================
def scarica_bloccante(id: int) -> str:
    time.sleep(0.2)
    return f"dati-{id}"


async def parte8() -> None:
    async def sbagliato(id: int) -> str:
        return scarica_bloccante(id)                         # blocca il loop!

    async def giusto(id: int) -> str:
        return await asyncio.to_thread(scarica_bloccante, id)

    for nome, fn in (("bloccante", sbagliato), ("to_thread", giusto)):
        inizio = time.perf_counter()
        await asyncio.gather(*(fn(id) for id in IDS))
        print(f"PARTE 8 {nome}: {time.perf_counter() - inizio:.2f}s")


async def main() -> None:
    await parte1()
    await parte2()
    await parte3()
    await parte4()
    await parte5()
    await parte6()
    await parte7()
    await parte8()


if __name__ == "__main__":
    asyncio.run(main())        # in Jupyter: await main()
