# Resilienza: il caso base

Parti da qui. Quando hai capito questo, passa a [`00_recipes_resilience.py`](00_recipes_resilience.py).

## 1. L'idea: chiamare un amico che non risponde

- Chiami un amico e **non risponde** (timeout, rete giù). Non rinunci subito: **riprovi**.
- Ma non lo chiami 100 volte al secondo: aspetti **1 minuto**, poi **2**, poi **4** (backoff esponenziale).
- Aggiungi qualche secondo **a caso** (jitter), così tu e altri amici non richiamate tutti nello stesso istante.
- Dopo 3-4 tentativi **smetti** e lo dici (errore).
- Se invece ti risponde "numero inesistente" (credenziali sbagliate, 401/400) **non ha senso riprovare**: smetti subito.

## 2. Le operazioni

```python
for tentativo in range(N):                 # numero massimo di tentativi
    try:
        return chiamata()                  # se riesce, esci subito
    except ErroreTemporaneo:               # riprova SOLO gli errori temporanei
        time.sleep(base * 2 ** tentativo)  # aspetta sempre di più
raise                                      # finiti i tentativi: rilancia l'errore
```

## 3. Lo scheletro, sempre lo stesso

```python
import random
import time

TENTATIVI = 4
BASE = 0.1                                   # secondi


class ErrorePermanente(Exception):           # es. 401, 400: inutile riprovare
    pass


def con_retry(chiamata):
    for i in range(TENTATIVI):
        try:
            return chiamata()                                # 1. prova
        except (TimeoutError, ConnectionError) as e:        # 2. solo errori TEMPORANEI
            if i == TENTATIVI - 1:
                raise                                        # 3. ultimo tentativo: arrenditi
            attesa = BASE * 2 ** i + random.uniform(0, 0.05)   # 4. backoff + jitter
            print(f"tentativo {i + 1} fallito ({e}), riprovo tra {attesa:.2f}s")
            time.sleep(attesa)
    # ErrorePermanente non è catturato: esce subito al primo tentativo


# ---- un servizio finto che fallisce 2 volte e poi funziona
chiamate = 0

def servizio_instabile():
    global chiamate
    chiamate += 1
    if chiamate <= 2:
        raise TimeoutError("timeout")
    return "risposta"


print(con_retry(servizio_instabile))         # 2 retry, poi "risposta"


def servizio_rotto():
    raise ErrorePermanente("401: credenziali sbagliate")

try:
    con_retry(servizio_rotto)
except ErrorePermanente as e:
    print("nessun retry:", e)                # fallisce subito
```

## 4. Cosa succede, passo per passo

1. Tentativo 1: `servizio_instabile` solleva `TimeoutError`. È temporaneo: aspetta ~0.1s.
2. Tentativo 2: di nuovo timeout. Aspetta ~0.2s (il doppio).
3. Tentativo 3: funziona, `con_retry` restituisce "risposta".
4. Con `servizio_rotto` l'errore è `ErrorePermanente`: non è nella lista dell'`except`, quindi esce subito senza aspettare.
5. Se tutti e 4 i tentativi fallissero, l'ultimo `raise` rilancerebbe l'errore al chiamante.

## Le 3 domande che di solito confondono

**"Perché aspettare sempre di più e con un po' di caso?"** Se il servizio è sovraccarico, riprovare subito lo peggiora. Il backoff gli dà respiro; il jitter evita che migliaia di client riprovino tutti nello stesso istante.

**"Quali errori riprovo?"** Timeout, errori di rete, HTTP 429 (troppe richieste: rispetta `Retry-After`) e 5xx. **Mai** 400/401/403/404: riprovando ottieni lo stesso errore.

**"E se il servizio è giù per minuti?"** Il retry da solo continua a martellarlo. Qui serve il **circuit breaker**: dopo N fallimenti smette di chiamare per un po' e fallisce subito (vedi `CircuitBreaker` e `chiamata_resiliente` nelle ricette).
