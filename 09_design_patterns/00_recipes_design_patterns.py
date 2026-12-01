"""
RICETTE DESIGN PATTERN - quale pattern per quale problema
==========================================================
Trova il tuo caso nella tabella, vai alla classe/funzione: sotto trovi
USA QUANDO / COSA FA / ATTENZIONE. Demo: `python 09_design_patterns/00_recipes_design_patterns.py`

Esempio unico per tutto il file: un servizio che invia notifiche.

<!-- INDEX -->
INDEX (use case -> function)

1. CREARE OGGETTI

  - crea_notificatore()                    l'implementazione da usare dipende da una stringa di configurazione e non vuoi una catena di if/elif. -> FACTORY + REGISTRY
  - RichiestaBuilder                       un oggetto ha molti parametri opzionali e vuoi costruirlo passo passo in modo leggibile. -> BUILDER

2. COLLEGARE E SOSTITUIRE COMPONENTI

  - ServizioOrdini                         una classe usa un servizio esterno (DB, API, email) e vuoi poterlo sostituire (test, altro provider). -> DEPENDENCY INJECTION
  - PushAdapter                            una libreria esterna fa ciò che ti serve ma con un'interfaccia DIVERSA dalla tua. -> ADAPTER
  - ConLog                                 aggiungere comportamento trasversale (log, retry, cache, metriche) senza modificare la classe originale. -> DECORATOR
  - Facade                                 un'operazione richiede di coordinare molti sottosistemi e vuoi esporre UN metodo semplice. -> FACADE

3. SCEGLIERE E REAGIRE

  - scegli_canale()                        lo stesso compito si fa in modi diversi e il modo si sceglie a runtime (algoritmo, canale, prezzo, routing). -> STRATEGY
  - EventBus                               quando succede qualcosa (ordine creato) più parti indipendenti devono reagire, senza che chi emette le conosca. -> OBSERVER / PUB-SUB
  - Ordine                                 un oggetto ha stati con transizioni ammesse (bozza -> pagato -> spedito) e vuoi impedire quelle illegali. -> STATE MACHINE

4. DATI E ARCHITETTURA

  - RepositoryInMemoria                    la logica di business non deve sapere DOVE sono salvati i dati (SQL, NoSQL, file, memoria). -> REPOSITORY
  - composition_root()                     devi decidere DOVE si collegano tutte le dipendenze (main, avvio app). -> COMPOSITION ROOT / HEXAGONAL

5. FLUSSI DI ELABORAZIONE

  - catena_middleware()                    ogni richiesta deve passare per più passi indipendenti (auth, log, rate limit, validazione) prima dell'handler. -> MIDDLEWARE / CHAIN OF RESPONSIBILITY
  - Comando                                azioni da mettere in coda, registrare, ripetere o ANNULLARE (undo). -> COMMAND
<!-- /INDEX -->
"""
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Protocol


class Notificatore(Protocol):
    def invia(self, a: str, testo: str) -> str: ...


class Email:
    def invia(self, a: str, testo: str) -> str:
        return f"email a {a}: {testo}"


class Sms:
    def invia(self, a: str, testo: str) -> str:
        return f"sms a {a}: {testo[:20]}"


# =============================================================================
# 1. CREARE OGGETTI
# =============================================================================
REGISTRO: dict[str, Callable[[], Notificatore]] = {"email": Email, "sms": Sms}


def crea_notificatore(tipo: str) -> Notificatore:
    """
    USE WHEN:   l'implementazione da usare dipende da una stringa di configurazione
                e non vuoi una catena di if/elif.               -> FACTORY + REGISTRY
    WHAT IT DOES:dict nome -> classe; aggiungere un tipo = una riga nel registro.
    WATCH OUT:  errore chiaro se il nome non esiste.
    """
    try:
        return REGISTRO[tipo]()
    except KeyError:
        raise ValueError(f"tipo sconosciuto {tipo!r}, disponibili {sorted(REGISTRO)}") from None


@dataclass
class Richiesta:
    url: str
    metodo: str = "GET"
    header: dict = field(default_factory=dict)
    timeout: float = 10.0


class RichiestaBuilder:
    """
    USE WHEN:   un oggetto ha molti parametri opzionali e vuoi costruirlo passo passo
                in modo leggibile.                                 -> BUILDER
    WHAT IT DOES:metodi che restituiscono self (fluent interface) e build() finale.
    WATCH OUT:  in Python spesso bastano argomenti keyword con default o una dataclass.
    """

    def __init__(self, url: str) -> None:
        self._r = Richiesta(url)

    def post(self) -> "RichiestaBuilder":
        self._r.metodo = "POST"
        return self

    def con_header(self, k: str, v: str) -> "RichiestaBuilder":
        self._r.header[k] = v
        return self

    def con_timeout(self, s: float) -> "RichiestaBuilder":
        self._r.timeout = s
        return self

    def build(self) -> Richiesta:
        return self._r


