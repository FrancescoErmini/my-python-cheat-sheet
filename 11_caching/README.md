# 11_caching

## Start here: [the basics](00_basics.md)

The core idea through an everyday analogy, the essential operations, the minimal skeleton, a step-by-step walkthrough and the three questions that usually cause confusion.

## Recipes: [`00_recipes_caching.py`](00_recipes_caching.py)

One function per use case. Under each signature: **USE WHEN / WHAT IT DOES / WATCH OUT**.

**1. CACHE SEMPLICI**

| Use when… | Function |
|---|---|
| funzione PURA (stesso input -> stesso output) chiamata spesso con gli stessi argomenti, pochi input distinti (ricorsione, DP). | [`fibonacci()`](00_recipes_caching.py#L48) |
| memoizzare ma con un numero MASSIMO di elementi. | [`configurazione()`](00_recipes_caching.py#L60) |
| ti chiedono di implementare una LRU cache "a mano" (classico da colloquio) o ti serve get/put espliciti. | [`LRUCache`](00_recipes_caching.py#L71) |
| i dati diventano vecchi dopo un po' (prezzi, token, profili): serve scadenza + capacità massima, usata da più thread. | [`TTLCache`](00_recipes_caching.py#L97) |
| vuoi un decoratore @cache_con_ttl(60) su una funzione. | [`cache_con_ttl()`](00_recipes_caching.py#L131) |

**2. CACHE STAMPEDE: TANTE RICHIESTE UGUALI INSIEME**

| Use when… | Function |
|---|---|
| alla scadenza della cache arrivano 100 richieste per la stessa chiave e partono 100 chiamate costose (cache stampede). | [`SingleFlight`](00_recipes_caching.py#L158) |
| lo schema completo "cache-aside" thread-safe: leggi dalla cache, se manca carica UNA volta sola e salva. | [`get_or_load()`](00_recipes_caching.py#L189) |
| lo stesso problema di stampede ma in codice asyncio. | [`SingleFlightAsync`](00_recipes_caching.py#L204) |

**3. ALTRI CASI TIPICI**

| Use when… | Function |
|---|---|
| costruire la chiave di cache per chiamate con molti parametri (utente/tenant, modello, prompt, temperatura, lingua...). | [`chiave_cache()`](00_recipes_caching.py#L226) |
| devi mettere in cache il risultato di un METODO (per istanza). | [`Repo`](00_recipes_caching.py#L241) |
| molte richieste per chiavi che NON esistono (utente inesistente) martellano il DB a ogni miss. | [`CacheConNegativi`](00_recipes_caching.py#L273) |
| un dato cambia e devi togliere dalla cache tutte le voci collegate (es. tutte le chiavi "utente:42:*"). | [`invalida_prefisso()`](00_recipes_caching.py#L299) |
| memoizzare una funzione ASYNC (lru_cache non funziona: cacherebbe la coroutine) con scadenza e senza chiamate doppie concorrenti. | [`cache_async_ttl()`](00_recipes_caching.py#L314) |
| risultati costosi da conservare tra un'esecuzione e l'altra (embedding, risposte API in sviluppo). | [`cache_su_disco()`](00_recipes_caching.py#L338) |

## Deep dives

Theory plus code in three levels: L1 basic, L2 variant, L3 production.

| File | Topic |
|---|---|
| [`01_lru_ttl_cache.py`](deep_dives/01_lru_ttl_cache.py) | LRU and TTL |
| [`02_singleflight_cache_stampede.py`](deep_dives/02_singleflight_cache_stampede.py) | cache stampede and singleflight |
