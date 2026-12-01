"""
RICETTE FUNZIONI - *args, **kwargs, spacchettamento, firme dei parametri
========================================================================
Trova il tuo caso nella tabella, vai alla funzione: sotto la firma trovi
USA QUANDO / COSA FA / ATTENZIONE. Demo: `python 14_funzioni_args_kwargs/00_ricette_funzioni.py`

Regola d'oro: nella def le stelle RACCOLGONO, nella chiamata SPACCHETTANO.
Ordine:       def f(solo_pos, /, normale, *args, solo_nome, **kwargs)

<!-- INDICE -->
INDICE (caso d'uso -> funzione)

1. RACCOGLIERE ARGOMENTI

  - somma()                                la funzione deve accettare "quanti argomenti vuoi" dello stesso tipo.
  - crea_utente()                          oltre ai campi obbligatori vuoi accettare opzioni libere con nome.
  - log()                                  mischi un parametro fisso, un numero variabile di valori e un'opzione (come print).

2. SPACCHETTARE NELLA CHIAMATA

  - spacchetta_lista_e_dict()              hai già gli argomenti in una lista/tupla e/o in un dict (da config, JSON, riga CSV).
  - unisci_dict_e_liste()                  devi fondere configurazioni (default + override) o concatenare sequenze.

3. CONTROLLARE COME SI CHIAMA LA FUNZIONE

  - trasferisci()                          parametri facili da confondere o flag booleani: vuoi OBBLIGARE a scriverne il nome.
  - distanza()                             il nome del parametro non ha significato per chi chiama e vuoi poterlo rinominare.
  - default_mutabile()                     un parametro ha come default una lista/dict/set.

4. INOLTRARE ARGOMENTI (wrapper, sottoclassi, callback)

  - inoltra()                              scrivi un wrapper/decoratore che deve funzionare con QUALSIASI firma.
  - Figlia                                 una sottoclasse aggiunge un parametro e deve passare il resto al genitore.
  - chiama_dopo()                          devi passare una funzione CON i suoi argomenti a qualcuno che la chiamerà dopo (thread, pool.submit, callback, retry).
  - filtra_kwargs()                        hai un dict grande (config) e la funzione accetta solo alcune di quelle chiavi.
<!-- /INDICE -->
"""
import functools
import inspect
from collections.abc import Callable
from typing import Any


# =============================================================================
# 1. RACCOGLIERE ARGOMENTI
# =============================================================================
def somma(*numeri: float) -> float:
    """
    USA QUANDO: la funzione deve accettare "quanti argomenti vuoi" dello stesso tipo.
    COSA FA:    *numeri raccoglie tutti i posizionali in una TUPLA (vuota se non ne passi).
    ATTENZIONE: chi ha già una lista deve chiamare somma(*lista), non somma(lista).
    """
    return sum(numeri)


def crea_utente(nome: str, **attributi: Any) -> dict:
    """
    USA QUANDO: oltre ai campi obbligatori vuoi accettare opzioni libere con nome.
    COSA FA:    **attributi raccoglie i keyword extra in un DICT e li fonde con i fissi.
    ATTENZIONE: nessun controllo sui nomi: un refuso (emial=) passa in silenzio.
                Se le opzioni sono note, meglio parametri espliciti o una dataclass.
    """
    return {"nome": nome, **attributi}


def log(livello: str, *messaggi: str, sep: str = " ") -> str:
    """
    USA QUANDO: mischi un parametro fisso, un numero variabile di valori e un'opzione (come print).
    COSA FA:    tutto ciò che viene DOPO *messaggi è automaticamente keyword-only (sep=).
    ATTENZIONE: log("INFO", "a", " ") NON imposta sep: finisce in messaggi.
    """
    return f"[{livello}] " + sep.join(messaggi)


# =============================================================================
# 2. SPACCHETTARE NELLA CHIAMATA
# =============================================================================
def spacchetta_lista_e_dict() -> str:
    """
    USA QUANDO: hai già gli argomenti in una lista/tupla e/o in un dict (da config, JSON, riga CSV).
    COSA FA:    f(*sequenza, **mappa) equivale a scrivere a mano tutti gli argomenti.
    ATTENZIONE: le chiavi del dict devono essere stringhe e nomi di parametri esistenti.
    """
    def connetti(host, porta, *, timeout=5):
        return f"{host}:{porta} t={timeout}"
    pos = ("db.local", 5432)
    opzioni = {"timeout": 10}
    return connetti(*pos, **opzioni)


def unisci_dict_e_liste() -> tuple:
    """
    USA QUANDO: devi fondere configurazioni (default + override) o concatenare sequenze.
    COSA FA:    {**a, **b} (vince l'ultimo), [*a, *b]; primo, *resto = seq per dividere.
    ATTENZIONE: copia SUPERFICIALE: dentro restano gli stessi oggetti annidati.
    """
    default = {"timeout": 5, "retry": 3}
    override = {"timeout": 30}
    config = {**default, **override}
    primo, *resto = [1, 2, 3, 4]
    return config, [*resto, *"ab"], primo


