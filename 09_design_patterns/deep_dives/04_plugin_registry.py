"""
TOPIC: Design patterns > Registry / plugin architecture
QUESTION: How do you implement a plugin architecture?

SUMMARY: Define a stable Protocol (the plugin contract), keep a REGISTRY
         name -> class, register plugins (decorator), create via a Factory
         from config, select via Strategy. For installable packages use
         importlib.metadata.entry_points(group="myapp.plugins"). Only load
         trusted plugins (it's executable code).
KEY IDEA: Open-Closed Principle: open for extension, closed for modification.
KEYWORDS: plugin, registry, register decorator, entry_points, importlib.metadata,
          factory, open closed principle, __init_subclass__, dynamic loading,
          importlib.import_module

LEVELS:
  L1 basic      - dict registry + factory
  L2 variant    - @register decorator; auto-registration via __init_subclass__
  L3 production - discover via entry_points + importlib.import_module("pkg.mod:Class")
"""
import importlib
from collections.abc import Callable
from importlib.metadata import entry_points
from typing import Protocol


class Plugin(Protocol):
    name: str

    def run(self, text: str) -> str: ...


# ---- L1 --------------------------------------------------------------------
class Upper:
    name = "upper"

    def run(self, text: str) -> str:
        return text.upper()


REGISTRY: dict[str, Callable[[], Plugin]] = {"upper": Upper}


def create(name: str) -> Plugin:
    if name not in REGISTRY:
        raise KeyError(f"unknown plugin {name!r}, available: {sorted(REGISTRY)}")
    return REGISTRY[name]()


# ---- L2a: decorator registration ---------------------------------------------
def register(name: str):
    def deco(cls):
        if name in REGISTRY:
            raise ValueError(f"duplicate plugin {name}")
        REGISTRY[name] = cls
        return cls
    return deco


@register("reverse")
class Reverse:
    name = "reverse"

    def run(self, text: str) -> str:
        return text[::-1]


# ---- L2b: auto-registration on subclassing -------------------------------------
class AutoPlugin:
    registry: dict[str, type] = {}

    def __init_subclass__(cls, key: str, **kw) -> None:
        super().__init_subclass__(**kw)
        AutoPlugin.registry[key] = cls


class Redact(AutoPlugin, key="redact"):
    def run(self, text: str) -> str:
        return text.replace("secret", "*****")


# ---- L3: discovery ---------------------------------------------------------------
def load_entry_point_plugins(group: str = "myapp.plugins") -> None:
    # In the plugin package's pyproject.toml:
    #   [project.entry-points."myapp.plugins"]
    #   shout = "myplugin.module:Shout"
    for ep in entry_points(group=group):
        if ep.name in REGISTRY:
            raise ValueError(f"duplicate plugin {ep.name}")
        REGISTRY[ep.name] = ep.load()


def load_from_path(dotted: str) -> type:
    """'package.module:ClassName' -> class (e.g. from a config file)."""
    module_name, _, attr = dotted.partition(":")
    return getattr(importlib.import_module(module_name), attr)


def pipeline(names: list[str], text: str) -> str:        # strategy chosen by config
    for n in names:
        text = create(n).run(text)
    return text


if __name__ == "__main__":
    print("L1:", create("upper").run("hi"))
    print("L2 decorator:", pipeline(["upper", "reverse"], "hello"))
    print("L2 __init_subclass__:", AutoPlugin.registry["redact"]().run("my secret"))
    load_entry_point_plugins()
    print("L3 registry after entry_points:", sorted(REGISTRY))
    print("L3 dotted path:", load_from_path("collections:OrderedDict"))
