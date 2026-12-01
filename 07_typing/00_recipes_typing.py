"""
RICETTE TYPING - come annotare i casi tipici
=============================================
Trova il tuo caso nella tabella, vai alla funzione: sotto trovi
USA QUANDO / COSA FA / ATTENZIONE. Demo: `python 07_typing/00_recipes_typing.py`
Le annotazioni le controlla mypy/pyright, NON Python a runtime.

<!-- INDEX -->
INDEX (use case -> function)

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
<!-- /INDEX -->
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
    USE WHEN:   una funzione può restituire un valore OPPURE niente.
    WHAT IT DOES:`X | None` (3.10+) = Optional[X]; il chiamante deve gestire None.
    WATCH OUT:  Mapping/Sequence/Iterable nei parametri (accetti di più),
                tipi concreti (dict, list) nei valori di ritorno.
    """
    return utenti.get(id)


def imposta_livello(livello: Literal["debug", "info", "error"]) -> str:
    """
    USE WHEN:   un parametro accetta solo alcuni valori stringa/numero precisi.
    WHAT IT DOES:Literal[...]: il type checker segnala valori non ammessi.
    WATCH OUT:  per insiemi più ricchi o con comportamento usa Enum.
    """
    return livello.upper()


class Utente(TypedDict):
    """
    USE WHEN:   dict con chiavi fisse (JSON da API) e vuoi tipizzare ogni chiave.
    WHAT IT DOES:TypedDict: a runtime è un normale dict, il checker conosce le chiavi.
    WATCH OUT:  nessuna validazione a runtime (per quella: Pydantic).
    """
    id: int
    nome: str


class Coordinata(NamedTuple):
    """
    USE WHEN:   tupla immutabile leggera con campi con nome.
    WHAT IT DOES:accesso per nome (c.lat) e per indice/unpacking.
    WATCH OUT:  alternativa moderna: @dataclass(frozen=True).
    """
    lat: float
    lon: float


UserId = NewType("UserId", int)


def carica(uid: UserId) -> str:
    """
    USE WHEN:   due valori hanno lo stesso tipo base ma significato diverso
                (UserId vs OrderId) e non vuoi confonderli.
    WHAT IT DOES:NewType crea un tipo distinto per il checker, costo zero a runtime.
    WATCH OUT:  carica(5) è un errore per mypy, carica(UserId(5)) no.
    """
    return f"utente {uid}"


# =============================================================================
# 2. FUNZIONI E CALLBACK
# =============================================================================
def applica(fn: Callable[[int], str], valori: Iterable[int]) -> list[str]:
    """
    USE WHEN:   un parametro è una funzione (callback, strategia, handler).
    WHAT IT DOES:Callable[[arg1, arg2], ritorno].
    WATCH OUT:  per una coroutine: Callable[[int], Awaitable[str]].
    """
    return [fn(v) for v in valori]


def numeri(n: int) -> Iterator[int]:
    """
    USE WHEN:   annotare un generatore.
    WHAT IT DOES:Iterator[T] (o Generator[YieldT, SendT, ReturnT] se usi send/return).
    WATCH OUT:  per async generator: AsyncIterator[T].
    """
    yield from range(n)


@overload
def parse(x: str) -> int: ...
@overload
def parse(x: bytes) -> str: ...
def parse(x):
    """
    USE WHEN:   il tipo di ritorno dipende dal tipo dell'argomento.
    WHAT IT DOES:@overload dichiara le combinazioni; l'ultima def è l'implementazione.
    WATCH OUT:  le versioni @overload non vengono mai eseguite.
    """
    return int(x) if isinstance(x, str) else x.decode()


# =============================================================================
# 3. GENERICI E CONTRATTI
# =============================================================================
def primo(elementi: Sequence[T]) -> T:
    """
    USE WHEN:   una funzione lavora su qualunque tipo ma l'output ha lo STESSO tipo
                dell'input.                                   -> TypeVar
    WHAT IT DOES:primo([1,2]) è int, primo(["a"]) è str per il checker.
    WATCH OUT:  con Any perderesti l'informazione. Python 3.12+: def primo[T](...).
    """
    return elementi[0]


class Cache(Generic[K, V]):
    """
    USE WHEN:   una classe contenitore riutilizzabile per tipi diversi.  -> Generic
    WHAT IT DOES:Cache[str, int]() accetta solo chiavi str e valori int.
    WATCH OUT:  Python 3.12+: class Cache[K, V]: ...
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
    USE WHEN:   vuoi un'interfaccia SENZA obbligare all'ereditarietà (duck typing
                verificato dal checker): dipendenze, fake nei test.  -> Protocol
    WHAT IT DOES:qualunque classe con un metodo salva(str) -> None è Salvabile.
    WATCH OUT:  @runtime_checkable permette isinstance ma controlla solo i NOMI
                dei metodi, non le firme.
    """

    def salva(self, dati: str) -> None: ...


def e_lista_di_str(x: list[Any]) -> TypeGuard[list[str]]:
    """
    USE WHEN:   scrivi una funzione di controllo e vuoi che il checker "capisca"
                il tipo dopo l'if.                               -> TypeGuard
    WHAT IT DOES:se restituisce True, x viene trattato come list[str].
    WATCH OUT:  per controlli semplici basta isinstance (narrowing automatico).
    """
    return all(isinstance(v, str) for v in x)


def normalizza(valore: object) -> str:
    """
    USE WHEN:   accetti "qualunque cosa" ma vuoi restare type-safe.
    WHAT IT DOES:`object` obbliga a restringere con isinstance prima di usarlo;
                `Any` disattiva i controlli (evitalo).
    WATCH OUT:  Any si propaga e nasconde bug.
    """
    if isinstance(valore, str):
        return valore.strip()
    return str(valore)


async def esegui(fn: Callable[[], Awaitable[T]]) -> T:
    """
    USE WHEN:   tipizzare funzioni che accettano/restituiscono coroutine.
    WHAT IT DOES:Awaitable[T] per "qualcosa che si può awaitare e restituisce T".
    WATCH OUT:  una funzione `async def f() -> int` ha tipo Callable[[], Coroutine[Any, Any, int]].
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