# =============================================================================
# 2. COLLEGARE E SOSTITUIRE COMPONENTI
# =============================================================================
class ServizioOrdini:
    """
    USE WHEN:   una classe usa un servizio esterno (DB, API, email) e vuoi poterlo
                sostituire (test, altro provider).          -> DEPENDENCY INJECTION
    WHAT IT DOES:riceve la dipendenza nel costruttore, tipizzata con un Protocol.
    WATCH OUT:  non creare la dipendenza dentro la classe (self.x = Email()):
                viola la Dependency Inversion e rende impossibili i test.
    """

    def __init__(self, notificatore: Notificatore) -> None:
        self.notificatore = notificatore

    def conferma(self, cliente: str, ordine: int) -> str:
        return self.notificatore.invia(cliente, f"ordine {ordine} confermato")


class LibreriaPushEsterna:
    def send_push(self, device_token: str, payload: dict) -> dict:
        return {"status": "delivered", "to": device_token, "body": payload["body"]}


class PushAdapter:
    """
    USE WHEN:   una libreria esterna fa ciò che ti serve ma con un'interfaccia
                DIVERSA dalla tua.                                     -> ADAPTER
    WHAT IT DOES:implementa la tua interfaccia (invia) traducendo verso la loro (send_push).
    WATCH OUT:  l'adapter cambia l'interfaccia; il decorator la mantiene.
    """

    def __init__(self, lib: LibreriaPushEsterna) -> None:
        self.lib = lib

    def invia(self, a: str, testo: str) -> str:
        r = self.lib.send_push(a, {"body": testo})
        return f"push {r['status']} a {r['to']}"


class ConLog:
    """
    USE WHEN:   aggiungere comportamento trasversale (log, retry, cache, metriche)
                senza modificare la classe originale.              -> DECORATOR
    WHAT IT DOES:avvolge un oggetto con la STESSA interfaccia e delega; si possono impilare.
    WATCH OUT:  diverso dalla sintassi @decoratore di Python (che però è la stessa idea).
    """

    def __init__(self, interno: Notificatore) -> None:
        self.interno, self.log = interno, []

    def invia(self, a: str, testo: str) -> str:
        self.log.append(f"invio a {a}")
        return self.interno.invia(a, testo)


class Facade:
    """
    USE WHEN:   un'operazione richiede di coordinare molti sottosistemi e vuoi
                esporre UN metodo semplice.                          -> FACADE
    WHAT IT DOES:un oggetto con metodi di alto livello che orchestra gli altri.
    WATCH OUT:  non deve diventare una "god class": solo orchestrazione.
    """

    def __init__(self, magazzino: dict, notificatore: Notificatore) -> None:
        self.magazzino, self.notificatore = magazzino, notificatore

    def acquista(self, cliente: str, articolo: str) -> str:
        if self.magazzino.get(articolo, 0) < 1:
            return "esaurito"
        self.magazzino[articolo] -= 1
        return self.notificatore.invia(cliente, f"hai comprato {articolo}")


# =============================================================================
# 3. SCEGLIERE E REAGIRE
# =============================================================================
def scegli_canale(priorita: str) -> Notificatore:
    """
    USE WHEN:   lo stesso compito si fa in modi diversi e il modo si sceglie a
                runtime (algoritmo, canale, prezzo, routing).       -> STRATEGY
    WHAT IT DOES:mappa condizione -> implementazione; in Python le strategie possono
                essere semplici funzioni passate come argomento.
    WATCH OUT:  aggiungere una strategia non deve richiedere modifiche al chiamante.
    """
    return {"alta": Sms(), "normale": Email()}[priorita]


class EventBus:
    """
    USE WHEN:   quando succede qualcosa (ordine creato) più parti indipendenti devono
                reagire, senza che chi emette le conosca.     -> OBSERVER / PUB-SUB
    WHAT IT DOES:subscribe(evento, handler) registra; publish(evento, dati) chiama tutti.
    WATCH OUT:  un handler che solleva non deve bloccare gli altri (qui gli errori
                vengono raccolti).
    """

    def __init__(self) -> None:
        self.handler: dict[str, list[Callable]] = {}

    def subscribe(self, evento: str, fn: Callable) -> None:
        self.handler.setdefault(evento, []).append(fn)

    def publish(self, evento: str, dati) -> list:
        risultati = []
        for fn in self.handler.get(evento, []):
            try:
                risultati.append(fn(dati))
            except Exception as e:
                risultati.append(e)
        return risultati


class Ordine:
    """
    USE WHEN:   un oggetto ha stati con transizioni ammesse (bozza -> pagato ->
                spedito) e vuoi impedire quelle illegali.     -> STATE MACHINE
    WHAT IT DOES:tabella delle transizioni consentite; vai() controlla e cambia stato.
    WATCH OUT:  tieni la tabella in un unico posto, non if sparsi nel codice.
    """
    TRANSIZIONI = {"bozza": {"pagato", "annullato"}, "pagato": {"spedito", "rimborsato"},
                   "spedito": set(), "annullato": set(), "rimborsato": set()}

    def __init__(self) -> None:
        self.stato = "bozza"

    def vai(self, nuovo: str) -> None:
        if nuovo not in self.TRANSIZIONI[self.stato]:
            raise ValueError(f"transizione non ammessa: {self.stato} -> {nuovo}")
        self.stato = nuovo


