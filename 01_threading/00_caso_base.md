# Threading: il caso base

Parti da qui. Quando hai capito questo, passa a [`00_ricette_threading.py`](00_ricette_threading.py).

Qui ci sono due scheletri: **A. far lavorare più thread insieme** (il più semplice) e
**B. producer / consumer con una coda** (il più chiesto nei colloqui).

---

## A. Più thread insieme

### 1. L'idea: le casse del supermercato

- Hai 10 clienti da servire. Con **una cassa** li servi uno dopo l'altro.
- Apri **4 casse** (4 thread): i clienti vengono serviti in parallelo e finisci prima.
- Le casse condividono **un solo registro dei totali**: se due cassieri ci scrivono nello stesso istante, uno cancella il numero dell'altro. Per questo il registro ha **una chiave** (il `Lock`): ci scrive solo chi ha la chiave.

Funziona bene quando il lavoro è soprattutto **attesa** (rete, disco): mentre un thread aspetta, gli altri lavorano.

### 2. Le operazioni

```python
from concurrent.futures import ThreadPoolExecutor
import threading

with ThreadPoolExecutor(max_workers=4) as pool:   # apre 4 "casse"
    risultati = list(pool.map(funzione, elementi))   # funzione(x) per ogni x, in parallelo

lock = threading.Lock()
with lock:            # solo un thread alla volta entra qui
    totale += 1
```

### 3. Lo scheletro, sempre lo stesso

```python
import threading
import time
from concurrent.futures import ThreadPoolExecutor

totale = 0
lock = threading.Lock()


def lavora(x):
    global totale
    time.sleep(0.1)            # <-- qui il lavoro vero (es. scarica(x))
    with lock:                 # proteggi lo stato condiviso
        totale += 1
    return x * 2


inizio = time.perf_counter()
with ThreadPoolExecutor(max_workers=4) as pool:
    risultati = list(pool.map(lavora, range(10)))   # stesso ordine dell'input

print(risultati)                                     # [0, 2, 4, ..., 18]
print(totale)                                        # 10
print(f"{time.perf_counter() - inizio:.1f}s")       # ~0.3s invece di 1s
```

### 4. Cosa succede, passo per passo

1. `ThreadPoolExecutor(4)` crea 4 thread pronti a lavorare.
2. `pool.map` dà a ogni thread un elemento; quando un thread finisce, prende il successivo.
3. Mentre un thread dorme (`sleep` = attesa di rete), gli altri lavorano: 10 lavori da 0.1s in ~0.3s.
4. Quando due thread vogliono aggiornare `totale`, il `Lock` li mette in fila.
5. All'uscita dal `with` il main aspetta che tutti i thread abbiano finito.

### Le 3 domande che di solito confondono

**"Perché serve il lock se c'è il GIL?"** `totale += 1` sono tre passi (leggi, somma, scrivi). Un thread può essere interrotto in mezzo e un incremento si perde. Il GIL non lo impedisce.

**"E se una chiamata fallisce?"** Con `map` l'eccezione salta fuori mentre leggi i risultati e perdi gli altri. Se possono esserci errori usa `submit` + `as_completed` (vedi `parallelo_ok_e_falliti` nelle ricette).

**"Thread o processi?"** Thread per lavoro di **attesa** (rete, disco). Per **calcoli** pesanti i thread non accelerano (GIL): usa i processi (cartella `02_multiprocessing`).

---

## B. Producer / consumer con la coda

### 1. L'idea: una pizzeria

- Il **cameriere** (producer) prende le ordinazioni e le appende su un gancio.
- Il **gancio** (la coda) è una fila di ordinazioni: chi arriva prima viene servito prima.
- I **pizzaioli** (consumer, 3 thread) prendono ciascuno la prossima ordinazione dal gancio, fanno la pizza, poi ne prendono un'altra.
- Se il gancio è vuoto, il pizzaiolo **aspetta** senza fare niente.
- A fine serata il cameriere appende un biglietto **"CHIUSO" per ogni pizzaiolo**. Chi lo legge si toglie il grembiule e va a casa. Questo biglietto è la **sentinella**.

Il producer non sa chi farà il lavoro e i consumer non sanno da dove arriva: si parlano solo attraverso la coda.

### 2. Le 3 operazioni sulla coda

```python
from queue import Queue

coda = Queue()
coda.put(x)      # mette x in fondo alla coda
x = coda.get()   # prende il primo elemento; se la coda è vuota, ASPETTA finché arriva qualcosa
```

`Queue` è già thread-safe: più thread possono fare `put` e `get` insieme senza lock. È per questo che si usa.

### 3. Lo scheletro, sempre lo stesso

```python
import threading
from queue import Queue

STOP = None          # la sentinella: un valore che non può essere un dato vero
N_WORKER = 3

coda = Queue()
risultati = []
lock = threading.Lock()


# ---- PRODUCER: riempie la coda, poi una sentinella per ogni worker
def producer():
    for i in range(1, 21):
        coda.put(i)
    for _ in range(N_WORKER):
        coda.put(STOP)


# ---- CONSUMER: ciclo infinito, esce quando trova la sentinella
def consumer():
    while True:
        item = coda.get()          # aspetta qui se la coda è vuota
        if item is STOP:
            break                  # fine lavoro per questo worker
        r = f"lavorato-{item}"     # <-- qui fai il lavoro vero (es. scarica(item))
        with lock:
            risultati.append(r)


# ---- MAIN: crea i thread, li avvia, aspetta che finiscano
threads = [threading.Thread(target=producer)]
threads += [threading.Thread(target=consumer) for _ in range(N_WORKER)]

for t in threads:
    t.start()      # partono tutti
for t in threads:
    t.join()       # il main aspetta che ognuno abbia finito

print(len(risultati))   # 20
```

Le parti sono sempre tre: **producer**, **consumer** e **main** che avvia e aspetta. Cambia solo cosa metti nella coda e cosa fa il consumer con ogni elemento.

### 4. Cosa succede, passo per passo

1. Il main avvia 4 thread: 1 producer e 3 consumer.
2. I consumer fanno `coda.get()` ma la coda è vuota, quindi restano fermi ad aspettare.
3. Il producer mette 1, 2, 3, ... e ogni consumer libero prende il prossimo elemento e lo lavora.
4. Il producer ha finito i numeri e mette STOP, STOP, STOP, uno per ogni consumer.
5. Ogni consumer, quando trova STOP, esce dal `while` e il suo thread termina.
6. Il main era fermo sui `join()`: quando tutti i thread sono finiti, prosegue e stampa.

### Le 3 domande che di solito confondono

**"Perché una sentinella per ogni worker?"** Ogni `get` prende un solo elemento. Se metti un solo STOP, un worker esce e gli altri due restano bloccati per sempre su `get()`, e il programma non finisce mai.

**"Come passo i dati?"** Con `put` dal producer e `get` dal consumer, nient'altro. Non passi argomenti alle funzioni dei thread: entrambi vedono la stessa coda.

**"Come restituisco i risultati?"** Un `Thread` non ha un return. O scrivi in una lista condivisa protetta da lock, come sopra, o metti i risultati in una seconda `Queue`, che è già thread-safe.
