"""
ESERCIZIO 1 - Threading: scaricare tanti id con una funzione lenta
====================================================================
Hai una funzione lenta, `scarica(id)`, che simula una chiamata di rete:
impiega ~0.2 secondi e restituisce una stringa. Alcuni id falliscono sempre.
Devi scaricare tutti gli id in IDS. Stampa i tempi di ogni parte.

PARTE 1 - In serie (3')
    Scarica tutti gli id uno dopo l'altro. Misura il tempo.
    Gli errori non devono fermare il programma.
PARTE 2 - Pool con map (5')
    Stessa cosa con un ThreadPoolExecutor da 5 thread, usando map.
    Cosa succede con gli id che falliscono?
PARTE 3 - Pool con submit + as_completed (7')
    Gestisci i risultati man mano che arrivano.
    Alla fine: risultati riusciti e id falliti, separati.
PARTE 4 - Contatore condiviso (5')
    Thread che incrementano un contatore globale di chiamate riuscite.
    Prima senza protezione, poi corretto.
PARTE 5 - Producer / consumer (10')
    Un thread mette gli id in una coda. 3 worker li prendono e li scaricano.
    Quando gli id finiscono, i worker si fermano da soli.
    Il main aspetta tutti e stampa i risultati.
BONUS
    PARTE 6 - timeout per singolo id con future.result(timeout=...)
    PARTE 7 - retry dentro il worker per errori temporanei

KEYWORDS: ThreadPoolExecutor, map, submit, as_completed, Lock, race condition,
          queue.Queue, sentinel, poison pill, task_done, join, producer consumer
"""
import queue
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

IDS = list(range(1, 16))
FALLISCONO = {4, 9, 13}          # questi id falliscono SEMPRE


def scarica(id: int) -> str:
    time.sleep(0.2)              # simula la rete (rilascia il GIL -> i thread aiutano)
    if id in FALLISCONO:
        raise ConnectionError(f"id {id} non disponibile")
    return f"dati-{id}"


# =============================================================================
# PARTE 1 - In serie
# Idea: un semplice for. try/except DENTRO il ciclo, così un errore salta
# solo quell'id e non ferma il programma. Tempo atteso: 15 x 0.2 = ~3s.
# =============================================================================
def parte1() -> None:
    inizio = time.perf_counter()
    ok, falliti = {}, []
    for id in IDS:
        try:
            ok[id] = scarica(id)
        except ConnectionError as e:
            falliti.append(id)
            print(f"   errore: {e}")
    print(f"PARTE 1 serie: {len(ok)} ok, falliti {falliti} in {time.perf_counter() - inizio:.2f}s")


# =============================================================================
# PARTE 2 - ThreadPoolExecutor.map
# Cosa cambia: 5 thread lavorano in parallelo -> ~3s / 5 = ~0.6s.
# ATTENZIONE: map restituisce i risultati IN ORDINE e, se una chiamata solleva
# un'eccezione, l'eccezione viene rilanciata quando ITERI su quel risultato:
# il ciclo si interrompe e perdi tutti i risultati successivi.
# Soluzione 2b: avvolgere la funzione in un "wrapper" che non solleva mai.
# =============================================================================
def scarica_sicuro(id: int) -> tuple[int, str | None, str | None]:
    try:
        return id, scarica(id), None
    except Exception as e:
        return id, None, str(e)


def parte2() -> None:
    inizio = time.perf_counter()
    risultati = []
    try:
        with ThreadPoolExecutor(max_workers=5) as pool:
            for r in pool.map(scarica, IDS):          # ordine = ordine di IDS
                risultati.append(r)
    except ConnectionError as e:
        print(f"   2a: map si ferma al primo errore ({e}); raccolti solo {len(risultati)} risultati")
    print(f"PARTE 2a map 'nudo': {time.perf_counter() - inizio:.2f}s")

    inizio = time.perf_counter()
    with ThreadPoolExecutor(max_workers=5) as pool:
        tutti = list(pool.map(scarica_sicuro, IDS))
    ok = {id: dati for id, dati, err in tutti if err is None}
    falliti = [id for id, dati, err in tutti if err is not None]
    print(f"PARTE 2b map + wrapper: {len(ok)} ok, falliti {falliti} in {time.perf_counter() - inizio:.2f}s")


