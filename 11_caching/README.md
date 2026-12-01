# 11_caching

Apri la ricetta, trova il tuo caso d'uso, clicca la funzione: sotto la firma ci sono **USA QUANDO / COSA FA / ATTENZIONE**. Ogni file gira da solo con `python <file>`.

## Ricette: [`00_ricette_caching.py`](00_ricette_caching.py)

**1. CACHE SEMPLICI**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| funzione PURA (stesso input -> stesso output) chiamata spesso con gli stessi argomenti, pochi input distinti (ricorsione, DP). | [`fibonacci()`](00_ricette_caching.py#L39) |
| memoizzare ma con un numero MASSIMO di elementi. | [`configurazione()`](00_ricette_caching.py#L51) |
| ti chiedono di implementare una LRU cache "a mano" (classico da colloquio) o ti serve get/put espliciti. | [`LRUCache`](00_ricette_caching.py#L62) |
| i dati diventano vecchi dopo un po' (prezzi, token, profili): serve scadenza + capacità massima, usata da più thread. | [`TTLCache`](00_ricette_caching.py#L88) |
| vuoi un decoratore @cache_con_ttl(60) su una funzione. | [`cache_con_ttl()`](00_ricette_caching.py#L122) |

**2. CACHE STAMPEDE: TANTE RICHIESTE UGUALI INSIEME**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| alla scadenza della cache arrivano 100 richieste per la stessa chiave e partono 100 chiamate costose (cache stampede). | [`SingleFlight`](00_ricette_caching.py#L149) |
| lo schema completo "cache-aside" thread-safe: leggi dalla cache, se manca carica UNA volta sola e salva. | [`get_or_load()`](00_ricette_caching.py#L180) |
| lo stesso problema di stampede ma in codice asyncio. | [`SingleFlightAsync`](00_ricette_caching.py#L195) |

## Approfondimenti (cartella approfondimenti/: teoria + livelli L1/L2/L3)

| File | Argomento | Domanda colloquio |
|---|---|---|
| [`01_lru_ttl_cache.py`](approfondimenti/01_lru_ttl_cache.py) | LRU and TTL | Q34 |
| [`02_singleflight_cache_stampede.py`](approfondimenti/02_singleflight_cache_stampede.py) | cache stampede and singleflight | Q33 |
