"""
RICETTE OOP - quale strumento della programmazione a oggetti per quale caso
============================================================================
Trova il tuo caso nella tabella, vai alla classe/funzione: sotto trovi
USA QUANDO / COSA FA / ATTENZIONE. Demo: `python 08_oop/00_ricette_oop.py`

<!-- INDICE -->
INDICE (caso d'uso -> funzione)

1. MODELLARE DATI

  - Prodotto                               una classe serve soprattutto a contenere dati. -> @dataclass
  - Punto                                  dati immutabili da usare come chiavi di dict o in set. -> frozen=True
  - Stato                                  un valore può essere solo uno di un insieme fisso (stati, ruoli). -> Enum
  - Misura                                 milioni di piccoli oggetti e vuoi meno memoria. -> slots=True

2. METODI E ATTRIBUTI

  - Conto                                  devi scegliere tra metodo di istanza, @classmethod, @staticmethod e @property.
  - Versione                               oggetti da confrontare/ordinare (sorted, <, ==) o stampare bene.
  - Carrello                               la tua classe deve comportarsi come un contenitore (len, for, in, []).

3. EREDITARIETÀ E COMPOSIZIONE

  - Esportatore                            più classi condividono uno schema fisso e solo alcuni passi cambiano; vuoi IMPEDIRE di istanziare classi incomplete. -> ABC + template method
  - Negozio                                una classe "usa" altre (ha-un catalogo, ha-un esportatore) invece di "essere" una di loro. -> COMPOSIZIONE
  - ConLogMixin                            un piccolo comportamento riutilizzabile da aggiungere a più classi diverse. -> MIXIN

4. TRAPPOLE CLASSICHE

  - copia_sicura()                         devi modificare una copia di una struttura annidata senza toccare l'originale. -> copy.deepcopy
  - aggiungi_messaggio()                   un parametro opzionale è una lista/dict. -> default None
<!-- /INDICE -->
"""
import copy
from abc import ABC, abstractmethod
from dataclasses import dataclass, field, replace
from enum import Enum
from functools import cached_property, total_ordering


# =============================================================================
# 1. MODELLARE DATI
# =============================================================================
@dataclass
class Prodotto:
    """
    USA QUANDO: una classe serve soprattutto a contenere dati.      -> @dataclass
    COSA FA:    genera __init__, __repr__, __eq__; default_factory per liste/dict.
    ATTENZIONE: NON valida i tipi a runtime (per dati esterni: Pydantic).
                Mai `tag: list = []` -> field(default_factory=list).
    """
    nome: str
    prezzo: float
    tag: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:          # validazione manuale opzionale
        if self.prezzo < 0:
            raise ValueError("prezzo negativo")


@dataclass(frozen=True)
class Punto:
    """
    USA QUANDO: dati immutabili da usare come chiavi di dict o in set.  -> frozen=True
    COSA FA:    impedisce le modifiche; rende l'oggetto hashable; replace() per copie modificate.
    ATTENZIONE: i campi mutabili interni (liste) restano modificabili: usa tuple.
    """
    x: float
    y: float


class Stato(Enum):
    """
    USA QUANDO: un valore può essere solo uno di un insieme fisso (stati, ruoli).  -> Enum
    COSA FA:    costanti con nome, confrontabili con `is`, iterabili.
    ATTENZIONE: Stato("attivo") converte da valore; Stato["ATTIVO"] da nome.
    """
    ATTIVO = "attivo"
    SOSPESO = "sospeso"


@dataclass(slots=True)
class Misura:
    """
    USA QUANDO: milioni di piccoli oggetti e vuoi meno memoria.   -> slots=True
    COSA FA:    niente __dict__ per istanza: meno RAM, accesso più veloce.
    ATTENZIONE: non puoi aggiungere attributi non dichiarati.
    """
    valore: float
    unita: str


