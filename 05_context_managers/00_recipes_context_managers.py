"""
RICETTE CONTEXT MANAGER - acquisire e rilasciare risorse in modo garantito
===========================================================================
Trova il tuo caso nella tabella, vai alla funzione: sotto la firma trovi
USA QUANDO / COSA FA / ATTENZIONE. Demo: `python 05_context_managers/00_recipes_context_managers.py`

Regola: tutto ciò che va "aperto e poi chiuso" (file, lock, connessioni,
transazioni, timer) -> `with`. Il cleanup avviene anche in caso di eccezione.

<!-- INDEX -->
INDEX (use case -> function)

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
<!-- /INDEX -->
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
    USE WHEN:   ti chiedono un context manager "a classe" (con __enter__/__exit__),
                qui per misurare quanto dura un blocco di codice.
    WHAT IT DOES:__enter__ salva l'inizio e restituisce self (va in `as t`);
                __exit__ calcola la durata, anche se il blocco solleva.
    WATCH OUT:  __exit__ che restituisce True NASCONDE l'eccezione: di solito return False.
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
    USE WHEN:   vuoi scrivere un context manager in poche righe (il modo più rapido).
    WHAT IT DOES:@contextmanager: codice prima di yield = apertura, yield = valore di `as`,
                finally dopo yield = chiusura garantita.
    WATCH OUT:  senza try/finally, un'eccezione nel blocco salta la chiusura.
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
    USE WHEN:   più scritture sul DB devono riuscire tutte o nessuna.
    WHAT IT DOES:commit se il blocco finisce bene, rollback (e rilancio) se solleva.
    WATCH OUT:  con sqlite3 anche `with conn:` fa commit/rollback, ma NON chiude la connessione.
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
    USE WHEN:   acquisire un lock senza rischiare di aspettare per sempre (deadlock).
    WHAT IT DOES:lock.acquire(timeout=...); se scade solleva TimeoutError; rilascia sempre.
    WATCH OUT:  rilascia SOLO se l'hai acquisito (il release è dopo il controllo).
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
    USE WHEN:   file temporanei che devono sparire alla fine (test, elaborazioni intermedie).
    WHAT IT DOES:tempfile.TemporaryDirectory: crea la cartella e la cancella all'uscita.
    WATCH OUT:  tutto il contenuto viene eliminato; non restituire path da usare dopo.
    """
    with tempfile.TemporaryDirectory() as d:
        yield Path(d)


@contextmanager
def nella_cartella(path: Path) -> Iterator[None]:
    """
    USE WHEN:   un pezzo di codice deve girare in un'altra directory di lavoro.
    WHAT IT DOES:os.chdir e ritorno alla cartella originale all'uscita.
    WATCH OUT:  cambia la cwd di TUTTO il processo (non thread-safe).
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
    USE WHEN:   test o blocco che richiede temporaneamente una variabile d'ambiente
                (o in generale: modifica temporanea di uno stato globale).
    WHAT IT DOES:salva il valore precedente, imposta il nuovo, ripristina all'uscita.
    WATCH OUT:  nei test pytest c'è monkeypatch.setenv.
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
    USE WHEN:   un errore è previsto e va semplicemente ignorato (file già cancellato,
                chiave mancante).
    WHAT IT DOES:with contextlib.suppress(FileNotFoundError): ... al posto di try/except/pass.
    WATCH OUT:  tutto il resto del blocco dopo l'errore viene saltato.
    """
    with suppress(FileNotFoundError):
        os.remove("/file/che/non/esiste")
    return "continuo"


def tante_risorse_insieme(nomi: list[str]) -> list[str]:
    """
    USE WHEN:   devi aprire un numero di risorse deciso a runtime (N file, N connessioni)
                e chiuderle tutte.
    WHAT IT DOES:contextlib.ExitStack: enter_context per ognuna; all'uscita le chiude
                in ordine inverso, anche se una apertura fallisce a metà.
    WATCH OUT:  per un numero fisso basta `with a() as x, b() as y:`.
    """
    with ExitStack() as stack:
        return [stack.enter_context(risorsa(n)) for n in nomi]


@asynccontextmanager
async def sessione_async(nome: str):
    """
    USE WHEN:   risorsa asincrona (client HTTP async, connessione DB async) da
                aprire/chiudere con `async with`.
    WHAT IT DOES:@asynccontextmanager: come @contextmanager ma con await nella chiusura.
    WATCH OUT:  a classe: __aenter__ / __aexit__ (async def).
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
    USE WHEN:   N risorse costose (connessioni) condivise tra thread: prendi,
                usa, restituisci SEMPRE.
    WHAT IT DOES:queue.Queue precaricata; acquisisci() è un context manager che fa
                get(timeout) e, nel finally, put().
    WATCH OUT:  in produzione usa il pool del driver (psycopg_pool, SQLAlchemy);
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
    USE WHEN:   catturare ciò che una funzione stampa (test, librerie rumorose).
    WHAT IT DOES:contextlib.redirect_stdout verso un io.StringIO.
    WATCH OUT:  cambia sys.stdout globalmente: non thread-safe.
    """
    import io
    from contextlib import redirect_stdout
    buf = io.StringIO()
    with redirect_stdout(buf):
        fn()
    return buf.getvalue()


def lock_opzionale(lock: threading.Lock | None):
    """
    USE WHEN:   a volte serve un context manager e a volte no (lock opzionale,
                transazione opzionale) e non vuoi duplicare il codice.
    WHAT IT DOES:contextlib.nullcontext(): un `with` che non fa niente.
    WATCH OUT:  nullcontext(valore) restituisce `valore` in `as`.
    """
    from contextlib import nullcontext
    return lock if lock is not None else nullcontext()


class ClientHttpFinto:
    """
    USE WHEN:   scrivi una classe che possiede una risorsa (client, file, socket) e
                vuoi che si usi con `with` e `async with`.
    WHAT IT DOES:__enter__/__exit__ e __aenter__/__aexit__ che aprono e chiudono;
                close() idempotente.
    WATCH OUT:  __exit__ deve restituire False (o None) per non nascondere errori.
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
