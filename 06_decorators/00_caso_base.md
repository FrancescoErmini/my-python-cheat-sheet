# Decoratori: il caso base

Parti da qui. Quando hai capito questo, passa a [`00_ricette_decoratori.py`](00_ricette_decoratori.py).

## 1. L'idea: la carta regalo

- Hai un regalo (la tua **funzione**). Non vuoi cambiarlo.
- Lo **avvolgi** nella carta regalo (il **decoratore**): da fuori lo usi come prima, ma ora c'è qualcosa in più attorno (un biglietto, un fiocco).
- Il "qualcosa in più" può essere: misurare il tempo, scrivere un log, riprovare se fallisce, mettere in cache.
- `@decoratore` sopra una funzione vuol dire semplicemente: **"incarta questa funzione"**.

## 2. Le operazioni

```python
@cronometra          # è ESATTAMENTE come scrivere, dopo la def:
def f(): ...         #     f = cronometra(f)

# un decoratore è una funzione che:
#   riceve una funzione   -> fn
#   crea un "involucro"   -> wrapper, che chiama fn e aggiunge qualcosa
#   restituisce l'involucro
```

## 3. Lo scheletro, sempre lo stesso

```python
import functools
import time


def cronometra(fn):                              # 1. riceve la funzione originale
    @functools.wraps(fn)                         #    (conserva nome e docstring di fn)
    def wrapper(*args, **kwargs):                # 2. l'involucro accetta qualunque argomento
        inizio = time.perf_counter()             #    PRIMA della chiamata
        risultato = fn(*args, **kwargs)          # 3. chiama la funzione originale
        print(f"{fn.__name__}: {time.perf_counter() - inizio:.2f}s")   # DOPO
        return risultato                         # 4. restituisce il suo risultato
    return wrapper                               # 5. restituisce l'involucro


@cronometra
def scarica(id):
    time.sleep(0.2)
    return f"dati-{id}"


print(scarica(1))         # stampa "scarica: 0.20s" e poi "dati-1"
print(scarica.__name__)   # "scarica" (grazie a functools.wraps)


# ---- versione CON argomenti: un livello in più
def ripeti(volte):                               # riceve l'argomento
    def decoratore(fn):                          # riceve la funzione
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            return [fn(*args, **kwargs) for _ in range(volte)]
        return wrapper
    return decoratore


@ripeti(3)
def saluta(nome):
    return f"ciao {nome}"


print(saluta("ann"))      # ['ciao ann', 'ciao ann', 'ciao ann']
```

## 4. Cosa succede, passo per passo

1. Quando Python legge `@cronometra def scarica`, esegue `scarica = cronometra(scarica)`: il nome `scarica` ora punta a `wrapper`.
2. Quando chiami `scarica(1)`, in realtà chiami `wrapper(1)`.
3. `wrapper` segna l'ora, chiama la `scarica` **originale** (che ha conservato in `fn`), stampa il tempo e restituisce il risultato.
4. Con `@ripeti(3)` Python prima esegue `ripeti(3)`, che restituisce `decoratore`, e poi `saluta = decoratore(saluta)`.

## Le 3 domande che di solito confondono

**"Perché `*args, **kwargs`?"** Così l'involucro funziona con qualunque funzione, qualunque siano i suoi argomenti, e li passa tali e quali all'originale.

**"A cosa serve `functools.wraps`?"** Senza, la funzione decorata si chiamerebbe "wrapper" e perderebbe la sua docstring: log e debug diventano confusi.

**"Perché il decoratore con argomenti ha tre funzioni annidate?"** Perché `@ripeti(3)` prima **chiama** `ripeti(3)`, e il risultato deve essere un decoratore normale (che riceve la funzione). Quindi: argomenti → decoratore → wrapper.
