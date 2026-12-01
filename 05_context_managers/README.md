# 05_context_managers

Apri la ricetta, trova il tuo caso d'uso, clicca la funzione: sotto la firma ci sono **USA QUANDO / COSA FA / ATTENZIONE**. Ogni file gira da solo con `python <file>`.

## 👉 Parti da qui: [il caso base](00_caso_base.md)

L'idea con un esempio di tutti i giorni, le operazioni essenziali, lo scheletro che si ripete sempre, cosa succede passo per passo e le 3 domande che confondono.

## Ricette: [`00_ricette_context_manager.py`](00_ricette_context_manager.py)

**1. SCRIVERE UN CONTEXT MANAGER**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| ti chiedono un context manager "a classe" (con __enter__/__exit__), qui per misurare quanto dura un blocco di codice. | [`Cronometro`](00_ricette_context_manager.py#L51) |
| vuoi scrivere un context manager in poche righe (il modo più rapido). | [`risorsa()`](00_ricette_context_manager.py#L74) |

**2. CASI D'USO TIPICI**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| più scritture sul DB devono riuscire tutte o nessuna. | [`transazione()`](00_ricette_context_manager.py#L92) |
| acquisire un lock senza rischiare di aspettare per sempre (deadlock). | [`lock_con_timeout()`](00_ricette_context_manager.py#L107) |
| file temporanei che devono sparire alla fine (test, elaborazioni intermedie). | [`cartella_temporanea()`](00_ricette_context_manager.py#L122) |
| un pezzo di codice deve girare in un'altra directory di lavoro. | [`nella_cartella()`](00_ricette_context_manager.py#L133) |
| test o blocco che richiede temporaneamente una variabile d'ambiente (o in generale: modifica temporanea di uno stato globale). | [`variabile_ambiente()`](00_ricette_context_manager.py#L149) |
| un errore è previsto e va semplicemente ignorato (file già cancellato, chiave mancante). | [`ignora_errore_atteso()`](00_ricette_context_manager.py#L167) |
| devi aprire un numero di risorse deciso a runtime (N file, N connessioni) e chiuderle tutte. | [`tante_risorse_insieme()`](00_ricette_context_manager.py#L179) |
| risorsa asincrona (client HTTP async, connessione DB async) da aprire/chiudere con `async with`. | [`async sessione_async()`](00_ricette_context_manager.py#L192) |

**3. ALTRI CASI TIPICI**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| N risorse costose (connessioni) condivise tra thread: prendi, usa, restituisci SEMPRE. | [`PoolRisorse`](00_ricette_context_manager.py#L210) |
| catturare ciò che una funzione stampa (test, librerie rumorose). | [`cattura_output()`](00_ricette_context_manager.py#L239) |
| a volte serve un context manager e a volte no (lock opzionale, transazione opzionale) e non vuoi duplicare il codice. | [`lock_opzionale()`](00_ricette_context_manager.py#L253) |
| scrivi una classe che possiede una risorsa (client, file, socket) e vuoi che si usi con `with` e `async with`. | [`ClientHttpFinto`](00_ricette_context_manager.py#L264) |

## Approfondimenti (cartella approfondimenti/: teoria + livelli L1/L2/L3)

| File | Argomento | Domanda colloquio |
|---|---|---|
| [`01_context_managers.py`](approfondimenti/01_context_managers.py) | __enter__/__exit__, contextmanager, ExitStack | Q22 |
