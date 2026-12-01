"""Regenerate the use-case index at the top of every 00_recipes_*.py and each folder README.

Usage: python scripts/build_index.py
"""
import ast
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent


def entries(path: pathlib.Path):
    """Return (section, name, use_when, line) for every function/class with a USE WHEN docstring."""
    src = path.read_text(encoding="utf-8")
    lines = src.splitlines()
    out = []
    for node in ast.parse(src).body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        doc = ast.get_docstring(node) or ""
        if "USE WHEN" not in doc:
            continue
        section = None
        for line in reversed(lines[:node.lineno - 1]):  # nearest "# N. TITLE" above the definition
            m = re.match(r"#\s+(\d+\.\s+.+)", line)
            if m:
                section = m.group(1).strip()
                break
        use = re.search(r"USE WHEN:\s*(.+?)(?:\n\s*[A-Z]{4,}[ A-Z]*:|\Z)", doc, re.S)
        use = " ".join(use.group(1).split()) if use else ""
        name = node.name + ("" if isinstance(node, ast.ClassDef) else "()")
        prefix = "async " if isinstance(node, ast.AsyncFunctionDef) else ""
        out.append((section, prefix + name, use, node.lineno))
    return out


def render(items, link=""):
    rows, last = [], None
    for section, name, use, line in items:
        if section != last:
            rows += ["", f"**{section}**", "", "| Use when… | Function |", "|---|---|"] if link else ["", section, ""]
            last = section
        rows.append(f"| {use} | [`{name}`]({link}#L{line}) |" if link else f"  - {name:<38} {use}")
    return rows


for recipe in sorted(ROOT.glob("[0-9][0-9]_*/00_recipes_*.py")):
    text = recipe.read_text(encoding="utf-8")
    block = "\n".join(["<!-- INDEX -->", "INDEX (use case -> function)"] + render(entries(recipe)) + ["<!-- /INDEX -->"])
    recipe.write_text(re.sub(r"<!-- INDEX -->.*?<!-- /INDEX -->", lambda _: block, text, flags=re.S), encoding="utf-8")

for folder in sorted(p for p in ROOT.glob("[0-9][0-9]_*") if p.is_dir()):
    rows = [f"# {folder.name}", ""]
    if (folder / "00_basics.md").exists():
        rows += ["## Start here: [the basics](00_basics.md)", "",
                 "The core idea through an everyday analogy, the essential operations, the minimal "
                 "skeleton, a step-by-step walkthrough and the three questions that usually cause confusion.", ""]
    for recipe in sorted(folder.glob("00_recipes_*.py")):
        rows += [f"## Recipes: [`{recipe.name}`]({recipe.name})", "",
                 "One function per use case. Under each signature: **USE WHEN / WHAT IT DOES / WATCH OUT**."]
        rows += render(entries(recipe), recipe.name) + [""]
    others = sorted((folder / "deep_dives").glob("*.py")) + [f for f in sorted(folder.glob("*.py")) if not f.name.startswith("00_")]
    if others:
        rows += ["## Deep dives", "", "Theory plus code in three levels: L1 basic, L2 variant, L3 production.", "",
                 "| File | Topic |", "|---|---|"]
        for f in others:
            doc = ast.get_docstring(ast.parse(f.read_text(encoding="utf-8"))) or ""
            topic = re.search(r"TOPIC:\s*(.+)", doc)
            rows.append(f"| [`{f.name}`]({f.relative_to(folder).as_posix()}) | {topic.group(1).split('>', 1)[-1].strip() if topic else ''} |")
    (folder / "README.md").write_text("\n".join(rows) + "\n", encoding="utf-8")
print("indexes updated")
