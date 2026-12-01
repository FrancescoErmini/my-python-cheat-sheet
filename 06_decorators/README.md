# 06_decorators

Apri la ricetta, trova il tuo caso d'uso, clicca la funzione: sotto la firma ci sono **USA QUANDO / COSA FA / ATTENZIONE**. Ogni file gira da solo con `python <file>`.

## Ricette: [`00_ricette_decoratori.py`](00_ricette_decoratori.py)

**1. OSSERVARE**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| vuoi sapere quanto impiega una funzione (il decoratore più chiesto). | [`cronometra()`](00_ricette_decoratori.py#L48) |
| tracciare chiamate: argomenti, risultato, eccezioni. | [`logga()`](00_ricette_decoratori.py#L64) |
| il decoratore deve avere STATO accessibile da fuori (contatore, metriche). | [`conta_chiamate`](00_ricette_decoratori.py#L83) |

**2. RENDERE ROBUSTO**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| @riprova(tentativi=3, eccezioni=(TimeoutError,)) su chiamate instabili. | [`riprova()`](00_ricette_decoratori.py#L105) |
| una funzione non deve essere chiamata più di N volte al secondo (API esterna con rate limit). | [`limita_frequenza()`](00_ricette_decoratori.py#L126) |
| ti chiedono di scrivere la cache "a mano" come decoratore. | [`memoizza()`](00_ricette_decoratori.py#L150) |
| vuoi controllare a RUNTIME che gli argomenti rispettino le annotazioni. | [`valida_tipi()`](00_ricette_decoratori.py#L166) |
| una funzione sta per essere rimossa e vuoi avvisare chi la usa. | [`deprecata()`](00_ricette_decoratori.py#L185) |

**3. CASI AVANZATI**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| lo stesso decoratore deve funzionare su funzioni normali E async def. | [`cronometra_sync_e_async()`](00_ricette_decoratori.py#L203) |
| vuoi poter scrivere sia @deco che @deco(prefisso="..."). | [`con_o_senza_parentesi()`](00_ricette_decoratori.py#L223) |
| plugin, comandi, handler di eventi o route: vuoi registrare funzioni per nome e chiamarle da configurazione/input. | [`registra()`](00_ricette_decoratori.py#L241) |
| una classe deve avere UNA sola istanza (config, pool, client condiviso). | [`singleton()`](00_ricette_decoratori.py#L254) |

## Approfondimenti (cartella approfondimenti/: teoria + livelli L1/L2/L3)

| File | Argomento | Domanda colloquio |
|---|---|---|
| [`01_function_decorators.py`](approfondimenti/01_function_decorators.py) | function decorators, with arguments, class-based, async-aware | Q18 |
