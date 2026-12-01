"""
RICETTE MULTIPROCESSING - una funzione per ogni caso d'uso tipico
==================================================================
Trova il tuo caso nella tabella, vai alla funzione: sotto la firma trovi
USA QUANDO / COSA FA / ATTENZIONE. Demo: `python 02_multiprocessing/00_recipes_multiprocessing.py`

Processi = parallelismo VERO per lavoro CPU-bound in Python (ogni processo ha il suo GIL).
Regole d'oro: funzioni a livello di modulo (pickle), argomenti/risultati serializzabili,
e `if __name__ == "__main__":` nello script.

<!-- INDEX -->
INDEX (use case -> function)

1. ESEGUIRE CALCOLI IN PARALLELO

  - parallelo_cpu()                        lavoro CPU-bound (calcoli, parsing, compressione, immagini) su tanti elementi indipendenti.
  - parallelo_cpu_tanti_piccoli()          hai MOLTI task piccoli (migliaia/milioni di elementi veloci).
  - parallelo_cpu_ok_e_falliti()           alcuni calcoli possono sollevare eccezioni e vuoi comunque tutti i risultati, separati in riusciti e falliti.
  - parallelo_cpu_risultati_in_streaming() vuoi processare i risultati appena pronti senza tenerli tutti in memoria e non ti interessa l'ordine.
  - map_reduce()                           devi aggregare tanti dati (contare parole, sommare statistiche) in parallelo.
  - con_timeout()                          un calcolo potrebbe non terminare (input patologico) e vuoi ucciderlo davvero dopo N secondi.

2. RISORSE E STATO TRA PROCESSI

  - risorsa_costosa_per_processo()         ogni processo ha bisogno di una risorsa costosa (modello ML, connessione, dizionario grande) da caricare UNA volta, non per item.
  - contatore_condiviso_tra_processi()     devi davvero condividere un numero tra processi (contatore globale).
  - dizionario_condiviso_tra_processi()    più processi devono scrivere in una struttura dati comune (dict, list).
  - producer_consumer_processi()           pipeline producer/consumer con lavoro CPU pesante per item.
  - scegli_thread_o_processi()             non sai se usare thread, processi o asyncio.

3. ALTRI CASI TIPICI

  - piu_argomenti()                        la funzione da parallelizzare prende PIÙ argomenti.
  - parallelo_cpu_con_retry()              lavoro in processi che può fallire in modo temporaneo e va riprovato.
  - parallelo_cpu_stop_al_primo_errore()   "tutto o niente": al primo errore non ha senso continuare.
  - parallelo_cpu_con_progresso()          calcoli lunghi in processi e vuoi mostrare l'avanzamento.
  - memoria_condivisa_grande_array()       un array GRANDE deve essere letto da più processi e copiarlo (pickle) a ciascuno costerebbe troppo.
<!-- /INDEX -->
"""
import multiprocessing as mp
import os
import time
from collections import Counter
from collections.abc import Callable, Iterable
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from typing import Any


def cpu_pesante(n: int) -> int:
    """Lavoro CPU finto per le demo."""
    if n < 0:
        raise ValueError(f"n negativo: {n}")
    return sum(i * i for i in range(n))


# =============================================================================
# 1. ESEGUIRE CALCOLI IN PARALLELO
# =============================================================================
def parallelo_cpu(fn: Callable, items: Iterable, workers: int | None = None) -> list:
    """
    USE WHEN:   lavoro CPU-bound (calcoli, parsing, compressione, immagini) su
                tanti elementi indipendenti.
    WHAT IT DOES:ProcessPoolExecutor.map -> risultati in ordine. workers=None usa os.cpu_count().
    WATCH OUT:  al primo errore l'eccezione esce durante l'iterazione (come con i thread).
                Per lavoro I/O usa i thread: i processi costano di più.
    """
    with ProcessPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(fn, items))