# =============================================================================
# 4. DATI E ARCHITETTURA
# =============================================================================
class RepositoryOrdini(Protocol):
    def salva(self, id: int, dati: dict) -> None: ...
    def trova(self, id: int) -> dict | None: ...


class RepositoryInMemoria:
    """
    USE WHEN:   la logica di business non deve sapere DOVE sono salvati i dati
                (SQL, NoSQL, file, memoria).                    -> REPOSITORY
    WHAT IT DOES:interfaccia orientata al dominio (salva/trova); l'implementazione
                in memoria serve per i test, quella SQL per la produzione.
    WATCH OUT:  Repository parla di dominio; DAO parla di tabelle/righe.
    """

    def __init__(self) -> None:
        self._dati: dict[int, dict] = {}

    def salva(self, id: int, dati: dict) -> None:
        self._dati[id] = dati

    def trova(self, id: int) -> dict | None:
        return self._dati.get(id)


def composition_root(config: dict) -> ServizioOrdini:
    """
    USE WHEN:   devi decidere DOVE si collegano tutte le dipendenze (main, avvio app).
                                                     -> COMPOSITION ROOT / HEXAGONAL
    WHAT IT DOES:un unico punto crea gli adapter concreti dalla config e li inietta nel core.
    WATCH OUT:  il core (logica) non importa mai librerie di infrastruttura;
                le dipendenze puntano verso l'interno.
    """
    notificatore = ConLog(crea_notificatore(config["canale"]))
    return ServizioOrdini(notificatore)


# =============================================================================
# 5. FLUSSI DI ELABORAZIONE
# =============================================================================
Handler = Callable[[dict], dict]
Middleware = Callable[[dict, Handler], dict]


def catena_middleware(handler: Handler, *middleware: Middleware) -> Handler:
    """
    USE WHEN:   ogni richiesta deve passare per più passi indipendenti (auth, log,
                rate limit, validazione) prima dell'handler.  -> MIDDLEWARE / CHAIN OF RESPONSIBILITY
    WHAT IT DOES:avvolge l'handler con i middleware: ognuno riceve (richiesta, prossimo)
                e può modificare, fermare o passare avanti.
    WATCH OUT:  l'ordine conta: il primo della lista è il più esterno.
    """
    for mw in reversed(middleware):
        handler = (lambda m, h: lambda req: m(req, h))(mw, handler)
    return handler


class Comando:
    """
    USE WHEN:   azioni da mettere in coda, registrare, ripetere o ANNULLARE (undo).
                                                                     -> COMMAND
    WHAT IT DOES:ogni azione è un oggetto con esegui() e annulla(); una pila tiene la storia.
    WATCH OUT:  annulla() deve riportare esattamente allo stato precedente.
    """

    def __init__(self, saldo: dict, importo: int) -> None:
        self.saldo, self.importo = saldo, importo

    def esegui(self) -> None:
        self.saldo["valore"] += self.importo

    def annulla(self) -> None:
        self.saldo["valore"] -= self.importo


# =============================================================================
# DEMO
# =============================================================================
if __name__ == "__main__":
    print("Factory:", crea_notificatore("sms").invia("ann", "ciao"))
    print("Builder:", RichiestaBuilder("https://x").post().con_header("Auth", "t").con_timeout(3).build())
    print("DI:", ServizioOrdini(Email()).conferma("ann", 7))
    print("Adapter:", PushAdapter(LibreriaPushEsterna()).invia("device-1", "ciao"))
    d = ConLog(Email())
    d.invia("bob", "x")
    print("Decorator log:", d.log)
    print("Facade:", Facade({"libro": 1}, Sms()).acquista("ann", "libro"))
    print("Strategy:", scegli_canale("alta").invia("ann", "urgente"))
    bus = EventBus()
    bus.subscribe("ordine_creato", lambda o: f"email per {o}")
    bus.subscribe("ordine_creato", lambda o: 1 / 0)
    bus.subscribe("ordine_creato", lambda o: f"magazzino aggiornato per {o}")
    print("Observer:", bus.publish("ordine_creato", 42))
    o = Ordine()
    o.vai("pagato")
    try:
        o.vai("bozza")
    except ValueError as e:
        print("State machine:", e)
    repo = RepositoryInMemoria()
    repo.salva(1, {"totale": 10})
    print("Repository:", repo.trova(1))
    print("Composition root:", composition_root({"canale": "email"}).conferma("zoe", 3))

    def auth(req, prossimo):
        if not req.get("token"):
            return {"status": 401}
        return prossimo(req)

    def log(req, prossimo):
        risposta = prossimo(req)
        return {**risposta, "log": f"{req['path']} -> {risposta['status']}"}
    app = catena_middleware(lambda req: {"status": 200}, log, auth)
    print("Middleware:", app({"path": "/a", "token": "t"}), app({"path": "/b"}))
    conto, storia = {"valore": 0}, []
    for imp in (10, 5):
        cmd = Comando(conto, imp)
        cmd.esegui()
        storia.append(cmd)
    storia.pop().annulla()
    print("Command con undo:", conto)
