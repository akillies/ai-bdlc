#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""bdlc_ontology: bring business terms drafted by NVIDIA Auto Ontology into an AI-BDLC business folder
as proposed kinds. Independent of the Auto Ontology project: it reads a file that project exports and
changes nothing in it.

  import  propose one kind for each term in an export. Nothing is approved
  drift   report the terms added, changed or removed at the source since the import. Nothing is changed

The export is the native model document (`data_layer` and `semantic_layer`), as JSON, or as YAML where
PyYAML is installed. Each kind keeps the id of its term, the tables the term stands for and a hash of
the term as it was read, so a later run can tell what has moved at the source. The kinds are written by
the kit's own `ontology propose --from`, and a listed person approves each one.
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))

from core.base import TOO_DEEP, load, read_json, too_deep  # noqa: E402

TOOL = os.path.join(HERE, "..", "..", "bdlc.py")
SYSTEM = "auto-ontology"
LIMIT = 1000  # the most characters of a description kept on a kind
NAME_LIMIT = 120  # the most characters in a kind's name, or in another name kept with it


def stop(sentence):
    sys.exit("error: " + sentence)


# ------------------------------------------------------------------ reading the export


def read_model(path):
    """The export as a Python object. JSON needs nothing. YAML needs PyYAML, which the kit does not carry."""
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError as e:
        stop(f"{path} could not be read ({e.strerror or e})")
    try:
        doc = read_json(text)
    except ValueError as e:
        if not isinstance(e, json.JSONDecodeError):  # it is JSON, and not in a form that is read
            stop(f"{path} is refused: {e}")
        try:
            import yaml
        except ImportError:
            stop(
                f"{path} is not JSON, and reading YAML needs PyYAML, which is not installed: install it "
                "with `python3 -m pip install pyyaml`, or convert the export to JSON on a machine that "
                "has it and pass the JSON file"
            )
        try:
            doc = yaml.safe_load(text)
            if too_deep(doc):
                raise RecursionError
        except RecursionError:
            stop(f"{path} is refused: {TOO_DEEP}")
        except yaml.YAMLError as e:
            stop(f"{path} is neither JSON nor YAML that can be read ({str(e).splitlines()[0]})")
    layer = doc.get("semantic_layer") if isinstance(doc, dict) else None
    terms = layer.get("terms") if isinstance(layer, dict) else None
    if not isinstance(terms, list):
        stop(
            f"{path} is not an Auto Ontology native export: it has no `semantic_layer.terms`. "
            "Export in the native format and check it against the format this adapter was read from"
        )
    for i, t in enumerate(terms, 1):
        if not isinstance(t, dict) or not isinstance(t.get("id"), str) or not t["id"]:
            stop(f"{path}: term {i} has no id, so it cannot be followed from one export to the next")
    return doc


def listed(v):
    return [x for x in v if isinstance(x, dict)] if isinstance(v, list) else []


def text(v):
    return v if isinstance(v, str) else ""


def names(doc):
    """Plain names for the ids in the data layer: each table as database.schema.table, and each column
    as that with the column's name after it."""
    tables, columns = {}, {}
    data = doc.get("data_layer") if isinstance(doc.get("data_layer"), dict) else {}
    for db in listed(data.get("databases")):
        for sch in listed(db.get("schemas")):
            for tb in listed(sch.get("tables")):
                parts = (text(sch.get("database_name")), text(sch.get("name")), text(tb.get("name")))
                name = ".".join(p for p in parts if p)
                if name and isinstance(tb.get("id"), str):
                    tables[tb["id"]] = name
                for col in listed(tb.get("columns")):
                    if name and isinstance(col.get("id"), str) and text(col.get("name")):
                        columns[col["id"]] = name + "." + col["name"]
    return tables, columns


def kind_name(name):
    """A term's name in the form the kit gives a kind: words joined, each starting with a capital."""
    return "".join(w[:1].upper() + w[1:] for w in re.findall(r"[^\W_]+", name))


