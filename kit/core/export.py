# SPDX-License-Identifier: Apache-2.0
"""The `pack` command: adding a pack to a running business, checking a pack file, and writing what a
business has worked out as a pack another business can load."""

import collections
import json
import os
import re

from .base import KIT, fail, load, person, seats
from .packs import apply_pack, keep_pack, load_pack, pack_name_refused, shipped
from .record import append, read_record
from .schemas import check
from .switches import restricts
from .zones import contained

# What an action catalogue entry carries into a pack. Coverage, the tool and the class of data are left
# behind: they describe one business's evidence, machines and boundaries.
ACTION_FIELDS = (
    "name", "description", "category", "reach", "reversible", "correctable", "stakes", "data_beyond_need",
    "kind", "standing", "subject_effect",
)  # fmt: skip


CARRIED = (
    "roles", "routines", "playbooks", "skills", "kinds of task", "evaluation standards", "fixed checks",
    "must-never-fail entries", "action catalogue entries", "decision-rights rows",
)  # fmt: skip


def names_here(d, rm):
    """Every name an export must not carry: each person the folder lists or has listed, and the
    business's own name."""
    rec = read_record(d)
    found = {p["name"] for p in rm["people"]} | {rm.get("decider"), rm.get("outside_person")}
    found |= {e.get("name") for e in rec if e["type"] in ("init", "person_added", "person_removed")}
    found |= {s["accountable_person"] for s in seats(d)}
    return sorted((n for n in found if isinstance(n, str) and n.strip()), key=len, reverse=True)


def without_names(obj, names, count):
    """The same structure with each of the names taken out of its text."""
    return name_scrubbed(obj, patterns(names), count)


def name_scrubbed(obj, pats, count):
    if isinstance(obj, dict):
        return {k: name_scrubbed(v, pats, count) for k, v in obj.items()}
    if isinstance(obj, list):
        return [name_scrubbed(v, pats, count) for v in obj]
    if isinstance(obj, str):
        for pat in pats:
            obj, found = pat.subn("[name removed]", obj)
            count["names"] += found
    return obj


def named(name):
    """A whole name where it stands as a word of its own, in any case and across any run of spaces. A
    person called Art is found in 'Art says' and 'art says' and not in 'article'."""
    words = (re.escape(w) for w in name.split())
    return re.compile(r"(?<!\w)" + r"\s+".join(words) + r"(?!\w)", re.IGNORECASE)


def part_of(name):
    """The first and last names of a listed person, and any other capitalised word of the name, each
    as a word of its own, in the form it was written and in capitals: 'Dana says' and 'DANA says' are
    found and 'dana' in lower case is left, which is how identifiers and everyday words are written.
    Words under three characters, and words written in lower case in the name ('van'), are left."""
    out = []
    for w in name.split():
        w = w.strip(".,;:()'\"")
        if len(w) >= 3 and w[:1].isupper() and w not in out:
            out += [w] + ([w.upper()] if w.upper() != w else [])
    return [re.compile(r"(?<!\w)" + re.escape(w) + r"(?!\w)") for w in out]


def patterns(names):
    """What to look for, longest first: each whole name, then the words of the names that have more
    than one."""
    whole = [named(n) for n in names]
    parts = [pat for n in names if len(n.split()) > 1 for pat in part_of(n)]
    return whole + parts


