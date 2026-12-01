"""
ESERCIZIO 6 - Rate limiting: massimo N richieste nel tempo
===========================================================
Un'API esterna accetta al massimo 5 richieste al secondo, altrimenti
risponde 429. Devi chiamarla 20 volte rispettando il limite.

PARTE 1 - Sleep fisso (3')
    Il modo più semplice: dormi 1/5 s tra una chiamata e l'altra.
PARTE 2 - Fixed window (5')
    Contatore che si azzera ogni secondo. Qual è il problema ai bordi?
PARTE 3 - Sliding window (7')
    deque dei timestamp dell'ultimo secondo: limite rigoroso.
PARTE 4 - Token bucket (7')
    Capacità (burst) + ricarica a velocità costante.
PARTE 5 - Thread-safe + attesa invece di rifiutare (5')
    acquire() che aspetta il prossimo token; 4 thread lo usano insieme.
PARTE 6 - Versione asyncio + Semaphore (7')
    Rate limit (richieste/secondo) E limite di concorrenza (in volo) insieme.

KEYWORDS: rate limiter, fixed window, sliding window, token bucket, deque,
          monotonic, 429, throttling, asyncio rate limit, semaphore vs rate limit
"""
import asyncio
import threading
import time
from collections import deque

LIMITE, FINESTRA = 5, 1.0          # 5 richieste al secondo


def chiama_api(i: int) -> str:
    return f"ok-{i}"


# PARTE 1 - semplice ma spreca: anche se l'API è libera aspetti sempre.
def parte1() -> None:
    inizio = time.perf_counter()
    for i in range(10):
        chiama_api(i)
        time.sleep(FINESTRA / LIMITE)
    print(f"PARTE 1 sleep fisso: 10 chiamate in {time.perf_counter() - inizio:.2f}s")


# PARTE 2 - fixed window: al confine tra due finestre puoi fare 2xLIMITE
# richieste in pochissimo tempo (5 alla fine di una + 5 all'inizio dell'altra).
class FixedWindow:
    def __init__(self, limite: int, finestra: float) -> None:
        self.limite, self.finestra = limite, finestra
        self.inizio, self.conteggio = time.monotonic(), 0

    def consenti(self) -> bool:
        ora = time.monotonic()
        if ora - self.inizio >= self.finestra:     # nuova finestra
            self.inizio, self.conteggio = ora, 0
        if self.conteggio < self.limite:
            self.conteggio += 1
            return True
        return False


# PARTE 3 - sliding window log: tengo i timestamp; tolgo quelli vecchi.
class SlidingWindow:
    def __init__(self, limite: int, finestra: float) -> None:
        self.limite, self.finestra = limite, finestra
        self.timestamp: deque[float] = deque()

    def consenti(self) -> bool:
        ora = time.monotonic()
        while self.timestamp and self.timestamp[0] <= ora - self.finestra:
            self.timestamp.popleft()
        if len(self.timestamp) < self.limite:
            self.timestamp.append(ora)
            return True
        return False


# PARTE 4 - token bucket: i token si ricaricano a `velocita` al secondo
# fino a `capacita`. Ogni richiesta consuma 1 token. Permette burst controllati.
class TokenBucket:
    def __init__(self, capacita: int, velocita: float) -> None:
        self.capacita, self.velocita = capacita, velocita
        self.token, self.ultimo = float(capacita), time.monotonic()
        self.lock = threading.Lock()                      # PARTE 5: thread-safe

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

    # PARTE 5 - invece di rifiutare, aspetta il tempo necessario per 1 token
    def acquire(self) -> None:
        while True:
            with self.lock:
                self._ricarica()
                if self.token >= 1:
                    self.token -= 1
                    return
                attesa = (1 - self.token) / self.velocita
            time.sleep(attesa)                            # dormi FUORI dal lock


def prova(nome: str, limiter, n: int = 12) -> None:
    risultati = [limiter.consenti() for _ in range(n)]
    print(f"{nome}: consentite {sum(risultati)}/{n} subito -> {''.join('✓' if r else '✗' for r in risultati)}")


def parte5() -> None:
    bucket = TokenBucket(capacita=5, velocita=5)
    inizio = time.perf_counter()
    tempi: list[float] = []
    lock = threading.Lock()

    def worker(k: int) -> None:
        for _ in range(5):
            bucket.acquire()
            with lock:
                tempi.append(time.perf_counter() - inizio)

    threads = [threading.Thread(target=worker, args=(k,)) for k in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    print(f"PARTE 5 4 thread x 5 = 20 chiamate in {time.perf_counter() - inizio:.2f}s "
          f"(5 in burst, poi 5/s -> ~3s)")


# PARTE 6 - asyncio: rate limit + concorrenza. asyncio.Lock al posto di threading.Lock.
class AsyncTokenBucket:
    def __init__(self, capacita: int, velocita: float) -> None:
        self.capacita, self.velocita = capacita, velocita
        self.token, self.ultimo = float(capacita), time.monotonic()
        self.lock = asyncio.Lock()

    async def acquire(self) -> None:
        async with self.lock:                             # i chiamanti passano in fila
            while True:
                ora = time.monotonic()
                self.token = min(self.capacita, self.token + (ora - self.ultimo) * self.velocita)
                self.ultimo = ora
                if self.token >= 1:
                    self.token -= 1
                    return
                await asyncio.sleep((1 - self.token) / self.velocita)


async def parte6() -> None:
    bucket = AsyncTokenBucket(capacita=5, velocita=5)
    sem = asyncio.Semaphore(3)                            # max 3 richieste in volo
    inizio = time.perf_counter()

    async def chiama(i: int) -> str:
        await bucket.acquire()                            # rispetta richieste/secondo
        async with sem:                                   # rispetta concorrenza
            await asyncio.sleep(0.3)                      # latenza della rete
            return f"ok-{i}"

    risultati = await asyncio.gather(*(chiama(i) for i in range(15)))
    print(f"PARTE 6 async: {len(risultati)} chiamate in {time.perf_counter() - inizio:.2f}s")


if __name__ == "__main__":
    parte1()
    prova("PARTE 2 fixed window  ", FixedWindow(LIMITE, FINESTRA))
    prova("PARTE 3 sliding window", SlidingWindow(LIMITE, FINESTRA))
    tb = TokenBucket(capacita=5, velocita=5)
    prova("PARTE 4 token bucket  ", tb)
    time.sleep(0.4)
    print(f"PARTE 4 dopo 0.4s si sono ricaricati ~2 token: {sum(tb.consenti() for _ in range(5))} consentite")
    parte5()
    asyncio.run(parte6())
