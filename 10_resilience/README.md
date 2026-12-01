# 10_resilience

Apri la ricetta, trova il tuo caso d'uso, clicca la funzione: sotto la firma ci sono **USA QUANDO / COSA FA / ATTENZIONE**. Ogni file gira da solo con `python <file>`.

## Ricette: [`00_ricette_resilience.py`](00_ricette_resilience.py)

**1. RIPROVARE**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| ti serve il retry più semplice possibile, scritto in 30 secondi. | [`retry_semplice()`](00_ricette_resilience.py#L55) |
| devi decidere SE riprovare un errore. | [`e_temporaneo()`](00_ricette_resilience.py#L70) |
| vuoi aggiungere il retry a più funzioni con @retry_decorator(...). | [`retry_decorator()`](00_ricette_resilience.py#L82) |
| retry in codice asyncio, con un tempo massimo complessivo. | [`async retry_async()`](00_ricette_resilience.py#L107) |

**2. PROTEGGERSI DA UN SERVIZIO CHE NON FUNZIONA**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| un servizio esterno è giù e non vuoi continuare a martellarlo (né far aspettare gli utenti a ogni richiesta). | [`CircuitBreaker`](00_ricette_resilience.py#L128) |
| hai alternative (provider secondario, cache, valore di default) se la fonte principale fallisce. | [`con_fallback()`](00_ricette_resilience.py#L161) |
| una funzione sincrona senza parametro timeout può bloccarsi. | [`con_timeout_sync()`](00_ricette_resilience.py#L177) |
| un servizio lento non deve consumare TUTTI i thread/connessioni dell'applicazione (isolamento delle risorse). | [`Bulkhead`](00_ricette_resilience.py#L193) |

**3. RATE LIMITING**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| limite "N richieste al secondo/minuto" con burst ammessi. | [`TokenBucket`](00_ricette_resilience.py#L217) |
| limite RIGOROSO "mai più di N richieste in qualunque finestra di T secondi". | [`SlidingWindow`](00_ricette_resilience.py#L254) |
| ogni utente/API key/tenant ha il suo limite separato. | [`RateLimiterPerUtente`](00_ricette_resilience.py#L277) |

**4. NON FARE DUE VOLTE LA STESSA OPERAZIONE**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| il client può ripetere una richiesta (retry, doppio click) e l'operazione non deve essere eseguita due volte (pagamento, report). | [`Idempotenza`](00_ricette_resilience.py#L299) |

## Approfondimenti (cartella approfondimenti/: teoria + livelli L1/L2/L3)

| File | Argomento | Domanda colloquio |
|---|---|---|
| [`01_retry_backoff_jitter.py`](approfondimenti/01_retry_backoff_jitter.py) | retry, exponential backoff, jitter | Q15 |
| [`02_circuit_breaker.py`](approfondimenti/02_circuit_breaker.py) | circuit breaker | Q16 |
| [`03_rate_limiter_token_bucket.py`](approfondimenti/03_rate_limiter_token_bucket.py) | rate limiting: token bucket, sliding window | Q09 |
| [`04_rate_limiter_distributed_redis.py`](approfondimenti/04_rate_limiter_distributed_redis.py) | distributed rate limiting with Redis | Q10 |
| [`05_idempotency_key.py`](approfondimenti/05_idempotency_key.py) | idempotency keys | Q17 |
