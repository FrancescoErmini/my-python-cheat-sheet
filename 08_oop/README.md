# 08_oop

## Start here: [the basics](00_basics.md)

The core idea through an everyday analogy, the essential operations, the minimal skeleton, a step-by-step walkthrough and the three questions that usually cause confusion.

## Recipes: [`00_recipes_oop.py`](00_recipes_oop.py)

One function per use case. Under each signature: **USE WHEN / WHAT IT DOES / WATCH OUT**.

**1. MODELLARE DATI**

| Use when… | Function |
|---|---|
| una classe serve soprattutto a contenere dati. -> @dataclass | [`Prodotto`](00_recipes_oop.py#L46) |
| dati immutabili da usare come chiavi di dict o in set. -> frozen=True | [`Punto`](00_recipes_oop.py#L63) |
| un valore può essere solo uno di un insieme fisso (stati, ruoli). -> Enum | [`Stato`](00_recipes_oop.py#L73) |
| milioni di piccoli oggetti e vuoi meno memoria. -> slots=True | [`Misura`](00_recipes_oop.py#L84) |

**2. METODI E ATTRIBUTI**

| Use when… | Function |
|---|---|
| devi scegliere tra metodo di istanza, @classmethod, @staticmethod e @property. | [`Conto`](00_recipes_oop.py#L97) |
| oggetti da confrontare/ordinare (sorted, <, ==) o stampare bene. | [`Versione`](00_recipes_oop.py#L140) |
| la tua classe deve comportarsi come un contenitore (len, for, in, []). | [`Carrello`](00_recipes_oop.py#L164) |

**3. EREDITARIETÀ E COMPOSIZIONE**

| Use when… | Function |
|---|---|
| più classi condividono uno schema fisso e solo alcuni passi cambiano; vuoi IMPEDIRE di istanziare classi incomplete. -> ABC + template method | [`Esportatore`](00_recipes_oop.py#L193) |
| una classe "usa" altre (ha-un catalogo, ha-un esportatore) invece di "essere" una di loro. -> COMPOSIZIONE | [`Negozio`](00_recipes_oop.py#L219) |
| un piccolo comportamento riutilizzabile da aggiungere a più classi diverse. -> MIXIN | [`ConLogMixin`](00_recipes_oop.py#L242) |

**4. TRAPPOLE CLASSICHE**

| Use when… | Function |
|---|---|
| devi modificare una copia di una struttura annidata senza toccare l'originale. -> copy.deepcopy | [`copia_sicura()`](00_recipes_oop.py#L262) |
| un parametro opzionale è una lista/dict. -> default None | [`aggiungi_messaggio()`](00_recipes_oop.py#L273) |

## Deep dives

Theory plus code in three levels: L1 basic, L2 variant, L3 production.

| File | Topic |
|---|---|
| [`01_instance_class_static_methods.py`](deep_dives/01_instance_class_static_methods.py) | instance, class, static methods, property |
| [`02_dataclass_vs_pydantic.py`](deep_dives/02_dataclass_vs_pydantic.py) | dataclass vs Pydantic |
| [`03_mutable_default_arguments.py`](deep_dives/03_mutable_default_arguments.py) | mutable default arguments, late binding |
| [`04_copy_shallow_vs_deep.py`](deep_dives/04_copy_shallow_vs_deep.py) | shallow vs deep copy |
| [`05_composition_vs_inheritance.py`](deep_dives/05_composition_vs_inheritance.py) | composition vs inheritance, mixins |
| [`06_solid_principles.py`](deep_dives/06_solid_principles.py) | SOLID principles |