def parallelo_cpu_tanti_piccoli(fn: Callable, items: list, workers: int = 4,
                                chunksize: int = 1000) -> list:
    """
    USE WHEN:   hai MOLTI task piccoli (migliaia/milioni di elementi veloci).
    WHAT IT DOES:map con chunksize: invia gli elementi ai processi a blocchi,
                riducendo l'overhead di comunicazione (pickle + IPC).
    WATCH OUT:  chunksize=1 (default) con tanti item piccoli può essere più lento
                della versione seriale.
    """
    with ProcessPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(fn, items, chunksize=chunksize))


def parallelo_cpu_ok_e_falliti(fn: Callable, items: Iterable, workers: int = 4) -> tuple[dict, dict]:
    """
    USE WHEN:   alcuni calcoli possono sollevare eccezioni e vuoi comunque tutti
                i risultati, separati in riusciti e falliti.
    WHAT IT DOES:submit + as_completed; l'eccezione del processo figlio riemerge
                in future.result() nel processo principale.
    WATCH OUT:  l'eccezione deve essere serializzabile (pickle) per tornare indietro.
    """
    ok, falliti = {}, {}
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(fn, x): x for x in items}
        for fut in as_completed(futures):
            try:
                ok[futures[fut]] = fut.result()
            except Exception as e:
                falliti[futures[fut]] = e
    return ok, falliti


def parallelo_cpu_risultati_in_streaming(fn: Callable, items: Iterable, workers: int = 4) -> list:
    """
    USE WHEN:   vuoi processare i risultati appena pronti senza tenerli tutti in
                memoria e non ti interessa l'ordine.
    WHAT IT DOES:multiprocessing.Pool.imap_unordered: iteratore lazy dei risultati.
    WATCH OUT:  Pool ha anche apply_async, starmap (più argomenti), imap (ordinato).
    """
    out = []
    with mp.Pool(workers) as pool:
        for r in pool.imap_unordered(fn, items, chunksize=2):
            out.append(r)                      # es. scrivi su file subito
    return out


def map_reduce(testi: list[str], workers: int = 4) -> Counter:
    """
    USE WHEN:   devi aggregare tanti dati (contare parole, sommare statistiche)
                in parallelo.
    WHAT IT DOES:MAP: ogni processo restituisce un Counter parziale del suo blocco;
                REDUCE: il main somma i Counter. Niente stato condiviso.
    WATCH OUT:  è il modo PREFERITO di condividere risultati tra processi:
                restituirli, non scrivere su variabili globali.
    """
    blocchi = [testi[i::workers] for i in range(workers)]
    with ProcessPoolExecutor(workers) as pool:
        parziali = pool.map(conta_parole, blocchi)
    return sum(parziali, Counter())


def conta_parole(blocco: list[str]) -> Counter:
    c: Counter = Counter()
    for t in blocco:
        c.update(t.lower().split())
    return c


def con_timeout(fn: Callable, x: Any, secondi: float) -> Any:
    """
    USE WHEN:   un calcolo potrebbe non terminare (input patologico) e vuoi
                ucciderlo davvero dopo N secondi.
    WHAT IT DOES:lancia un mp.Process dedicato e lo termina (terminate) allo scadere;
                il risultato torna tramite una mp.Queue.
    WATCH OUT:  a differenza dei thread, i processi SI POSSONO uccidere.
                future.result(timeout) del pool smette solo di aspettare.
    """
    q: mp.Queue = mp.Queue()
    p = mp.Process(target=_esegui_in_coda, args=(fn, x, q))
    p.start()
    p.join(secondi)
    if p.is_alive():
        p.terminate()
        p.join()
        return "TIMEOUT"
    return q.get()


def _esegui_in_coda(fn, x, q) -> None:
    q.put(fn(x))


def dormi_e_restituisci(s: float) -> str:
    time.sleep(s)
    return f"finito dopo {s}s"


# =============================================================================
# 2. RISORSE E STATO TRA PROCESSI
# =============================================================================
_modello = None


def _init_worker(nome: str) -> None:
    global _modello
    _modello = f"{nome} caricato nel processo {os.getpid()}"   # es. carica un modello ML