# =============================================================================
# PARTE 3 - submit + as_completed
# Cosa cambia: submit restituisce un Future per ogni id; as_completed li
# restituisce nell'ordine in cui FINISCONO (non in ordine di id).
# Mappa future -> id per sapere chi è fallito. future.result() rilancia
# l'eccezione del thread: la catturiamo per ogni future separatamente.
# =============================================================================
def parte3() -> tuple[dict[int, str], list[int]]:
    inizio = time.perf_counter()
    ok: dict[int, str] = {}
    falliti: list[int] = []
    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = {pool.submit(scarica, id): id for id in IDS}
        for fut in as_completed(futures):
            id = futures[fut]
            try:
                ok[id] = fut.result()
                print(f"   arrivato id {id}")
            except ConnectionError:
                falliti.append(id)
    print(f"PARTE 3 as_completed: {len(ok)} ok, falliti {sorted(falliti)} in {time.perf_counter() - inizio:.2f}s")
    return ok, falliti


# =============================================================================
# PARTE 4 - Contatore condiviso
# 4a SENZA protezione: `contatore += 1` NON è atomico (leggi, somma, scrivi).
#    Due thread leggono lo stesso valore -> un incremento si perde.
#    Per rendere visibile il bug forziamo un cambio di thread tra lettura e scrittura.
# 4b CON Lock: `with lock:` rende la sezione critica atomica.
# =============================================================================
contatore = 0
lock = threading.Lock()


def worker_non_sicuro(ids: list[int]) -> None:
    global contatore
    for id in ids:
        try:
            scarica(id)
        except ConnectionError:
            continue
        valore = contatore           # leggi
        time.sleep(0.001)            # cambio di thread "sfortunato"
        contatore = valore + 1       # scrivi -> sovrascrive l'incremento di un altro


def worker_sicuro(ids: list[int]) -> None:
    global contatore
    for id in ids:
        try:
            scarica(id)
        except ConnectionError:
            continue
        with lock:                   # solo un thread alla volta qui dentro
            contatore += 1           # sezione critica: tienila CORTA (niente rete qui)


