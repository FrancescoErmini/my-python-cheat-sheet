# 04_generators_iterators

## Start here: [the basics](00_basics.md)

The core idea through an everyday analogy, the essential operations, the minimal skeleton, a step-by-step walkthrough and the three questions that usually cause confusion.

## Recipes: [`00_recipes_generators.py`](00_recipes_generators.py)

One function per use case. Under each signature: **USE WHEN / WHAT IT DOES / WATCH OUT**.

**1. LEGGERE DATI GRANDI SENZA CARICARLI IN MEMORIA**

| Use when… | Function |
|---|---|
| file di testo/log enorme da elaborare riga per riga. | [`leggi_righe()`](00_recipes_generators.py#L47) |
| file JSON Lines (un JSON per riga) grande, con righe forse corrotte. | [`leggi_jsonl()`](00_recipes_generators.py#L58) |
| file binario grande (upload, hash, copia) da leggere a pezzi. | [`leggi_a_chunk_binari()`](00_recipes_generators.py#L76) |
| un'API restituisce i dati paginati e vuoi iterare su TUTTI gli elementi come se fossero una lista. | [`pagine_api()`](00_recipes_generators.py#L86) |

**2. TRASFORMARE IN PIPELINE**

| Use when… | Function |
|---|---|
| filtra -> trasforma -> aggrega su tanti dati, senza liste intermedie. | [`pipeline()`](00_recipes_generators.py#L103) |
| devi elaborare a gruppi di N (insert nel DB, chiamate API batch). | [`a_blocchi()`](00_recipes_generators.py#L114) |
| medie mobili, n-grammi, confronti tra elementi consecutivi. | [`finestra_scorrevole()`](00_recipes_generators.py#L125) |
| rimuovere duplicati da uno stream mantenendo l'ordine. | [`senza_duplicati()`](00_recipes_generators.py#L138) |
| lista di liste (anche a più livelli) da appiattire. | [`appiattisci()`](00_recipes_generators.py#L152) |
| hai più sequenze GIÀ ordinate (file di log per giorno, shard) e vuoi un unico flusso ordinato. | [`unisci_ordinati()`](00_recipes_generators.py#L165) |
| raggruppare per chiave (es. ordini per cliente). | [`raggruppa_consecutivi()`](00_recipes_generators.py#L175) |
| prendere i primi N elementi di un generatore (anche infinito). | [`primi_n()`](00_recipes_generators.py#L185) |

**3. ITERATORI E GENERATORI CON STATO**

| Use when… | Function |
|---|---|
| ti chiedono di scrivere un iterabile personalizzato (protocollo iteratore). | [`Intervallo`](00_recipes_generators.py#L197) |
| un generatore deve RICEVERE valori nel tempo e mantenere stato (accumulatore, coroutine "classica"). | [`media_mobile()`](00_recipes_generators.py#L215) |
| sequenza infinita (id progressivi, retry infiniti, round-robin). | [`genera_id()`](00_recipes_generators.py#L230) |

## Deep dives

Theory plus code in three levels: L1 basic, L2 variant, L3 production.

| File | Topic |
|---|---|
| [`01_yield_generators.py`](deep_dives/01_yield_generators.py) | yield vs return, yield from, send, async generators |
| [`02_iterators_itertools.py`](deep_dives/02_iterators_itertools.py) | iterator protocol, iterable vs iterator, itertools |
