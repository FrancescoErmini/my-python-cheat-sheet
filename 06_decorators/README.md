# 06_decorators

Apri la ricetta, trova il tuo caso d'uso, clicca la funzione: sotto la firma ci sono **USA QUANDO / COSA FA / ATTENZIONE**. Ogni file gira da solo con `python <file>`.

## 👉 Parti da qui: [il caso base](00_caso_base.md)

L'idea con un esempio di tutti i giorni, le operazioni essenziali, lo scheletro che si ripete sempre, cosa succede passo per passo e le 3 domande che confondono.

## Ricette: [`00_ricette_decoratori.py`](00_ricette_decoratori.py)

**1. OSSERVARE**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| vuoi sapere quanto impiega una funzione (il decoratore più chiesto). | [`cronometra()`](00_ricette_decoratori.py#L56) |
| tracciare chiamate: argomenti, risultato, eccezioni. | [`logga()`](00_ricette_decoratori.py#L72) |
| il decoratore deve avere STATO accessibile da fuori (contatore, metriche). | [`conta_chiamate`](00_ricette_decoratori.py#L91) |

**2. RENDERE ROBUSTO**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| @riprova(tentativi=3, eccezioni=(TimeoutError,)) su chiamate instabili. | [`riprova()`](00_ricette_decoratori.py#L113) |
| una funzione non deve essere chiamata più di N volte al secondo (API esterna con rate limit). | [`limita_frequenza()`](00_ricette_decoratori.py#L134) |
| ti chiedono di scrivere la cache "a mano" come decoratore. | [`memoizza()`](00_ricette_decoratori.py#L158) |
| vuoi controllare a RUNTIME che gli argomenti rispettino le annotazioni. | [`valida_tipi()`](00_ricette_decoratori.py#L174) |
| una funzione sta per essere rimossa e vuoi avvisare chi la usa. | [`deprecata()`](00_ricette_decoratori.py#L193) |

**3. CASI AVANZATI**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| lo stesso decoratore deve funzionare su funzioni normali E async def. | [`cronometra_sync_e_async()`](00_ricette_decoratori.py#L211) |
| vuoi poter scrivere sia @deco che @deco(prefisso="..."). | [`con_o_senza_parentesi()`](00_ricette_decoratori.py#L231) |
| plugin, comandi, handler di eventi o route: vuoi registrare funzioni per nome e chiamarle da configurazione/input. | [`registra()`](00_ricette_decoratori.py#L249) |
| una classe deve avere UNA sola istanza (config, pool, client condiviso). | [`singleton()`](00_ricette_decoratori.py#L262) |

**4. ALTRI CASI TIPICI**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| una funzione SINCRONA non deve bloccare il chiamante oltre N secondi. | [`con_timeout()`](00_ricette_decoratori.py#L284) |
| controllo di permessi/autenticazione prima di eseguire una funzione (come i decoratori delle route nei web framework). | [`richiede_ruolo()`](00_ricette_decoratori.py#L309) |
| molte funzioni hanno bisogno della stessa risorsa (connessione DB, client) aperta e chiusa correttamente attorno alla chiamata. | [`inietta_connessione()`](00_ricette_decoratori.py#L328) |
| applicare lo stesso decoratore a TUTTI i metodi di una classe. | [`misura_metodi()`](00_ricette_decoratori.py#L347) |
| ti chiedono "in che ordine vengono applicati/eseguiti più decoratori?". | [`ordine_dei_decoratori()`](00_ricette_decoratori.py#L360) |

## Approfondimenti (cartella approfondimenti/: teoria + livelli L1/L2/L3)

| File | Argomento | Domanda colloquio |
|---|---|---|
| [`01_function_decorators.py`](approfondimenti/01_function_decorators.py) | function decorators, with arguments, class-based, async-aware | Q18 |
