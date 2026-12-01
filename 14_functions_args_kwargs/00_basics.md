# Funzioni, *args e **kwargs: il caso base

Parti da qui. Quando hai capito questo, passa a [`00_recipes_functions.py`](00_recipes_functions.py).

---

## 1. L'idea: il cameriere che prende l'ordinazione

- Il cliente dice: *"due pizze, una birra, un tiramisù"*. Il cameriere non sa in anticipo **quante** cose ordinerai: le scrive tutte una dopo l'altra su una **lista**. Questo è `*args`: tutti gli argomenti **posizionali** in più finiscono in una **tupla**.
- Poi aggiungi: *"pizza senza cipolla, birra media, tavolo=7"*. Queste sono richieste **con un nome**: il cameriere le scrive come **"nome: valore"**. Questo è `**kwargs`: tutti gli argomenti **con nome** in più finiscono in un **dizionario**.
- In cucina il cameriere fa il contrario: **svuota** la lista e il foglietto e passa tutto al cuoco. Questo è lo **spacchettamento** con `*` e `**` quando **chiami** una funzione.

Regola d'oro: **nella `def` le stelle raccolgono, nella chiamata le stelle spacchettano.**

## 2. Le operazioni

```python
def ordina(*args, **kwargs):     # NELLA DEF: raccolgo
    print(args)                  # tupla:  ('pizza', 'birra')
    print(kwargs)                # dict:   {'tavolo': 7}

ordina("pizza", "birra", tavolo=7)

piatti = ["pizza", "birra"]
extra = {"tavolo": 7}
ordina(*piatti, **extra)         # NELLA CHIAMATA: spacchetto (uguale alla riga sopra)
```

L'ordine dei parametri in una `def` è **sempre** questo:

```python
def f(solo_pos, /, normale, *args, solo_nome, **kwargs): ...
#     ^^^^^^^^^^^           ^^^^^  ^^^^^^^^^   ^^^^^^^^
#     prima di /: solo      resto  dopo *args: resto con nome
#     posizionale           posiz. solo per nome
```

## 3. Lo scheletro, sempre lo stesso

Il caso che ti chiedono davvero: **una funzione che inoltra tutto a un'altra** (wrapper, decoratore, sottoclasse).

```python
import functools


def ordina(piatto, quantita=1, *, tavolo):
    return f"{quantita} x {piatto} al tavolo {tavolo}"


def con_log(fn):
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):              # 1. raccolgo TUTTO quello che arriva
        print(f"chiamo {fn.__name__} args={args} kwargs={kwargs}")
        return fn(*args, **kwargs)             # 2. lo ripasso IDENTICO, spacchettato
    return wrapper


ordina_loggato = con_log(ordina)
print(ordina_loggato("pizza", 2, tavolo=7))
print(ordina_loggato(piatto="birra", tavolo=3))

# spacchettare dati che hai già in una lista/dict
riga = ("tiramisù", 1)
opzioni = {"tavolo": 5}
print(ordina(*riga, **opzioni))

# funzione che accetta "quanti numeri vuoi"
def somma(*numeri):
    return sum(numeri)

print(somma(), somma(1, 2, 3), somma(*range(5)))
```

## 4. Cosa succede passo per passo

1. `ordina_loggato("pizza", 2, tavolo=7)` chiama `wrapper`.
2. `wrapper` **raccoglie**: `args = ("pizza", 2)`, `kwargs = {"tavolo": 7}`. Non gli importa quali parametri abbia `ordina`.
3. Stampa il log.
4. `fn(*args, **kwargs)` **spacchetta**: diventa esattamente `ordina("pizza", 2, tavolo=7)`.
5. `ordina` riceve i suoi parametri normali e restituisce la stringa, che il wrapper ritorna.
6. Con `ordina(*riga, **opzioni)`: `*riga` diventa `"tiramisù", 1`, `**opzioni` diventa `tavolo=5`.
7. `somma()` con zero argomenti: `numeri` è la tupla vuota `()`, e `sum(()) == 0`.

## Le 3 domande che di solito confondono

**1. Cos'è `*` da solo nella `def`, tipo `def f(a, *, b)`? E `/`?**
`*` da solo non raccoglie niente: dice "da qui in poi **solo per nome**". Quindi `f(1, b=2)` va bene, `f(1, 2)` dà `TypeError`. Serve per parametri che non vuoi confondere (`timeout=`, `force=True`).
`/` è il contrario: "tutto **prima** di me è **solo posizionale**". `def f(a, /)` → `f(1)` sì, `f(a=1)` no. Lo vedi in `len(obj, /)`; serve a poter rinominare il parametro senza rompere chi chiama.

**2. `args` e `kwargs` sono parole speciali?**
No. Speciali sono solo `*` e `**`. Potresti scrivere `*numeri`, `**opzioni`. `args`/`kwargs` è solo la convenzione, usala nei wrapper generici e usa nomi chiari altrove (`*numeri`).

**3. Che errori si fanno di solito?**
- `fn(args, kwargs)` invece di `fn(*args, **kwargs)` nel wrapper: passi **una tupla e un dict** come due argomenti, non i loro contenuti.
- Ordine sbagliato nella chiamata: i posizionali vanno **prima** dei nominati: `f(x=1, 2)` è `SyntaxError`.
- Stesso argomento due volte: `def f(a, **kw)` chiamata con `f(1, a=2)` → `TypeError: got multiple values for argument 'a'`.
- `**` funziona solo con chiavi **stringa**: `f(**{1: "x"})` → `TypeError`.
- Bonus: `def f(x, lista=[])` → la lista di default è **condivisa** tra le chiamate. Usa `lista=None` e poi `if lista is None: lista = []`.
