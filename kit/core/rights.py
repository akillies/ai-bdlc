# SPDX-License-Identifier: Apache-2.0
"""Decision rights: for each kind of decision, who proposes, who decides, who must agree, who gives
input, who carries it out and who is told (spec §6.5).

The table is one governed file, RIGHTS.json. It takes effect only as the person who decides for the
business last approved it. One listed person decides each kind of decision, and a seat is never named
to decide or to agree."""

import json
import os

from .base import KIT, fail, load, now, people, person, save, seat_path, ts
from .packs import load_pack
from .record import append, approved_version, file_hash, superseded

FILE = "RIGHTS.json"
# The specification's own words for the six parts a party can have in a decision. The named schemes an
# organization may already use are mapped onto these in schemas/decision-schemes.json.
PARTS = ("proposes", "decides", "must_agree", "gives_input", "carries_out", "is_told")


def table(d):
    """The rows in force: the table as last approved. A change that waits for approval adds nothing
    and takes nothing away. Returns (rows, whether the file in place is the approved one)."""
    path = os.path.join(d, FILE)
    if not os.path.lexists(path):
        return [], True
    doc, current = approved_version(d, path, FILE, "rights")
    return (doc or {}).get("decisions", []), current


def row_for(d, category):
    """The row in force for a kind of task, or None."""
    return next((r for r in table(d)[0] if category and r.get("category") == category), None)


def decider_for(d, seat, category):
    """Who a seat's request in this kind of task goes to: the person the table names to decide it,
    and the seat's accountable person where the table says nothing or names someone no longer listed."""
    row = row_for(d, category)
    return row["decides"] if row and row.get("decides") in people(d) else seat["accountable_person"]


def agreement(d, rec, gate_entry):
    """What stands between a person's approval and the release of this exact request: the names still
    to agree, and the first objection if there is one, as (waiting, objection or None)."""
    row = row_for(d, gate_entry.get("category"))
    if not row:
        return [], None
    said = {}
    for e in rec:
        if e["type"] == "agreement" and e.get("ref") == gate_entry["id"]:
            said[e.get("on_behalf_of") or e.get("by")] = e
    objection = next((e for e in said.values() if e.get("outcome") == "objected"), None)
    return [n for n in row.get("must_agree", []) if n not in said], objection


def resolves(d, name, names):
    """Whether a party named in the table exists: a listed person, `role:<id>` or `seat:<id>`."""
    kind, _, ident = name.partition(":")
    if kind == "role" and ident:
        return any(r["id"] == ident for r in load(os.path.join(d, "roles", "role-map.json"))["roles"])
    if kind == "seat" and ident:
        return os.path.lexists(seat_path(d, ident))
    return name in names


def check_rights(d, names, errs):
    """The rules that span files, on the table as it stands in the folder."""
    path = os.path.join(d, FILE)
    if not os.path.lexists(path):
        return
    seen, categories = set(), set()
    for r in load(path).get("decisions", []):
        rid = r["id"]
        if rid in seen:
            errs.append(f"{FILE}: two rows are named '{rid}'")
        seen.add(rid)
        if r.get("category"):
            if r["category"] in categories:
                errs.append(
                    f"{FILE}: more than one row covers the kind of task '{r['category']}'. One person "
                    "decides each kind of decision, so one row covers it"
                )
            categories.add(r["category"])
        if r["decides"] not in names:
            what = "a seat or a role" if ":" in r["decides"] else "not a listed person"
            errs.append(
                f"{FILE}: '{rid}' is decided by '{r['decides']}', which is {what}. Exactly one listed "
                "person decides each kind of decision"
            )
        for n in r.get("must_agree", []):
            if n not in names:
                errs.append(f"{FILE}: '{rid}' needs the agreement of '{n}', who is not a listed person")
            elif n == r["decides"]:
                errs.append(f"{FILE}: in '{rid}', {n} both decides and must agree. Name them once, to decide")
        for part in ("proposes", "gives_input", "carries_out", "is_told"):
            for n in r.get(part, []):
                if not resolves(d, n, names):
                    errs.append(
                        f"{FILE}: '{rid}' names '{n}' under {part}, which is not a listed person, "
                        "role:<id> or seat:<id> of this business"
                    )
    if not table(d)[1]:
        errs.append(
            f"{FILE}: changed since it was approved, or never approved. Until the person who decides "
            "signs it (`sign rights`), the earlier approved table is the one in force"
        )


def schemes():
    return load(os.path.join(KIT, "schemas", "decision-schemes.json"))["schemes"]


