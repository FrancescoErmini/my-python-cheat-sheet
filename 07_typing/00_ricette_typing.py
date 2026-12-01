"""
RICETTE TYPING - come annotare i casi tipici
=============================================
Trova il tuo caso nella tabella, vai alla funzione: sotto trovi
USA QUANDO / COSA FA / ATTENZIONE. Demo: `python 07_typing/00_ricette_typing.py`
Le annotazioni le controlla mypy/pyright, NON Python a runtime.

<!-- INDICE -->
INDICE (caso d'uso -> funzione)

1. BASI

  - cerca_utente()                         una funzione può restituire un valore OPPURE niente.
  - imposta_livello()                      un parametro accetta solo alcuni valori stringa/numero precisi.
  - Utente                                 dict con chiavi fisse (JSON da API) e vuoi tipizzare ogni chiave.
  - Coordinata                             tupla immutabile leggera con campi con nome.
  - carica()                               due valori hanno lo stesso tipo base ma significato diverso (UserId vs OrderId) e non vuoi confonderli.

2. FUNZIONI E CALLBACK

  - applica()                              un parametro è una funzione (callback, strategia, handler).
  - numeri()                               annotare un generatore.
  - parse()                                il tipo di ritorno dipende dal tipo dell'argomento.

3. GENERICI E CONTRATTI

  - primo()                                una funzione lavora su qualunque tipo ma l'output ha lo STESSO tipo dell'input. -> TypeVar
  - Cache                                  una classe contenitore riutilizzabile per tipi diversi. -> Generic
  - Salvabile                              vuoi un'interfaccia SENZA obbligare all'ereditarietà (duck typing verificato dal checker): dipendenze, fake nei test. -> Protocol
  - e_lista_di_str()                       scrivi una funzione di controllo e vuoi che il checker "capisca" il tipo dopo l'if. -> TypeGuard
  - normalizza()                           accetti "qualunque cosa" ma vuoi restare type-safe.
  - async esegui()                         tipizzare funzioni che accettano/restituiscono coroutine.
<!-- /INDICE -->
"""
from collections.abc import Awaitable, Callable, Iterable, Iterator, Mapping, Sequence
from typing import (Any, Generic, Literal, NamedTuple, NewType, Optional, Protocol, TypedDict,
                    TypeGuard, TypeVar, overload, runtime_checkable)

T = TypeVar("T")
K = TypeVar("K")
V = TypeVar("V")


# =============================================================================
# 1. BASI
# =============================================================================
def cerca_utente(id: int, utenti: Mapping[int, str]) -> str | None:
    """
    USA QUANDO: una funzione può restituire un valore OPPURE niente.
    COSA FA:    `X | None` (3.10+) = Optional[X]; il chiamante deve gestire None.
    ATTENZIONE: Mapping/Sequence/Iterable nei parametri (accetti di più),
                tipi concreti (dict, list) nei valori di ritorno.
    """
    return utenti.get(id)


def imposta_livello(livello: Literal["debug", "info", "error"]) -> str:
    """
    USA QUANDO: un parametro accetta solo alcuni valori stringa/numero precisi.
    COSA FA:    Literal[...]: il type checker segnala valori non ammessi.
    ATTENZIONE: per insiemi più ricchi o con comportamento usa Enum.
    """
    return livello.upper()


class Utente(TypedDict):
    """
    USA QUANDO: dict con chiavi fisse (JSON da API) e vuoi tipizzare ogni chiave.
    COSA FA:    TypedDict: a runtime è un normale dict, il checker conosce le chiavi.
    ATTENZIONE: nessuna validazione a runtime (per quella: Pydantic).
    """
    id: int
    nome: str


class Coordinata(NamedTuple):
    """
    USA QUANDO: tupla immutabile leggera con campi con nome.
    COSA FA:    accesso per nome (c.lat) e per indice/unpacking.
    ATTENZIONE: alternativa moderna: @dataclass(frozen=True).
    """
    lat: float
    lon: float


UserId = NewType("UserId", int)


def carica(uid: UserId) -> str:
    """
    USA QUANDO: due valori hanno lo stesso tipo base ma significato diverso
                (UserId vs OrderId) e non vuoi confonderli.
    COSA FA:    NewType crea un tipo distinto per il checker, costo zero a runtime.
    ATTENZIONE: carica(5) è un errore per mypy, carica(UserId(5)) no.
    """
    return f"utente {uid}"


# =============================================================================
# 2. FUNZIONI E CALLBACK
# =============================================================================
def applica(fn: Callable[[int], str], valori: Iterable[int]) -> list[str]:
    """
    USA QUANDO: un parametro è una funzione (callback, strategia, handler).
    COSA FA:    Callable[[arg1, arg2], ritorno].
    ATTENZIONE: per una coroutine: Callable[[int], Awaitable[str]].
    """
    return [fn(v) for v in valori]


