# 06_decorators

## Start here: [the basics](00_basics.md)

The core idea through an everyday analogy, the essential operations, the minimal skeleton, a step-by-step walkthrough and the three questions that usually cause confusion.

## Recipes: [`00_recipes_decorators.py`](00_recipes_decorators.py)

One function per use case. Under each signature: **USE WHEN / WHAT IT DOES / WATCH OUT**.

**1. OSSERVARE**

| Use when… | Function |
|---|---|
| vuoi sapere quanto impiega una funzione (il decoratore più chiesto). | [`cronometra()`](00_recipes_decorators.py#L56) |
| tracciare chiamate: argomenti, risultato, eccezioni. | [`logga()`](00_recipes_decorators.py#L72) |
| il decoratore deve avere STATO accessibile da fuori (contatore, metriche). | [`conta_chiamate`](00_recipes_decorators.py#L91) |

**2. RENDERE ROBUSTO**

| Use when… | Function |
|---|---|
| @riprova(tentativi=3, eccezioni=(TimeoutError,)) su chiamate instabili. | [`riprova()`](00_recipes_decorators.py#L113) |
| una funzione non deve essere chiamata più di N volte al secondo (API esterna con rate limit). | [`limita_frequenza()`](00_recipes_decorators.py#L134) |
| ti chiedono di scrivere la cache "a mano" come decoratore. | [`memoizza()`](00_recipes_decorators.py#L158) |
| vuoi controllare a RUNTIME che gli argomenti rispettino le annotazioni. | [`valida_tipi()`](00_recipes_decorators.py#L174) |
| una funzione sta per essere rimossa e vuoi avvisare chi la usa. | [`deprecata()`](00_recipes_decorators.py#L193) |

**3. CASI AVANZATI**

| Use when… | Function |
|---|---|
| lo stesso decoratore deve funzionare su funzioni normali E async def. | [`cronometra_sync_e_async()`](00_recipes_decorators.py#L211) |
| vuoi poter scrivere sia @deco che @deco(prefisso="..."). | [`con_o_senza_parentesi()`](00_recipes_decorators.py#L231) |
| plugin, comandi, handler di eventi o route: vuoi registrare funzioni per nome e chiamarle da configurazione/input. | [`registra()`](00_recipes_decorators.py#L249) |
| una classe deve avere UNA sola istanza (config, pool, client condiviso). | [`singleton()`](00_recipes_decorators.py#L262) |

**4. ALTRI CASI TIPICI**

| Use when… | Function |
|---|---|
| una funzione SINCRONA non deve bloccare il chiamante oltre N secondi. | [`con_timeout()`](00_recipes_decorators.py#L284) |
| controllo di permessi/autenticazione prima di eseguire una funzione (come i decoratori delle route nei web framework). | [`richiede_ruolo()`](00_recipes_decorators.py#L309) |
| molte funzioni hanno bisogno della stessa risorsa (connessione DB, client) aperta e chiusa correttamente attorno alla chiamata. | [`inietta_connessione()`](00_recipes_decorators.py#L328) |
| applicare lo stesso decoratore a TUTTI i metodi di una classe. | [`misura_metodi()`](00_recipes_decorators.py#L347) |
| ti chiedono "in che ordine vengono applicati/eseguiti più decoratori?". | [`ordine_dei_decoratori()`](00_recipes_decorators.py#L360) |

## Deep dives

Theory plus code in three levels: L1 basic, L2 variant, L3 production.

| File | Topic |
|---|---|
| [`01_function_decorators.py`](deep_dives/01_function_decorators.py) | function decorators, with arguments, class-based, async-aware |
