# 10_resilience

Apri la ricetta, trova il tuo caso d'uso, clicca la funzione: sotto la firma ci sono **USA QUANDO / COSA FA / ATTENZIONE**. Ogni file gira da solo con `python <file>`.

## 👉 Parti da qui: [il caso base](00_caso_base.md)

L'idea con un esempio di tutti i giorni, le operazioni essenziali, lo scheletro che si ripete sempre, cosa succede passo per passo e le 3 domande che confondono.

## Ricette: [`00_ricette_resilience.py`](00_ricette_resilience.py)

**1. RIPROVARE**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| ti serve il retry più semplice possibile, scritto in 30 secondi. | [`retry_semplice()`](00_ricette_resilience.py#L63) |
| devi decidere SE riprovare un errore. | [`e_temporaneo()`](00_ricette_resilience.py#L78) |
| vuoi aggiungere il retry a più funzioni con @retry_decorator(...). | [`retry_decorator()`](00_ricette_resilience.py#L90) |
| retry in codice asyncio, con un tempo massimo complessivo. | [`async retry_async()`](00_ricette_resilience.py#L115) |

**2. PROTEGGERSI DA UN SERVIZIO CHE NON FUNZIONA**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| un servizio esterno è giù e non vuoi continuare a martellarlo (né far aspettare gli utenti a ogni richiesta). | [`CircuitBreaker`](00_ricette_resilience.py#L136) |
| hai alternative (provider secondario, cache, valore di default) se la fonte principale fallisce. | [`con_fallback()`](00_ricette_resilience.py#L169) |
| una funzione sincrona senza parametro timeout può bloccarsi. | [`con_timeout_sync()`](00_ricette_resilience.py#L185) |
| un servizio lento non deve consumare TUTTI i thread/connessioni dell'applicazione (isolamento delle risorse). | [`Bulkhead`](00_ricette_resilience.py#L201) |

**3. RATE LIMITING**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| limite "N richieste al secondo/minuto" con burst ammessi. | [`TokenBucket`](00_ricette_resilience.py#L225) |
| limite RIGOROSO "mai più di N richieste in qualunque finestra di T secondi". | [`SlidingWindow`](00_ricette_resilience.py#L262) |
| ogni utente/API key/tenant ha il suo limite separato. | [`RateLimiterPerUtente`](00_ricette_resilience.py#L285) |

**4. NON FARE DUE VOLTE LA STESSA OPERAZIONE**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| il client può ripetere una richiesta (retry, doppio click) e l'operazione non deve essere eseguita due volte (pagamento, report). | [`Idempotenza`](00_ricette_resilience.py#L307) |

**5. COMBINAZIONI E PATTERN AVANZATI**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| il pacchetto completo per una chiamata esterna: retry sugli errori temporanei, circuit breaker per non martellare un servizio giù, fallback se proprio non va. | [`chiamata_resiliente()`](00_ricette_resilience.py#L339) |
| latenza di coda (p99) alta: ogni tanto una richiesta è lentissima e vuoi tagliare i tempi peggiori. | [`richiesta_hedged()`](00_ricette_resilience.py#L365) |
| una richiesta attraversa più passi/servizi e il tempo TOTALE è limitato (es. 2s per tutta la richiesta HTTP). | [`Scadenza`](00_ricette_resilience.py#L391) |
| meglio un dato vecchio che un errore (raccomandazioni, prezzi indicativi). | [`degrada_con_grazia()`](00_ricette_resilience.py#L411) |
| endpoint /health o readiness: verificare in parallelo che DB, cache, API esterne rispondano. | [`health_check()`](00_ricette_resilience.py#L428) |

## Approfondimenti (cartella approfondimenti/: teoria + livelli L1/L2/L3)

| File | Argomento | Domanda colloquio |
|---|---|---|
| [`01_retry_backoff_jitter.py`](approfondimenti/01_retry_backoff_jitter.py) | retry, exponential backoff, jitter | Q15 |
| [`02_circuit_breaker.py`](approfondimenti/02_circuit_breaker.py) | circuit breaker | Q16 |
| [`03_rate_limiter_token_bucket.py`](approfondimenti/03_rate_limiter_token_bucket.py) | rate limiting: token bucket, sliding window | Q09 |
| [`04_rate_limiter_distributed_redis.py`](approfondimenti/04_rate_limiter_distributed_redis.py) | distributed rate limiting with Redis | Q10 |
| [`05_idempotency_key.py`](approfondimenti/05_idempotency_key.py) | idempotency keys | Q17 |
