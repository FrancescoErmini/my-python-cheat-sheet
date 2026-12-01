# OOP: il caso base

Parti da qui. Quando hai capito questo, passa a [`00_recipes_oop.py`](00_recipes_oop.py).

## 1. L'idea: lo stampo dei biscotti

- La **classe** è lo **stampo**: descrive la forma, ma non è un biscotto.
- Ogni **istanza** è un **biscotto** fatto con lo stampo: tutti hanno la stessa forma, ma ognuno ha la sua decorazione (i suoi dati).
- `__init__` è il momento in cui premi lo stampo: decidi la decorazione di quel biscotto.
- `self` è "**questo** biscotto": dentro un metodo, il biscotto su cui stai lavorando.
- I **metodi** sono le cose che un biscotto sa fare.

## 2. Le operazioni

```python
class Conto:                       # lo stampo
    def __init__(self, nome):      # costruttore: chiamato quando crei un oggetto
        self.nome = nome           # attributo dell'istanza
    def saluta(self):              # metodo: riceve sempre self per primo
        return f"ciao {self.nome}"

c = Conto("ann")                   # crea un'istanza (un biscotto)
c.saluta()                         # chiama un metodo
```

## 3. Lo scheletro, sempre lo stesso

```python
from dataclasses import dataclass, field


# ---- MODO 1: classe "classica" con comportamento e regole
class Conto:
    tasso = 0.02                          # attributo di CLASSE: uguale per tutti i conti

    def __init__(self, titolare: str, saldo: float = 0):
        self.titolare = titolare          # attributi di ISTANZA: diversi per ogni conto
        self.saldo = saldo

    def deposita(self, importo: float) -> None:
        if importo <= 0:
            raise ValueError("importo non valido")
        self.saldo += importo             # modifica QUESTO conto

    def __repr__(self) -> str:            # come appare quando lo stampi
        return f"Conto({self.titolare}, {self.saldo})"


# ---- MODO 2: dataclass quando la classe serve soprattutto a contenere dati
@dataclass
class Ordine:
    id: int
    cliente: str
    articoli: list[str] = field(default_factory=list)   # MAI "= []"

    def totale_articoli(self) -> int:
        return len(self.articoli)


# ---- USO
a = Conto("ann", 100)
b = Conto("bob")
a.deposita(50)
print(a, b)                     # Conto(ann, 150) Conto(bob, 0)
print(a.tasso, b.tasso)         # 0.02 0.02 (condiviso)

o = Ordine(1, "ann")
o.articoli.append("pizza")
print(o, o.totale_articoli())   # Ordine(id=1, cliente='ann', articoli=['pizza']) 1
```

## 4. Cosa succede, passo per passo

1. `Conto("ann", 100)` crea un oggetto vuoto e chiama `__init__(oggetto, "ann", 100)`: `self` è quell'oggetto.
2. `__init__` salva `titolare` e `saldo` **dentro** quell'oggetto.
3. `a.deposita(50)` è in realtà `Conto.deposita(a, 50)`: per questo il metodo riceve `self`.
4. `tasso` è definito sulla classe: tutte le istanze lo leggono dallo stesso posto.
5. `@dataclass` scrive per te `__init__`, `__repr__` e `__eq__` a partire dai campi.

## Le 3 domande che di solito confondono

**"Cos'è `self` e perché devo scriverlo?"** È l'istanza su cui stai lavorando. Python lo passa in automatico quando scrivi `a.deposita(50)`; nella definizione devi dichiararlo come primo parametro.

**"Attributo di classe o di istanza?"** Di istanza (`self.x` in `__init__`) per i dati di ogni oggetto. Di classe (scritto direttamente nella classe) per costanti condivise. Attento: una lista come attributo di classe è **condivisa** da tutti gli oggetti.

**"Quando uso l'ereditarietà?"** Solo quando vale davvero "è un" (un `ContoRisparmio` **è un** `Conto`). Se invece una classe **usa** un'altra ("ha un" notificatore, "ha un" database), passala nel costruttore: è la composizione, ed è quasi sempre la scelta migliore.
