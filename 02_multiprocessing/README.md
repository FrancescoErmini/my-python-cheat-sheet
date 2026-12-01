# 02_multiprocessing

Apri la ricetta, trova il tuo caso d'uso, clicca la funzione: sotto la firma ci sono **USA QUANDO / COSA FA / ATTENZIONE**. Ogni file gira da solo con `python <file>`.

## 👉 Parti da qui: [il caso base](00_caso_base.md)

L'idea con un esempio di tutti i giorni, le operazioni essenziali, lo scheletro che si ripete sempre, cosa succede passo per passo e le 3 domande che confondono.

## Ricette: [`00_ricette_multiprocessing.py`](00_ricette_multiprocessing.py)

**1. ESEGUIRE CALCOLI IN PARALLELO**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| lavoro CPU-bound (calcoli, parsing, compressione, immagini) su tanti elementi indipendenti. | [`parallelo_cpu()`](00_ricette_multiprocessing.py#L59) |
| hai MOLTI task piccoli (migliaia/milioni di elementi veloci). | [`parallelo_cpu_tanti_piccoli()`](00_ricette_multiprocessing.py#L71) |
| alcuni calcoli possono sollevare eccezioni e vuoi comunque tutti i risultati, separati in riusciti e falliti. | [`parallelo_cpu_ok_e_falliti()`](00_ricette_multiprocessing.py#L84) |
| vuoi processare i risultati appena pronti senza tenerli tutti in memoria e non ti interessa l'ordine. | [`parallelo_cpu_risultati_in_streaming()`](00_ricette_multiprocessing.py#L103) |
| devi aggregare tanti dati (contare parole, sommare statistiche) in parallelo. | [`map_reduce()`](00_ricette_multiprocessing.py#L117) |
| un calcolo potrebbe non terminare (input patologico) e vuoi ucciderlo davvero dopo N secondi. | [`con_timeout()`](00_ricette_multiprocessing.py#L139) |

**2. RISORSE E STATO TRA PROCESSI**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| ogni processo ha bisogno di una risorsa costosa (modello ML, connessione, dizionario grande) da caricare UNA volta, non per item. | [`risorsa_costosa_per_processo()`](00_ricette_multiprocessing.py#L183) |
| devi davvero condividere un numero tra processi (contatore globale). | [`contatore_condiviso_tra_processi()`](00_ricette_multiprocessing.py#L201) |
| più processi devono scrivere in una struttura dati comune (dict, list). | [`dizionario_condiviso_tra_processi()`](00_ricette_multiprocessing.py#L221) |
| pipeline producer/consumer con lavoro CPU pesante per item. | [`producer_consumer_processi()`](00_ricette_multiprocessing.py#L243) |
| non sai se usare thread, processi o asyncio. | [`scegli_thread_o_processi()`](00_ricette_multiprocessing.py#L265) |

**3. ALTRI CASI TIPICI**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| la funzione da parallelizzare prende PIÙ argomenti. | [`piu_argomenti()`](00_ricette_multiprocessing.py#L284) |
| lavoro in processi che può fallire in modo temporaneo e va riprovato. | [`parallelo_cpu_con_retry()`](00_ricette_multiprocessing.py#L305) |
| "tutto o niente": al primo errore non ha senso continuare. | [`parallelo_cpu_stop_al_primo_errore()`](00_ricette_multiprocessing.py#L318) |
| calcoli lunghi in processi e vuoi mostrare l'avanzamento. | [`parallelo_cpu_con_progresso()`](00_ricette_multiprocessing.py#L336) |
| un array GRANDE deve essere letto da più processi e copiarlo (pickle) a ciascuno costerebbe troppo. | [`memoria_condivisa_grande_array()`](00_ricette_multiprocessing.py#L365) |

## Approfondimenti (cartella approfondimenti/: teoria + livelli L1/L2/L3)

| File | Argomento | Domanda colloquio |
|---|---|---|
| [`01_gil_threads_vs_processes.py`](approfondimenti/01_gil_threads_vs_processes.py) | GIL, CPU-bound vs I/O-bound | Q11 |
| [`02_threads_vs_processes_vs_asyncio.py`](approfondimenti/02_threads_vs_processes_vs_asyncio.py) | threads vs processes vs asyncio | Q07 |
