# 08_oop

## Start here: [the basics](00_basics.md)

The core idea through an everyday analogy, the essential operations, the minimal skeleton, a step-by-step walkthrough and the three questions that usually cause confusion.

## Recipes: [`00_recipes_oop.py`](00_recipes_oop.py)

One function per use case. Under each signature: **USE WHEN / WHAT IT DOES / WATCH OUT**.

**1. MODELLING DATA**

| Use when… | Function |
|---|---|
| a class mostly exists to hold data. -> @dataclass | [`Product`](00_recipes_oop.py#L46) |
| immutable data to use as dict keys or in sets. -> frozen=True | [`Point`](00_recipes_oop.py#L63) |
| a value can only be one of a fixed set (states, roles). -> Enum | [`Status`](00_recipes_oop.py#L73) |
| millions of small objects and you want less memory. -> slots=True | [`Measurement`](00_recipes_oop.py#L84) |

**2. METHODS AND ATTRIBUTES**

| Use when… | Function |
|---|---|
| choosing between an instance method, @classmethod, @staticmethod and @property. | [`Account`](00_recipes_oop.py#L97) |
| objects to compare/sort (sorted, <, ==) or print nicely. | [`Version`](00_recipes_oop.py#L140) |
| your class should behave like a container (len, for, in, []). | [`Cart`](00_recipes_oop.py#L164) |

**3. INHERITANCE AND COMPOSITION**

| Use when… | Function |
|---|---|
| several classes share a fixed outline and only some steps change; you want to PREVENT instantiating incomplete classes. -> ABC + template method | [`Exporter`](00_recipes_oop.py#L193) |
| a class "uses" others (has-a catalogue, has-an exporter) instead of "being" one of them. -> COMPOSITION | [`Shop`](00_recipes_oop.py#L219) |
| a small reusable behaviour to add to several unrelated classes. -> MIXIN | [`LoggingMixin`](00_recipes_oop.py#L242) |

**4. CLASSIC PITFALLS**

| Use when… | Function |
|---|---|
| you need to modify a copy of a nested structure without touching the original. -> copy.deepcopy | [`safe_copy()`](00_recipes_oop.py#L262) |
| an optional parameter is a list/dict. -> default None | [`add_message()`](00_recipes_oop.py#L273) |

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