def esegui_thread(target, n_thread: int = 5) -> None:
    # ogni thread riceve una fetta degli id: IDS[0::5], IDS[1::5], ...
    threads = [threading.Thread(target=target, args=(IDS[i::n_thread],)) for i in range(n_thread)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()


def parte4() -> None:
    global contatore
    attesi = len(IDS) - len(FALLISCONO)
    contatore = 0
    inizio = time.perf_counter()
    esegui_thread(worker_non_sicuro)
    print(f"PARTE 4a senza lock: contatore={contatore} (attesi {attesi}) in {time.perf_counter() - inizio:.2f}s")
    contatore = 0
    inizio = time.perf_counter()
    esegui_thread(worker_sicuro)
    print(f"PARTE 4b con lock:   contatore={contatore} (attesi {attesi}) in {time.perf_counter() - inizio:.2f}s")


# =============================================================================
# PARTE 5 - Producer / consumer con queue.Queue
# - queue.Queue è già thread-safe: niente lock per la coda.
# - maxsize limita la coda (backpressure): il producer si blocca se è piena.
# - Come si fermano i worker "da soli"? Il producer, finiti gli id, mette
#   UN SENTINEL (None) PER OGNI WORKER. Chi riceve None esce dal ciclo.
# - I risultati vanno in strutture protette da lock (o in un'altra Queue).
# - Il main fa join() su producer e worker, poi stampa.
# =============================================================================
N_WORKER = 3


def parte5() -> None:
    inizio = time.perf_counter()
    coda: queue.Queue[int | None] = queue.Queue(maxsize=5)
    ok: dict[int, str] = {}
    falliti: list[int] = []
    lock_risultati = threading.Lock()

    def producer() -> None:
        for id in IDS:
            coda.put(id)                     # si blocca se la coda è piena
        for _ in range(N_WORKER):
            coda.put(None)                   # un sentinel per worker

    def worker(nome: str) -> None:
        while True:
            id = coda.get()
            if id is None:                   # sentinel -> fine lavoro
                print(f"   {nome} si ferma")
                return
            try:
                dati = scarica(id)
                with lock_risultati:
                    ok[id] = dati
            except ConnectionError:
                with lock_risultati:
                    falliti.append(id)

    threads = [threading.Thread(target=producer)]
    threads += [threading.Thread(target=worker, args=(f"worker-{i}",)) for i in range(N_WORKER)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()                             # il main aspetta tutti
    print(f"PARTE 5 producer/consumer: {len(ok)} ok, falliti {sorted(falliti)} in {time.perf_counter() - inizio:.2f}s")
    # Variante: invece del sentinel, i worker usano coda.task_done() e il main
    # chiama coda.join(); poi serve comunque un modo per far uscire i worker
    # (sentinel, oppure threading.Event + get(timeout=...)).


# =============================================================================
# BONUS PARTE 6 - Timeout per singolo id
# fut.result(timeout=...) smette di ASPETTARE dopo N secondi, ma il thread
# continua a girare (i thread non si possono uccidere). Utile per non bloccarsi.
# =============================================================================
def scarica_a_volte_lento(id: int) -> str:
    time.sleep(1.0 if id == 7 else 0.2)
    return f"dati-{id}"


def parte6() -> None:
    inizio = time.perf_counter()
    lenti = []
    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = {id: pool.submit(scarica_a_volte_lento, id) for id in IDS}
        for id, fut in futures.items():
            try:
                fut.result(timeout=0.5)
            except TimeoutError:             # concurrent.futures.TimeoutError == TimeoutError (3.11+)
                lenti.append(id)
    # nota: il `with` aspetta comunque la fine di tutti i thread all'uscita
    print(f"PARTE 6 timeout: troppo lenti {lenti} in {time.perf_counter() - inizio:.2f}s")


# =============================================================================
# BONUS PARTE 7 - Retry dentro il worker
# Riprova solo gli errori temporanei, con backoff esponenziale e un massimo
# di tentativi. Qui alcuni id falliscono la prima volta e poi funzionano.
# =============================================================================
tentativi: dict[int, int] = {}
lock_tentativi = threading.Lock()


def scarica_instabile(id: int) -> str:
    with lock_tentativi:
        tentativi[id] = tentativi.get(id, 0) + 1
        n = tentativi[id]
    time.sleep(0.05)
    if id % 3 == 0 and n == 1:               # fallisce solo al primo tentativo
        raise TimeoutError(f"id {id} timeout temporaneo")
    if id in FALLISCONO:
        raise ConnectionError(f"id {id} non disponibile")
    return f"dati-{id}"


def con_retry(id: int, max_tentativi: int = 3) -> str:
    for i in range(max_tentativi):
        try:
            return scarica_instabile(id)
        except TimeoutError:                 # temporaneo -> riprovo
            time.sleep(0.05 * 2 ** i)
        # ConnectionError (permanente) NON viene catturato -> esce subito
    raise TimeoutError(f"id {id}: esauriti i tentativi")


def parte7() -> None:
    inizio = time.perf_counter()
    ok, falliti = {}, []
    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = {pool.submit(con_retry, id): id for id in IDS}
        for fut in as_completed(futures):
            try:
                ok[futures[fut]] = fut.result()
            except (ConnectionError, TimeoutError):
                falliti.append(futures[fut])
    ripresi = sorted(i for i, n in tentativi.items() if n > 1 and i in ok)
    print(f"PARTE 7 retry: {len(ok)} ok (ripresi al 2° tentativo: {ripresi}), falliti {sorted(falliti)} "
          f"in {time.perf_counter() - inizio:.2f}s")


# =============================================================================
# IL TUO CODICE (soluzione): esegue tutte le parti e stampa i tempi
# =============================================================================
if __name__ == "__main__":
    parte1()
    parte2()
    parte3()
    parte4()
    parte5()
    parte6()
    parte7()
