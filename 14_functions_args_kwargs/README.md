# 14_functions_args_kwargs

## Start here: [the basics](00_basics.md)

The core idea through an everyday analogy, the essential operations, the minimal skeleton, a step-by-step walkthrough and the three questions that usually cause confusion.

## Recipes: [`00_recipes_functions.py`](00_recipes_functions.py)

One function per use case. Under each signature: **USE WHEN / WHAT IT DOES / WATCH OUT**.

**1. RACCOGLIERE ARGOMENTI**

| Use when… | Function |
|---|---|
| la funzione deve accettare "quanti argomenti vuoi" dello stesso tipo. | [`somma()`](00_recipes_functions.py#L47) |
| oltre ai campi obbligatori vuoi accettare opzioni libere con nome. | [`crea_utente()`](00_recipes_functions.py#L56) |
| mischi un parametro fisso, un numero variabile di valori e un'opzione (come print). | [`log()`](00_recipes_functions.py#L66) |

**2. SPACCHETTARE NELLA CHIAMATA**

| Use when… | Function |
|---|---|
| hai già gli argomenti in una lista/tupla e/o in un dict (da config, JSON, riga CSV). | [`spacchetta_lista_e_dict()`](00_recipes_functions.py#L78) |
| devi fondere configurazioni (default + override) o concatenare sequenze. | [`unisci_dict_e_liste()`](00_recipes_functions.py#L91) |

**3. CONTROLLARE COME SI CHIAMA LA FUNZIONE**

| Use when… | Function |
|---|---|
| parametri facili da confondere o flag booleani: vuoi OBBLIGARE a scriverne il nome. | [`trasferisci()`](00_recipes_functions.py#L107) |
| il nome del parametro non ha significato per chi chiama e vuoi poterlo rinominare. | [`distanza()`](00_recipes_functions.py#L116) |
| un parametro ha come default una lista/dict/set. | [`default_mutabile()`](00_recipes_functions.py#L125) |

**4. INOLTRARE ARGOMENTI (wrapper, sottoclassi, callback)**

| Use when… | Function |
|---|---|
| scrivi un wrapper/decoratore che deve funzionare con QUALSIASI firma. | [`inoltra()`](00_recipes_functions.py#L140) |
| una sottoclasse aggiunge un parametro e deve passare il resto al genitore. | [`Figlia`](00_recipes_functions.py#L158) |
| devi passare una funzione CON i suoi argomenti a qualcuno che la chiamerà dopo (thread, pool.submit, callback, retry). | [`chiama_dopo()`](00_recipes_functions.py#L169) |
| hai un dict grande (config) e la funzione accetta solo alcune di quelle chiavi. | [`filtra_kwargs()`](00_recipes_functions.py#L179) |