# =============================================================================
# 3. CONTROLLARE COME SI CHIAMA LA FUNZIONE
# =============================================================================
def trasferisci(importo: float, *, da: str, a: str, forza: bool = False) -> str:
    """
    USA QUANDO: parametri facili da confondere o flag booleani: vuoi OBBLIGARE a scriverne il nome.
    COSA FA:    il * da solo rende keyword-only tutto ciò che segue: trasferisci(10, da="A", a="B").
    ATTENZIONE: trasferisci(10, "A", "B") -> TypeError. È voluto: chiamate leggibili.
    """
    return f"{importo} da {da} a {a}" + (" (forzato)" if forza else "")


def distanza(x: float, y: float, /) -> float:
    """
    USA QUANDO: il nome del parametro non ha significato per chi chiama e vuoi poterlo rinominare.
    COSA FA:    tutto prima di / è solo posizionale: distanza(3, 4) sì, distanza(x=3, y=4) no.
    ATTENZIONE: permette anche f(a, /, **kw) con kw che contiene una chiave "a" senza conflitti.
    """
    return (x * x + y * y) ** 0.5


def default_mutabile(elemento: Any, lista: list | None = None) -> list:
    """
    USA QUANDO: un parametro ha come default una lista/dict/set.
    COSA FA:    usa None come default e crea l'oggetto nuovo dentro la funzione.
    ATTENZIONE: def f(x, lista=[]) crea la lista UNA volta: viene condivisa tra tutte le chiamate.
    """
    if lista is None:
        lista = []
    lista.append(elemento)
    return lista


# =============================================================================
# 4. INOLTRARE ARGOMENTI (wrapper, sottoclassi, callback)
# =============================================================================
def inoltra(fn: Callable) -> Callable:
    """
    USA QUANDO: scrivi un wrapper/decoratore che deve funzionare con QUALSIASI firma.
    COSA FA:    raccoglie con (*args, **kwargs) e ripassa identico con fn(*args, **kwargs).
    ATTENZIONE: fn(args, kwargs) senza stelle passa una tupla e un dict come 2 argomenti.
    """
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        print(f"  -> {fn.__name__} args={args} kwargs={kwargs}")
        return fn(*args, **kwargs)
    return wrapper


class Base:
    def __init__(self, nome: str, *, debug: bool = False):
        self.nome, self.debug = nome, debug


class Figlia(Base):
    """
    USA QUANDO: una sottoclasse aggiunge un parametro e deve passare il resto al genitore.
    COSA FA:    prende il suo parametro e inoltra *args, **kwargs a super().__init__.
    ATTENZIONE: così non devi ricopiare la firma del genitore, ma l'IDE non la vede più.
    """
    def __init__(self, *args, colore: str = "rosso", **kwargs):
        super().__init__(*args, **kwargs)
        self.colore = colore


def chiama_dopo(fn: Callable, *args, **kwargs) -> Callable[[], Any]:
    """
    USA QUANDO: devi passare una funzione CON i suoi argomenti a qualcuno che la chiamerà dopo
                (thread, pool.submit, callback, retry).
    COSA FA:    ritorna functools.partial(fn, *args, **kwargs): una funzione senza argomenti.
    ATTENZIONE: Thread(target=f(x)) chiama f SUBITO. Si scrive Thread(target=f, args=(x,)).
    """
    return functools.partial(fn, *args, **kwargs)


def filtra_kwargs(fn: Callable, **kwargs) -> Any:
    """
    USA QUANDO: hai un dict grande (config) e la funzione accetta solo alcune di quelle chiavi.
    COSA FA:    legge la firma con inspect.signature e passa solo i parametri che esistono.
    ATTENZIONE: nasconde i refusi; usalo ai bordi (config), non come abitudine.
    """
    accettati = inspect.signature(fn).parameters
    return fn(**{k: v for k, v in kwargs.items() if k in accettati})


if __name__ == "__main__":
    print("somma:", somma(), somma(1, 2, 3), somma(*range(5)))
    print("crea_utente:", crea_utente("Ada", eta=36, ruolo="admin"))
    print("log:", log("INFO", "avvio", "ok", sep=" | "))
    print("spacchetta:", spacchetta_lista_e_dict())
    print("unisci:", unisci_dict_e_liste())
    print("trasferisci:", trasferisci(10, da="A", a="B", forza=True))
    try:
        trasferisci(10, "A", "B")
    except TypeError as e:
        print("  keyword-only rispettato:", e)
    print("distanza:", distanza(3, 4))
    print("default mutabile:", default_mutabile(1), default_mutabile(2))
    inoltra(trasferisci)(5, da="X", a="Y")
    f = Figlia("pippo", colore="blu", debug=True)
    print("Figlia:", f.nome, f.colore, f.debug)
    print("chiama_dopo:", chiama_dopo(somma, 1, 2)())
    print("filtra_kwargs:", filtra_kwargs(trasferisci, importo=1, da="A", a="B", inutile=99))
