"""
RICETTE CONTEXT MANAGER - acquisire e rilasciare risorse in modo garantito
===========================================================================
Trova il tuo caso nella tabella, vai alla funzione: sotto la firma trovi
USA QUANDO / COSA FA / ATTENZIONE. Demo: `python 05_context_managers/00_ricette_context_manager.py`

Regola: tutto ciò che va "aperto e poi chiuso" (file, lock, connessioni,
transazioni, timer) -> `with`. Il cleanup avviene anche in caso di eccezione.

<!-- INDICE -->
INDICE (caso d'uso -> funzione)

1. SCRIVERE UN CONTEXT MANAGER

  - Cronometro                             ti chiedono un context manager "a classe" (con __enter__/__exit__), qui per misurare quanto dura un blocco di codice.
  - risorsa()                              vuoi scrivere un context manager in poche righe (il modo più rapido).

2. CASI D'USO TIPICI

  - transazione()                          più scritture sul DB devono riuscire tutte o nessuna.
  - lock_con_timeout()                     acquisire un lock senza rischiare di aspettare per sempre (deadlock).
  - cartella_temporanea()                  file temporanei che devono sparire alla fine (test, elaborazioni intermedie).
  - nella_cartella()                       un pezzo di codice deve girare in un'altra directory di lavoro.
  - variabile_ambiente()                   test o blocco che richiede temporaneamente una variabile d'ambiente (o in generale: modifica temporanea di uno stato globale).
  - ignora_errore_atteso()                 un errore è previsto e va semplicemente ignorato (file già cancellato, chiave mancante).
  - tante_risorse_insieme()                devi aprire un numero di risorse deciso a runtime (N file, N connessioni) e chiuderle tutte.
  - async sessione_async()                 risorsa asincrona (client HTTP async, connessione DB async) da aprire/chiudere con `async with`.

3. ALTRI CASI TIPICI

  - PoolRisorse                            N risorse costose (connessioni) condivise tra thread: prendi, usa, restituisci SEMPRE.
  - cattura_output()                       catturare ciò che una funzione stampa (test, librerie rumorose).
  - lock_opzionale()                       a volte serve un context manager e a volte no (lock opzionale, transazione opzionale) e non vuoi duplicare il codice.
  - ClientHttpFinto                        scrivi una classe che possiede una risorsa (client, file, socket) e vuoi che si usi con `with` e `async with`.
<!-- /INDICE -->
"""
import asyncio
import os
import sqlite3
import tempfile
import threading
import time
from collections.abc import Iterator
from contextlib import ExitStack, asynccontextmanager, contextmanager, suppress
from pathlib import Path


# =============================================================================
# 1. SCRIVERE UN CONTEXT MANAGER
# =============================================================================
class Cronometro:
    """
    USA QUANDO: ti chiedono un context manager "a classe" (con __enter__/__exit__),
                qui per misurare quanto dura un blocco di codice.
    COSA FA:    __enter__ salva l'inizio e restituisce self (va in `as t`);
                __exit__ calcola la durata, anche se il blocco solleva.
    ATTENZIONE: __exit__ che restituisce True NASCONDE l'eccezione: di solito return False.
    """

    def __init__(self, nome: str = "blocco") -> None:
        self.nome = nome

    def __enter__(self) -> "Cronometro":
        self.inizio = time.perf_counter()
        return self

    def __exit__(self, tipo, exc, tb) -> bool:
        self.durata = time.perf_counter() - self.inizio
        print(f"   [{self.nome}] {self.durata:.3f}s" + (f" (errore: {tipo.__name__})" if tipo else ""))
        return False


@contextmanager
def risorsa(nome: str) -> Iterator[str]:
    """
    USA QUANDO: vuoi scrivere un context manager in poche righe (il modo più rapido).
    COSA FA:    @contextmanager: codice prima di yield = apertura, yield = valore di `as`,
                finally dopo yield = chiusura garantita.
    ATTENZIONE: senza try/finally, un'eccezione nel blocco salta la chiusura.
    """
    print(f"   apro {nome}")
    try:
        yield nome
    finally:
        print(f"   chiudo {nome}")


