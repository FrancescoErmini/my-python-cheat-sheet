"""
RICETTE DECORATORI - aggiungere comportamento a una funzione senza modificarla
===============================================================================
Trova il tuo caso nella tabella, vai alla funzione: sotto la firma trovi
USA QUANDO / COSA FA / ATTENZIONE. Demo: `python 06_decorators/00_ricette_decoratori.py`

Schema base:   def deco(fn): @wraps(fn) def wrapper(*a, **kw): ...; return fn(*a, **kw); return wrapper
Con argomenti: def deco(arg): def decoratore(fn): ...; return decoratore   (un livello in più)

<!-- INDICE -->
INDICE (caso d'uso -> funzione)

1. OSSERVARE

  - cronometra()                           vuoi sapere quanto impiega una funzione (il decoratore più chiesto).
  - logga()                                tracciare chiamate: argomenti, risultato, eccezioni.
  - conta_chiamate                         il decoratore deve avere STATO accessibile da fuori (contatore, metriche).

2. RENDERE ROBUSTO

  - riprova()                              @riprova(tentativi=3, eccezioni=(TimeoutError,)) su chiamate instabili.
  - limita_frequenza()                     una funzione non deve essere chiamata più di N volte al secondo (API esterna con rate limit).
  - memoizza()                             ti chiedono di scrivere la cache "a mano" come decoratore.
  - valida_tipi()                          vuoi controllare a RUNTIME che gli argomenti rispettino le annotazioni.
  - deprecata()                            una funzione sta per essere rimossa e vuoi avvisare chi la usa.

3. CASI AVANZATI

  - cronometra_sync_e_async()              lo stesso decoratore deve funzionare su funzioni normali E async def.
  - con_o_senza_parentesi()                vuoi poter scrivere sia @deco che @deco(prefisso="...").
  - registra()                             plugin, comandi, handler di eventi o route: vuoi registrare funzioni per nome e chiamarle da configurazione/input.
  - singleton()                            una classe deve avere UNA sola istanza (config, pool, client condiviso).

4. ALTRI CASI TIPICI

  - con_timeout()                          una funzione SINCRONA non deve bloccare il chiamante oltre N secondi.
  - richiede_ruolo()                       controllo di permessi/autenticazione prima di eseguire una funzione (come i decoratori delle route nei web framework).
  - inietta_connessione()                  molte funzioni hanno bisogno della stessa risorsa (connessione DB, client) aperta e chiusa correttamente attorno alla chiamata.
  - misura_metodi()                        applicare lo stesso decoratore a TUTTI i metodi di una classe.
  - ordine_dei_decoratori()                ti chiedono "in che ordine vengono applicati/eseguiti più decoratori?".
<!-- /INDICE -->
"""
import asyncio
import functools
import inspect
import threading
import time
import warnings
from collections.abc import Callable
from typing import Any


# =============================================================================
# 1. OSSERVARE
# =============================================================================
def cronometra(fn: Callable) -> Callable:
    """
    USA QUANDO: vuoi sapere quanto impiega una funzione (il decoratore più chiesto).
    COSA FA:    misura con perf_counter e stampa, anche se la funzione solleva (finally).
    ATTENZIONE: functools.wraps conserva nome e docstring dell'originale.
    """
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        inizio = time.perf_counter()
        try:
            return fn(*args, **kwargs)
        finally:
            print(f"   [cronometra] {fn.__name__}: {time.perf_counter() - inizio:.3f}s")
    return wrapper


def logga(fn: Callable) -> Callable:
    """
    USA QUANDO: tracciare chiamate: argomenti, risultato, eccezioni.
    COSA FA:    stampa ingresso/uscita; in caso di errore lo registra e lo rilancia.
    ATTENZIONE: non loggare dati sensibili (password, token, dati personali).
    """
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        print(f"   [log] {fn.__name__}{args} {kwargs or ''}")
        try:
            r = fn(*args, **kwargs)
        except Exception as e:
            print(f"   [log] {fn.__name__} ha sollevato {e!r}")
            raise
        print(f"   [log] {fn.__name__} -> {r!r}")
        return r
    return wrapper


class conta_chiamate:
    """
    USA QUANDO: il decoratore deve avere STATO accessibile da fuori (contatore, metriche).
    COSA FA:    decoratore a classe: __init__ riceve fn, __call__ la esegue;
                lo stato sta nell'istanza (f.chiamate).
    ATTENZIONE: su metodi di classe serve anche __get__; per le funzioni va bene così.
    """

    def __init__(self, fn: Callable) -> None:
        functools.update_wrapper(self, fn)
        self.fn, self.chiamate = fn, 0
        self._lock = threading.Lock()

    def __call__(self, *args, **kwargs):
        with self._lock:
            self.chiamate += 1
        return self.fn(*args, **kwargs)