def one_line(s, limit=LIMIT):
    out = " ".join("".join(c if c.isprintable() else " " for c in s).split())
    return out[:limit] + ("..." if len(out) > limit else "")


def term_hash(term, tables, columns):
    """A hash of what a term says: its name, its description, the tables it stands for and its attributes.
    Ids inside the export are left out where a name is known, so a re-keyed export of the same terms matches."""
    refs = [r for r in term.get("represents") or [] if isinstance(r, str)]
    body = {
        "name": text(term.get("name")),
        "description": text(term.get("description")),
        "tables": sorted(tables.get(r, r) for r in refs),
        "attributes": sorted(
            [
                text(a.get("name")),
                text(a.get("description")),
                columns.get(a.get("column_id"), text(a.get("column_id"))),
            ]
            for a in listed(term.get("columns_attributes"))
        ),
    }
    packed = json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(packed.encode("utf-8")).hexdigest()


def as_kind(term, tables, columns):
    """One term as a kind to propose."""
    name = text(term.get("name")).strip()
    kind = kind_name(name)
    refs = [r for r in term.get("represents") or [] if isinstance(r, str)]
    out = {"kind": kind}
    if one_line(text(term.get("description"))):
        out["description"] = one_line(text(term.get("description")))
    if name and name != kind:
        out["also_called"] = [one_line(name, NAME_LIMIT - 3)]
    out["source"] = {
        "system": SYSTEM,
        "id": term["id"],
        "hash": term_hash(term, tables, columns),
        "tables": sorted({tables[r] for r in refs if r in tables}),
    }
    return out


# ------------------------------------------------------------------ comparing with the folder


def read_kinds(folder):
    path = os.path.join(folder, "ONTOLOGY.json")
    if not os.path.exists(path):
        stop(f"{folder} is not a business folder: it has no ONTOLOGY.json")
    try:
        return load(path)["kinds"]
    except ValueError as e:
        stop(f"{path} cannot be read ({e})")


def compare(folder, doc):
    """Sort every term in the export, and every kind once imported, into what has happened to it.

    new        a term the folder has no kind for
    same       a term imported before and unchanged at the source
    changed    a term imported before whose content at the source now differs
    clash      a term whose name is already a kind that did not come from this term
    unnamed    a term with no name a kind could take, or one longer than a kind's name may be
    removed    a kind imported before whose term is no longer in the export"""
    kinds = read_kinds(folder)
    tables, columns = names(doc)
    mine = {
        k["source"]["id"]: k
        for k in kinds
        if isinstance(k.get("source"), dict) and k["source"].get("system") == SYSTEM
    }
    taken = {k["kind"] for k in kinds}
    out = {"new": [], "same": [], "changed": [], "clash": [], "unnamed": [], "removed": []}
    seen = set()
    for term in doc["semantic_layer"]["terms"]:
        if term["id"] in seen:
            stop(f"the export lists the term id {term['id']} twice, so it cannot be relied on")
        seen.add(term["id"])
        new = as_kind(term, tables, columns)
        had = mine.get(term["id"])
        if had:
            where = "same" if had["source"].get("hash") == new["source"]["hash"] else "changed"
            out[where].append((had, new))
        elif not new["kind"] or len(new["kind"]) > NAME_LIMIT:
            out["unnamed"].append(term["id"])
        elif new["kind"] in taken:
            out["clash"].append(new)
        else:
            taken.add(new["kind"])
            out["new"].append(new)
    out["removed"] = [k for i, k in mine.items() if i not in seen]
    out["fallback"] = sum(
        1 for t in doc["semantic_layer"]["terms"] if t.get("generation_status") == "fallback"
    )
    return out


