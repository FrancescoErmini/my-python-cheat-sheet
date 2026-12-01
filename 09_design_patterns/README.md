# 09_design_patterns

Apri la ricetta, trova il tuo caso d'uso, clicca la funzione: sotto la firma ci sono **USA QUANDO / COSA FA / ATTENZIONE**. Ogni file gira da solo con `python <file>`.

## 👉 Parti da qui: [il caso base](00_caso_base.md)

L'idea con un esempio di tutti i giorni, le operazioni essenziali, lo scheletro che si ripete sempre, cosa succede passo per passo e le 3 domande che confondono.

## Ricette: [`00_ricette_pattern.py`](00_ricette_pattern.py)

**1. CREARE OGGETTI**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| l'implementazione da usare dipende da una stringa di configurazione e non vuoi una catena di if/elif. -> FACTORY + REGISTRY | [`crea_notificatore()`](00_ricette_pattern.py#L66) |
| un oggetto ha molti parametri opzionali e vuoi costruirlo passo passo in modo leggibile. -> BUILDER | [`RichiestaBuilder`](00_ricette_pattern.py#L87) |

**2. COLLEGARE E SOSTITUIRE COMPONENTI**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| una classe usa un servizio esterno (DB, API, email) e vuoi poterlo sostituire (test, altro provider). -> DEPENDENCY INJECTION | [`ServizioOrdini`](00_ricette_pattern.py#L117) |
| una libreria esterna fa ciò che ti serve ma con un'interfaccia DIVERSA dalla tua. -> ADAPTER | [`PushAdapter`](00_ricette_pattern.py#L138) |
| aggiungere comportamento trasversale (log, retry, cache, metriche) senza modificare la classe originale. -> DECORATOR | [`ConLog`](00_ricette_pattern.py#L154) |
| un'operazione richiede di coordinare molti sottosistemi e vuoi esporre UN metodo semplice. -> FACADE | [`Facade`](00_ricette_pattern.py#L170) |

**3. SCEGLIERE E REAGIRE**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| lo stesso compito si fa in modi diversi e il modo si sceglie a runtime (algoritmo, canale, prezzo, routing). -> STRATEGY | [`scegli_canale()`](00_ricette_pattern.py#L191) |
| quando succede qualcosa (ordine creato) più parti indipendenti devono reagire, senza che chi emette le conosca. -> OBSERVER / PUB-SUB | [`EventBus`](00_ricette_pattern.py#L202) |
| un oggetto ha stati con transizioni ammesse (bozza -> pagato -> spedito) e vuoi impedire quelle illegali. -> STATE MACHINE | [`Ordine`](00_ricette_pattern.py#L227) |

**4. DATI E ARCHITETTURA**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| la logica di business non deve sapere DOVE sono salvati i dati (SQL, NoSQL, file, memoria). -> REPOSITORY | [`RepositoryInMemoria`](00_ricette_pattern.py#L254) |
| devi decidere DOVE si collegano tutte le dipendenze (main, avvio app). -> COMPOSITION ROOT / HEXAGONAL | [`composition_root()`](00_ricette_pattern.py#L273) |

**5. FLUSSI DI ELABORAZIONE**

| Caso d'uso: usa quando… | Funzione |
|---|---|
| ogni richiesta deve passare per più passi indipendenti (auth, log, rate limit, validazione) prima dell'handler. -> MIDDLEWARE / CHAIN OF RESPONSIBILITY | [`catena_middleware()`](00_ricette_pattern.py#L292) |
| azioni da mettere in coda, registrare, ripetere o ANNULLARE (undo). -> COMMAND | [`Comando`](00_ricette_pattern.py#L305) |

## Approfondimenti (cartella approfondimenti/: teoria + livelli L1/L2/L3)

| File | Argomento | Domanda colloquio |
|---|---|---|
| [`01_adapter_strategy_factory.py`](approfondimenti/01_adapter_strategy_factory.py) | Adapter, Strategy, Factory, DI | Q04 |
| [`02_adapter_vs_decorator.py`](approfondimenti/02_adapter_vs_decorator.py) | Adapter vs Decorator | Q18 |
| [`03_dependency_injection_testing.py`](approfondimenti/03_dependency_injection_testing.py) | Dependency Injection and testing with fakes | Q06 |
| [`04_plugin_registry.py`](approfondimenti/04_plugin_registry.py) | Registry / plugin architecture | Q25 |
| [`05_repository_vs_dao.py`](approfondimenti/05_repository_vs_dao.py) | Repository vs DAO | Q35 |
| [`06_hexagonal_ports_adapters.py`](approfondimenti/06_hexagonal_ports_adapters.py) | Hexagonal architecture (ports and adapters) | Q36 |
