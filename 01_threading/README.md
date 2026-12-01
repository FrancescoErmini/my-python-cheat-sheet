# 01_threading

Apri la ricetta, trova il tuo caso d'uso, clicca la funzione: sotto la firma ci sono **USA QUANDO / COSA FA / ATTENZIONE**. Ogni file gira da solo con `python <file>`.

## 👉 Parti da qui: [il caso base](00_caso_base.md)

L'idea con un esempio di tutti i giorni, le operazioni essenziali, lo scheletro che si ripete sempre, cosa succede passo per passo e le 3 domande che confondono.

## Ricette: [`00_ricette_threading.py`](00_ricette_threading.py)

**1. ESEGUIRE IN PARALLELO**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| devi applicare la stessa funzione a tanti elementi e nessuno fallisce (o vuoi che il primo errore fermi tutto). | [`parallelo_map()`](00_ricette_threading.py#L73) |
| alcune chiamate possono fallire e vuoi comunque TUTTI i risultati, con riusciti e falliti separati. | [`parallelo_ok_e_falliti()`](00_ricette_threading.py#L85) |
| vuoi elaborare ogni risultato appena arriva (salvarlo, stampare l'avanzamento "7/20") invece di aspettare la fine. | [`parallelo_con_progresso()`](00_ricette_threading.py#L105) |
| chiamate in parallelo che possono fallire in modo TEMPORANEO (timeout, rete, 429) e vanno riprovate. | [`parallelo_con_retry()`](00_ricette_threading.py#L124) |
| hai un tempo massimo TOTALE e vuoi i risultati arrivati entro quel tempo, scartando i lenti. | [`parallelo_con_timeout()`](00_ricette_threading.py#L146) |
| se un elemento fallisce non ha senso continuare (fail-fast), es. validazione di un batch "tutto o niente". | [`parallelo_stop_al_primo_errore()`](00_ricette_threading.py#L164) |
| puoi chiedere la stessa cosa a più sorgenti (repliche, mirror, provider) e ti basta la PRIMA risposta valida (hedging / race). | [`primo_che_risponde()`](00_ricette_threading.py#L184) |

**2. STATO CONDIVISO TRA THREAD**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| più thread incrementano un contatore globale (chiamate riuscite, errori, byte scaricati...). | [`ContatoreThreadSafe`](00_ricette_threading.py#L210) |
| il contatore condiviso è un collo di bottiglia (milioni di incrementi). | [`conta_con_subtotali()`](00_ricette_threading.py#L233) |
| più thread leggono/scrivono la stessa mappa e fanno "se non c'è, crealo" (check-then-act), es. cache, registro sessioni. | [`DizionarioThreadSafe`](00_ricette_threading.py#L246) |
| usi threading.Thread "a mano" e devi raccogliere i risultati. | [`raccogli_risultati_da_thread()`](00_ricette_threading.py#L271) |
| un oggetto NON è thread-safe (sessione HTTP, connessione sqlite, parser) e vuoi un'istanza separata per ogni thread. | [`oggetto_per_thread()`](00_ricette_threading.py#L295) |

**3. CODE, WORKER, PRODUCER / CONSUMER**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| gli elementi arrivano nel tempo (stream, file, altra coda) o sono troppi per creare un future ciascuno; vuoi N worker fissi. | [`producer_consumer()`](00_ricette_threading.py#L315) |
| il lavoro ha più fasi (scarica -> elabora -> salva) e vuoi che le fasi lavorino in parallelo tra loro. | [`pipeline_a_stadi()`](00_ricette_threading.py#L354) |
| serve un'attività periodica in background (heartbeat, flush metriche, polling) da fermare in modo pulito. | [`worker_in_background_fermabile()`](00_ricette_threading.py#L387) |

**4. LIMITARE, COORDINARE, EVITARE DEADLOCK**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| hai tanti thread ma una risorsa che regge solo N accessi insieme (API con limite di connessioni, licenze, GPU). | [`limita_accesso_risorsa()`](00_ricette_threading.py#L413) |
| chiamate in parallelo verso un'API con limite "N richieste al secondo". | [`pool_con_rate_limit()`](00_ricette_threading.py#L441) |
| vuoi che N thread partano nello STESSO istante (test di carico, riprodurre una race condition). | [`avvia_tutti_insieme()`](00_ricette_threading.py#L466) |
| un thread deve aspettare che un altro produca qualcosa (wait/notify), senza fare polling. | [`aspetta_condizione()`](00_ricette_threading.py#L491) |
| un'operazione deve prendere DUE (o più) lock insieme, es. trasferimento tra due conti, aggiornare due risorse. | [`trasferisci_senza_deadlock()`](00_ricette_threading.py#L517) |
| un metodo protetto da lock chiama un ALTRO metodo che prende lo stesso lock (es. deposita_due_volte -> deposita). | [`RisorsaConMetodiAnnidati`](00_ricette_threading.py#L532) |

## Approfondimenti (cartella approfondimenti/: teoria + livelli L1/L2/L3)

| File | Argomento | Domanda colloquio |
|---|---|---|
| [`01_lock_thread_safe_counter.py`](approfondimenti/01_lock_thread_safe_counter.py) | Lock: thread-safe shared counter | Q01 |
| [`02_lock_vs_rlock_condition.py`](approfondimenti/02_lock_vs_rlock_condition.py) | Lock vs RLock, Condition | Q03 |
| [`03_race_condition_check_then_act.py`](approfondimenti/03_race_condition_check_then_act.py) | race conditions (check-then-act) | Q30 |
| [`04_thread_local_aggregation.py`](approfondimenti/04_thread_local_aggregation.py) | reduce lock contention (thread-local, map-reduce) | Q02 |
| [`05_queue_producer_consumer.py`](approfondimenti/05_queue_producer_consumer.py) | queue.Queue producer-consumer |  |
| [`06_queue_resource_pool.py`](approfondimenti/06_queue_resource_pool.py) | queue.Queue resource / connection pool | Q23 |
| [`07_deadlock_lock_ordering.py`](approfondimenti/07_deadlock_lock_ordering.py) | deadlock and lock ordering | Q31 |
| [`08_deadlock_livelock_starvation.py`](approfondimenti/08_deadlock_livelock_starvation.py) | deadlock vs livelock vs starvation | Q32 |
