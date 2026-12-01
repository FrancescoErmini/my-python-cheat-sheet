"""
ESERCIZIO 8 - OOP e design pattern: un sistema di notifiche che evolve
========================================================================
Devi inviare notifiche agli utenti. Si parte da una funzione con if/elif e
la si fa evolvere passo passo verso un design estendibile e testabile.

PARTE 1 - Versione ingenua con if/elif (3')
    Perché aggiungere "push" richiede di modificare la funzione? (viola Open/Closed)
PARTE 2 - Contratto con ABC, poi con Protocol (5')
PARTE 3 - Dependency Injection + test con un Fake (5')
    Il servizio riceve il canale nel costruttore: niente rete nei test.
PARTE 4 - Factory + registry da configurazione (5')
    Aggiungere un canale = registrarlo, senza toccare il resto.
PARTE 5 - Adapter: integra una libreria esterna con un'API diversa (5')
PARTE 6 - Decorator (pattern): aggiungi retry e log senza modificare i canali (7')
PARTE 7 - Strategy: scegli il canale in base alla priorità del messaggio (5')
PARTE 8 - dataclass per i dati, classmethod come costruttore alternativo (3')

KEYWORDS: OOP, ABC, Protocol, dependency injection, fake, test, factory,
          registry, adapter, decorator pattern, strategy, open closed, SOLID,
          dataclass, classmethod, composizione vs ereditarietà
"""
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Protocol


# PARTE 8 (usata ovunque) - dataclass: __init__/__repr__/__eq__ generati
@dataclass(frozen=True)
class Messaggio:
    destinatario: str
    testo: str
    priorita: str = "normale"
    tag: tuple[str, ...] = field(default_factory=tuple)

    @classmethod
    def da_dict(cls, d: dict) -> "Messaggio":        # costruttore alternativo
        return cls(d["to"], d["text"], d.get("priority", "normale"))


# ---- PARTE 1: if/elif ---------------------------------------------------------
def invia_v1(canale: str, msg: Messaggio) -> str:
    if canale == "email":
        return f"EMAIL a {msg.destinatario}: {msg.testo}"
    elif canale == "sms":
        return f"SMS a {msg.destinatario}: {msg.testo[:20]}"
    raise ValueError(canale)                          # ogni nuovo canale = modifica qui


# ---- PARTE 2: contratto -----------------------------------------------------------
class CanaleBase(ABC):                                # ABC: ereditarietà esplicita
    @abstractmethod
    def invia(self, msg: Messaggio) -> str: ...


class Email(CanaleBase):
    def invia(self, msg: Messaggio) -> str:
        return f"EMAIL a {msg.destinatario}: {msg.testo}"


class Canale(Protocol):                               # Protocol: basta avere invia()
    def invia(self, msg: Messaggio) -> str: ...


class Sms:                                            # NON eredita nulla
    def invia(self, msg: Messaggio) -> str:
        return f"SMS a {msg.destinatario}: {msg.testo[:20]}"


# ---- PARTE 3: DI + Fake -------------------------------------------------------------
class ServizioNotifiche:
    def __init__(self, canale: Canale) -> None:       # dipende dal contratto
        self.canale = canale

    def benvenuto(self, utente: str) -> str:
        return self.canale.invia(Messaggio(utente, f"Benvenuto {utente}!"))


class CanaleFake:
    def __init__(self) -> None:
        self.inviati: list[Messaggio] = []

    def invia(self, msg: Messaggio) -> str:
        self.inviati.append(msg)
        return "fake-ok"


def test_benvenuto() -> None:
    fake = CanaleFake()
    assert ServizioNotifiche(fake).benvenuto("ann") == "fake-ok"
    assert fake.inviati[0].testo == "Benvenuto ann!"


# ---- PARTE 4: Factory + registry ----------------------------------------------------
REGISTRO: dict[str, Callable[[], Canale]] = {}