def differs(had, new):
    """In which parts a term now differs from the kind made from it, as far as the kind shows."""
    parts = []
    if had.get("description", "") != new.get("description", ""):
        parts.append("description")
    if had.get("kind") != new["kind"]:
        parts.append(f"name (now {new['kind'] or 'empty'})")
    if sorted(had["source"].get("tables") or []) != new["source"]["tables"]:
        parts.append("tables")
    return ", ".join(parts) or "attributes"


def report(title, lines):
    if lines:
        print(f"{title} ({len(lines)}):")
        for line in lines:
            print("  " + line)


def report_moved(found):
    """What a person has to look at: the same lines from `import` and from `drift`."""
    report(
        "changed at the source since the import, and left as they are in the folder",
        [
            f"{had['kind']}: {differs(had, new)}. Source hash now {new['source']['hash']}"
            for had, new in found["changed"]
        ],
    )
    report(
        "removed at the source, and left as they are in the folder",
        [f"{k['kind']} ({k.get('status', 'no status')})" for k in found["removed"]],
    )
    report(
        "not proposed, because the folder already has a kind of that name from elsewhere",
        [f"{k['kind']} (term {k['source']['id']})" for k in found["clash"]],
    )
    report(
        f"not proposed, because the term has no name, or a name over {NAME_LIMIT} characters",
        found["unnamed"],
    )


# ------------------------------------------------------------------ commands


def cmd_import(a):
    found = compare(a.dir, read_model(a.model))
    if found["new"]:
        fd, path = tempfile.mkstemp(suffix=".json")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(found["new"], f)
            p = subprocess.run(
                [sys.executable, TOOL, "ontology", a.dir, "propose", "--from", path, "--by", a.by],
                capture_output=True,
                text=True,
            )
        finally:
            os.unlink(path)
        if p.returncode != 0:
            sys.stderr.write(p.stdout + p.stderr)
            stop("the kit refused the proposals, so nothing was imported")
    print(f"proposed {len(found['new'])} kind(s) from {a.model}. None is approved")
    if found["same"]:
        print(f"skipped {len(found['same'])} imported before and unchanged at the source")
    report_moved(found)
    if found["fallback"]:
        print(
            f"note: {found['fallback']} term(s) carry a fallback description, which the source wrote "
            "when it could not generate one"
        )
    if found["new"]:
        print(
            f"A listed person reads and approves each one: `bdlc.py ontology {a.dir} list`, then "
            f"`bdlc.py ontology {a.dir} approve --kind KIND --by NAME`"
        )


def cmd_drift(a):
    found = compare(a.dir, read_model(a.model))
    report(
        "added at the source and not yet proposed",
        [f"{k['kind']} (term {k['source']['id']})" for k in found["new"]],
    )
    report_moved(found)
    moved = sum(len(found[k]) for k in ("new", "changed", "removed", "clash", "unnamed"))
    print(
        f"{len(found['same'])} term(s) match what was imported. "
        + (f"{moved} differ, listed above. Nothing was changed" if moved else "No drift")
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("import", help="propose one kind for each term in an Auto Ontology export")
    p.add_argument("dir", help="the business folder")
    p.add_argument("--model", required=True, help="the native export, as JSON, or as YAML with PyYAML")
    p.add_argument("--by", required=True, help="the person or seat proposing")
    p.set_defaults(fn=cmd_import)
    p = sub.add_parser("drift", help="report what has changed at the source since the import")
    p.add_argument("dir", help="the business folder")
    p.add_argument("--model", required=True, help="a current native export")
    p.set_defaults(fn=cmd_drift)
    a = ap.parse_args()
    try:
        a.fn(a)
    except (KeyError, TypeError, AttributeError, ValueError, IndexError, OSError) as e:
        if os.environ.get("BDLC_DEBUG"):
            raise
        sys.exit(
            f"error: `{a.cmd}` could not finish: a file is missing or not in the form expected "
            f"({type(e).__name__}: {e}). BDLC_DEBUG=1 shows the full trace"
        )


if __name__ == "__main__":
    main()
