# 04_generators_iterators

Apri la ricetta, trova il tuo caso d'uso, clicca la funzione: sotto la firma ci sono **USA QUANDO / COSA FA / ATTENZIONE**. Ogni file gira da solo con `python <file>`.

## 👉 Parti da qui: [il caso base](00_caso_base.md)

L'idea con un esempio di tutti i giorni, le operazioni essenziali, lo scheletro che si ripete sempre, cosa succede passo per passo e le 3 domande che confondono.

## Ricette: [`00_ricette_generatori.py`](00_ricette_generatori.py)

**1. LEGGERE DATI GRANDI SENZA CARICARLI IN MEMORIA**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| file di testo/log enorme da elaborare riga per riga. | [`leggi_righe()`](00_ricette_generatori.py#L47) |
| file JSON Lines (un JSON per riga) grande, con righe forse corrotte. | [`leggi_jsonl()`](00_ricette_generatori.py#L58) |
| file binario grande (upload, hash, copia) da leggere a pezzi. | [`leggi_a_chunk_binari()`](00_ricette_generatori.py#L76) |
| un'API restituisce i dati paginati e vuoi iterare su TUTTI gli elementi come se fossero una lista. | [`pagine_api()`](00_ricette_generatori.py#L86) |

**2. TRASFORMARE IN PIPELINE**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| filtra -> trasforma -> aggrega su tanti dati, senza liste intermedie. | [`pipeline()`](00_ricette_generatori.py#L103) |
| devi elaborare a gruppi di N (insert nel DB, chiamate API batch). | [`a_blocchi()`](00_ricette_generatori.py#L114) |
| medie mobili, n-grammi, confronti tra elementi consecutivi. | [`finestra_scorrevole()`](00_ricette_generatori.py#L125) |
| rimuovere duplicati da uno stream mantenendo l'ordine. | [`senza_duplicati()`](00_ricette_generatori.py#L138) |
| lista di liste (anche a più livelli) da appiattire. | [`appiattisci()`](00_ricette_generatori.py#L152) |
| hai più sequenze GIÀ ordinate (file di log per giorno, shard) e vuoi un unico flusso ordinato. | [`unisci_ordinati()`](00_ricette_generatori.py#L165) |
| raggruppare per chiave (es. ordini per cliente). | [`raggruppa_consecutivi()`](00_ricette_generatori.py#L175) |
| prendere i primi N elementi di un generatore (anche infinito). | [`primi_n()`](00_ricette_generatori.py#L185) |

**3. ITERATORI E GENERATORI CON STATO**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| ti chiedono di scrivere un iterabile personalizzato (protocollo iteratore). | [`Intervallo`](00_ricette_generatori.py#L197) |
| un generatore deve RICEVERE valori nel tempo e mantenere stato (accumulatore, coroutine "classica"). | [`media_mobile()`](00_ricette_generatori.py#L215) |
| sequenza infinita (id progressivi, retry infiniti, round-robin). | [`genera_id()`](00_ricette_generatori.py#L230) |

## Approfondimenti (cartella approfondimenti/: teoria + livelli L1/L2/L3)

| File | Argomento | Domanda colloquio |
|---|---|---|
| [`01_yield_generators.py`](approfondimenti/01_yield_generators.py) | yield vs return, yield from, send, async generators | Q21 |
| [`02_iterators_itertools.py`](approfondimenti/02_iterators_itertools.py) | iterator protocol, iterable vs iterator, itertools |  |