# =============================================================================
# 2. METODI E ATTRIBUTI
# =============================================================================
class Conto:
    """
    USA QUANDO: devi scegliere tra metodo di istanza, @classmethod, @staticmethod
                e @property.
    COSA FA:    istanza (self) = usa lo stato; classmethod (cls) = costruttori
                alternativi; staticmethod = utility senza stato; property = attributo
                calcolato/validato; cached_property = calcolato una volta.
    ATTENZIONE: classmethod con cls(...) funziona anche per le sottoclassi.
    """
    tasso = 0.02                                   # attributo di classe (condiviso)

    def __init__(self, titolare: str, saldo: float = 0) -> None:
        self.titolare = titolare
        self._saldo = saldo

    def deposita(self, x: float) -> None:          # istanza
        self.saldo = self._saldo + x

    @classmethod
    def da_stringa(cls, s: str) -> "Conto":        # costruttore alternativo
        nome, saldo = s.split(":")
        return cls(nome, float(saldo))

    @staticmethod
    def iban_valido(iban: str) -> bool:            # utility
        return iban.startswith("IT") and len(iban) == 27

    @property
    def saldo(self) -> float:
        return self._saldo

    @saldo.setter
    def saldo(self, v: float) -> None:
        if v < 0:
            raise ValueError("saldo negativo")
        self._saldo = v

    @cached_property
    def report_costoso(self) -> str:
        return f"report di {self.titolare}"


@total_ordering
class Versione:
    """
    USA QUANDO: oggetti da confrontare/ordinare (sorted, <, ==) o stampare bene.
    COSA FA:    __eq__ + __lt__ (total_ordering genera gli altri), __hash__ coerente
                con __eq__, __repr__ per il debug, __str__ per l'utente.
    ATTENZIONE: se definisci __eq__ devi definire __hash__ (o l'oggetto non è hashable).
    """

    def __init__(self, s: str) -> None:
        self.parti = tuple(int(p) for p in s.split("."))

    def __eq__(self, o) -> bool:
        return isinstance(o, Versione) and self.parti == o.parti

    def __lt__(self, o: "Versione") -> bool:
        return self.parti < o.parti

    def __hash__(self) -> int:
        return hash(self.parti)

    def __repr__(self) -> str:
        return f"Versione('{'.'.join(map(str, self.parti))}')"


class Carrello:
    """
    USA QUANDO: la tua classe deve comportarsi come un contenitore (len, for, in, []).
    COSA FA:    implementa __len__, __iter__, __contains__, __getitem__.
    ATTENZIONE: i "dunder" li chiama Python, non chiamarli direttamente.
    """

    def __init__(self) -> None:
        self._voci: list[Prodotto] = []

    def aggiungi(self, p: Prodotto) -> None:
        self._voci.append(p)

    def __len__(self) -> int:
        return len(self._voci)

    def __iter__(self):
        return iter(self._voci)

    def __contains__(self, nome: str) -> bool:
        return any(p.nome == nome for p in self._voci)

    def __getitem__(self, i: int) -> Prodotto:
        return self._voci[i]


# =============================================================================
# 3. EREDITARIETÀ E COMPOSIZIONE
# =============================================================================
class Esportatore(ABC):
    """
    USA QUANDO: più classi condividono uno schema fisso e solo alcuni passi cambiano;
                vuoi IMPEDIRE di istanziare classi incomplete.   -> ABC + template method
    COSA FA:    esporta() definisce lo scheletro; formatta() è @abstractmethod.
    ATTENZIONE: per contratti senza ereditarietà usa typing.Protocol (07_typing).
    """

    def esporta(self, righe: list[dict]) -> str:
        return self.intestazione() + "\n".join(self.formatta(r) for r in righe)

    def intestazione(self) -> str:
        return ""

    @abstractmethod
    def formatta(self, riga: dict) -> str: ...


class EsportatoreCsv(Esportatore):
    def intestazione(self) -> str:
        return "nome,prezzo\n"

    def formatta(self, riga: dict) -> str:
        return f"{riga['nome']},{riga['prezzo']}"


