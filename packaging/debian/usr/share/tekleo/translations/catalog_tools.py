#!/usr/bin/env python3
"""Tekleo: extract active gettext literals and build standard UTF-8 PO/MO.
Uses only the Python standard library. The module directory is a context,
not a location from which to load translations.
"""
import ast
from collections import defaultdict
import gettext
import json
from pathlib import Path
import re
import struct

LANGUAGES = "af am ar as ay az be bg bi bn bs ca ceb ckb cs cy da de el es et eu fa fi fil fj fr ga gd gn gu ha hi hr ht hu hy id ig ilo is it ja jv ka kk kl km kn ko ky lt lv mai mg mi mk ml mn mr ms mt my nb ne nl om or pa pis pl ps pt_BR qu ro ru sd si sk sm sq sr su sv sw ta te th tk to tpi tr tt uk ur uz vi xh yo zh_CN zh_TW zu".split()

def inventory(root):
    found = defaultdict(list)
    dynamic = []
    for file in sorted((root / "modules").rglob("*.py")):
        rel = file.relative_to(root)
        ctx = rel.parent.relative_to("modules").as_posix()
        for n in ast.walk(ast.parse(file.read_text(encoding="utf-8"), filename=str(rel))):
            if not isinstance(n, ast.Call): continue
            f = n.func
            name = f.id if isinstance(f, ast.Name) else ""
            if name not in {"_", "_tr", "_tip", "translate", "ngettext", "_tekleo_tr"}:
                if isinstance(f, ast.Call) and isinstance(f.func, ast.Attribute) and f.func.attr == "get" and f.args and isinstance(f.args[0], ast.Constant) and f.args[0].value == "_":
                    name = "_"
                else: continue
            idx = 1 if name == "_tekleo_tr" else 0
            if len(n.args) <= idx or not isinstance(n.args[idx], ast.Constant) or not isinstance(n.args[idx].value, str):
                dynamic.append(f"{rel}:{n.lineno} {name}")
                continue
            msg = n.args[idx].value
            if not msg: continue
            plural = None
            if name == "ngettext":
                if len(n.args) < 2 or not isinstance(n.args[1], ast.Constant) or not isinstance(n.args[1].value, str):
                    raise ValueError(f"Nonliteral plural: {rel}:{n.lineno}")
                plural = n.args[1].value
            target = "org/openteacher/interfaces/qt/print/words" if name == "translate" and rel.name == "uiController.py" and msg == "Untitled list" else ctx
            found[(target, msg, plural)].append(f"{rel}:{n.lineno}")
    return dict(found), dynamic

def read_po(path, recover=False):
    """Read normal GNU PO quoted strings, contexts, plurals and flags."""
    records = []
    entry = {}; key = None; fuzzy = False
    def flush():
        nonlocal entry, key, fuzzy
        if "msgid" in entry and not fuzzy: records.append(entry)
        entry = {}; key = None; fuzzy = False
    source = path.read_text(encoding="utf-8-sig")
    if recover:
        # Some legacy files concatenate msgstr and the next msgid.
        source = re.sub(r'(?<=")(msgid "|#,)', r"\n\n\1", source)
    for line in source.splitlines():
        line = line.strip()
        if not line:
            flush(); continue
        if line.startswith("#"):
            if "msgid" in entry and any(k.startswith("msgstr") for k in entry): flush()
            if line.startswith("#,") and "fuzzy" in line[2:].split(","): fuzzy = True
            if line.startswith("#,") and re.search(r"\bfuzzy\b",line): fuzzy = True
            continue
        m = re.match(r'^(msgctxt|msgid_plural|msgid|msgstr(?:\[\d+\])?)\s+(".*")$', line)
        if m:
            key = m.group(1)
            if key in entry:
                flush()
                key = m.group(1)
            entry[key] = ast.literal_eval(m.group(2))
        elif line.startswith('"') and key:
            entry[key] += ast.literal_eval(line)
        else: raise ValueError(f"Unknown PO syntax: {path}: {line[:90]}")
    flush()
    return records

def quote(s):
    return json.dumps(s,ensure_ascii=False)

def emit_po(path, entries, header, template=False):
    chunks = ["# Tekleo — catálogo central de la interfaz.\n# Las referencias proceden del código fuente actual.\nmsgid \"\"\nmsgstr " + quote(header)]
    for (ctx,msg,plural), (refs,vals) in sorted(entries.items(), key=lambda x:(x[0][1].casefold(),x[0][0] or "",x[0][2] or "")):
        lines = ["#: " + r for r in sorted(set(refs))]
        if ctx: lines.append("msgctxt " + quote(ctx))
        lines.append("msgid " + quote(msg))
        if plural is None: lines.append("msgstr " + quote(vals[0]))
        else:
            lines.append("msgid_plural " + quote(plural))
            lines += [f"msgstr[{i}] " + quote(v) for i,v in enumerate(vals)]
        chunks.append("\n".join(lines))
    path.write_text("\n\n".join(chunks)+"\n",encoding="utf-8")

def compile_po(path, output):
    data = {}
    for e in read_po(path):
        key = (e["msgctxt"]+"\x04" if e.get("msgctxt") else "")+e["msgid"]
        if "msgid_plural" in e:
            key += "\0" + e["msgid_plural"]
            vals = [e[k] for k in sorted((k for k in e if k.startswith("msgstr[")),key=lambda s:int(s[7:-1]))]
            if not vals or not all(vals): continue
            value = "\0".join(vals)
        else:
            value = e.get("msgstr","")
            if key and not value: continue
        if key in data: raise ValueError(f"Duplicate {key!r} in {path}")
        data[key.encode("utf-8")] = value.encode("utf-8")
    keys = sorted(data)
    n = len(keys); start = 28 + 16*n
    originals = b""; translations = b""; a=[]; b=[]
    for k in keys:
        a += [len(k),start+len(originals)]
        originals += k+b"\0"
    for k in keys:
        v = data[k]; b += [len(v),start+len(originals)+len(translations)]
        translations += v+b"\0"
    blob = struct.pack("<7I",0x950412de,0,n,28,28+8*n,0,0)+struct.pack(f"<{2*n}I",*a)+struct.pack(f"<{2*n}I",*b)+originals+translations
    output.write_bytes(blob)
    with output.open("rb") as f: gettext.GNUTranslations(f)

if __name__ == "__main__":
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("directory",type=Path,nargs="?",default=Path(__file__).resolve().parent)
    p.add_argument("--extract",type=Path,metavar="PROJECT",help="Regenerate tekleo.pot from project source; retain existing contextual entries")
    a=p.parse_args()
    if a.extract:
        refs,dynamic=inventory(a.extract.resolve())
        pot=a.directory/"tekleo.pot"
        contextual={e["msgid"] for e in read_po(pot) if e.get("msgctxt")} if pot.exists() else set()
        entries={}
        for (ctx,msg,plural),rr in refs.items():
            key=(ctx if msg in contextual else None,msg,plural)
            if key not in entries: entries[key]=([],("",)*(2 if plural else 1))
            entries[key][0].extend(rr)
        emit_po(pot,entries,"Project-Id-Version: Tekleo 0.9\nContent-Type: text/plain; charset=UTF-8\nMIME-Version: 1.0\nContent-Transfer-Encoding: 8bit\n")
        print("POT:",len(entries),"entradas")
        for d in dynamic: print("Revisar llamada dinámica:",d)
    else:
        for path in sorted(a.directory.glob("*.po")):
            compile_po(path,path.with_suffix(".mo"))
            print("OK:",path.name)
