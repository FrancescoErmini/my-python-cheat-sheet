# Multiprocessing: il caso base

Parti da qui. Quando hai capito questo, passa a [`00_ricette_multiprocessing.py`](00_ricette_multiprocessing.py).

## 1. L'idea: cuochi in una cucina sola vs cucine separate

- **Thread** = 4 cuochi nella **stessa cucina con un solo fornello** (il GIL). Se il lavoro è "aspettare che l'acqua bolla" (rete, disco) va benissimo: mentre uno aspetta, un altro usa il fornello. Ma se tutti devono **cucinare** (calcolare), il fornello è uno e vanno uno alla volta.
- **Processi** = 4 cuochi in **4 cucine separate**, ognuna col suo fornello. Cucinano davvero in parallelo.
- Prezzo da pagare: aprire una cucina costa, e gli ingredienti vanno **portati** da una cucina all'altra (i dati vengono copiati tra processi).

Usa i processi per lavoro **CPU** (calcoli, parsing, compressione) in Python puro.

## 2. Le operazioni

```python
from concurrent.futures import ProcessPoolExecutor

with ProcessPoolExecutor(max_workers=4) as pool:       # apre 4 "cucine"
    risultati = list(pool.map(funzione, elementi))     # funzione(x) in parallelo, risultati in ordine
```

È la **stessa interfaccia** di `ThreadPoolExecutor`: cambi una parola.

## 3. Lo scheletro, sempre lo stesso

```python
import time
from concurrent.futures import ProcessPoolExecutor


def calcola(n):                      # DEVE stare a livello di modulo (non dentro un'altra funzione)
    return sum(i * i for i in range(n))


if __name__ == "__main__":           # OBBLIGATORIO con i processi
    numeri = [3_000_000] * 8

    inizio = time.perf_counter()
    seriale = [calcola(n) for n in numeri]
    print(f"seriale:  {time.perf_counter() - inizio:.2f}s")

    inizio = time.perf_counter()
    with ProcessPoolExecutor(max_workers=4) as pool:
        paralleli = list(pool.map(calcola, numeri))
    print(f"processi: {time.perf_counter() - inizio:.2f}s")   # più veloce: dipende da quanti core hai

    print(seriale == paralleli)      # True
```

## 4. Cosa succede, passo per passo

1. `ProcessPoolExecutor(4)` avvia 4 processi Python separati, ognuno con il suo interprete.
2. `pool.map` **impacchetta** (pickle) la funzione e ogni numero e li manda ai processi.
3. Ogni processo calcola sul suo core, in parallelo vero.
4. I risultati vengono impacchettati, rimandati al main e rimessi **nell'ordine** dell'input.
5. All'uscita dal `with` i processi vengono chiusi.

## Le 3 domande che di solito confondono

**"Perché serve `if __name__ == "__main__":`?"** Ogni processo nuovo **reimporta** il tuo file. Senza quel controllo, ogni processo creerebbe a sua volta un pool, all'infinito (o andrebbe in errore).

**"Perché la mia lambda / funzione interna dà errore?"** I dati e la funzione vengono spediti ai processi con `pickle`, che sa spedire solo funzioni definite a livello di modulo. Niente lambda, niente funzioni annidate.

**"Se modifico una variabile globale nel processo, il main la vede?"** No. Ogni processo ha la sua **copia** della memoria. Per riportare i dati: **restituiscili** con `return` (il modo giusto), oppure usa `multiprocessing.Value`/`Manager` (vedi ricette).