def _usa_modello(x: int) -> str:
    return f"{x} -> {_modello is not None}"


def risorsa_costosa_per_processo(items: list, workers: int = 2) -> list:
    """
    USE WHEN:   ogni processo ha bisogno di una risorsa costosa (modello ML,
                connessione, dizionario grande) da caricare UNA volta, non per item.
    WHAT IT DOES:ProcessPoolExecutor(initializer=..., initargs=...): l'initializer
                gira una volta per processo e salva la risorsa in una globale del processo.
    WATCH OUT:  la risorsa vive in OGNI processo (memoria x N).
    """
    with ProcessPoolExecutor(workers, initializer=_init_worker, initargs=("modello-v1",)) as pool:
        return list(pool.map(_usa_modello, items))


def _incrementa(contatore, n: int) -> None:
    for _ in range(n):
        with contatore.get_lock():
            contatore.value += 1


def contatore_condiviso_tra_processi(n_processi: int = 4, n: int = 1000) -> int:
    """
    USE WHEN:   devi davvero condividere un numero tra processi (contatore globale).
    WHAT IT DOES:multiprocessing.Value("i", 0) in memoria condivisa + get_lock().
    WATCH OUT:  le variabili globali NON sono condivise (ogni processo ha una copia).
                `+=` non è atomico: serve il lock. Se puoi, usa map_reduce.
    """
    contatore = mp.Value("i", 0)
    procs = [mp.Process(target=_incrementa, args=(contatore, n)) for _ in range(n_processi)]
    for p in procs:
        p.start()
    for p in procs:
        p.join()
    return contatore.value


def _registra(d, k) -> None:
    d[k] = os.getpid()


def dizionario_condiviso_tra_processi(chiavi: list[str]) -> dict:
    """
    USE WHEN:   più processi devono scrivere in una struttura dati comune (dict, list).
    WHAT IT DOES:mp.Manager().dict(): proxy verso un processo server che tiene il dict.
    WATCH OUT:  ogni accesso passa per IPC (lento); le operazioni composte
                (leggi-modifica-scrivi) richiedono comunque un Manager().Lock().
    """
    with mp.Manager() as manager:
        d = manager.dict()
        procs = [mp.Process(target=_registra, args=(d, k)) for k in chiavi]
        for p in procs:
            p.start()
        for p in procs:
            p.join()
        return dict(d)


def _worker_coda(entrata, uscita) -> None:
    while (x := entrata.get()) is not None:
        uscita.put((x, cpu_pesante(x)))


def producer_consumer_processi(items: list, n_worker: int = 3) -> dict:
    """
    USE WHEN:   pipeline producer/consumer con lavoro CPU pesante per item.
    WHAT IT DOES:mp.Queue di input + mp.Queue di output; N processi worker;
                sentinel None per ognuno.
    WATCH OUT:  leggi la coda di output PRIMA di fare join() dei processi:
                un processo con dati non letti in coda può non terminare.
    """
    entrata, uscita = mp.Queue(), mp.Queue()
    procs = [mp.Process(target=_worker_coda, args=(entrata, uscita)) for _ in range(n_worker)]
    for p in procs:
        p.start()
    for x in items:
        entrata.put(x)
    for _ in procs:
        entrata.put(None)
    risultati = dict(uscita.get() for _ in items)    # prima leggi...
    for p in procs:
        p.join()                                      # ...poi join
    return risultati


def scegli_thread_o_processi(tipo_lavoro: str) -> str:
    """
    USE WHEN:   non sai se usare thread, processi o asyncio.
    WHAT IT DOES:regola pratica: I/O con libreria sync -> thread; I/O con tante
                connessioni e libreria async -> asyncio; CPU in Python puro -> processi;
                CPU in NumPy/librerie C che rilasciano il GIL -> anche thread.
    WATCH OUT:  misura sempre; l'overhead dei processi può annullare il guadagno.
    """
    return {"io_sync": "ThreadPoolExecutor", "io_async": "asyncio",
            "cpu_python": "ProcessPoolExecutor", "cpu_numpy": "ThreadPoolExecutor"}[tipo_lavoro]


