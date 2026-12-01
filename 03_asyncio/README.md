# 03_asyncio

Apri la ricetta, trova il tuo caso d'uso, clicca la funzione: sotto la firma ci sono **USA QUANDO / COSA FA / ATTENZIONE**. Ogni file gira da solo con `python <file>`.

## Ricette: [`00_ricette_asyncio.py`](00_ricette_asyncio.py)

**1. ESEGUIRE IN CONCORRENZA**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| devi lanciare tante chiamate async insieme e nessuna dovrebbe fallire. | [`async tutti_insieme()`](00_ricette_asyncio.py#L67) |
| alcune chiamate possono fallire e vuoi tutti i risultati, con riusciti e falliti separati. | [`async ok_e_falliti()`](00_ricette_asyncio.py#L78) |
| vuoi gestire ogni risultato appena è pronto (salvare, mostrare progresso, streaming verso il client). | [`async man_mano_che_arrivano()`](00_ricette_asyncio.py#L93) |
| "tutto o niente": se una chiamata fallisce le altre sono inutili e vanno CANCELLATE (fail-fast, structured concurrency). | [`async al_primo_errore_cancella_tutto()`](00_ricette_asyncio.py#L112) |
| chiedi la stessa cosa a più sorgenti e ti basta la PRIMA risposta valida (repliche, provider alternativi, hedging). | [`async primo_che_risponde()`](00_ricette_asyncio.py#L125) |

**2. LIMITARE: CONCORRENZA, RATE, TEMPO**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| hai migliaia di chiamate ma il server (o tu) ne regge solo N insieme. | [`async con_limite_concorrenza()`](00_ricette_asyncio.py#L151) |
| l'API accetta al massimo N richieste al secondo (altrimenti 429). | [`async con_rate_limit()`](00_ricette_asyncio.py#L167) |
| una singola chiamata non deve durare più di N secondi. | [`async con_timeout()`](00_ricette_asyncio.py#L188) |
| hai un budget di tempo per TUTTO il batch e prendi ciò che arriva. | [`async con_scadenza_totale()`](00_ricette_asyncio.py#L202) |
| una chiamata può fallire in modo temporaneo e va riprovata. | [`async con_retry()`](00_ricette_asyncio.py#L218) |

**3. CODE E WORKER**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| tantissimi item, o item che arrivano nel tempo (producer/consumer); vuoi N worker fissi e memoria limitata. | [`async worker_pool()`](00_ricette_asyncio.py#L242) |
| serve un'attività ripetuta in background (heartbeat, refresh token, polling) da fermare in modo pulito. | [`async task_periodico()`](00_ricette_asyncio.py#L270) |
| vuoi esporre i risultati come stream (`async for`), es. risposta in streaming, paginazione di un'API. | [`async stream_risultati()`](00_ricette_asyncio.py#L302) |

**4. CODICE SINCRONO E CPU DENTRO ASYNC**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| devi usare una libreria SINCRONA (requests, SDK, file, time.sleep) dentro codice async. | [`async chiama_funzione_bloccante()`](00_ricette_asyncio.py#L319) |
| in un'app async devi fare calcoli pesanti (parsing, hashing, ML). | [`async cpu_in_processi()`](00_ricette_asyncio.py#L330) |

**5. STATO CONDIVISO IN ASYNC**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| più coroutine aggiornano lo stesso stato e TRA lettura e scrittura c'è un await (es. leggi saldo, await chiamata, scrivi saldo). | [`ContatoreAsync`](00_ricette_asyncio.py#L349) |
| molte coroutine chiedono la stessa cosa nello stesso momento (cache miss) e vuoi UNA sola chiamata reale (singleflight). | [`async una_sola_volta_per_chiave()`](00_ricette_asyncio.py#L369) |

## Approfondimenti (cartella approfondimenti/: teoria + livelli L1/L2/L3)

| File | Argomento | Domanda colloquio |
|---|---|---|
| [`01_asyncio_basics.py`](approfondimenti/01_asyncio_basics.py) | basics: gather, Task, TaskGroup, timeout, cancel |  |
| [`02_semaphore_limit_concurrency.py`](approfondimenti/02_semaphore_limit_concurrency.py) | Semaphore and worker pool | Q08 |
| [`03_to_thread_blocking_calls.py`](approfondimenti/03_to_thread_blocking_calls.py) | blocking calls: to_thread / run_in_executor | Q37 |
| [`04_queue_pipeline_process_pool.py`](approfondimenti/04_queue_pipeline_process_pool.py) | Queue pipeline + ProcessPoolExecutor | Q12 |