def carried_roles(d, chosen, categories, carried, left):
    """Each chosen role as a pack states a role: what it is for and how its work is done, without its
    accountable person and without the lessons its people taught."""
    out = []
    for r in chosen:
        path = os.path.join(d, "roles", r["id"] + ".json")
        if not os.path.exists(path):
            continue
        rp = load(path)
        left["lessons"] += len(rp.get("guidance", []))
        left["fields naming an accountable person or owner"] += bool(rp.get("accountable_person"))
        routines = []
        for x in rp["routines"]:
            if categories and x["category"] not in categories:
                left["routines in a kind of task that was not chosen"] += 1
                continue
            routines.append(
                {
                    "id": x["id"],
                    **{k: v for k, v in x["when"].items() if k in ("cadence", "day", "event")},
                    "category": x["category"],
                    "token_budget": x["token_budget"],
                    "uses": x.get("uses", []),
                    "playbook": x.get("playbook", ""),
                    "on_failure": x.get("on_failure", ""),
                    "follows": x.get("follows", []),
                }
            )
            carried["playbooks"] += bool(x.get("playbook"))
        skills = [
            {k: v for k, v in s.items() if k in ("id", "does", "steps", "needs", "model")}
            for s in rp.get("skills", [])
        ]
        out.append(
            {
                "id": r["id"],
                "layer": "line" if r.get("line") else "common",
                "function": r.get("function", r["id"]),
                "onet": (r.get("occupation") or {}).get("onet_soc", ""),
                "pcf": (r.get("process") or {}).get("apqc_pcf", ""),
                "purpose": rp["purpose"],
                "owns": rp["decisions"]["owns"],
                "proposes": rp["decisions"]["proposes"],
                "hands_up": rp["decisions"]["hands_up"],
                "keeps_true": rp.get("keeps_true", []),
                "measure": rp["measure"],
                "counter_measure": rp["counter_measure"],
                "routines": routines,
                "skills": skills,
                "receives": rp["handoffs"].get("receives", []),
                "passes": rp["handoffs"].get("passes", []),
            }
        )
        carried["roles"] += 1
        carried["routines"] += len(routines)
        carried["skills"] += len(skills)
    held = {f"{r['id']}/{x['id']}" for r in out for x in r["routines"]}
    for r in out:  # a routine follows only a routine the pack also carries
        for x in r["routines"]:
            x["follows"] = [f for f in x["follows"] if (f if "/" in f else f"{r['id']}/{f}") in held]
    return out


def carried_standards(d, kinds, used, carried, left):
    """Each kind of task with the standard its work is judged by. The cases stay where they were collected."""
    out = {}
    for c in sorted(used & set(kinds)):
        cat = kinds[c]
        path = os.path.join(d, "evaluations", str(cat.get("evaluation_set")) + ".json")
        es = load(path) if os.path.exists(path) else {}
        cases = es.get("cases", [])
        left["cases"] += len(cases)
        left["fields naming an accountable person or owner"] += bool(es.get("owner"))
        out[c] = {
            "external": restricts(cat, "external"),
            "money": restricts(cat, "money"),
            "outcome_period_days": cat.get("outcome_period_days") or 0,
            "counter_measure": (cat.get("counter_measure") or {}).get("name") or "",
            "fixed_rule_checks": [x["check"] for x in es.get("fixed_rule_checks", [])],
            "must_never_fail": [
                {"error": x["error"], "why": x.get("why", "")} for x in es.get("must_never_fail", [])
            ],
            "standard": es.get("standard", ""),
            "pass_mark": es.get("pass_mark", 0.9),
            "outside_coverage": es.get("outside_coverage", []),
            "case_kinds": dict(sorted(collections.Counter(x["kind"] for x in cases).items())),
        }
        carried["kinds of task"] += 1
        carried["evaluation standards"] += bool(es.get("standard"))
        carried["fixed checks"] += len(out[c]["fixed_rule_checks"])
        carried["must-never-fail entries"] += len(out[c]["must_never_fail"])
    return out


def carried_actions(d, all_seats, ids, cats, carried, left):
    """The action catalogue's entries for the seats of the chosen roles, by role."""
    out = {}
    for s in all_seats:
        path = os.path.join(d, "actions", s["id"] + ".json")
        left["fields naming an accountable person or owner"] += bool(s.get("accountable_person"))
        if s.get("role") not in ids or not os.path.exists(path):
            continue
        mine = out.setdefault(s["role"], [])
        for x in load(path)["actions"]:
            if x["category"] in cats and x["name"] not in {y["name"] for y in mine}:
                mine.append({k: x[k] for k in ACTION_FIELDS if k in x})
                carried["action catalogue entries"] += 1
    return {r: x for r, x in out.items() if x}


