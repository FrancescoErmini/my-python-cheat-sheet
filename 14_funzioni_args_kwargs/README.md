# 14_funzioni_args_kwargs

Apri la ricetta, trova il tuo caso d'uso, clicca la funzione: sotto la firma ci sono **USA QUANDO / COSA FA / ATTENZIONE**. Ogni file gira da solo con `python <file>`.

## 👉 Parti da qui: [il caso base](00_caso_base.md)

L'idea con un esempio di tutti i giorni, le operazioni essenziali, lo scheletro che si ripete sempre, cosa succede passo per passo e le 3 domande che confondono.

## Ricette: [`00_ricette_funzioni.py`](00_ricette_funzioni.py)

**1. RACCOGLIERE ARGOMENTI**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| la funzione deve accettare "quanti argomenti vuoi" dello stesso tipo. | [`somma()`](00_ricette_funzioni.py#L47) |
| oltre ai campi obbligatori vuoi accettare opzioni libere con nome. | [`crea_utente()`](00_ricette_funzioni.py#L56) |
| mischi un parametro fisso, un numero variabile di valori e un'opzione (come print). | [`log()`](00_ricette_funzioni.py#L66) |

**2. SPACCHETTARE NELLA CHIAMATA**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| hai già gli argomenti in una lista/tupla e/o in un dict (da config, JSON, riga CSV). | [`spacchetta_lista_e_dict()`](00_ricette_funzioni.py#L78) |
| devi fondere configurazioni (default + override) o concatenare sequenze. | [`unisci_dict_e_liste()`](00_ricette_funzioni.py#L91) |

**3. CONTROLLARE COME SI CHIAMA LA FUNZIONE**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| parametri facili da confondere o flag booleani: vuoi OBBLIGARE a scriverne il nome. | [`trasferisci()`](00_ricette_funzioni.py#L107) |
| il nome del parametro non ha significato per chi chiama e vuoi poterlo rinominare. | [`distanza()`](00_ricette_funzioni.py#L116) |
| un parametro ha come default una lista/dict/set. | [`default_mutabile()`](00_ricette_funzioni.py#L125) |

**4. INOLTRARE ARGOMENTI (wrapper, sottoclassi, callback)**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| scrivi un wrapper/decoratore che deve funzionare con QUALSIASI firma. | [`inoltra()`](00_ricette_funzioni.py#L140) |
| una sottoclasse aggiunge un parametro e deve passare il resto al genitore. | [`Figlia`](00_ricette_funzioni.py#L158) |
| devi passare una funzione CON i suoi argomenti a qualcuno che la chiamerà dopo (thread, pool.submit, callback, retry). | [`chiama_dopo()`](00_ricette_funzioni.py#L169) |
| hai un dict grande (config) e la funzione accetta solo alcune di quelle chiavi. | [`filtra_kwargs()`](00_ricette_funzioni.py#L179) |