# =============================================================================
# 3. ALTRI CASI TIPICI
# =============================================================================
def potenza(base: int, esponente: int) -> int:
    return base ** esponente


def piu_argomenti(coppie: list[tuple[int, int]], workers: int = 4) -> list:
    """
    USE WHEN:   la funzione da parallelizzare prende PIÙ argomenti.
    WHAT IT DOES:Pool.starmap(fn, [(a1, b1), (a2, b2)]); con ProcessPoolExecutor:
                pool.map(fn, lista_a, lista_b) (zip degli iterabili).
    WATCH OUT:  per argomenti fissi usa functools.partial(fn, fisso) (è picklabile).
    """
    with mp.Pool(workers) as pool:
        return pool.starmap(potenza, coppie)


def _con_retry(fn: Callable, tentativi: int, x: Any) -> Any:
    for i in range(tentativi):
        try:
            return fn(x)
        except (TimeoutError, ConnectionError, OSError):
            if i == tentativi - 1:
                raise
            time.sleep(0.01 * 2 ** i)


def parallelo_cpu_con_retry(fn: Callable, items: Iterable, tentativi: int = 3,
                            workers: int = 4) -> tuple[dict, dict]:
    """
    USE WHEN:   lavoro in processi che può fallire in modo temporaneo e va riprovato.
    WHAT IT DOES:functools.partial(_con_retry, fn, tentativi) a livello di modulo:
                il retry gira DENTRO il processo figlio; poi ok/falliti come sopra.
    WATCH OUT:  lambda e funzioni annidate NON sono picklabili: usa funzioni di modulo
                + partial.
    """
    import functools
    return parallelo_cpu_ok_e_falliti(functools.partial(_con_retry, fn, tentativi), items, workers)


def parallelo_cpu_stop_al_primo_errore(fn: Callable, items: list, workers: int = 4) -> list:
    """
    USE WHEN:   "tutto o niente": al primo errore non ha senso continuare.
    WHAT IT DOES:wait(FIRST_EXCEPTION) e poi shutdown(cancel_futures=True) annulla i
                task non ancora partiti; rilancia l'errore.
    WATCH OUT:  i task già in esecuzione finiscono comunque.
    """
    from concurrent.futures import FIRST_EXCEPTION, wait
    pool = ProcessPoolExecutor(workers)
    futures = [pool.submit(fn, x) for x in items]
    finiti, _ = wait(futures, return_when=FIRST_EXCEPTION)
    errori = [f.exception() for f in finiti if f.exception()]
    pool.shutdown(wait=True, cancel_futures=True)
    if errori:
        raise errori[0]
    return [f.result() for f in futures]


def parallelo_cpu_con_progresso(fn: Callable, items: list, workers: int = 4) -> dict:
    """
    USE WHEN:   calcoli lunghi in processi e vuoi mostrare l'avanzamento.
    WHAT IT DOES:as_completed nel processo principale: stampa "k/N" a ogni risultato.
    WATCH OUT:  non stampare dai processi figli (output mescolato): fallo nel main.
    """
    out = {}
    with ProcessPoolExecutor(workers) as pool:
        futures = {pool.submit(fn, x): x for x in items}
        for k, fut in enumerate(as_completed(futures), 1):
            out[futures[fut]] = fut.result()
            if k in (1, len(items)):
                print(f"   avanzamento {k}/{len(items)}")
    return out


def _somma_blocco(nome: str, inizio: int, fine: int) -> int:
    from multiprocessing import shared_memory
    shm = shared_memory.SharedMemory(name=nome)
    dati = shm.buf.cast("q")                # vista come interi a 64 bit, niente copia
    fetta = dati[inizio:fine]
    try:
        return sum(fetta)
    finally:
        fetta.release()                     # rilascia le viste prima di close()
        dati.release()
        shm.close()