# =============================================================================
# 2. RENDERE ROBUSTO
# =============================================================================
def riprova(tentativi: int = 3, eccezioni: tuple = (Exception,), attesa: float = 0.05):
    """
    USA QUANDO: @riprova(tentativi=3, eccezioni=(TimeoutError,)) su chiamate instabili.
    COSA FA:    decoratore CON argomenti; backoff esponenziale tra i tentativi.
    ATTENZIONE: solo errori temporanei; versione completa con jitter e Retry-After
                in 10_resilience/00_ricette_resilience.py.
    """
    def decoratore(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            for i in range(tentativi):
                try:
                    return fn(*args, **kwargs)
                except eccezioni:
                    if i == tentativi - 1:
                        raise
                    time.sleep(attesa * 2 ** i)
        return wrapper
    return decoratore


def limita_frequenza(chiamate_al_secondo: float):
    """
    USA QUANDO: una funzione non deve essere chiamata più di N volte al secondo
                (API esterna con rate limit).
    COSA FA:    tiene l'orario del prossimo turno (thread-safe) e dorme se necessario.
    ATTENZIONE: rallenta il chiamante invece di rifiutare.
    """
    intervallo = 1 / chiamate_al_secondo

    def decoratore(fn):
        lock, prossimo = threading.Lock(), [0.0]

        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            with lock:
                ora = time.monotonic()
                turno = max(ora, prossimo[0])
                prossimo[0] = turno + intervallo
            time.sleep(max(0.0, turno - ora))
            return fn(*args, **kwargs)
        return wrapper
    return decoratore


def memoizza(fn: Callable) -> Callable:
    """
    USA QUANDO: ti chiedono di scrivere la cache "a mano" come decoratore.
    COSA FA:    dict nella closure, chiave = argomenti posizionali.
    ATTENZIONE: in produzione: functools.lru_cache / cache (11_caching).
    """
    memo: dict = {}

    @functools.wraps(fn)
    def wrapper(*args):
        if args not in memo:
            memo[args] = fn(*args)
        return memo[args]
    return wrapper


def valida_tipi(fn: Callable) -> Callable:
    """
    USA QUANDO: vuoi controllare a RUNTIME che gli argomenti rispettino le annotazioni.
    COSA FA:    inspect.signature + bind; per ogni argomento annotato con un tipo
                semplice fa isinstance, altrimenti TypeError.
    ATTENZIONE: gestisce solo tipi semplici (int, str...); per dati esterni usa Pydantic.
    """
    firma = inspect.signature(fn)

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        for nome, valore in firma.bind(*args, **kwargs).arguments.items():
            tipo = fn.__annotations__.get(nome)
            if isinstance(tipo, type) and not isinstance(valore, tipo):
                raise TypeError(f"{nome} deve essere {tipo.__name__}, non {type(valore).__name__}")
        return fn(*args, **kwargs)
    return wrapper


def deprecata(messaggio: str):
    """
    USA QUANDO: una funzione sta per essere rimossa e vuoi avvisare chi la usa.
    COSA FA:    emette DeprecationWarning a ogni chiamata.
    ATTENZIONE: Python 3.13+: @warnings.deprecated.
    """
    def decoratore(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            warnings.warn(f"{fn.__name__} è deprecata: {messaggio}", DeprecationWarning, stacklevel=2)
            return fn(*args, **kwargs)
        return wrapper
    return decoratore


# =============================================================================
# 3. CASI AVANZATI
# =============================================================================
def cronometra_sync_e_async(fn: Callable) -> Callable:
    """
    USA QUANDO: lo stesso decoratore deve funzionare su funzioni normali E async def.
    COSA FA:    se fn è una coroutine function crea un wrapper async con await,
                altrimenti un wrapper normale.
    ATTENZIONE: un wrapper sync su una async restituirebbe la coroutine senza eseguirla
                (e misurerebbe ~0s).
    """
    if inspect.iscoroutinefunction(fn):
        @functools.wraps(fn)
        async def wrapper_async(*args, **kwargs):
            inizio = time.perf_counter()
            try:
                return await fn(*args, **kwargs)
            finally:
                print(f"   [async] {fn.__name__}: {time.perf_counter() - inizio:.3f}s")
        return wrapper_async
    return cronometra(fn)


def con_o_senza_parentesi(fn: Callable | None = None, *, prefisso: str = "[x]"):
    """
    USA QUANDO: vuoi poter scrivere sia @deco che @deco(prefisso="...").
    COSA FA:    se riceve direttamente la funzione la decora, altrimenti restituisce
                il decoratore (parametri keyword-only dopo *).
    ATTENZIONE: gli argomenti del decoratore DEVONO essere keyword.
    """
    def decoratore(f):
        @functools.wraps(f)
        def wrapper(*a, **kw):
            return f"{prefisso} {f(*a, **kw)}"
        return wrapper
    return decoratore(fn) if fn else decoratore


REGISTRO: dict[str, Callable] = {}


def registra(nome: str):
    """
    USA QUANDO: plugin, comandi, handler di eventi o route: vuoi registrare funzioni
                per nome e chiamarle da configurazione/input.
    COSA FA:    salva la funzione in un dict e la restituisce INVARIATA.
    ATTENZIONE: la registrazione avviene all'import del modulo.
    """
    def decoratore(fn):
        REGISTRO[nome] = fn
        return fn
    return decoratore


def singleton(cls):
    """
    USA QUANDO: una classe deve avere UNA sola istanza (config, pool, client condiviso).
    COSA FA:    decoratore di CLASSE: sostituisce la classe con una funzione che crea
                l'istanza la prima volta (sotto lock) e poi restituisce sempre quella.
    ATTENZIONE: spesso basta un'istanza a livello di modulo o la dependency injection.
    """
    istanze: dict = {}
    lock = threading.Lock()

    @functools.wraps(cls)
    def get(*args, **kwargs):
        with lock:
            if cls not in istanze:
                istanze[cls] = cls(*args, **kwargs)
        return istanze[cls]
    return get


# =============================================================================
# 4. ALTRI CASI TIPICI
# =============================================================================
def con_timeout(secondi: float):
    """
    USA QUANDO: una funzione SINCRONA non deve bloccare il chiamante oltre N secondi.
    COSA FA:    la esegue in un thread e aspetta future.result(timeout); allo scadere
                solleva TimeoutError.
    ATTENZIONE: il thread continua in background (non si può uccidere). Per async:
                asyncio.timeout. Per uccidere davvero: un processo.
    """
    from concurrent.futures import ThreadPoolExecutor
    from concurrent.futures import TimeoutError as FuturesTimeout

    def decoratore(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            pool = ThreadPoolExecutor(1)
            try:
                return pool.submit(fn, *args, **kwargs).result(timeout=secondi)
            except FuturesTimeout:
                raise TimeoutError(f"{fn.__name__} oltre {secondi}s") from None
            finally:
                pool.shutdown(wait=False)
        return wrapper
    return decoratore


def richiede_ruolo(ruolo: str):
    """
    USA QUANDO: controllo di permessi/autenticazione prima di eseguire una funzione
                (come i decoratori delle route nei web framework).
    COSA FA:    legge l'utente dal primo argomento e solleva PermissionError se non
                ha il ruolo.
    ATTENZIONE: funziona anche sui METODI se l'utente è il secondo argomento: adatta
                la posizione (args[1] dopo self).
    """
    def decoratore(fn):
        @functools.wraps(fn)
        def wrapper(utente: dict, *args, **kwargs):
            if ruolo not in utente.get("ruoli", []):
                raise PermissionError(f"{utente.get('nome')} non ha il ruolo {ruolo}")
            return fn(utente, *args, **kwargs)
        return wrapper
    return decoratore


def inietta_connessione(fabbrica: Callable[[], Any]):
    """
    USA QUANDO: molte funzioni hanno bisogno della stessa risorsa (connessione DB,
                client) aperta e chiusa correttamente attorno alla chiamata.
    COSA FA:    apre la risorsa, la passa come keyword `conn`, la chiude in finally.
    ATTENZIONE: la firma della funzione deve accettare `conn`.
    """
    def decoratore(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            conn = fabbrica()
            try:
                return fn(*args, conn=conn, **kwargs)
            finally:
                conn.close()
        return wrapper
    return decoratore


def misura_metodi(cls):
    """
    USA QUANDO: applicare lo stesso decoratore a TUTTI i metodi di una classe.
    COSA FA:    decoratore di classe: scorre gli attributi e avvolge ogni metodo
                pubblico con cronometra.
    ATTENZIONE: salta i dunder (__init__ ecc.) e gli attributi non funzione.
    """
    for nome, attr in list(vars(cls).items()):
        if callable(attr) and not nome.startswith("_"):
            setattr(cls, nome, cronometra(attr))
    return cls


def ordine_dei_decoratori() -> list[str]:
    """
    USA QUANDO: ti chiedono "in che ordine vengono applicati/eseguiti più decoratori?".
    COSA FA:    @a sopra @b sopra def f  ==  f = a(b(f)). Applicati dal BASSO verso
                l'alto; eseguiti dall'ALTO (a entra per primo, esce per ultimo).
    ATTENZIONE: @cronometra sopra @riprova misura tutti i tentativi; sotto, ognuno.
    """
    traccia: list[str] = []

    def etichetta(nome):
        def deco(fn):
            traccia.append(f"applico {nome}")

            @functools.wraps(fn)
            def w(*a):
                traccia.append(f"entro {nome}")
                r = fn(*a)
                traccia.append(f"esco {nome}")
                return r
            return w
        return deco

    @etichetta("A")
    @etichetta("B")
    def f():
        traccia.append("f")
    f()
    return traccia


# =============================================================================
# DEMO
# =============================================================================
@cronometra
def lenta(x: int) -> int:
    """Doc originale."""
    time.sleep(0.05)
    return x * 2


@logga
def dividi(a: int, b: int) -> float:
    return a / b


@conta_chiamate
def saluta(n: str) -> str:
    return f"ciao {n}"


stato = {"n": 0}


@riprova(tentativi=3, eccezioni=(TimeoutError,))
def instabile() -> str:
    stato["n"] += 1
    if stato["n"] < 3:
        raise TimeoutError
    return f"ok al tentativo {stato['n']}"


@limita_frequenza(10)
def chiama_api(i: int) -> int:
    return i


@memoizza
def fib(n: int) -> int:
    return n if n < 2 else fib(n - 1) + fib(n - 2)


@valida_tipi
def crea_utente(nome: str, eta: int) -> str:
    return f"{nome} ({eta})"


@deprecata("usa nuova_funzione")
def vecchia() -> str:
    return "vecchia"


@cronometra_sync_e_async
async def scarica_async() -> str:
    await asyncio.sleep(0.05)
    return "dati"


@con_o_senza_parentesi
def a() -> str:
    return "senza parentesi"


@con_o_senza_parentesi(prefisso="[!]")
def b() -> str:
    return "con parentesi"


@registra("csv")
def esporta_csv(dati: list) -> str:
    return ",".join(map(str, dati))


@singleton
class Config:
    def __init__(self) -> None:
        self.valori = {"debug": True}


@con_timeout(0.1)
def bloccante(s: float) -> str:
    time.sleep(s)
    return "finita"


@richiede_ruolo("admin")
def cancella_tutto(utente: dict) -> str:
    return "cancellato"


class ConnFinta:
    aperte = 0

    def __init__(self) -> None:
        ConnFinta.aperte += 1

    def close(self) -> None:
        ConnFinta.aperte -= 1


@inietta_connessione(ConnFinta)
def conta_ordini(cliente: str, conn: ConnFinta) -> str:
    return f"ordini di {cliente} (connessioni aperte ora: {ConnFinta.aperte})"


@misura_metodi
class Servizio:
    def lavora(self) -> str:
        time.sleep(0.01)
        return "fatto"


if __name__ == "__main__":
    print("cronometra:", lenta(2), "| nome/doc conservati:", lenta.__name__, lenta.__doc__)
    dividi(1, 2)
    try:
        dividi(1, 0)
    except ZeroDivisionError:
        pass
    saluta("a"); saluta("b")
    print("conta_chiamate:", saluta.chiamate)
    print("riprova:", instabile())
    inizio = time.perf_counter()
    [chiama_api(i) for i in range(5)]
    print(f"limita_frequenza: 5 chiamate a 10/s in {time.perf_counter() - inizio:.2f}s")
    print("memoizza: fib(80) =", fib(80))
    try:
        crea_utente("ann", "trenta")
    except TypeError as e:
        print("valida_tipi:", e)
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        vecchia()
        print("deprecata:", w[0].message)
    print("cronometra_sync_e_async:", asyncio.run(scarica_async()))
    print("con_o_senza_parentesi:", a(), "|", b())
    print("registra:", REGISTRO["csv"]([1, 2, 3]))
    print("singleton:", Config() is Config())
    print("con_timeout:", bloccante(0.01), end=" | ")
    try:
        bloccante(0.5)
    except TimeoutError as e:
        print(e)
    print("richiede_ruolo:", cancella_tutto({"nome": "ann", "ruoli": ["admin"]}), end=" | ")
    try:
        cancella_tutto({"nome": "bob", "ruoli": []})
    except PermissionError as e:
        print(e)
    print("inietta_connessione:", conta_ordini("ann"), "| dopo:", ConnFinta.aperte)
    print("misura_metodi:", Servizio().lavora())
    print("ordine_dei_decoratori:", ordine_dei_decoratori())