def carried_rows(d, ids, cats, carried):
    """The rows of the decision rights, as a pack offers them: the roles with a part in each kind of
    decision, and never the person who decides or the people who must agree."""
    out = []
    path = os.path.join(d, "RIGHTS.json")
    parties = {"role:" + r for r in ids} | {f"seat:{r}-seat" for r in ids}
    for row in load(path).get("decisions", []) if os.path.exists(path) else []:
        if row.get("category") and row["category"] not in cats:
            continue
        new = {"about": row["id"], **{k: row[k] for k in ("id", "about", "category") if row.get(k)}}
        for part in ("proposes", "gives_input", "carries_out", "is_told"):
            who = [n for n in row.get(part, []) if n in parties]
            if who:
                new[part] = who
        out.append(new)
        carried["decision-rights rows"] += 1
    return out


def export_pack(d, name, roles, categories):
    """Build a pack from what this business has written down that another business could reuse: roles
    with their routines, skills and playbooks, the standard each kind of task is judged by, the action
    catalogue's entries and the rows of the decision rights. Nothing that names a person is read into
    it, and no case, lesson or record entry. Returns the pack, the names it must not carry, and counts
    of what was carried and what was left."""
    rm = load(os.path.join(d, "roles", "role-map.json"))
    known = {r["id"]: r for r in rm["roles"]}
    for r in roles or []:
        if r not in known:
            fail(f"no such role '{r}'. Roles: " + ", ".join(sorted(known)))
    all_seats = seats(d)
    kinds = {c: v for s in reversed(all_seats) for c, v in s["categories"].items()}
    for c in categories or []:
        if c not in kinds:
            fail(f"no such kind of task '{c}'. Kinds of task: " + ", ".join(sorted(kinds)))
    left = collections.Counter()
    carried = collections.Counter(dict.fromkeys(CARRIED, 0))
    out_roles = carried_roles(
        d, [known[r] for r in known if not roles or r in roles], categories, carried, left
    )
    ids = {r["id"] for r in out_roles}
    left["roles that were not chosen"] = len(known) - len(ids)
    used = {x["category"] for r in out_roles for x in r["routines"]}
    cats = carried_standards(d, kinds, used, carried, left)
    pack = {
        "pack": name,
        "layer": "line" if any(r["layer"] == "line" for r in out_roles) else "common",
        "title": name,
        "note": "Written by `pack export` from a business folder. It carries structure and no person, "
        "lesson, case or record entry. Everything in it arrives unapproved, for the people of the "
        "business that loads it to read, complete and sign.",
        "roles": out_roles,
        "categories": cats,
        "actions": carried_actions(d, all_seats, ids, cats, carried, left),
        "decisions": carried_rows(d, ids, cats, carried),
    }
    names = names_here(d, rm)
    pack = dict(without_names(pack, names, left), pack=name, title=name)
    left["people"] = len({p["name"] for p in rm["people"]})
    left["record entries"] = len(read_record(d))
    left["files under workspace/"] = sum(len(f) for _, _, f in os.walk(os.path.join(d, "workspace")))
    wk = os.path.join(d, "WORKING-KNOWLEDGE.md")
    if os.path.exists(wk):
        with open(wk) as f:
            left["lines of working knowledge"] = sum(1 for x in f.readlines()[3:] if x.strip())
    left["seats with their models, limits and places"] = len(all_seats)
    return pack, names, carried, left


def export_target(d, given):
    """The file a pack is written to: the folder it names resolved, and the file's own name as given. A
    name that is a link, whether or not it leads anywhere, or that exists, is refused, and so is one inside
    the business folder, compared without regard to letter case for a file system that ignores it."""
    name = os.path.basename(given)
    if name in ("", ".", ".."):
        fail("give --out as the name of a file, not a folder")
    if os.path.islink(given) or os.path.lexists(given):
        fail(f"{given} already exists or is a link. Give the name of a file that does not exist")
    out = os.path.join(os.path.realpath(os.path.dirname(os.path.abspath(given))), name)
    if contained(out, os.path.realpath(d), fold=True):
        fail("write the pack outside the business folder: it is made to be given to another business")
    return out


def write_new(path, obj):
    """Write a JSON file that must not exist yet, never through a link at its name."""
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    with os.fdopen(os.open(path, flags, 0o644), "w") as f:
        json.dump(obj, f, indent=2)
        f.write("\n")


