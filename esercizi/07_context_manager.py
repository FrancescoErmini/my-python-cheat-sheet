"""
ESERCIZIO 7 - Context manager: acquisire e rilasciare risorse in modo sicuro
=============================================================================
Hai una "connessione" a un database finto. Deve SEMPRE essere chiusa, anche
se il codice in mezzo solleva un'eccezione.

PARTE 1 - try/finally a mano (3')
PARTE 2 - Classe con __enter__ / __exit__ (5')
    `with Connessione() as c:` ; stampa se c'è stata un'eccezione.
PARTE 3 - Transazione: commit se ok, rollback se eccezione (5')
PARTE 4 - @contextmanager con yield (5')
    Stessa transazione scritta come generatore.
PARTE 5 - Sopprimere un'eccezione: __exit__ che restituisce True (3')
    e contextlib.suppress.
PARTE 6 - Pool di connessioni con queue.Queue + context manager (7')
    Più thread prendono e restituiscono connessioni; timeout se il pool è vuoto.
PARTE 7 - Numero variabile di risorse con ExitStack; versione async (5')

KEYWORDS: context manager, with, __enter__, __exit__, contextmanager, yield,
          try finally, transazione, commit rollback, suppress, ExitStack,
          asynccontextmanager, connection pool, queue.Queue
"""
import asyncio
import queue
import threading
import time
from contextlib import ExitStack, asynccontextmanager, contextmanager, suppress


class Connessione:
    aperte = 0

    def __init__(self, nome: str = "db") -> None:
        self.nome = nome
        Connessione.aperte += 1
        self.chiusa = False

    def esegui(self, sql: str) -> str:
        if "ERRORE" in sql:
            raise ValueError(f"SQL non valido: {sql}")
        return f"{self.nome}: {sql} ok"

    def commit(self) -> None:
        print(f"   {self.nome} COMMIT")

    def rollback(self) -> None:
        print(f"   {self.nome} ROLLBACK")

    def close(self) -> None:
        if not self.chiusa:
            Connessione.aperte -= 1
            self.chiusa = True


# PARTE 1 - funziona, ma devi ricordartelo ogni volta
def parte1() -> None:
    c = Connessione()
    try:
        c.esegui("SELECT 1")
    finally:
        c.close()
    print("PARTE 1 aperte dopo:", Connessione.aperte)


# PARTE 2 + 3 - __enter__ restituisce ciò che va in `as`; __exit__ riceve
# (tipo, eccezione, traceback) oppure (None, None, None) se tutto ok.
class Transazione:
    def __init__(self, nome: str = "db") -> None:
        self.nome = nome

    def __enter__(self) -> Connessione:
        self.conn = Connessione(self.nome)
        return self.conn

    def __exit__(self, tipo, exc, tb) -> bool:
        try:
            if tipo is None:
                self.conn.commit()
            else:
                print(f"   eccezione intercettata: {tipo.__name__}: {exc}")
                self.conn.rollback()
        finally:
            self.conn.close()
        return False                  # False = l'eccezione PROSEGUE (non la nascondo)


def parte2_3() -> None:
    with Transazione() as c:
        c.esegui("INSERT 1")
    try:
        with Transazione() as c:
            c.esegui("INSERT ERRORE")
    except ValueError:
        pass
    print("PARTE 2/3 aperte dopo:", Connessione.aperte)


# PARTE 4 - prima di yield = __enter__, dopo = __exit__. Il try/except/finally
# attorno a yield cattura le eccezioni sollevate nel blocco with.
@contextmanager
def transazione(nome: str = "db"):
    conn = Connessione(nome)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def parte4() -> None:
    with transazione() as c:
        c.esegui("UPDATE 1")
    with suppress(ValueError):
        with transazione() as c:
            c.esegui("UPDATE ERRORE")
    print("PARTE 4 aperte dopo:", Connessione.aperte)


# PARTE 5 - un __exit__ che restituisce True "ingoia" l'eccezione
class IgnoraErrori:
    def __init__(self, *tipi) -> None:
        self.tipi = tipi

    def __enter__(self):
        return self

    def __exit__(self, tipo, exc, tb) -> bool:
        return tipo is not None and issubclass(tipo, self.tipi)


def parte5() -> None:
    with IgnoraErrori(KeyError):
        {}["manca"]
    with suppress(FileNotFoundError):          # equivalente standard
        open("/non/esiste")
    print("PARTE 5 il programma continua")


# PARTE 6 - pool: Queue è thread-safe e bloccante; il context manager
# garantisce che la connessione torni nel pool anche in caso di errore.
class Pool:
    def __init__(self, dimensione: int) -> None:
        self.coda: queue.Queue[Connessione] = queue.Queue()
        for i in range(dimensione):
            self.coda.put(Connessione(f"conn-{i}"))

    @contextmanager
    def connessione(self, timeout: float = 1.0):
        try:
            c = self.coda.get(timeout=timeout)
        except queue.Empty:
            raise TimeoutError("pool esaurito") from None
        try:
            yield c
        finally:
            self.coda.put(c)                   # restituisci SEMPRE


def parte6() -> None:
    pool = Pool(2)
    usate: list[str] = []
    lock = threading.Lock()

    def lavoro(i: int) -> None:
        with pool.connessione() as c:
            time.sleep(0.1)
            with lock:
                usate.append(c.nome)

    inizio = time.perf_counter()
    ts = [threading.Thread(target=lavoro, args=(i,)) for i in range(6)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    print(f"PARTE 6 6 lavori con 2 connessioni in {time.perf_counter() - inizio:.2f}s, usate {sorted(set(usate))}")
    with pool.connessione(), pool.connessione():
        try:
            with pool.connessione(timeout=0.1):
                pass
        except TimeoutError as e:
            print("PARTE 6 terzo prelievo:", e)


# PARTE 7 - ExitStack: apri N risorse decise a runtime, chiuse tutte alla fine
@asynccontextmanager
async def sessione_async(nome: str):
    print(f"   apro {nome}")
    try:
        yield nome
    finally:
        await asyncio.sleep(0)
        print(f"   chiudo {nome}")


def parte7() -> None:
    with ExitStack() as stack:
        conns = [stack.enter_context(transazione(f"shard-{i}")) for i in range(3)]
        print("PARTE 7 aperte insieme:", [c.nome for c in conns])
    print("PARTE 7 aperte dopo:", Connessione.aperte - 2)   # le 2 del pool restano aperte

    async def main():
        async with sessione_async("http-client") as s:
            print("   uso", s)
    asyncio.run(main())


if __name__ == "__main__":
    parte1()
    parte2_3()
    parte4()
    parte5()
    parte6()
    parte7()
