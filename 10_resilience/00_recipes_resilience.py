"""
RICETTE RESILIENZA - retry, timeout, circuit breaker, rate limit, idempotenza
==============================================================================
Trova il tuo caso nella tabella, vai alla funzione: sotto la firma trovi
USA QUANDO / COSA FA / ATTENZIONE. Demo: `python 10_resilience/00_recipes_resilience.py`

<!-- INDEX -->
INDEX (use case -> function)

1. RIPROVARE

  - retry_semplice()                       ti serve il retry più semplice possibile, scritto in 30 secondi.
  - e_temporaneo()                         devi decidere SE riprovare un errore.
  - retry_decorator()                      vuoi aggiungere il retry a più funzioni con @retry_decorator(...).
  - async retry_async()                    retry in codice asyncio, con un tempo massimo complessivo.

2. PROTEGGERSI DA UN SERVIZIO CHE NON FUNZIONA

  - CircuitBreaker                         un servizio esterno è giù e non vuoi continuare a martellarlo (né far aspettare gli utenti a ogni richiesta).
  - con_fallback()                         hai alternative (provider secondario, cache, valore di default) se la fonte principale fallisce.
  - con_timeout_sync()                     una funzione sincrona senza parametro timeout può bloccarsi.
  - Bulkhead                               un servizio lento non deve consumare TUTTI i thread/connessioni dell'applicazione (isolamento delle risorse).

3. RATE LIMITING

  - TokenBucket                            limite "N richieste al secondo/minuto" con burst ammessi.
  - SlidingWindow                          limite RIGOROSO "mai più di N richieste in qualunque finestra di T secondi".
  - RateLimiterPerUtente                   ogni utente/API key/tenant ha il suo limite separato.

4. NON FARE DUE VOLTE LA STESSA OPERAZIONE

  - Idempotenza                            il client può ripetere una richiesta (retry, doppio click) e l'operazione non deve essere eseguita due volte (pagamento, report).

5. COMBINAZIONI E PATTERN AVANZATI

  - chiamata_resiliente()                  il pacchetto completo per una chiamata esterna: retry sugli errori temporanei, circuit breaker per non martellare un servizio giù, fallback se proprio non va.
  - richiesta_hedged()                     latenza di coda (p99) alta: ogni tanto una richiesta è lentissima e vuoi tagliare i tempi peggiori.
  - Scadenza                               una richiesta attraversa più passi/servizi e il tempo TOTALE è limitato (es. 2s per tutta la richiesta HTTP).
  - degrada_con_grazia()                   meglio un dato vecchio che un errore (raccomandazioni, prezzi indicativi).
  - health_check()                         endpoint /health o readiness: verificare in parallelo che DB, cache, API esterne rispondano.
<!-- /INDEX -->
"""
import asyncio
import functools
import random
import sqlite3
import threading
import time
from collections import deque
from collections.abc import Callable
from typing import Any


class HTTPError(Exception):
    def __init__(self, status: int, retry_after: float | None = None) -> None:
        super().__init__(f"HTTP {status}")
        self.status, self.retry_after = status, retry_after


# =============================================================================
# 1. RIPROVARE
# =============================================================================
def retry_semplice(fn: Callable[[], Any], tentativi: int = 3, attesa: float = 0.05) -> Any:
    """
    USE WHEN:   ti serve il retry più semplice possibile, scritto in 30 secondi.
    WHAT IT DOES:ciclo for con try/except; attesa che raddoppia (backoff esponenziale).
    WATCH OUT:  cattura solo errori TEMPORANEI (qui TimeoutError/ConnectionError).
    """
    for i in range(tentativi):
        try:
            return fn()
        except (TimeoutError, ConnectionError):
            if i == tentativi - 1:
                raise
            time.sleep(attesa * 2 ** i)


def e_temporaneo(e: Exception) -> bool:
    """
    USE WHEN:   devi decidere SE riprovare un errore.
    WHAT IT DOES:True per timeout, errori di rete, HTTP 429 e 5xx; False per 4xx
                (400 richiesta sbagliata, 401/403 credenziali: riprovare non serve).
    WATCH OUT:  riprova solo operazioni idempotenti (o con idempotency key).
    """
    if isinstance(e, (TimeoutError, ConnectionError)):
        return True
    return isinstance(e, HTTPError) and (e.status == 429 or e.status >= 500)