def numeri(n: int) -> Iterator[int]:
    """
    USA QUANDO: annotare un generatore.
    COSA FA:    Iterator[T] (o Generator[YieldT, SendT, ReturnT] se usi send/return).
    ATTENZIONE: per async generator: AsyncIterator[T].
    """
    yield from range(n)


@overload
def parse(x: str) -> int: ...
@overload
def parse(x: bytes) -> str: ...
def parse(x):
    """
    USA QUANDO: il tipo di ritorno dipende dal tipo dell'argomento.
    COSA FA:    @overload dichiara le combinazioni; l'ultima def è l'implementazione.
    ATTENZIONE: le versioni @overload non vengono mai eseguite.
    """
    return int(x) if isinstance(x, str) else x.decode()


# =============================================================================
# 3. GENERICI E CONTRATTI
# =============================================================================
def primo(elementi: Sequence[T]) -> T:
    """
    USA QUANDO: una funzione lavora su qualunque tipo ma l'output ha lo STESSO tipo
                dell'input.                                   -> TypeVar
    COSA FA:    primo([1,2]) è int, primo(["a"]) è str per il checker.
    ATTENZIONE: con Any perderesti l'informazione. Python 3.12+: def primo[T](...).
    """
    return elementi[0]


class Cache(Generic[K, V]):
    """
    USA QUANDO: una classe contenitore riutilizzabile per tipi diversi.  -> Generic
    COSA FA:    Cache[str, int]() accetta solo chiavi str e valori int.
    ATTENZIONE: Python 3.12+: class Cache[K, V]: ...
    """

    def __init__(self) -> None:
        self._d: dict[K, V] = {}

    def set(self, k: K, v: V) -> None:
        self._d[k] = v

    def get(self, k: K) -> V | None:
        return self._d.get(k)


@runtime_checkable
class Salvabile(Protocol):
    """
    USA QUANDO: vuoi un'interfaccia SENZA obbligare all'ereditarietà (duck typing
                verificato dal checker): dipendenze, fake nei test.  -> Protocol
    COSA FA:    qualunque classe con un metodo salva(str) -> None è Salvabile.
    ATTENZIONE: @runtime_checkable permette isinstance ma controlla solo i NOMI
                dei metodi, non le firme.
    """

    def salva(self, dati: str) -> None: ...


def e_lista_di_str(x: list[Any]) -> TypeGuard[list[str]]:
    """
    USA QUANDO: scrivi una funzione di controllo e vuoi che il checker "capisca"
                il tipo dopo l'if.                               -> TypeGuard
    COSA FA:    se restituisce True, x viene trattato come list[str].
    ATTENZIONE: per controlli semplici basta isinstance (narrowing automatico).
    """
    return all(isinstance(v, str) for v in x)


def normalizza(valore: object) -> str:
    """
    USA QUANDO: accetti "qualunque cosa" ma vuoi restare type-safe.
    COSA FA:    `object` obbliga a restringere con isinstance prima di usarlo;
                `Any` disattiva i controlli (evitalo).
    ATTENZIONE: Any si propaga e nasconde bug.
    """
    if isinstance(valore, str):
        return valore.strip()
    return str(valore)


async def esegui(fn: Callable[[], Awaitable[T]]) -> T:
    """
    USA QUANDO: tipizzare funzioni che accettano/restituiscono coroutine.
    COSA FA:    Awaitable[T] per "qualcosa che si può awaitare e restituisce T".
    ATTENZIONE: una funzione `async def f() -> int` ha tipo Callable[[], Coroutine[Any, Any, int]].
    """
    return await fn()


if __name__ == "__main__":
    import asyncio
    print("Optional:", cerca_utente(1, {1: "ann"}), cerca_utente(2, {}))
    print("Literal:", imposta_livello("info"))
    u: Utente = {"id": 1, "nome": "ann"}
    print("TypedDict:", u, "| NamedTuple:", Coordinata(45.4, 9.2).lat)
    print("NewType:", carica(UserId(5)))
    print("Callable:", applica(str, [1, 2]), "| Iterator:", list(numeri(3)))
    print("overload:", parse("42"), parse(b"ok"))
    print("TypeVar:", primo([1, 2]), primo("abc"))
    c: Cache[str, int] = Cache()
    c.set("a", 1)
    print("Generic:", c.get("a"))

    class FileFinto:
        def salva(self, dati: str) -> None:
            pass
    print("Protocol:", isinstance(FileFinto(), Salvabile))
    print("TypeGuard:", e_lista_di_str(["a", "b"]), e_lista_di_str(["a", 1]))
    print("object:", normalizza("  x "), normalizza(3))

    async def f() -> int:
        return 7
    print("Awaitable:", asyncio.run(esegui(f)))
