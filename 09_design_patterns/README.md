# 09_design_patterns

## Start here: [the basics](00_basics.md)

The core idea through an everyday analogy, the essential operations, the minimal skeleton, a step-by-step walkthrough and the three questions that usually cause confusion.

## Recipes: [`00_recipes_design_patterns.py`](00_recipes_design_patterns.py)

One function per use case. Under each signature: **USE WHEN / WHAT IT DOES / WATCH OUT**.

**1. CREATING OBJECTS**

| Use when… | Function |
|---|---|
| the implementation to use depends on a configuration string and you don't want an if/elif chain. -> FACTORY + REGISTRY | [`create_notifier()`](00_recipes_design_patterns.py#L66) |
| an object has many optional parameters and you want to build it step by step, readably. -> BUILDER | [`RequestBuilder`](00_recipes_design_patterns.py#L87) |

**2. CONNECTING AND SWAPPING COMPONENTS**

| Use when… | Function |
|---|---|
| a class uses an external service (DB, API, email) and you want to be able to swap it (tests, another provider). -> DEPENDENCY INJECTION | [`OrderService`](00_recipes_design_patterns.py#L117) |
| an external library does what you need but with a DIFFERENT interface from yours. -> ADAPTER | [`PushAdapter`](00_recipes_design_patterns.py#L138) |
| adding cross-cutting behaviour (logging, retry, cache, metrics) without changing the original class. -> DECORATOR | [`WithLogging`](00_recipes_design_patterns.py#L154) |
| an operation requires coordinating many subsystems and you want to expose ONE simple method. -> FACADE | [`ShopFacade`](00_recipes_design_patterns.py#L170) |

**3. CHOOSING AND REACTING**

| Use when… | Function |
|---|---|
| the same task can be done in different ways and the way is chosen at runtime (algorithm, channel, pricing, routing). -> STRATEGY | [`choose_channel()`](00_recipes_design_patterns.py#L191) |
| when something happens (order created) several independent parts must react, without the emitter knowing about them. -> OBSERVER / PUB-SUB | [`EventBus`](00_recipes_design_patterns.py#L202) |
| an object has states with allowed transitions (draft -> paid -> shipped) and you want to forbid illegal ones. -> STATE MACHINE | [`Order`](00_recipes_design_patterns.py#L227) |

**4. DATA AND ARCHITECTURE**

| Use when… | Function |
|---|---|
| business logic must not know WHERE data is stored (SQL, NoSQL, files, memory). -> REPOSITORY | [`InMemoryRepository`](00_recipes_design_patterns.py#L254) |
| you need to decide WHERE all dependencies are wired (main, app start-up). -> COMPOSITION ROOT / HEXAGONAL | [`composition_root()`](00_recipes_design_patterns.py#L273) |

**5. PROCESSING FLOWS**

| Use when… | Function |
|---|---|
| every request must go through several independent steps (auth, logging, rate limiting, validation) before the handler. -> MIDDLEWARE / CHAIN OF RESPONSIBILITY | [`middleware_chain()`](00_recipes_design_patterns.py#L292) |
| actions to queue, record, replay or UNDO. -> COMMAND | [`Command`](00_recipes_design_patterns.py#L305) |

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
