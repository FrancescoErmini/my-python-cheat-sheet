"""
ESERCIZIO 3 - Multiprocessing: lavoro CPU-bound
=================================================
`calcola(n)` è CPU-bound (somma di quadrati, niente I/O). Elabora tutti i
valori in NUMERI e confronta i tempi.

PARTE 1 - In serie (3')
    Un for. Misura il tempo.
PARTE 2 - ThreadPoolExecutor (3')
    Con 4 thread. Perché NON va più veloce? (GIL)
PARTE 3 - ProcessPoolExecutor.map (5')
    Con 4 processi. Ricorda `if __name__ == "__main__":`.
PARTE 4 - chunksize e overhead (5')
    Tanti task piccoli: confronta chunksize=1 e chunksize grande.
PARTE 5 - Errori nei processi + submit/as_completed (5')
    Un valore solleva un'eccezione: raccogli riusciti e falliti.
PARTE 6 - Stato condiviso tra processi (5')
    Le variabili globali NON sono condivise: usa multiprocessing.Value con lock,
    oppure (meglio) fai restituire i risultati e somma nel main.

KEYWORDS: multiprocessing, ProcessPoolExecutor, GIL, CPU-bound, chunksize,
          pickle, __main__ guard, multiprocessing.Value, get_lock, Pool
"""
import multiprocessing as mp
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed

NUMERI = [3_000_000] * 8


def calcola(n: int) -> int:
    # deve stare a livello di modulo: i processi la importano (pickle)
    if n < 0:
        raise ValueError(f"n negativo: {n}")
    return sum(i * i for i in range(n))


def cronometra(etichetta: str, fn) -> None:
    inizio = time.perf_counter()
    fn()
    print(f"{etichetta}: {time.perf_counter() - inizio:.2f}s")


# PARTE 1 - serie: baseline
def parte1() -> None:
    cronometra("PARTE 1 serie", lambda: [calcola(n) for n in NUMERI])


# PARTE 2 - thread: con il GIL un solo thread alla volta esegue bytecode
# Python -> stesso tempo della serie (o peggio). I thread aiutano solo con I/O.
def parte2() -> None:
    def run():
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(calcola, NUMERI))
    cronometra("PARTE 2 thread (GIL, nessun guadagno)", run)


# PARTE 3 - processi: ognuno ha il suo interprete e il suo GIL -> parallelo vero.
# Costi: avvio processi + serializzazione (pickle) di argomenti e risultati.
def parte3() -> None:
    def run():
        with ProcessPoolExecutor(4) as pool:
            list(pool.map(calcola, NUMERI))
    cronometra("PARTE 3 processi", run)


# PARTE 4 - chunksize: con migliaia di task piccoli, l'overhead di IPC domina.
# chunksize raggruppa più elementi per singolo invio al processo.
def parte4() -> None:
    piccoli = [200] * 20_000

    def run(chunk: int):
        with ProcessPoolExecutor(4) as pool:
            list(pool.map(calcola, piccoli, chunksize=chunk))
    cronometra("PARTE 4 chunksize=1   ", lambda: run(1))
    cronometra("PARTE 4 chunksize=1000", lambda: run(1000))


# PARTE 5 - errori: l'eccezione del processo figlio viene rilanciata da
# future.result() nel main. Gestisci per singolo future.
def parte5() -> None:
    valori = [100_000, -1, 200_000, -5, 300_000]
    ok, falliti = {}, []
    with ProcessPoolExecutor(4) as pool:
        futures = {pool.submit(calcola, v): v for v in valori}
        for fut in as_completed(futures):
            try:
                ok[futures[fut]] = fut.result()
            except ValueError:
                falliti.append(futures[fut])
    print(f"PARTE 5 errori: ok={sorted(ok)}, falliti={sorted(falliti)}")


# PARTE 6 - stato condiviso. Ogni processo ha una COPIA delle globali.
totale_globale = 0


def incrementa_globale(_: int) -> None:
    global totale_globale
    totale_globale += 1                       # modifica la copia nel figlio!


def incrementa_value(v, n: int) -> None:
    for _ in range(n):
        with v.get_lock():                    # += non è atomico neanche qui
            v.value += 1


def parte6() -> None:
    with ProcessPoolExecutor(2) as pool:
        list(pool.map(incrementa_globale, range(10)))
    print(f"PARTE 6a globale nel main: {totale_globale} (le modifiche restano nei figli)")

    v = mp.Value("i", 0)
    procs = [mp.Process(target=incrementa_value, args=(v, 1000)) for _ in range(4)]
    for p in procs:
        p.start()
    for p in procs:
        p.join()
    print(f"PARTE 6b multiprocessing.Value: {v.value}")

    with ProcessPoolExecutor(4) as pool:     # soluzione migliore: niente stato condiviso
        print(f"PARTE 6c map-reduce: {sum(pool.map(calcola, [10, 20, 30]))}")


if __name__ == "__main__":                    # OBBLIGATORIO con multiprocessing (spawn)
    parte1()
    parte2()
    parte3()
    parte4()
    parte5()
    parte6()
