# 07_typing

## Start here: [the basics](00_basics.md)

The core idea through an everyday analogy, the essential operations, the minimal skeleton, a step-by-step walkthrough and the three questions that usually cause confusion.

## Recipes: [`00_recipes_typing.py`](00_recipes_typing.py)

One function per use case. Under each signature: **USE WHEN / WHAT IT DOES / WATCH OUT**.

**1. BASICS**

| Use when… | Function |
|---|---|
| a function may return a value OR nothing. | [`find_user()`](00_recipes_typing.py#L47) |
| a parameter only accepts a few specific string/number values. | [`set_level()`](00_recipes_typing.py#L57) |
| a dict with fixed keys (JSON from an API) and you want to type each key. | [`User`](00_recipes_typing.py#L66) |
| a lightweight immutable tuple with named fields. | [`Coordinate`](00_recipes_typing.py#L76) |
| two values share a base type but mean different things (UserId vs OrderId) and you don't want to mix them up. | [`load()`](00_recipes_typing.py#L89) |

**2. FUNCTIONS AND CALLBACKS**

| Use when… | Function |
|---|---|
| a parameter is a function (callback, strategy, handler). | [`apply()`](00_recipes_typing.py#L102) |
| annotating a generator. | [`numbers()`](00_recipes_typing.py#L111) |
| the return type depends on the argument's type. | [`parse()`](00_recipes_typing.py#L124) |

**3. GENERICS AND CONTRACTS**

| Use when… | Function |
|---|---|
| a function works on any type but the output has the SAME type as the input. -> TypeVar | [`first()`](00_recipes_typing.py#L136) |
| a reusable container class for different types. -> Generic | [`Cache`](00_recipes_typing.py#L146) |
| you want an interface WITHOUT forcing inheritance (duck typing checked by the type checker): dependencies, fakes in tests. -> Protocol | [`Saveable`](00_recipes_typing.py#L164) |
| you write a check function and want the checker to "understand" the type after the if. -> TypeGuard | [`is_list_of_str()`](00_recipes_typing.py#L176) |
| you accept "anything" but want to stay type-safe. | [`normalize()`](00_recipes_typing.py#L186) |
| typing functions that accept/return coroutines. | [`async run()`](00_recipes_typing.py#L198) |

## Deep dives

Theory plus code in three levels: L1 basic, L2 variant, L3 production.

| File | Topic |
|---|---|
| [`01_any_vs_object_narrowing.py`](deep_dives/01_any_vs_object_narrowing.py) | Any vs object, narrowing, TypeGuard |
| [`02_generics_typevar.py`](deep_dives/02_generics_typevar.py) | Generic and TypeVar |
| [`03_abc_vs_protocol.py`](deep_dives/03_abc_vs_protocol.py) | ABC vs Protocol |
