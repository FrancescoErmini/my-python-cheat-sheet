# 09_design_patterns

## Start here: [the basics](00_basics.md)

The core idea through an everyday analogy, the essential operations, the minimal skeleton, a step-by-step walkthrough and the three questions that usually cause confusion.

## Recipes: [`00_recipes_design_patterns.py`](00_recipes_design_patterns.py)

One function per use case. Under each signature: **USE WHEN / WHAT IT DOES / WATCH OUT**.

**1. CREARE OGGETTI**

| Use when… | Function |
|---|---|
| l'implementazione da usare dipende da una stringa di configurazione e non vuoi una catena di if/elif. -> FACTORY + REGISTRY | [`crea_notificatore()`](00_recipes_design_patterns.py#L66) |
| un oggetto ha molti parametri opzionali e vuoi costruirlo passo passo in modo leggibile. -> BUILDER | [`RichiestaBuilder`](00_recipes_design_patterns.py#L87) |

**2. COLLEGARE E SOSTITUIRE COMPONENTI**

| Use when… | Function |
|---|---|
| una classe usa un servizio esterno (DB, API, email) e vuoi poterlo sostituire (test, altro provider). -> DEPENDENCY INJECTION | [`ServizioOrdini`](00_recipes_design_patterns.py#L117) |
| una libreria esterna fa ciò che ti serve ma con un'interfaccia DIVERSA dalla tua. -> ADAPTER | [`PushAdapter`](00_recipes_design_patterns.py#L138) |
| aggiungere comportamento trasversale (log, retry, cache, metriche) senza modificare la classe originale. -> DECORATOR | [`ConLog`](00_recipes_design_patterns.py#L154) |
| un'operazione richiede di coordinare molti sottosistemi e vuoi esporre UN metodo semplice. -> FACADE | [`Facade`](00_recipes_design_patterns.py#L170) |

**3. SCEGLIERE E REAGIRE**

| Use when… | Function |
|---|---|
| lo stesso compito si fa in modi diversi e il modo si sceglie a runtime (algoritmo, canale, prezzo, routing). -> STRATEGY | [`scegli_canale()`](00_recipes_design_patterns.py#L191) |
| quando succede qualcosa (ordine creato) più parti indipendenti devono reagire, senza che chi emette le conosca. -> OBSERVER / PUB-SUB | [`EventBus`](00_recipes_design_patterns.py#L202) |
| un oggetto ha stati con transizioni ammesse (bozza -> pagato -> spedito) e vuoi impedire quelle illegali. -> STATE MACHINE | [`Ordine`](00_recipes_design_patterns.py#L227) |

**4. DATI E ARCHITETTURA**

| Use when… | Function |
|---|---|
| la logica di business non deve sapere DOVE sono salvati i dati (SQL, NoSQL, file, memoria). -> REPOSITORY | [`RepositoryInMemoria`](00_recipes_design_patterns.py#L254) |
| devi decidere DOVE si collegano tutte le dipendenze (main, avvio app). -> COMPOSITION ROOT / HEXAGONAL | [`composition_root()`](00_recipes_design_patterns.py#L273) |

**5. FLUSSI DI ELABORAZIONE**

| Use when… | Function |
|---|---|
| ogni richiesta deve passare per più passi indipendenti (auth, log, rate limit, validazione) prima dell'handler. -> MIDDLEWARE / CHAIN OF RESPONSIBILITY | [`catena_middleware()`](00_recipes_design_patterns.py#L292) |
| azioni da mettere in coda, registrare, ripetere o ANNULLARE (undo). -> COMMAND | [`Comando`](00_recipes_design_patterns.py#L305) |

## Deep dives

Theory plus code in three levels: L1 basic, L2 variant, L3 production.

| File | Topic |
|---|---|
| [`01_adapter_strategy_factory.py`](deep_dives/01_adapter_strategy_factory.py) | Adapter, Strategy, Factory, DI |
| [`02_adapter_vs_decorator.py`](deep_dives/02_adapter_vs_decorator.py) | Adapter vs Decorator |
| [`03_dependency_injection_testing.py`](deep_dives/03_dependency_injection_testing.py) | Dependency Injection and testing with fakes |
| [`04_plugin_registry.py`](deep_dives/04_plugin_registry.py) | Registry / plugin architecture |
| [`05_repository_vs_dao.py`](deep_dives/05_repository_vs_dao.py) | Repository vs DAO |
| [`06_hexagonal_ports_adapters.py`](deep_dives/06_hexagonal_ports_adapters.py) | Hexagonal architecture (ports and adapters) |
