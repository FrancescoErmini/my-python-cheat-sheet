# 07_typing

## Start here: [the basics](00_basics.md)

The core idea through an everyday analogy, the essential operations, the minimal skeleton, a step-by-step walkthrough and the three questions that usually cause confusion.

## Recipes: [`00_recipes_typing.py`](00_recipes_typing.py)

One function per use case. Under each signature: **USE WHEN / WHAT IT DOES / WATCH OUT**.

**1. BASI**

| Use when… | Function |
|---|---|
| una funzione può restituire un valore OPPURE niente. | [`cerca_utente()`](00_recipes_typing.py#L47) |
| un parametro accetta solo alcuni valori stringa/numero precisi. | [`imposta_livello()`](00_recipes_typing.py#L57) |
| dict con chiavi fisse (JSON da API) e vuoi tipizzare ogni chiave. | [`Utente`](00_recipes_typing.py#L66) |
| tupla immutabile leggera con campi con nome. | [`Coordinata`](00_recipes_typing.py#L76) |
| due valori hanno lo stesso tipo base ma significato diverso (UserId vs OrderId) e non vuoi confonderli. | [`carica()`](00_recipes_typing.py#L89) |

**2. FUNZIONI E CALLBACK**

| Use when… | Function |
|---|---|
| un parametro è una funzione (callback, strategia, handler). | [`applica()`](00_recipes_typing.py#L102) |
| annotare un generatore. | [`numeri()`](00_recipes_typing.py#L111) |
| il tipo di ritorno dipende dal tipo dell'argomento. | [`parse()`](00_recipes_typing.py#L124) |

**3. GENERICI E CONTRATTI**

| Use when… | Function |
|---|---|
| una funzione lavora su qualunque tipo ma l'output ha lo STESSO tipo dell'input. -> TypeVar | [`primo()`](00_recipes_typing.py#L136) |
| una classe contenitore riutilizzabile per tipi diversi. -> Generic | [`Cache`](00_recipes_typing.py#L146) |
| vuoi un'interfaccia SENZA obbligare all'ereditarietà (duck typing verificato dal checker): dipendenze, fake nei test. -> Protocol | [`Salvabile`](00_recipes_typing.py#L164) |
| scrivi una funzione di controllo e vuoi che il checker "capisca" il tipo dopo l'if. -> TypeGuard | [`e_lista_di_str()`](00_recipes_typing.py#L176) |
| accetti "qualunque cosa" ma vuoi restare type-safe. | [`normalizza()`](00_recipes_typing.py#L186) |
| tipizzare funzioni che accettano/restituiscono coroutine. | [`async esegui()`](00_recipes_typing.py#L198) |

## Deep dives

Theory plus code in three levels: L1 basic, L2 variant, L3 production.

| File | Topic |
|---|---|
| [`01_any_vs_object_narrowing.py`](deep_dives/01_any_vs_object_narrowing.py) | Any vs object, narrowing, TypeGuard |
| [`02_generics_typevar.py`](deep_dives/02_generics_typevar.py) | Generic and TypeVar |
| [`03_abc_vs_protocol.py`](deep_dives/03_abc_vs_protocol.py) | ABC vs Protocol |