def registra(nome: str):
    def deco(cls):
        REGISTRO[nome] = cls
        return cls
    return deco


registra("email")(Email)
registra("sms")(Sms)


@registra("push")                                     # nuovo canale: nessuna modifica altrove
class Push:
    def invia(self, msg: Messaggio) -> str:
        return f"PUSH a {msg.destinatario}: {msg.testo}"


def crea_canale(nome: str) -> Canale:
    if nome not in REGISTRO:
        raise ValueError(f"canale sconosciuto {nome!r}, disponibili: {sorted(REGISTRO)}")
    return REGISTRO[nome]()


# ---- PARTE 5: Adapter -----------------------------------------------------------------
class LibreriaSlackEsterna:                           # API diversa, non modificabile
    def post_message(self, channel: str, payload: dict) -> dict:
        return {"ok": True, "ts": f"{channel}:{payload['text']}"}


@registra("slack")
class SlackAdapter:
    def __init__(self, client: LibreriaSlackEsterna | None = None) -> None:
        self.client = client or LibreriaSlackEsterna()

    def invia(self, msg: Messaggio) -> str:           # traduce la NOSTRA interfaccia nella loro
        r = self.client.post_message(f"@{msg.destinatario}", {"text": msg.testo})
        return f"SLACK {r['ts']}"


# ---- PARTE 6: Decorator pattern (stessa interfaccia, comportamento in più) -------------
class ConLog:
    def __init__(self, interno: Canale) -> None:
        self.interno = interno

    def invia(self, msg: Messaggio) -> str:
        print(f"   [log] invio a {msg.destinatario} via {type(self.interno).__name__}")
        return self.interno.invia(msg)


class ConRetry:
    def __init__(self, interno: Canale, tentativi: int = 3) -> None:
        self.interno, self.tentativi = interno, tentativi

    def invia(self, msg: Messaggio) -> str:
        for i in range(self.tentativi):
            try:
                return self.interno.invia(msg)
            except ConnectionError:
                if i == self.tentativi - 1:
                    raise
        raise AssertionError


class SmsInstabile:
    def __init__(self) -> None:
        self.n = 0

    def invia(self, msg: Messaggio) -> str:
        self.n += 1
        if self.n < 3:
            raise ConnectionError("gateway sms giù")
        return f"SMS (tentativo {self.n}) a {msg.destinatario}"


# ---- PARTE 7: Strategy ------------------------------------------------------------------
Strategia = Callable[[Messaggio], str]


def per_priorita(msg: Messaggio) -> str:
    return {"alta": "sms", "normale": "email", "bassa": "push"}[msg.priorita]


class Router:
    def __init__(self, strategia: Strategia) -> None:   # strategia intercambiabile
        self.strategia = strategia

    def invia(self, msg: Messaggio) -> str:
        return crea_canale(self.strategia(msg)).invia(msg)


if __name__ == "__main__":
    m = Messaggio("ann", "Il tuo ordine è partito")
    print("PARTE 1:", invia_v1("email", m))
    try:
        CanaleBase()
    except TypeError as e:
        print("PARTE 2 ABC non istanziabile:", e)
    print("PARTE 2 Protocol:", ServizioNotifiche(Sms()).benvenuto("bob"))
    test_benvenuto()
    print("PARTE 3 test con fake: ok")
    print("PARTE 4 factory:", [crea_canale(n).invia(m) for n in ("email", "push")])
    print("PARTE 5 adapter:", crea_canale("slack").invia(m))
    print("PARTE 6 decorator:", ConLog(ConRetry(SmsInstabile())).invia(m))
    r = Router(per_priorita)
    for p in ("alta", "normale", "bassa"):
        print(f"PARTE 7 strategy [{p}]:", r.invia(Messaggio("ann", "ciao", p)))
    print("PARTE 8 da_dict:", Messaggio.da_dict({"to": "zoe", "text": "hey", "priority": "alta"}))
