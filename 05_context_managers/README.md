# 05_context_managers

## Start here: [the basics](00_basics.md)

The core idea through an everyday analogy, the essential operations, the minimal skeleton, a step-by-step walkthrough and the three questions that usually cause confusion.

## Recipes: [`00_recipes_context_managers.py`](00_recipes_context_managers.py)

One function per use case. Under each signature: **USE WHEN / WHAT IT DOES / WATCH OUT**.

**1. SCRIVERE UN CONTEXT MANAGER**

| Use when… | Function |
|---|---|
| ti chiedono un context manager "a classe" (con __enter__/__exit__), qui per misurare quanto dura un blocco di codice. | [`Cronometro`](00_recipes_context_managers.py#L51) |
| vuoi scrivere un context manager in poche righe (il modo più rapido). | [`risorsa()`](00_recipes_context_managers.py#L74) |

**2. CASI D'USO TIPICI**

| Use when… | Function |
|---|---|
| più scritture sul DB devono riuscire tutte o nessuna. | [`transazione()`](00_recipes_context_managers.py#L92) |
| acquisire un lock senza rischiare di aspettare per sempre (deadlock). | [`lock_con_timeout()`](00_recipes_context_managers.py#L107) |
| file temporanei che devono sparire alla fine (test, elaborazioni intermedie). | [`cartella_temporanea()`](00_recipes_context_managers.py#L122) |
| un pezzo di codice deve girare in un'altra directory di lavoro. | [`nella_cartella()`](00_recipes_context_managers.py#L133) |
| test o blocco che richiede temporaneamente una variabile d'ambiente (o in generale: modifica temporanea di uno stato globale). | [`variabile_ambiente()`](00_recipes_context_managers.py#L149) |
| un errore è previsto e va semplicemente ignorato (file già cancellato, chiave mancante). | [`ignora_errore_atteso()`](00_recipes_context_managers.py#L167) |
| devi aprire un numero di risorse deciso a runtime (N file, N connessioni) e chiuderle tutte. | [`tante_risorse_insieme()`](00_recipes_context_managers.py#L179) |
| risorsa asincrona (client HTTP async, connessione DB async) da aprire/chiudere con `async with`. | [`async sessione_async()`](00_recipes_context_managers.py#L192) |

**3. ALTRI CASI TIPICI**

| Use when… | Function |
|---|---|
| N risorse costose (connessioni) condivise tra thread: prendi, usa, restituisci SEMPRE. | [`PoolRisorse`](00_recipes_context_managers.py#L210) |
| catturare ciò che una funzione stampa (test, librerie rumorose). | [`cattura_output()`](00_recipes_context_managers.py#L239) |
| a volte serve un context manager e a volte no (lock opzionale, transazione opzionale) e non vuoi duplicare il codice. | [`lock_opzionale()`](00_recipes_context_managers.py#L253) |
| scrivi una classe che possiede una risorsa (client, file, socket) e vuoi che si usi con `with` e `async with`. | [`ClientHttpFinto`](00_recipes_context_managers.py#L264) |

## Deep dives

Theory plus code in three levels: L1 basic, L2 variant, L3 production.

| File | Topic |
|---|---|
| [`01_context_managers.py`](deep_dives/01_context_managers.py) | __enter__/__exit__, contextmanager, ExitStack |