# =============================================================================
# 2. CASI D'USO TIPICI
# =============================================================================
@contextmanager
def transazione(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """
    USA QUANDO: più scritture sul DB devono riuscire tutte o nessuna.
    COSA FA:    commit se il blocco finisce bene, rollback (e rilancio) se solleva.
    ATTENZIONE: con sqlite3 anche `with conn:` fa commit/rollback, ma NON chiude la connessione.
    """
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise


@contextmanager
def lock_con_timeout(lock: threading.Lock, secondi: float) -> Iterator[None]:
    """
    USA QUANDO: acquisire un lock senza rischiare di aspettare per sempre (deadlock).
    COSA FA:    lock.acquire(timeout=...); se scade solleva TimeoutError; rilascia sempre.
    ATTENZIONE: rilascia SOLO se l'hai acquisito (il release è dopo il controllo).
    """
    if not lock.acquire(timeout=secondi):
        raise TimeoutError(f"lock non ottenuto in {secondi}s")
    try:
        yield
    finally:
        lock.release()


@contextmanager
def cartella_temporanea() -> Iterator[Path]:
    """
    USA QUANDO: file temporanei che devono sparire alla fine (test, elaborazioni intermedie).
    COSA FA:    tempfile.TemporaryDirectory: crea la cartella e la cancella all'uscita.
    ATTENZIONE: tutto il contenuto viene eliminato; non restituire path da usare dopo.
    """
    with tempfile.TemporaryDirectory() as d:
        yield Path(d)


@contextmanager
def nella_cartella(path: Path) -> Iterator[None]:
    """
    USA QUANDO: un pezzo di codice deve girare in un'altra directory di lavoro.
    COSA FA:    os.chdir e ritorno alla cartella originale all'uscita.
    ATTENZIONE: cambia la cwd di TUTTO il processo (non thread-safe).
                Python 3.11+: contextlib.chdir.
    """
    prima = os.getcwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(prima)


@contextmanager
def variabile_ambiente(nome: str, valore: str) -> Iterator[None]:
    """
    USA QUANDO: test o blocco che richiede temporaneamente una variabile d'ambiente
                (o in generale: modifica temporanea di uno stato globale).
    COSA FA:    salva il valore precedente, imposta il nuovo, ripristina all'uscita.
    ATTENZIONE: nei test pytest c'è monkeypatch.setenv.
    """
    vecchio = os.environ.get(nome)
    os.environ[nome] = valore
    try:
        yield
    finally:
        if vecchio is None:
            del os.environ[nome]
        else:
            os.environ[nome] = vecchio


def ignora_errore_atteso() -> str:
    """
    USA QUANDO: un errore è previsto e va semplicemente ignorato (file già cancellato,
                chiave mancante).
    COSA FA:    with contextlib.suppress(FileNotFoundError): ... al posto di try/except/pass.
    ATTENZIONE: tutto il resto del blocco dopo l'errore viene saltato.
    """
    with suppress(FileNotFoundError):
        os.remove("/file/che/non/esiste")
    return "continuo"


def tante_risorse_insieme(nomi: list[str]) -> list[str]:
    """
    USA QUANDO: devi aprire un numero di risorse deciso a runtime (N file, N connessioni)
                e chiuderle tutte.
    COSA FA:    contextlib.ExitStack: enter_context per ognuna; all'uscita le chiude
                in ordine inverso, anche se una apertura fallisce a metà.
    ATTENZIONE: per un numero fisso basta `with a() as x, b() as y:`.
    """
    with ExitStack() as stack:
        return [stack.enter_context(risorsa(n)) for n in nomi]


@asynccontextmanager
async def sessione_async(nome: str):
    """
    USA QUANDO: risorsa asincrona (client HTTP async, connessione DB async) da
                aprire/chiudere con `async with`.
    COSA FA:    @asynccontextmanager: come @contextmanager ma con await nella chiusura.
    ATTENZIONE: a classe: __aenter__ / __aexit__ (async def).
    """
    await asyncio.sleep(0)
    try:
        yield f"sessione {nome}"
    finally:
        await asyncio.sleep(0)
        print(f"   sessione {nome} chiusa")


# =============================================================================
# 3. ALTRI CASI TIPICI
# =============================================================================
class PoolRisorse:
    """
    USA QUANDO: N risorse costose (connessioni) condivise tra thread: prendi,
                usa, restituisci SEMPRE.
    COSA FA:    queue.Queue precaricata; acquisisci() è un context manager che fa
                get(timeout) e, nel finally, put().
    ATTENZIONE: in produzione usa il pool del driver (psycopg_pool, SQLAlchemy);
                fai rollback prima di restituire una connessione "sporca".
    """

    def __init__(self, fabbrica, n: int) -> None:
        import queue
        self.coda: "queue.Queue" = queue.Queue()
        for _ in range(n):
            self.coda.put(fabbrica())

    @contextmanager
    def acquisisci(self, timeout: float = 1.0):
        import queue
        try:
            r = self.coda.get(timeout=timeout)
        except queue.Empty:
            raise TimeoutError("pool esaurito") from None
        try:
            yield r
        finally:
            self.coda.put(r)


def cattura_output(fn) -> str:
    """
    USA QUANDO: catturare ciò che una funzione stampa (test, librerie rumorose).
    COSA FA:    contextlib.redirect_stdout verso un io.StringIO.
    ATTENZIONE: cambia sys.stdout globalmente: non thread-safe.
    """
    import io
    from contextlib import redirect_stdout
    buf = io.StringIO()
    with redirect_stdout(buf):
        fn()
    return buf.getvalue()


def lock_opzionale(lock: threading.Lock | None):
    """
    USA QUANDO: a volte serve un context manager e a volte no (lock opzionale,
                transazione opzionale) e non vuoi duplicare il codice.
    COSA FA:    contextlib.nullcontext(): un `with` che non fa niente.
    ATTENZIONE: nullcontext(valore) restituisce `valore` in `as`.
    """
    from contextlib import nullcontext
    return lock if lock is not None else nullcontext()


class ClientHttpFinto:
    """
    USA QUANDO: scrivi una classe che possiede una risorsa (client, file, socket) e
                vuoi che si usi con `with` e `async with`.
    COSA FA:    __enter__/__exit__ e __aenter__/__aexit__ che aprono e chiudono;
                close() idempotente.
    ATTENZIONE: __exit__ deve restituire False (o None) per non nascondere errori.
    """

    def __init__(self) -> None:
        self.aperto = False

    def __enter__(self):
        self.aperto = True
        return self

    def __exit__(self, *exc) -> bool:
        self.close()
        return False

    async def __aenter__(self):
        return self.__enter__()

    async def __aexit__(self, *exc) -> bool:
        return self.__exit__(*exc)

    def close(self) -> None:
        self.aperto = False


# =============================================================================
# DEMO
# =============================================================================
if __name__ == "__main__":
    with Cronometro("somma"):
        sum(range(100_000))
    try:
        with Cronometro("con errore"):
            raise ValueError
    except ValueError:
        pass
    with risorsa("file") as r:
        print("   uso", r)

    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE t (x INT)")
    with transazione(conn):
        conn.execute("INSERT INTO t VALUES (1)")
    with suppress(ZeroDivisionError):
        with transazione(conn):
            conn.execute("INSERT INTO t VALUES (2)")
            1 / 0
    print("transazione: righe =", conn.execute("SELECT COUNT(*) FROM t").fetchone()[0], "(la seconda annullata)")

    lk = threading.Lock()
    lk.acquire()
    try:
        with lock_con_timeout(lk, 0.05):
            pass
    except TimeoutError as e:
        print("lock_con_timeout:", e)
    lk.release()
    with cartella_temporanea() as d:
        (d / "x.txt").write_text("ciao")
        with nella_cartella(d):
            print("nella_cartella:", os.listdir("."))
    print("cartella_temporanea esiste ancora?", d.exists())
    with variabile_ambiente("MODALITA", "test"):
        print("variabile_ambiente:", os.environ["MODALITA"])
    print("dopo:", os.environ.get("MODALITA"))
    print("ignora_errore_atteso:", ignora_errore_atteso())
    print("tante_risorse_insieme:", tante_risorse_insieme(["a", "b"]))

    async def main():
        async with sessione_async("http") as s:
            print("  ", s)
    asyncio.run(main())
    pool = PoolRisorse(lambda: object(), 1)
    with pool.acquisisci() as r1:
        try:
            with pool.acquisisci(timeout=0.05):
                pass
        except TimeoutError as e:
            print("PoolRisorse:", e)
    print("cattura_output:", repr(cattura_output(lambda: print("rumore"))))
    with lock_opzionale(None):
        print("lock_opzionale: nessun lock, stesso codice")
    with ClientHttpFinto() as c:
        print("ClientHttpFinto aperto:", c.aperto)
    print("ClientHttpFinto dopo:", c.aperto)
