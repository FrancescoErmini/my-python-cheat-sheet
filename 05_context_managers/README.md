# 05_context_managers

Apri la ricetta, trova il tuo caso d'uso, clicca la funzione: sotto la firma ci sono **USA QUANDO / COSA FA / ATTENZIONE**. Ogni file gira da solo con `python <file>`.

## Ricette: [`00_ricette_context_manager.py`](00_ricette_context_manager.py)

**1. SCRIVERE UN CONTEXT MANAGER**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| ti chiedono un context manager "a classe" (con __enter__/__exit__), qui per misurare quanto dura un blocco di codice. | [`Cronometro`](00_ricette_context_manager.py#L44) |
| vuoi scrivere un context manager in poche righe (il modo più rapido). | [`risorsa()`](00_ricette_context_manager.py#L67) |

**2. CASI D'USO TIPICI**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| più scritture sul DB devono riuscire tutte o nessuna. | [`transazione()`](00_ricette_context_manager.py#L85) |
| acquisire un lock senza rischiare di aspettare per sempre (deadlock). | [`lock_con_timeout()`](00_ricette_context_manager.py#L100) |
| file temporanei che devono sparire alla fine (test, elaborazioni intermedie). | [`cartella_temporanea()`](00_ricette_context_manager.py#L115) |
| un pezzo di codice deve girare in un'altra directory di lavoro. | [`nella_cartella()`](00_ricette_context_manager.py#L126) |
| test o blocco che richiede temporaneamente una variabile d'ambiente (o in generale: modifica temporanea di uno stato globale). | [`variabile_ambiente()`](00_ricette_context_manager.py#L142) |
| un errore è previsto e va semplicemente ignorato (file già cancellato, chiave mancante). | [`ignora_errore_atteso()`](00_ricette_context_manager.py#L160) |
| devi aprire un numero di risorse deciso a runtime (N file, N connessioni) e chiuderle tutte. | [`tante_risorse_insieme()`](00_ricette_context_manager.py#L172) |
| risorsa asincrona (client HTTP async, connessione DB async) da aprire/chiudere con `async with`. | [`async sessione_async()`](00_ricette_context_manager.py#L185) |

## Approfondimenti (cartella approfondimenti/: teoria + livelli L1/L2/L3)

| File | Argomento | Domanda colloquio |
|---|---|---|
| [`01_context_managers.py`](approfondimenti/01_context_managers.py) | __enter__/__exit__, contextmanager, ExitStack | Q22 |
