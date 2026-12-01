# Typing: il caso base

Parti da qui. Quando hai capito questo, passa a [`00_ricette_typing.py`](00_ricette_typing.py).

## 1. L'idea: le etichette sui barattoli

- In cucina scrivi un'**etichetta** su ogni barattolo: "zucchero", "sale".
- L'etichetta **non impedisce** fisicamente di metterci dentro il sale: Python a runtime **non controlla** i tipi.
- Ma c'è un **controllore** (mypy, Pyright, l'editor) che legge le etichette **prima** di cucinare e ti avvisa: "stai mettendo il sale nel barattolo dello zucchero".
- Più etichette metti, più errori trova il controllore prima che il programma giri.

## 2. Le operazioni

```python
def f(nome: str, eta: int = 0) -> str: ...   # tipo dei parametri e del valore restituito
x: list[int] = []                            # contenitori: list[int], dict[str, float], tuple[int, str]
y: str | None = None                         # "una stringa oppure niente"
from typing import Protocol                  # "qualunque oggetto che ha questi metodi"
```

## 3. Lo scheletro, sempre lo stesso

```python
from dataclasses import dataclass
from typing import Protocol


# ---- dati: dataclass con campi tipizzati
@dataclass
class Utente:
    id: int
    nome: str
    email: str | None = None          # opzionale


# ---- funzione: parametri e ritorno tipizzati
def trova(utenti: list[Utente], id: int) -> Utente | None:
    for u in utenti:
        if u.id == id:
            return u
    return None                       # il tipo dice al chiamante: "controlla il None!"


# ---- contratto: Protocol = "mi basta che abbia questo metodo"
class Notificatore(Protocol):
    def invia(self, a: str, testo: str) -> None: ...


class Email:                          # NON eredita da Notificatore, ma ha invia(): va bene
    def invia(self, a: str, testo: str) -> None:
        print(f"email a {a}: {testo}")


def benvenuto(n: Notificatore, u: Utente) -> None:
    n.invia(u.nome, "benvenuto!")


utenti = [Utente(1, "ann"), Utente(2, "bob", "bob@x.it")]
u = trova(utenti, 2)
if u is not None:                     # "restringi" il tipo: da Utente | None a Utente
    benvenuto(Email(), u)
```

## 4. Cosa succede, passo per passo

1. Python esegue il codice **ignorando** i tipi: `Utente("1", 2)` girerebbe senza errori.
2. Se lanci `mypy file.py`, mypy legge le etichette e segnala ad esempio `Utente("1", 2)` o `trova(utenti, "2")`.
3. Dopo `u = trova(...)` il controllore sa che `u` può essere `None`: se scrivi `u.nome` senza `if` ti avvisa.
4. Dentro `if u is not None:` sa che `u` è un `Utente`: niente avvisi.
5. `Email` va bene come `Notificatore` perché ha il metodo `invia` con la firma giusta, anche senza ereditarietà.

## Le 3 domande che di solito confondono

**"Se sbaglio un tipo, Python dà errore?"** No. Le annotazioni sono solo informazioni: l'errore lo trova mypy/l'editor. Se ti serve la validazione **a runtime** (dati da un'API, JSON) usa Pydantic.

**"Che differenza c'è tra `Any` e `object`?"** `Any` spegne i controlli: puoi fare qualunque cosa (e sbagliare). `object` accetta tutto ma ti obbliga a controllare il tipo (`isinstance`) prima di usarlo.

**"Protocol o ABC?"** ABC: le classi devono **ereditare** esplicitamente. Protocol: basta **avere** i metodi giusti, comodo per librerie esterne e oggetti finti nei test.