def cmd_pack_export(a):
    d = a.dir
    person(d, a.by, "export a pack")
    if not a.out or not a.name:
        fail("give --out, the file to write, and --name, the name of the pack")
    pack_name_refused(a.name, "--name")
    out = export_target(d, a.out)
    pack, names, carried, left = export_pack(d, a.name, a.role, a.category)
    if not pack["roles"]:
        fail("nothing to export: no role with a role pack was chosen")
    text = json.dumps(pack, ensure_ascii=False)
    found = [n for n in names if any(p.search(text) for p in patterns([n]))]
    errs = []
    check(pack, load(os.path.join(KIT, "schemas", "pack.schema.json")), os.path.basename(out), errs)
    if found or errs:  # nothing is written unless the pack is free of names and can be loaded
        fail(
            "not written: "
            + (
                "the pack would still carry the name of " + ", ".join(found)
                if found
                else "the pack would not be valid:\n  " + "\n  ".join(errs)
            )
        )
    try:
        write_new(out, pack)
    except FileExistsError:
        fail(f"{a.out} already exists. Give the name of a file that does not")
    except OSError as err:
        fail(f"{a.out} could not be written: {err.strerror or err}. Give a file in a folder you may write to")
    e = append(d, "pack_exported", pack=a.name, by=a.by, carried={k: v for k, v in carried.items() if v})
    said = left.pop("names", 0)
    print(f"{e['id']}: wrote the pack '{a.name}' to {a.out}.")
    print("Carried: " + ", ".join(f"{k} {v}" for k, v in carried.items()) + ".")
    print("Left out: " + ", ".join(f"{k} {v}" for k, v in left.items() if v) + ".")
    if said:
        print(
            f"A listed person's name, or the name of the business, was taken out of the text in {said} places."
        )
    print(
        "Not carried at all: the Compass, the boundaries, the priority list, the policy, keys and the "
        "ontology. Coverage is not carried: every action entry arrives outside coverage."
    )
    print(
        "The text of playbooks and standards is carried as written. Read the file before you give it to "
        "anyone, in case it names a client or a person the folder does not list."
    )
    print(
        f"Another business loads it with `init FOLDER --domain {a.out} --owner NAME` or `pack FOLDER add "
        f"--domain {a.out} --by NAME`"
        + (
            f", and takes up its decision rows with `rights FOLDER --propose {a.name} --by NAME`."
            if pack["decisions"]
            else "."
        )
    )


def cmd_pack(a):
    """Add a pack to a running business, check a pack file you have written, or write what this
    business has worked out as a pack another business can load."""
    d = a.dir
    if a.action == "export":
        cmd_pack_export(a)
        return
    if not a.domain:
        fail("give --domain: the name of a pack, or the path to a pack file")
    if a.action == "check":
        load_pack(a.domain, d)
        print("that pack is valid")
        return
    person(d, a.by, "add a pack")
    pack = load_pack(a.domain, d)
    added = apply_pack(d, pack, a.by, a.by)
    if not shipped(a.domain):
        keep_pack(d, pack)
    print(
        f"added roles {added['roles'] or 'none'} and task categories {added['categories'] or 'none'}. "
        f"Nothing existing was changed. Everything new is unapproved and at Level 0."
    )
    if added["left"]:
        print(
            "This business already has the role"
            + ("s " if len(added["left"]) > 1 else " ")
            + ", ".join(added["left"])
            + ", so what the pack says about "
            + ("them" if len(added["left"]) > 1 else "it")
            + " was not added. Add what you want from the pack to the role with `put`."
        )
    if pack.get("decisions"):
        print(
            f"The pack offers {len(pack['decisions'])} decision-rights rows. Take them up with "
            f"`rights {d} --propose {pack['pack']} --by NAME`."
        )


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd("pack", cmd_pack, "add a pack to a running business, check a pack file, or export one")
    p.add_argument("action", choices=["add", "check", "export"])
    p.add_argument(
        "--domain",
        help="with add and check: a pack by name, the path to a pack file, or the name of a pack this "
        "business loaded from a file before",
    )
    p.add_argument("--by")
    p.add_argument("--out", help="with export: the file to write, outside the business folder")
    p.add_argument("--name", help="with export: the name of the pack")
    p.add_argument(
        "--role", action="append", help="with export: a role to carry. Repeat. Default: every role"
    )
    p.add_argument(
        "--category",
        action="append",
        help="with export: a kind of task to carry. Repeat. Default: every kind the chosen roles work in",
    )