def retry_decorator(tentativi: int = 4, base: float = 0.05, massimo: float = 2.0):
    """
    USE WHEN:   vuoi aggiungere il retry a più funzioni con @retry_decorator(...).
    WHAT IT DOES:backoff esponenziale con FULL JITTER (attesa casuale tra 0 e base*2^i),
                rispetta Retry-After se il server lo manda, non riprova errori permanenti.
    WATCH OUT:  il jitter evita che tutti i client riprovino nello stesso istante
                (thundering herd). Libreria pronta: tenacity.
    """
    def deco(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            for i in range(tentativi):
                try:
                    return fn(*args, **kwargs)
                except Exception as e:
                    if not e_temporaneo(e) or i == tentativi - 1:
                        raise
                    attesa = random.uniform(0, min(massimo, base * 2 ** i))
                    if isinstance(e, HTTPError) and e.retry_after:
                        attesa = e.retry_after
                    time.sleep(attesa)
        return wrapper
    return deco


async def retry_async(fn: Callable[[], Any], tentativi: int = 4, base: float = 0.05,
                      scadenza_totale: float = 5.0) -> Any:
    """
    USE WHEN:   retry in codice asyncio, con un tempo massimo complessivo.
    WHAT IT DOES:come retry_decorator ma con await e asyncio.timeout sul totale
                (il budget include attese e tentativi).
    WATCH OUT:  fn deve CREARE la coroutine a ogni tentativo (lambda: chiama()).
    """
    async with asyncio.timeout(scadenza_totale):
        for i in range(tentativi):
            try:
                return await fn()
            except Exception as e:
                if not e_temporaneo(e) or i == tentativi - 1:
                    raise
                await asyncio.sleep(random.uniform(0, base * 2 ** i))


# =============================================================================
# 2. PROTEGGERSI DA UN SERVIZIO CHE NON FUNZIONA
# =============================================================================
class CircuitBreaker:
    """
    USE WHEN:   un servizio esterno è giù e non vuoi continuare a martellarlo
                (né far aspettare gli utenti a ogni richiesta).
    WHAT IT DOES:CLOSED (normale) -> dopo N fallimenti OPEN (fallisce subito senza
                chiamare) -> dopo il cooldown HALF_OPEN (una prova) -> CLOSED se ok.
    WATCH OUT:  thread-safe con lock; il retry va DENTRO il breaker, non fuori.
    """

    def __init__(self, soglia: int = 3, cooldown: float = 1.0) -> None:
        self.soglia, self.cooldown = soglia, cooldown
        self.stato, self.fallimenti, self.aperto_alle = "CLOSED", 0, 0.0
        self.lock = threading.Lock()

    def chiama(self, fn: Callable, *args) -> Any:
        with self.lock:
            if self.stato == "OPEN":
                if time.monotonic() - self.aperto_alle < self.cooldown:
                    raise RuntimeError("circuito aperto: fallisco subito")
                self.stato = "HALF_OPEN"
        try:
            risultato = fn(*args)
        except Exception:
            with self.lock:
                self.fallimenti += 1
                if self.stato == "HALF_OPEN" or self.fallimenti >= self.soglia:
                    self.stato, self.aperto_alle = "OPEN", time.monotonic()
            raise
        with self.lock:
            self.stato, self.fallimenti = "CLOSED", 0
        return risultato


def con_fallback(*fonti: Callable[[], Any]) -> Any:
    """
    USE WHEN:   hai alternative (provider secondario, cache, valore di default)
                se la fonte principale fallisce.
    WHAT IT DOES:prova le fonti in ordine e restituisce il primo risultato riuscito.
    WATCH OUT:  se falliscono tutte rilancia un errore con l'elenco delle cause.
    """
    errori = []
    for fonte in fonti:
        try:
            return fonte()
        except Exception as e:
            errori.append(repr(e))
    raise RuntimeError(f"tutte le fonti fallite: {errori}")


def con_timeout_sync(fn: Callable[[], Any], secondi: float) -> Any:
    """
    USE WHEN:   una funzione sincrona senza parametro timeout può bloccarsi.
    WHAT IT DOES:la esegue in un thread e aspetta al massimo `secondi`
                (future.result(timeout)); poi solleva TimeoutError.
    WATCH OUT:  il thread NON viene ucciso. Se la libreria ha un timeout nativo
                (requests.get(timeout=...)), usa quello.
    """
    from concurrent.futures import ThreadPoolExecutor
    pool = ThreadPoolExecutor(1)
    try:
        return pool.submit(fn).result(timeout=secondi)
    finally:
        pool.shutdown(wait=False)


class Bulkhead:
    """
    USE WHEN:   un servizio lento non deve consumare TUTTI i thread/connessioni
                dell'applicazione (isolamento delle risorse).
    WHAT IT DOES:semaforo per dipendenza: max N chiamate insieme; se pieno rifiuta
                subito invece di accodare.
    WATCH OUT:  un bulkhead per ogni dipendenza esterna.
    """

    def __init__(self, max_contemporanee: int) -> None:
        self.sem = threading.BoundedSemaphore(max_contemporanee)

    def chiama(self, fn: Callable, *args) -> Any:
        if not self.sem.acquire(blocking=False):
            raise RuntimeError("bulkhead pieno")
        try:
            return fn(*args)
        finally:
            self.sem.release()


# =============================================================================
# 3. RATE LIMITING
# =============================================================================
class TokenBucket:
    """
    USE WHEN:   limite "N richieste al secondo/minuto" con burst ammessi.
    WHAT IT DOES:i token si ricaricano a `velocita`/s fino a `capacita`; consenti()
                spende un token o restituisce False; attendi() aspetta il token.
    WATCH OUT:  thread-safe con lock; dormi fuori dal lock.
    """

    def __init__(self, capacita: int, velocita: float) -> None:
        self.capacita, self.velocita = capacita, velocita
        self.token, self.ultimo = float(capacita), time.monotonic()
        self.lock = threading.Lock()

    def _ricarica(self) -> None:
        ora = time.monotonic()
        self.token = min(self.capacita, self.token + (ora - self.ultimo) * self.velocita)
        self.ultimo = ora

    def consenti(self) -> bool:
        with self.lock:
            self._ricarica()
            if self.token >= 1:
                self.token -= 1
                return True
            return False

    def attendi(self) -> None:
        while True:
            with self.lock:
                self._ricarica()
                if self.token >= 1:
                    self.token -= 1
                    return
                attesa = (1 - self.token) / self.velocita
            time.sleep(attesa)


class SlidingWindow:
    """
    USE WHEN:   limite RIGOROSO "mai più di N richieste in qualunque finestra di T secondi".
    WHAT IT DOES:deque dei timestamp; rimuove quelli fuori finestra; rifiuta se pieno.
    WATCH OUT:  memoria O(N) per chiave; per utente usa un dict chiave -> SlidingWindow.
    """

    def __init__(self, limite: int, secondi: float) -> None:
        self.limite, self.secondi = limite, secondi
        self.ts: deque[float] = deque()
        self.lock = threading.Lock()

    def consenti(self) -> bool:
        with self.lock:
            ora = time.monotonic()
            while self.ts and self.ts[0] <= ora - self.secondi:
                self.ts.popleft()
            if len(self.ts) >= self.limite:
                return False
            self.ts.append(ora)
            return True


class RateLimiterPerUtente:
    """
    USE WHEN:   ogni utente/API key/tenant ha il suo limite separato.
    WHAT IT DOES:dict chiave -> TokenBucket creato al primo uso (sotto lock).
    WATCH OUT:  su più processi/pod la quota va in Redis con script Lua atomico
                (vedi deep_dives/04_rate_limiter_distributed_redis.py).
    """

    def __init__(self, capacita: int, velocita: float) -> None:
        self.capacita, self.velocita = capacita, velocita
        self.bucket: dict[str, TokenBucket] = {}
        self.lock = threading.Lock()

    def consenti(self, chiave: str) -> bool:
        with self.lock:
            b = self.bucket.setdefault(chiave, TokenBucket(self.capacita, self.velocita))
        return b.consenti()


# =============================================================================
# 4. NON FARE DUE VOLTE LA STESSA OPERAZIONE
# =============================================================================
class Idempotenza:
    """
    USE WHEN:   il client può ripetere una richiesta (retry, doppio click) e
                l'operazione non deve essere eseguita due volte (pagamento, report).
    WHAT IT DOES:il client manda una idempotency key; il server la registra con
                vincolo UNIQUE (INSERT ... ON CONFLICT DO NOTHING); se esiste già
                restituisce il risultato salvato.
    WATCH OUT:  la registrazione è atomica, la chiamata esterna no: idempotenza
                != exactly-once. Scopa la chiave per utente/tenant.
    """

    def __init__(self) -> None:
        self.db = sqlite3.connect(":memory:", check_same_thread=False)
        self.db.execute("CREATE TABLE ops (chiave TEXT PRIMARY KEY, stato TEXT, risultato TEXT)")
        self.lock = threading.Lock()

    def esegui(self, chiave: str, fn: Callable[[], str]) -> tuple[str, str]:
        with self.lock, self.db:
            nuova = self.db.execute("INSERT INTO ops VALUES (?, 'pending', NULL) ON CONFLICT DO NOTHING",
                                    (chiave,)).rowcount == 1
            if not nuova:
                stato, ris = self.db.execute("SELECT stato, risultato FROM ops WHERE chiave=?", (chiave,)).fetchone()
                return ("in corso", "") if stato == "pending" else ("già fatto", ris)
        ris = fn()
        with self.lock, self.db:
            self.db.execute("UPDATE ops SET stato='done', risultato=? WHERE chiave=?", (ris, chiave))
        return "eseguito", ris


# =============================================================================
# 5. COMBINAZIONI E PATTERN AVANZATI
# =============================================================================
def chiamata_resiliente(fn: Callable[[], Any], breaker: "CircuitBreaker", tentativi: int = 3,
                        fallback: Callable[[], Any] | None = None) -> Any:
    """
    USE WHEN:   il pacchetto completo per una chiamata esterna: retry sugli errori
                temporanei, circuit breaker per non martellare un servizio giù,
                fallback se proprio non va.
    WHAT IT DOES:ordine: fallback( breaker( retry( fn ) ) ). Il retry è DENTRO il
                breaker: una "chiamata" fallita = tutti i tentativi falliti.
    WATCH OUT:  con il circuito aperto si va subito al fallback senza retry.
    """
    def con_retry():
        for i in range(tentativi):
            try:
                return fn()
            except Exception as e:
                if not e_temporaneo(e) or i == tentativi - 1:
                    raise
                time.sleep(random.uniform(0, 0.02 * 2 ** i))
    try:
        return breaker.chiama(con_retry)
    except Exception:
        if fallback is None:
            raise
        return fallback()


def richiesta_hedged(fn: Callable[[], Any], ritardo: float = 0.1, copie: int = 2) -> Any:
    """
    USE WHEN:   latenza di coda (p99) alta: ogni tanto una richiesta è lentissima
                e vuoi tagliare i tempi peggiori.
    WHAT IT DOES:lancia la richiesta; se non risponde entro `ritardo` ne lancia una
                copia; restituisce la prima risposta valida.
    WATCH OUT:  solo per operazioni idempotenti (letture); aumenta il carico.
    """
    from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
    pool = ThreadPoolExecutor(copie)
    pendenti = {pool.submit(fn)}
    try:
        for i in range(copie):
            finiti, pendenti = wait(pendenti, timeout=ritardo if i < copie - 1 else None,
                                    return_when=FIRST_COMPLETED)
            for f in finiti:
                if f.exception() is None:
                    return f.result()
            if i < copie - 1:
                pendenti.add(pool.submit(fn))
        finiti, _ = wait(pendenti, return_when=FIRST_COMPLETED)
        return next(iter(finiti)).result()
    finally:
        pool.shutdown(wait=False, cancel_futures=True)


class Scadenza:
    """
    USE WHEN:   una richiesta attraversa più passi/servizi e il tempo TOTALE è
                limitato (es. 2s per tutta la richiesta HTTP).
    WHAT IT DOES:calcola l'istante di fine una volta; ogni passo chiede rimanente()
                e lo usa come timeout; scaduta() per fermarsi prima.
    WATCH OUT:  passa il tempo rimanente ai servizi a valle (deadline propagation),
                non un timeout fisso per ognuno.
    """

    def __init__(self, secondi: float) -> None:
        self.fine = time.monotonic() + secondi

    def rimanente(self) -> float:
        return max(0.0, self.fine - time.monotonic())

    def scaduta(self) -> bool:
        return self.rimanente() == 0


def degrada_con_grazia(principale: Callable[[], Any], cache: dict, chiave: str) -> tuple[str, Any]:
    """
    USE WHEN:   meglio un dato vecchio che un errore (raccomandazioni, prezzi indicativi).
    WHAT IT DOES:prova la fonte principale e aggiorna la cache; se fallisce restituisce
                l'ultimo valore buono marcato come "stale".
    WATCH OUT:  segnala al chiamante che il dato è vecchio.
    """
    try:
        valore = principale()
        cache[chiave] = valore
        return "fresco", valore
    except Exception:
        if chiave in cache:
            return "stale", cache[chiave]
        raise


def health_check(controlli: dict[str, Callable[[], Any]], timeout: float = 0.5) -> dict[str, str]:
    """
    USE WHEN:   endpoint /health o readiness: verificare in parallelo che DB, cache,
                API esterne rispondano.
    WHAT IT DOES:esegue i controlli in thread con timeout ciascuno; restituisce
                {nome: "ok" | "errore: ..." | "timeout"}.
    WATCH OUT:  i controlli devono essere leggeri (SELECT 1, ping).
    """
    from concurrent.futures import ThreadPoolExecutor
    from concurrent.futures import TimeoutError as FuturesTimeout
    pool = ThreadPoolExecutor(len(controlli))
    futures = {nome: pool.submit(fn) for nome, fn in controlli.items()}
    esito = {}
    for nome, f in futures.items():
        try:
            f.result(timeout=timeout)
            esito[nome] = "ok"
        except FuturesTimeout:
            esito[nome] = "timeout"
        except Exception as e:
            esito[nome] = f"errore: {e}"
    pool.shutdown(wait=False, cancel_futures=True)
    return esito


# =============================================================================
# DEMO
# =============================================================================
if __name__ == "__main__":
    def instabile_n(n_fallimenti: int, errore: Exception):
        stato = {"n": 0}

        def fn(*_):
            stato["n"] += 1
            if stato["n"] <= n_fallimenti:
                raise errore
            return f"ok dopo {stato['n']} tentativi"
        return fn

    print("retry_semplice:", retry_semplice(instabile_n(2, TimeoutError())))
    print("retry_decorator 429:", retry_decorator()(instabile_n(1, HTTPError(429, retry_after=0.05)))())
    try:
        retry_decorator()(instabile_n(1, HTTPError(401)))()
    except HTTPError as e:
        print("retry_decorator 401: non riprova ->", e)

    async def _a():
        f = instabile_n(2, ConnectionError())

        async def chiama():
            return f()
        return await retry_async(chiama)
    print("retry_async:", asyncio.run(_a()))

    cb = CircuitBreaker(soglia=2, cooldown=0.2)
    chiamate = {"n": 0}

    def giu():
        chiamate["n"] += 1
        raise ConnectionError("giù")
    for _ in range(5):
        try:
            cb.chiama(giu)
        except Exception:
            pass
    print(f"CircuitBreaker: 5 richieste, servizio chiamato {chiamate['n']} volte, stato {cb.stato}")
    time.sleep(0.25)
    print("CircuitBreaker dopo cooldown:", cb.chiama(lambda: "ok"), cb.stato)

    print("con_fallback:", con_fallback(giu, lambda: "dalla cache"))
    try:
        con_timeout_sync(lambda: time.sleep(1), 0.1)
    except TimeoutError:
        print("con_timeout_sync: TimeoutError dopo 0.1s")
    bh = Bulkhead(1)
    t = threading.Thread(target=bh.chiama, args=(time.sleep, 0.2))
    t.start()
    time.sleep(0.02)
    try:
        bh.chiama(lambda: "x")
    except RuntimeError as e:
        print("Bulkhead:", e)
    t.join()

    tb = TokenBucket(capacita=3, velocita=10)
    print("TokenBucket:", [tb.consenti() for _ in range(5)])
    inizio = time.perf_counter()
    for _ in range(5):
        tb.attendi()
    print(f"TokenBucket.attendi: 5 richieste a 10/s in {time.perf_counter() - inizio:.2f}s")
    sw = SlidingWindow(3, 0.2)
    print("SlidingWindow:", [sw.consenti() for _ in range(4)])
    ru = RateLimiterPerUtente(2, 1)
    print("RateLimiterPerUtente:", [ru.consenti("ann") for _ in range(3)], [ru.consenti("bob") for _ in range(1)])

    idem = Idempotenza()
    print("Idempotenza:", idem.esegui("k1", lambda: "pagato 10€"), idem.esegui("k1", lambda: "pagato DI NUOVO"))

    cb2 = CircuitBreaker(soglia=1, cooldown=5)
    print("chiamata_resiliente:", chiamata_resiliente(instabile_n(2, TimeoutError()), cb2))
    print("chiamata_resiliente con servizio giù:",
          chiamata_resiliente(instabile_n(99, ConnectionError()), cb2, fallback=lambda: "fallback"),
          "| stato", cb2.stato)
    lente = iter([0.5, 0.05])
    inizio = time.perf_counter()
    print("richiesta_hedged:", richiesta_hedged(lambda: time.sleep(next(lente)) or "risposta", ritardo=0.1),
          f"in {time.perf_counter() - inizio:.2f}s (invece di 0.5s)")
    sc = Scadenza(0.2)
    time.sleep(0.05)
    print(f"Scadenza: rimangono {sc.rimanente():.2f}s, scaduta={sc.scaduta()}")
    cache_prezzi: dict = {}
    print("degrada_con_grazia:", degrada_con_grazia(lambda: 10, cache_prezzi, "p"), degrada_con_grazia(giu, cache_prezzi, "p"))
    print("health_check:", health_check({"db": lambda: True, "api": giu, "lento": lambda: time.sleep(1)}, 0.1))
