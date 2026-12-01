# 03_asyncio

Apri la ricetta, trova il tuo caso d'uso, clicca la funzione: sotto la firma ci sono **USA QUANDO / COSA FA / ATTENZIONE**. Ogni file gira da solo con `python <file>`.

## 👉 Parti da qui: [il caso base](00_caso_base.md)

L'idea con un esempio di tutti i giorni, le operazioni essenziali, lo scheletro che si ripete sempre, cosa succede passo per passo e le 3 domande che confondono.

## Ricette: [`00_ricette_asyncio.py`](00_ricette_asyncio.py)

**1. ESEGUIRE IN CONCORRENZA**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| devi lanciare tante chiamate async insieme e nessuna dovrebbe fallire. | [`async tutti_insieme()`](00_ricette_asyncio.py#L76) |
| alcune chiamate possono fallire e vuoi tutti i risultati, con riusciti e falliti separati. | [`async ok_e_falliti()`](00_ricette_asyncio.py#L87) |
| vuoi gestire ogni risultato appena è pronto (salvare, mostrare progresso, streaming verso il client). | [`async man_mano_che_arrivano()`](00_ricette_asyncio.py#L102) |
| "tutto o niente": se una chiamata fallisce le altre sono inutili e vanno CANCELLATE (fail-fast, structured concurrency). | [`async al_primo_errore_cancella_tutto()`](00_ricette_asyncio.py#L121) |
| chiedi la stessa cosa a più sorgenti e ti basta la PRIMA risposta valida (repliche, provider alternativi, hedging). | [`async primo_che_risponde()`](00_ricette_asyncio.py#L134) |

**2. LIMITARE: CONCORRENZA, RATE, TEMPO**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| hai migliaia di chiamate ma il server (o tu) ne regge solo N insieme. | [`async con_limite_concorrenza()`](00_ricette_asyncio.py#L160) |
| l'API accetta al massimo N richieste al secondo (altrimenti 429). | [`async con_rate_limit()`](00_ricette_asyncio.py#L176) |
| una singola chiamata non deve durare più di N secondi. | [`async con_timeout()`](00_ricette_asyncio.py#L197) |
| hai un budget di tempo per TUTTO il batch e prendi ciò che arriva. | [`async con_scadenza_totale()`](00_ricette_asyncio.py#L211) |
| una chiamata può fallire in modo temporaneo e va riprovata. | [`async con_retry()`](00_ricette_asyncio.py#L227) |

**3. CODE E WORKER**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| tantissimi item, o item che arrivano nel tempo (producer/consumer); vuoi N worker fissi e memoria limitata. | [`async worker_pool()`](00_ricette_asyncio.py#L251) |
| serve un'attività ripetuta in background (heartbeat, refresh token, polling) da fermare in modo pulito. | [`async task_periodico()`](00_ricette_asyncio.py#L279) |
| vuoi esporre i risultati come stream (`async for`), es. risposta in streaming, paginazione di un'API. | [`async stream_risultati()`](00_ricette_asyncio.py#L311) |

**4. CODICE SINCRONO E CPU DENTRO ASYNC**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| devi usare una libreria SINCRONA (requests, SDK, file, time.sleep) dentro codice async. | [`async chiama_funzione_bloccante()`](00_ricette_asyncio.py#L328) |
| in un'app async devi fare calcoli pesanti (parsing, hashing, ML). | [`async cpu_in_processi()`](00_ricette_asyncio.py#L339) |

**5. STATO CONDIVISO IN ASYNC**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| più coroutine aggiornano lo stesso stato e TRA lettura e scrittura c'è un await (es. leggi saldo, await chiamata, scrivi saldo). | [`ContatoreAsync`](00_ricette_asyncio.py#L358) |
| molte coroutine chiedono la stessa cosa nello stesso momento (cache miss) e vuoi UNA sola chiamata reale (singleflight). | [`async una_sola_volta_per_chiave()`](00_ricette_asyncio.py#L378) |

**6. COMBINAZIONI TIPICHE DA COLLOQUIO**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| il caso classico: "scarica N URL in parallelo, massimo K insieme, riprova gli errori temporanei, dammi riusciti e falliti". | [`async parallelo_con_retry()`](00_ricette_asyncio.py#L394) |
| vuoi limitare la concorrenza PER host/utente/tenant (es. max 2 richieste insieme verso lo stesso dominio), non globalmente. | [`async limite_per_chiave()`](00_ricette_asyncio.py#L420) |
| più fasi (scarica -> elabora -> salva) che devono lavorare in parallelo tra loro, ognuna con i suoi worker. | [`async pipeline_a_stadi()`](00_ricette_asyncio.py#L437) |
| N coroutine devono partire tutte quando arriva un segnale (es. "via!" dopo il setup), o aspettare che qualcosa sia pronto. | [`async avvia_tutti_insieme()`](00_ricette_asyncio.py#L474) |
| "fire and forget": avviare un lavoro (log, notifica, metrica) senza aspettarlo. | [`lancia_in_background()`](00_ricette_asyncio.py#L496) |
| sei in codice SINCRONO (script, test, vecchia libreria) e devi usare una funzione async. | [`chiama_async_da_codice_sync()`](00_ricette_asyncio.py#L516) |

## Approfondimenti (cartella approfondimenti/: teoria + livelli L1/L2/L3)

| File | Argomento | Domanda colloquio |
|---|---|---|
| [`01_asyncio_basics.py`](approfondimenti/01_asyncio_basics.py) | basics: gather, Task, TaskGroup, timeout, cancel |  |
| [`02_semaphore_limit_concurrency.py`](approfondimenti/02_semaphore_limit_concurrency.py) | Semaphore and worker pool | Q08 |
| [`03_to_thread_blocking_calls.py`](approfondimenti/03_to_thread_blocking_calls.py) | blocking calls: to_thread / run_in_executor | Q37 |
| [`04_queue_pipeline_process_pool.py`](approfondimenti/04_queue_pipeline_process_pool.py) | Queue pipeline + ProcessPoolExecutor | Q12 |
