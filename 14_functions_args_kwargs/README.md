# 14_functions_args_kwargs

## Start here: [the basics](00_basics.md)

The core idea through an everyday analogy, the essential operations, the minimal skeleton, a step-by-step walkthrough and the three questions that usually cause confusion.

## Recipes: [`00_recipes_functions.py`](00_recipes_functions.py)

One function per use case. Under each signature: **USE WHEN / WHAT IT DOES / WATCH OUT**.

**1. COLLECTING ARGUMENTS**

| Use when… | Function |
|---|---|
| the function should accept "as many arguments as you like" of the same kind. | [`total()`](00_recipes_functions.py#L47) |
| besides the required fields you want to accept free-form named options. | [`create_user()`](00_recipes_functions.py#L56) |
| mixing a fixed parameter, a variable number of values and an option (like print). | [`log()`](00_recipes_functions.py#L66) |

**2. UNPACKING AT CALL TIME**

| Use when… | Function |
|---|---|
| you already have the arguments in a list/tuple and/or a dict (config, JSON, CSV row). | [`unpack_list_and_dict()`](00_recipes_functions.py#L78) |
| merging configurations (defaults + overrides) or concatenating sequences. | [`merge_dicts_and_lists()`](00_recipes_functions.py#L91) |

**3. CONTROLLING HOW A FUNCTION IS CALLED**

| Use when… | Function |
|---|---|
| parameters that are easy to mix up, or boolean flags: you want to FORCE callers to name them. | [`transfer()`](00_recipes_functions.py#L107) |
| the parameter names mean nothing to callers and you want to be free to rename them. | [`distance()`](00_recipes_functions.py#L116) |
| a parameter has a list/dict/set as its default. | [`mutable_default()`](00_recipes_functions.py#L125) |

**4. FORWARDING ARGUMENTS (wrappers, subclasses, callbacks)**

| Use when… | Function |
|---|---|
| writing a wrapper/decorator that must work with ANY signature. | [`forward()`](00_recipes_functions.py#L140) |
| a subclass adds a parameter and must pass the rest to its parent. | [`Child`](00_recipes_functions.py#L158) |
| you must hand a function WITH its arguments to something that calls it later (thread, pool.submit, callback, retry). | [`call_later()`](00_recipes_functions.py#L169) |
| you have a big dict (config) and the function only accepts some of its keys. | [`filter_kwargs()`](00_recipes_functions.py#L179) |

