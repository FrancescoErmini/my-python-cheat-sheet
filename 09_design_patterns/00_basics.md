# Design pattern: il caso base

Parti da qui. Quando hai capito questo, passa a [`00_recipes_design_patterns.py`](00_recipes_design_patterns.py).

Quasi tutti i pattern chiesti nei colloqui nascono da **un'idea sola**: dipendere da un'interfaccia, non da una classe concreta. Questo è il caso base.

## 1. L'idea: la presa elettrica

- La tua lampada non sa **chi** produce la corrente (centrale, pannelli solari, generatore). Sa solo che si attacca a una **presa** standard.
- La presa è l'**interfaccia** (in Python un `Protocol`): "qualunque cosa che dia corrente in questo formato".
- Puoi cambiare fornitore senza toccare la lampada: basta che rispetti la presa.
- Se un apparecchio ha la spina americana usi un **adattatore** (Adapter).
- Chi attacca la spina alla presa è chi monta l'impianto, non la lampada: è la **Dependency Injection**.

## 2. Le operazioni

```python
class Presa(Protocol):                  # 1. l'interfaccia: cosa serve, non chi lo fa
    def corrente(self) -> int: ...

class Lampada:
    def __init__(self, fonte: Presa):   # 2. la dipendenza arriva da FUORI (iniezione)
        self.fonte = fonte

Lampada(Centrale())                     # 3. chi crea l'oggetto sceglie l'implementazione
```

## 3. Lo scheletro, sempre lo stesso

```python
from typing import Protocol


# ---- 1. L'INTERFACCIA: cosa mi serve
class Notificatore(Protocol):
    def invia(self, a: str, testo: str) -> str: ...


# ---- 2. LE IMPLEMENTAZIONI: chi lo fa (intercambiabili)
class Email:
    def invia(self, a: str, testo: str) -> str:
        return f"email a {a}: {testo}"


class Sms:
    def invia(self, a: str, testo: str) -> str:
        return f"sms a {a}: {testo}"


class Finto:                                   # per i test: niente rete
    def __init__(self):
        self.inviati = []

    def invia(self, a: str, testo: str) -> str:
        self.inviati.append((a, testo))
        return "ok"


# ---- 3. LA LOGICA: usa l'interfaccia, riceve l'implementazione dall'esterno
class ServizioOrdini:
    def __init__(self, notificatore: Notificatore):   # dependency injection
        self.notificatore = notificatore

    def conferma(self, cliente: str, ordine: int) -> str:
        return self.notificatore.invia(cliente, f"ordine {ordine} confermato")


# ---- 4. IL MONTAGGIO: un solo punto decide quale implementazione usare
CANALI = {"email": Email, "sms": Sms}          # factory / registry

def crea_servizio(canale: str) -> ServizioOrdini:
    return ServizioOrdini(CANALI[canale]())


print(crea_servizio("email").conferma("ann", 1))
print(crea_servizio("sms").conferma("bob", 2))

finto = Finto()
ServizioOrdini(finto).conferma("zoe", 3)       # test senza inviare niente
print(finto.inviati)                           # [('zoe', 'ordine 3 confermato')]
```

## 4. Cosa succede, passo per passo

1. `Notificatore` dice solo "serve un metodo `invia(a, testo)`".
2. `Email`, `Sms`, `Finto` lo implementano, ognuno a modo suo.
3. `ServizioOrdini` **non crea** il notificatore: lo riceve nel costruttore e chiama solo `invia`.
4. `crea_servizio` legge la configurazione ("email" o "sms") e monta il pezzo giusto.
5. Nel test passi `Finto`: stessa logica, nessun messaggio vero, e puoi controllare cosa è stato "inviato".

## Le 3 domande che di solito confondono

**"Che cosa c'è di sbagliato nel creare `Email()` dentro `ServizioOrdini`?"** Il servizio resta legato per sempre a Email: per usare gli SMS o per testarlo devi modificarlo. Ricevendolo da fuori, cambi pezzo senza toccare la logica.

**"Questo è Strategy, Adapter, Factory o DI?"** Tutti insieme. **DI**: il notificatore arriva da fuori. **Strategy**: email o sms sono strategie intercambiabili. **Factory**: `crea_servizio` sceglie e crea. **Adapter**: se una libreria avesse `send_message()` invece di `invia()`, scrivi una piccola classe che traduce.

**"Serve un framework per la Dependency Injection?"** No. Passare l'oggetto nel costruttore **è** la dependency injection.
