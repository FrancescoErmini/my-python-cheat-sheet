"""Rigenera gli indici: tabella in cima a ogni 00_ricette_*.py, README di ogni cartella.
Uso: python tools_indice.py"""
import ast
import pathlib
import re

ROOT = pathlib.Path(__file__).parent


def voci(path: pathlib.Path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    sezione = None
    src = path.read_text(encoding="utf-8").splitlines()
    out = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            doc = ast.get_docstring(node) or ""
            if "USA QUANDO" not in doc:
                continue
            # sezione = ultimo titolo "# N. TITOLO" sopra la funzione
            for line in reversed(src[:node.lineno - 1]):
                m = re.match(r"#\s+(\d+\.\s+.+)", line)
                if m:
                    sezione = m.group(1).strip()
                    break
            usa = re.search(r"USA QUANDO:\s*(.+?)(?:\n\s*[A-Z]{4,}[ A-Z]*:|\Z)", doc, re.S)
            usa = " ".join(usa.group(1).split()) if usa else ""
            nome = node.name + ("()" if not isinstance(node, ast.ClassDef) else "")
            pref = "async " if isinstance(node, ast.AsyncFunctionDef) else ""
            out.append((sezione, pref + nome, usa, node.lineno))
    return out


def tabella(entries, link_prefix=""):
    righe, ultima = [], None
    for sez, nome, usa, ln in entries:
        if sez != ultima:
            righe += ["", f"{sez}", ""] if not link_prefix else ["", f"**{sez}**", "", "| Caso d'uso: usa quando… | Funzione |", "|---|---|"]
            ultima = sez
        if link_prefix:
            righe.append(f"| {usa} | [`{nome}`]({link_prefix}#L{ln}) |")
        else:
            righe.append(f"  - {nome:<38} {usa}")
    return righe


for ric in sorted(ROOT.glob("[0-9][0-9]_*/00_ricette_*.py")):
    entries = voci(ric)
    s = ric.read_text(encoding="utf-8")
    blocco = "\n".join(["<!-- INDICE -->", "INDICE (caso d'uso -> funzione)"] + tabella(entries) + ["<!-- /INDICE -->"])
    s = re.sub(r"<!-- INDICE -->.*?<!-- /INDICE -->", lambda m: blocco, s, flags=re.S)
    ric.write_text(s, encoding="utf-8")

for folder in sorted(ROOT.glob("[0-9][0-9]_*")):
    if not folder.is_dir():
        continue
    righe = [f"# {folder.name}", "",
             "Apri la ricetta, trova il tuo caso d'uso, clicca la funzione: sotto la firma ci sono "
             "**USA QUANDO / COSA FA / ATTENZIONE**. Ogni file gira da solo con `python <file>`.", ""]
    if (folder / "00_caso_base.md").exists():
        righe += ["## 👉 Parti da qui: [il caso base](00_caso_base.md)", "",
                  "L'idea con un esempio di tutti i giorni, le operazioni essenziali, lo scheletro "
                  "che si ripete sempre, cosa succede passo per passo e le 3 domande che confondono.", ""]
    for ric in sorted(folder.glob("00_ricette_*.py")):
        righe += [f"## Ricette: [`{ric.name}`]({ric.name})"] + tabella(voci(ric), ric.name) + [""]
    altri = sorted((folder / "approfondimenti").glob("*.py")) + [f for f in sorted(folder.glob("*.py")) if not f.name.startswith("00_")]
    if altri:
        righe += ["## Approfondimenti (cartella approfondimenti/: teoria + livelli L1/L2/L3)", "", "| File | Argomento | Domanda colloquio |", "|---|---|---|"]
        for f in altri:
            doc = ast.get_docstring(ast.parse(f.read_text(encoding="utf-8"))) or ""
            topic = re.search(r"TOPIC:\s*(.+)", doc)
            q = re.search(r"INTERVIEW (Q\d+)", doc)
            righe.append(f"| [`{f.name}`]({f.relative_to(folder).as_posix()}) | {topic.group(1).split('>', 1)[-1].strip() if topic else ''} | {q.group(1) if q else ''} |")
    (folder / "README.md").write_text("\n".join(righe) + "\n", encoding="utf-8")
print("indici aggiornati")