def memoria_condivisa_grande_array(n: int = 1_000_000, workers: int = 4) -> int:
    """
    USE WHEN:   un array GRANDE deve essere letto da più processi e copiarlo
                (pickle) a ciascuno costerebbe troppo.
    WHAT IT DOES:multiprocessing.shared_memory: il main crea il blocco e ci scrive;
                i figli lo aprono per nome e leggono la loro fetta senza copie.
    WATCH OUT:  chiudi (close) in ogni processo e libera (unlink) nel main.
                Con NumPy: np.ndarray(shape, dtype, buffer=shm.buf).
    """
    import array
    from multiprocessing import shared_memory
    dati = array.array("q", range(n))
    shm = shared_memory.SharedMemory(create=True, size=dati.itemsize * n)
    try:
        shm.buf[:len(dati.tobytes())] = dati.tobytes()
        passo = n // workers
        blocchi = [(shm.name, i * passo, n if i == workers - 1 else (i + 1) * passo) for i in range(workers)]
        with mp.Pool(workers) as pool:
            return sum(pool.starmap(_somma_blocco, blocchi))
    finally:
        shm.close()
        shm.unlink()


# =============================================================================
# DEMO
# =============================================================================
if __name__ == "__main__":
    def t(nome, fn):
        inizio = time.perf_counter()
        r = fn()
        print(f"{nome:<36} {time.perf_counter() - inizio:5.2f}s  {str(r)[:90]}")

    lavoro = [2_000_000] * 4
    t("seriale (confronto)", lambda: len([cpu_pesante(n) for n in lavoro]))
    t("thread (GIL: nessun guadagno)", lambda: len(list(ThreadPoolExecutor(4).map(cpu_pesante, lavoro))))
    t("parallelo_cpu", lambda: len(parallelo_cpu(cpu_pesante, lavoro, 4)))
    t("parallelo_cpu_tanti_piccoli", lambda: len(parallelo_cpu_tanti_piccoli(cpu_pesante, [100] * 50_000)))
    t("parallelo_cpu_ok_e_falliti", lambda: (lambda ok, ko: f"ok={sorted(ok)} falliti={sorted(ko)}")(
        *parallelo_cpu_ok_e_falliti(cpu_pesante, [10, -1, 20, -2])))
    t("parallelo_cpu_risultati_in_streaming", lambda: sorted(parallelo_cpu_risultati_in_streaming(cpu_pesante, [10, 20, 30])))
    t("map_reduce", lambda: map_reduce(["a b a", "b c", "a"] * 1000).most_common(2))
    t("con_timeout (1s, limite 0.2)", lambda: con_timeout(dormi_e_restituisci, 1, 0.2))
    t("con_timeout (0.05s, limite 1)", lambda: con_timeout(dormi_e_restituisci, 0.05, 1))
    t("risorsa_costosa_per_processo", lambda: risorsa_costosa_per_processo([1, 2, 3]))
    t("contatore_condiviso_tra_processi", contatore_condiviso_tra_processi)
    t("dizionario_condiviso_tra_processi", lambda: len(dizionario_condiviso_tra_processi(["a", "b", "c"])))
    t("producer_consumer_processi", lambda: len(producer_consumer_processi([100_000 + i for i in range(6)])))
    print("scegli_thread_o_processi('cpu_python') ->", scegli_thread_o_processi("cpu_python"))
    t("piu_argomenti", lambda: piu_argomenti([(2, 10), (3, 3)]))
    t("parallelo_cpu_con_retry", lambda: (lambda ok, ko: f"ok={sorted(ok)} falliti={sorted(ko)}")(
        *parallelo_cpu_con_retry(cpu_pesante, [10, -1, 20])))
    try:
        parallelo_cpu_stop_al_primo_errore(cpu_pesante, [10, -1, 2_000_000, 2_000_000])
    except ValueError as e:
        print(f"{'parallelo_cpu_stop_al_primo_errore':<36} fermato: {e}")
    t("parallelo_cpu_con_progresso", lambda: len(parallelo_cpu_con_progresso(cpu_pesante, [100_000 + i for i in range(8)])))
    t("memoria_condivisa_grande_array", lambda: memoria_condivisa_grande_array())
