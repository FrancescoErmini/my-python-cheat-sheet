"""
ESERCIZIO 5 - Decoratori: aggiungere comportamento senza toccare la funzione
==============================================================================
Hai `scarica(id)` lenta e a volte instabile. Senza modificarne il codice,
aggiungi comportamento con decoratori, dal più semplice al più completo.

PARTE 1 - @cronometro (3')
    Stampa quanto impiega ogni chiamata. Usa functools.wraps.
PARTE 2 - @log con argomenti e risultato (3')
PARTE 3 - @retry(tentativi=3, eccezioni=(TimeoutError,)) (7')
    Decoratore CON argomenti: un livello di funzioni in più.
PARTE 4 - @cache fatta a mano, poi functools.lru_cache (5')
PARTE 5 - Ordine dei decoratori (3')
    @cronometro sopra o sotto @retry: cosa misura?
PARTE 6 - Decoratore a classe con stato: @conta_chiamate (5')
PARTE 7 - Decoratore che funziona anche con funzioni async (7')

KEYWORDS: decoratore, decorator, functools.wraps, decoratore con argomenti,
          retry decorator, cache, lru_cache, class decorator, __call__,
          async decorator, ordine decoratori, closure
"""
import asyncio
import functools
import inspect
import time


# PARTE 1 - @deco sopra def f equivale a: f = deco(f)
def cronometro(fn):
    @functools.wraps(fn)              # conserva __name__ e __doc__ di fn
    def wrapper(*args, **kwargs):
        inizio = time.perf_counter()
        try:
            return fn(*args, **kwargs)
        finally:                      # misura anche se solleva
            print(f"   [cronometro] {fn.__name__}{args} {time.perf_counter() - inizio:.3f}s")
    return wrapper


# PARTE 2
def log(fn):
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        print(f"   [log] -> {fn.__name__} args={args} kwargs={kwargs}")
        risultato = fn(*args, **kwargs)
        print(f"   [log] <- {risultato!r}")
        return risultato
    return wrapper


# PARTE 3 - decoratore con argomenti = funzione che RESTITUISCE un decoratore
def retry(tentativi: int = 3, eccezioni: tuple = (Exception,), attesa: float = 0.01):
    def decoratore(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            for i in range(1, tentativi + 1):
                try:
                    return fn(*args, **kwargs)
                except eccezioni as e:
                    if i == tentativi:
                        raise
                    print(f"   [retry] tentativo {i} fallito: {e}")
                    time.sleep(attesa * 2 ** (i - 1))          # backoff esponenziale
        return wrapper
    return decoratore


# PARTE 4 - cache: il dict vive nella closure del wrapper
def cache(fn):
    memo: dict = {}

    @functools.wraps(fn)
    def wrapper(*args):
        if args not in memo:          # gli argomenti devono essere hashable
            memo[args] = fn(*args)
        return memo[args]
    wrapper.memo = memo
    return wrapper


chiamate_reali = {"n": 0}
instabile = {"n": 0}


@cache
def scarica_lenta(id: int) -> str:
    chiamate_reali["n"] += 1
    time.sleep(0.1)
    return f"dati-{id}"


@functools.lru_cache(maxsize=128)     # versione standard (ha anche cache_info())
def scarica_lru(id: int) -> str:
    time.sleep(0.1)
    return f"dati-{id}"


@retry(tentativi=3, eccezioni=(TimeoutError,))
def scarica_con_retry(id: int) -> str:
    instabile["n"] += 1
    if instabile["n"] < 3:                 # fallisce 2 volte, poi funziona
        raise TimeoutError("timeout temporaneo")
    return f"dati-{id}"


# PARTE 5 - l'ordine conta: il decoratore più in ALTO è il più esterno.
@cronometro                            # misura TUTTI i tentativi insieme
@retry(tentativi=3, eccezioni=(TimeoutError,))
def scarica_instabile_a(id: int) -> str:
    instabile["n"] += 1
    time.sleep(0.05)
    if instabile["n"] % 3 != 0:
        raise TimeoutError("timeout temporaneo")
    return f"dati-{id}"


@retry(tentativi=3, eccezioni=(TimeoutError,))
@cronometro                            # misura OGNI singolo tentativo
def scarica_instabile_b(id: int) -> str:
    instabile["n"] += 1
    time.sleep(0.05)
    if instabile["n"] % 3 != 0:
        raise TimeoutError("timeout temporaneo")
    return f"dati-{id}"


# PARTE 6 - decoratore come classe: lo stato sta nell'istanza
class conta_chiamate:
    def __init__(self, fn) -> None:
        functools.update_wrapper(self, fn)
        self.fn, self.chiamate = fn, 0

    def __call__(self, *args, **kwargs):
        self.chiamate += 1
        return self.fn(*args, **kwargs)


@conta_chiamate
def saluta(nome: str) -> str:
    return f"ciao {nome}"


# PARTE 7 - se fn è async, il wrapper deve essere async e fare await
def cronometro_universale(fn):
    if inspect.iscoroutinefunction(fn):
        @functools.wraps(fn)
        async def wrapper_async(*args, **kwargs):
            inizio = time.perf_counter()
            try:
                return await fn(*args, **kwargs)
            finally:
                print(f"   [async] {fn.__name__} {time.perf_counter() - inizio:.3f}s")
        return wrapper_async
    return cronometro(fn)


@cronometro_universale
async def scarica_async(id: int) -> str:
    await asyncio.sleep(0.1)
    return f"dati-{id}"


if __name__ == "__main__":
    print("PARTE 1:", cronometro(lambda x: x * 2)(21))
    print("PARTE 2:", log(lambda a, b=1: a + b)(1, b=2))

    print("PARTE 3:", scarica_con_retry(1))

    inizio = time.perf_counter()
    [scarica_lenta(i) for i in (1, 2, 1, 1, 2)]
    print(f"PARTE 4 cache: 5 chiamate, {chiamate_reali['n']} reali, {time.perf_counter() - inizio:.2f}s")
    [scarica_lru(i) for i in (1, 1, 2)]
    print("PARTE 4 lru_cache:", scarica_lru.cache_info())

    instabile["n"] = 0
    print("PARTE 5a cronometro FUORI dal retry:")
    scarica_instabile_a(1)
    instabile["n"] = 0
    print("PARTE 5b cronometro DENTRO il retry:")
    scarica_instabile_b(1)

    saluta("a"); saluta("b")
    print("PARTE 6 chiamate:", saluta.chiamate)
    print("PARTE 7:", asyncio.run(scarica_async(5)))