def take_up(d, pack, by):
    """Take up the rows a pack offers. A pack names roles and never a person, so each row arrives with the
    person who decides for the business named to decide, for that person to change. Rows the table already
    has, by name or by kind of task, are left alone, and the table waits for approval like any change."""
    path = os.path.join(d, FILE)
    doc = load(path) if os.path.lexists(path) else {"decisions": []}
    ids = {r["id"] for r in doc["decisions"]}
    covered = {r.get("category") for r in doc["decisions"]} - {None}
    decider = load(os.path.join(d, "roles", "role-map.json")).get("decider") or by
    names, added = people(d), []
    for row in pack.get("decisions", []):
        if row["id"] in ids or row.get("category") in covered:
            continue
        new = {"id": row["id"], "about": row["about"]}
        if row.get("category"):
            new["category"] = row["category"]
        new["decides"] = decider
        for part in ("proposes", "gives_input", "carries_out", "is_told"):
            who = [n for n in row.get(part, []) if resolves(d, n, names)]  # a role the business retired
            if who:
                new[part] = who
        doc["decisions"].append(new)
        added.append(row["id"])
    if not added:
        return added, decider
    old = superseded(d, path, FILE)
    doc["approval"] = {"approved_by": "", "approved_on": ""}
    save(path, doc)
    append(
        d,
        "document_changed",
        doc="rights",
        by=by,
        reason=f"rows offered by the pack '{pack['pack']}': " + ", ".join(added),
        replaced=old,
        file_hash=file_hash(path),
    )
    return added, decider


def cmd_rights(a):
    """Print the table in force, in the specification's words or in a named scheme's."""
    d = a.dir
    if a.propose:
        person(d, a.by, "change the decision rights")
        added, decider = take_up(d, load_pack(a.propose, d), a.by)
        if not added:
            print("That pack offers no row this business lacks. Nothing was changed.")
            return
        print(
            f"Added {len(added)} row{'s' if len(added) != 1 else ''} to {FILE}: " + ", ".join(added) + ".\n"
            f"Each names {decider} to decide, because a pack never names a person. Put the right person "
            "on each row and add who must agree (`put rights`), then `sign rights`. Until it is signed "
            "the table changes nothing."
        )
        return
    rows, current = table(d)
    if not os.path.lexists(os.path.join(d, FILE)):
        print(
            "This business has stated no decision rights. Each seat's requests go to its accountable "
            f"person. Write {FILE} with `put rights`, then `sign rights`."
        )
        return
    known = schemes()
    if a.as_ and a.as_ not in known:
        fail("unknown scheme. Use one of: " + ", ".join(sorted(known)))
    if a.json:
        print(json.dumps({"in_force": rows, "file_in_place_is_approved": current}, indent=2))
        return
    if not current:
        print(
            "The file has changed since it was approved. What follows is the approved table, which is in force."
        )
    if not rows:
        print("No approved table yet: sign it with `sign rights`.")
    scheme = known.get(a.as_) if a.as_ else None
    for r in rows:
        about = f" ({r['category']})" if r.get("category") else ""
        print(f"\n{r['id']}{about}: {r.get('about', '')}".rstrip())
        if not scheme:
            for part in PARTS:
                who = [r["decides"]] if part == "decides" else r.get(part, [])
                if who:
                    print(f"  {part.replace('_', ' '):<12} {', '.join(who)}")
            continue
        for role in scheme["roles"]:
            who = []
            for part in role["from"]:
                who += [r["decides"]] if part == "decides" else r.get(part, [])
            print(f"  {role['name']:<12} {', '.join(dict.fromkeys(who)) or '-'}")
    if scheme:
        print(f"\nRead as {scheme['title']}. {scheme['note']}")


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd("rights", cmd_rights, "who decides what: the decision rights in force")
    p.add_argument("--as", dest="as_", help="read the table in a named scheme: raci, rapid, daci, mocha")
    p.add_argument("--json", action="store_true")
    p.add_argument(
        "--propose",
        metavar="PACK",
        help="add the rows a pack offers, for a person to complete and sign. Name a shipped pack or one this "
        "business loaded from a file, or give the path to a pack file",
    )
    p.add_argument("--by", help="the listed person taking up the rows, with --propose")


def waiting_on(d, rec, names, valid_hours):
    """Requests in a kind of task whose row names one of these people to agree, that they have not yet
    answered and that are still waiting on a person or were approved and not yet used."""
    used = {e.get("approval") for e in rec if e["type"] == "gate" and e.get("approval")}
    reviewed = {}
    for e in rec:
        if e["type"] == "review":
            reviewed[e.get("ref")] = e
    closed = {e.get("ref") for e in rec if e["type"] == "superseded"}
    out = []
    for g in rec:
        if g["type"] != "gate" or g.get("decision") != "needs_approval" or g["id"] in closed:
            continue
        r = reviewed.get(g["id"])
        if r and (r["id"] in used or r.get("outcome") != "approved"):
            continue
        if r and (now() - ts(r["ts"])).total_seconds() > valid_hours * 3600:
            continue
        waiting, objection = agreement(d, rec, g)
        if not objection and any(n in names for n in waiting):
            out.append(g)
    return out