class Negozio:
    """
    USA QUANDO: una classe "usa" altre (ha-un catalogo, ha-un esportatore) invece
                di "essere" una di loro.                  -> COMPOSIZIONE
    COSA FA:    riceve i componenti nel costruttore e delega; i componenti si
                sostituiscono senza nuove sottoclassi.
    ATTENZIONE: preferisci la composizione; eredita solo se vale "è-un" e il
                sottotipo è davvero sostituibile (Liskov).
    """

    def __init__(self, esportatore: Esportatore) -> None:
        self.esportatore = esportatore
        self.catalogo: list[dict] = []

    def report(self) -> str:
        return self.esportatore.esporta(self.catalogo)


class Base:
    def saluta(self) -> str:
        return "base"


class ConLogMixin:
    """
    USA QUANDO: un piccolo comportamento riutilizzabile da aggiungere a più classi
                diverse.                                          -> MIXIN
    COSA FA:    classe senza stato propria, combinata con ereditarietà multipla;
                super() segue l'MRO (Classe.__mro__).
    ATTENZIONE: metti i mixin PRIMA della classe base: class X(Mixin, Base).
    """

    def saluta(self) -> str:
        return f"[log] {super().saluta()}"


class Servizio(ConLogMixin, Base):
    pass


# =============================================================================
# 4. TRAPPOLE CLASSICHE
# =============================================================================
def copia_sicura(dati: dict) -> tuple[dict, dict]:
    """
    USA QUANDO: devi modificare una copia di una struttura annidata senza toccare
                l'originale.                               -> copy.deepcopy
    COSA FA:    restituisce (shallow, deep): la shallow condivide le liste interne,
                la deep le duplica.
    ATTENZIONE: dict.copy(), list(x), x[:] sono SHALLOW.
    """
    return copy.copy(dati), copy.deepcopy(dati)


def aggiungi_messaggio(msg: str, storia: list[str] | None = None) -> list[str]:
    """
    USA QUANDO: un parametro opzionale è una lista/dict.     -> default None
    COSA FA:    crea una nuova lista a ogni chiamata se non viene passata.
    ATTENZIONE: `storia: list = []` viene creata UNA volta sola alla definizione
                e condivisa tra tutte le chiamate.
    """
    if storia is None:
        storia = []
    storia.append(msg)
    return storia


# =============================================================================
# DEMO
# =============================================================================
if __name__ == "__main__":
    p = Prodotto("penna", 1.5)
    print("dataclass:", p, "| uguali:", p == Prodotto("penna", 1.5))
    pt = Punto(1, 2)
    print("frozen:", {pt: "ok"}, replace(pt, x=9))
    print("Enum:", Stato("attivo"), [s.value for s in Stato])
    print("slots: ha __dict__?", hasattr(Misura(1, "kg"), "__dict__"))
    c = Conto.da_stringa("ann:100")
    c.deposita(50)
    print("Conto:", c.saldo, Conto.iban_valido("IT" + "0" * 25), c.report_costoso)
    try:
        c.saldo = -1
    except ValueError as e:
        print("property setter:", e)
    print("ordinamento:", sorted([Versione("1.10.0"), Versione("1.2.0"), Versione("1.9.9")]))
    cart = Carrello()
    cart.aggiungi(p)
    print("contenitore:", len(cart), "penna" in cart, cart[0].nome, [x.nome for x in cart])
    n = Negozio(EsportatoreCsv())
    n.catalogo.append({"nome": "penna", "prezzo": 1.5})
    print("composizione + template method:\n" + n.report())
    print("mixin:", Servizio().saluta(), [k.__name__ for k in Servizio.__mro__])
    orig = {"a": [1]}
    sh, dp = copia_sicura(orig)
    orig["a"].append(2)
    print("copia: shallow", sh, "deep", dp)
    print("default None:", aggiungi_messaggio("a"), aggiungi_messaggio("b"))
