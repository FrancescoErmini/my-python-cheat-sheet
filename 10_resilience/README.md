# 10_resilience

## Start here: [the basics](00_basics.md)

The core idea through an everyday analogy, the essential operations, the minimal skeleton, a step-by-step walkthrough and the three questions that usually cause confusion.

## Recipes: [`00_recipes_resilience.py`](00_recipes_resilience.py)

One function per use case. Under each signature: **USE WHEN / WHAT IT DOES / WATCH OUT**.

**1. RIPROVARE**

| Use when… | Function |
|---|---|
| ti serve il retry più semplice possibile, scritto in 30 secondi. | [`retry_semplice()`](00_recipes_resilience.py#L63) |
| devi decidere SE riprovare un errore. | [`e_temporaneo()`](00_recipes_resilience.py#L78) |
| vuoi aggiungere il retry a più funzioni con @retry_decorator(...). | [`retry_decorator()`](00_recipes_resilience.py#L90) |
| retry in codice asyncio, con un tempo massimo complessivo. | [`async retry_async()`](00_recipes_resilience.py#L115) |

**2. PROTEGGERSI DA UN SERVIZIO CHE NON FUNZIONA**

| Use when… | Function |
|---|---|
| un servizio esterno è giù e non vuoi continuare a martellarlo (né far aspettare gli utenti a ogni richiesta). | [`CircuitBreaker`](00_recipes_resilience.py#L136) |
| hai alternative (provider secondario, cache, valore di default) se la fonte principale fallisce. | [`con_fallback()`](00_recipes_resilience.py#L169) |
| una funzione sincrona senza parametro timeout può bloccarsi. | [`con_timeout_sync()`](00_recipes_resilience.py#L185) |
| un servizio lento non deve consumare TUTTI i thread/connessioni dell'applicazione (isolamento delle risorse). | [`Bulkhead`](00_recipes_resilience.py#L201) |

**3. RATE LIMITING**

| Use when… | Function |
|---|---|
| limite "N richieste al secondo/minuto" con burst ammessi. | [`TokenBucket`](00_recipes_resilience.py#L225) |
| limite RIGOROSO "mai più di N richieste in qualunque finestra di T secondi". | [`SlidingWindow`](00_recipes_resilience.py#L262) |
| ogni utente/API key/tenant ha il suo limite separato. | [`RateLimiterPerUtente`](00_recipes_resilience.py#L285) |

**4. NON FARE DUE VOLTE LA STESSA OPERAZIONE**

| Use when… | Function |
|---|---|
| il client può ripetere una richiesta (retry, doppio click) e l'operazione non deve essere eseguita due volte (pagamento, report). | [`Idempotenza`](00_recipes_resilience.py#L307) |

**5. COMBINAZIONI E PATTERN AVANZATI**

| Use when… | Function |
|---|---|
| il pacchetto completo per una chiamata esterna: retry sugli errori temporanei, circuit breaker per non martellare un servizio giù, fallback se proprio non va. | [`chiamata_resiliente()`](00_recipes_resilience.py#L339) |
| latenza di coda (p99) alta: ogni tanto una richiesta è lentissima e vuoi tagliare i tempi peggiori. | [`richiesta_hedged()`](00_recipes_resilience.py#L365) |
| una richiesta attraversa più passi/servizi e il tempo TOTALE è limitato (es. 2s per tutta la richiesta HTTP). | [`Scadenza`](00_recipes_resilience.py#L391) |
| meglio un dato vecchio che un errore (raccomandazioni, prezzi indicativi). | [`degrada_con_grazia()`](00_recipes_resilience.py#L411) |
| endpoint /health o readiness: verificare in parallelo che DB, cache, API esterne rispondano. | [`health_check()`](00_recipes_resilience.py#L428) |

## Deep dives

Theory plus code in three levels: L1 basic, L2 variant, L3 production.

| File | Topic |
|---|---|
| [`01_retry_backoff_jitter.py`](deep_dives/01_retry_backoff_jitter.py) | retry, exponential backoff, jitter |
| [`02_circuit_breaker.py`](deep_dives/02_circuit_breaker.py) | circuit breaker |
| [`03_rate_limiter_token_bucket.py`](deep_dives/03_rate_limiter_token_bucket.py) | rate limiting: token bucket, sliding window |
| [`04_rate_limiter_distributed_redis.py`](deep_dives/04_rate_limiter_distributed_redis.py) | distributed rate limiting with Redis |
| [`05_idempotency_key.py`](deep_dives/05_idempotency_key.py) | idempotency keys |
