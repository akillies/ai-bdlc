# SPDX-License-Identifier: Apache-2.0
"""Conformance: the adoption level a business has reached, the data dictionary, and migration between versions."""

import datetime as dt
import glob
import json
import os

from .base import KIT, SPEC_VERSION, fail, load, now, person, policy, save, seats, today, ts
from .checks import validate
from .documents import ATTESTATIONS, DEMAND, FOUNDING
from .inventory import skills_due
from .metering import compute
from .record import (
    append,
    from_elsewhere,
    levels_of,
    of,
    read_record,
    record_types,
    recorded_limits,
    unchanged_since,
    verify_chain,
)
from .switches import restricts


def conformance(d):
    """The adoption level a business has reached (spec §12): the highest level with nothing missing
    at it or below it. Returns (level, {level: [what is missing]})."""
    errs = validate(d)
    missing = {1: [f"{len(errs)} validation problem(s); run `validate`"] if errs else [], 2: [], 3: [], 4: []}
    try:
        comp = load(os.path.join(d, "COMPASS.json"))
        pri = load(os.path.join(d, "PRIORITIES.json"))
        rm = load(os.path.join(d, "roles", "role-map.json"))
        bnd = load(os.path.join(d, "BOUNDARIES.json"))
    except (OSError, ValueError) as e:
        return 0, {1: [f"a core file is missing or not valid JSON: {e}"], 2: [], 3: [], 4: []}
    pol, rec = policy(d), read_record(d)
    names = {p["name"] for p in rm["people"]}
    changed = not unchanged_since(d, os.path.join(d, "PRIORITIES.json"), "priorities_reviewed")
    missing[1] += directed(comp, pri, rm, names, pol, changed) + one_measure(d, comp)
    if stage(d, rec) == "foundation":
        missing[0] = founding(d, comp, rm, names, rec)
    missing[2] += recorded(d, rec, pri, bnd)
    missing[3] += enforced(d, rec, bnd, names, pol)
    missing[4] += measured(d, rec, pol)
    level = 0
    for n in (1, 2, 3, 4):
        if missing[n] or missing.get(0):  # a business in Stage 0 is at level 0 until it leaves
            break
        level = n
    return level, missing


# What a business folder governs (spec §3). Anything else in it is kept there by the business's own
# word (`kept_here`) or belongs in another home.
GOVERNED = frozenset((
    "bdlc.json", "COMPASS.json", "PRIORITIES.json", "BOUNDARIES.json", "REGISTER.json", "ONTOLOGY.json",
    "policy.json", "lines.json", "POSITION.json", "PLAN.json", "SIGNALS.json", "EXPERIMENTS.json",
    "VOICE.json", "MAP.md", "WORKING-KNOWLEDGE.md", "roles", "seats", "actions", "evaluations", "record",
    "history", "workspace", "carry-forward", "entry", "to-engineering", "from-engineering", "packs",
))  # fmt: skip


# Files a tool leaves that are no one's knowledge, and what each governed folder holds.
TOOLING = frozenset((".git", ".gitignore", ".gitattributes", ".DS_Store", ".claude", ".mcp.json"))
SHAPES = {"roles": ".json", "seats": ".json", "actions": ".json", "evaluations": ".json", "entry": ".md"}
SHAPES["packs"] = ".json"
SHAPES["record"] = ("decisions.jsonl", ".lock")


def strays(d):
    """Where the boundaries say what is written where (spec §10.1): the files in this folder that the
    folder does not govern and the business has not said it keeps here."""
    path = os.path.join(d, "BOUNDARIES.json")
    homes = load(path).get("homes") if os.path.exists(path) else None
    if not isinstance(homes, dict):
        return []
    kept = GOVERNED | TOOLING | set(homes.get("kept_here") or ())
    out = [x for x in os.listdir(d) if x not in kept]
    for folder, suffix in SHAPES.items():  # inside a governed folder, only what that folder is for
        inside = os.path.join(d, folder)
        for x in os.listdir(inside) if os.path.isdir(inside) else ():
            if os.path.isfile(os.path.join(inside, x)) and not x.endswith(suffix) and x not in TOOLING:
                out.append(f"{folder}/{x}")
    return sorted(out)


def stage(d, rec=None):
    """The stage the business is in, read from the record: the last time it entered or left Stage 0.
    The mark in bdlc.json is a copy. It is believed only for a folder whose record never mentions the
    stage, which is one begun before entering the stage was recorded."""
    moves = [
        e for e in (read_record(d) if rec is None else rec) if e["type"] in ("stage_entered", "stage_left")
    ]
    if moves:
        return moves[-1].get("stage") if moves[-1]["type"] == "stage_entered" else None
    mark = os.path.join(d, "bdlc.json")
    return load(mark).get("stage") if os.path.exists(mark) else None


def founding(d, comp, rm, names, rec):
    """Stage 0 (spec §14.2): what a business being formed has in place before it takes up the levels."""
    out = []
    approver = comp["approval"].get("approved_by")
    signed = unchanged_since(d, os.path.join(d, "COMPASS.json"), "document_approved", "compass")
    if not signed or approver not in names or not comp["why_we_exist"].get("text"):
        # A name typed into the file is not an approval: the record holds the hash of what was signed.
        out.append("the Compass is not filled in and approved by a listed person (`sign compass`)")
    decider = rm.get("decider")
    if decider not in names:
        out.append("no listed person is named as the one who decides")
    attested = {e["what"] for e in rec if e["type"] == "attestation" and e.get("by") == decider}
    out += [
        f"{decider or 'the decider'} has not attested '{k}': {text} (see `attest`)"
        for k, text in FOUNDING.items()
        if k not in attested and k not in DEMAND
    ]
    if not attested & set(DEMAND):
        out.append(
            f"{decider or 'the decider'} has not attested that someone outside wants the work: "
            + ", or ".join(f"'{k}' ({FOUNDING[k]})" for k in DEMAND)
            + " (see `attest`)"
        )
    real = False
    for p in sorted(glob.glob(os.path.join(d, "evaluations", "*.json"))):
        kept = load(p)
        away = {id(c) for c in from_elsewhere(d, kept)}  # another business's cases are not this one's
        real = real or any(
            isinstance(c, dict) and c.get("origin") in ("real", "redacted") and id(c) not in away
            for c in kept.get("cases", [])
        )
    if not real:
        out.append(
            "no kind of task has a case from real work yet (a case marked real or redacted): name one piece "
            "of repeatable work and keep its first case"
        )
    return out


def one_measure(d, comp):
    """The Compass names the money measure. A business with one line has one measure, so the line's is
    the Compass's. A bet whose number was promised by a date is reported once the date has passed."""
    out = []
    path = os.path.join(d, "lines.json")
    lines = load(path).get("lines", []) if os.path.exists(path) else []
    stated = (comp["how_we_know"].get("money_measure") or "").strip()
    if len(lines) == 1 and stated:
        line = (lines[0].get("money_measure") or "").strip()
        if line and line.casefold() != stated.casefold():
            out.append(
                f"the line measures money as '{line}' and the Compass as '{stated}'. One line has one "
                "measure: make lines.json say what the Compass says"
            )
    for n, bet in enumerate(comp["where_we_are_heading"].get("bets", []), 1):
        due = bet.get("number_due")
        try:
            late = bool(due) and dt.date.fromisoformat(due) < today()
        except (TypeError, ValueError):
            out.append(f"bet {n}: 'number_due' is not a date written as YYYY-MM-DD")
            continue
        if late:
            out.append(
                f"bet {n}: the number that would end it was due on {due}. Set it in the Compass's kill "
                "criterion and remove or move the date"
            )
    return out


def directed(comp, pri, rm, names, pol, changed):
    """Level 1: a named person has set the direction and reviews the priorities each week."""
    out = []
    approver = comp["approval"].get("approved_by")
    if not approver or not comp["why_we_exist"].get("text"):
        out.append("Compass is not filled in and approved by a named person")
    if approver and approver not in names:
        out.append("Compass approver is not a listed person")
    reviewed = pri.get("reviewed_on")
    if not reviewed or (today() - dt.date.fromisoformat(reviewed)).days > pol["review_max_age_days"]:
        out.append("priority list has not been reviewed in the last week")
    elif changed:
        out.append("priority list has changed since it was last reviewed and signed")
    if not rm.get("decider"):
        out.append("no named person decides when the weekly review cannot agree")
    return out


def recorded(d, rec, pri, bnd):
    """Level 2: what agents do is recorded, bounded and attested."""
    out = []
    ok, msg = verify_chain(d)
    if not ok:
        out.append("decision record: " + msg)
    if not any(e["type"] in ("gate", "review") for e in rec) and seats(d):
        out.append("no agent actions or approvals in the decision record yet")
    if pri["scoreboard"].get("money") is None or pri["scoreboard"].get("trust") is None:
        out.append("scoreboard has no money or trust number")
    if not bnd["approval"].get("approved_by"):
        out.append("boundaries file is not approved by a named person")
    out += [
        f"orientation set is missing {f}"
        for f in ("MAP.md", "WORKING-KNOWLEDGE.md")
        if not os.path.exists(os.path.join(d, f))
    ]
    attested = {e["what"] for e in rec if e["type"] == "attestation"}
    out += [f"no named person has attested '{k}' (see `attest`)" for k in ATTESTATIONS if k not in attested]
    return out


def enforced(d, rec, bnd, names, pol):
    """Level 3: boundaries hold outside the agent, the stop works, and autonomy rests on evaluation."""
    out = []
    eo = bnd["enforced_outside_agent"]
    if eo.get("enforced") is not True or not eo.get("mechanism") or eo.get("attested_by") not in names:
        out.append(
            "no named person has attested that zones are enforced outside the agent, with the mechanism"
        )
    tests = of(rec, "stop_test")
    recent = tests and (now() - ts(tests[-1]["ts"])).days <= pol["stop_test_max_age_days"]
    if not tests or not tests[-1]["passed"] or not recent:
        out.append("no passed stop test on record within the stated interval")
    for s in seats(d):
        level = levels_of(rec, s)
        for c, cat in s["categories"].items():
            if not cat.get("counter_measure"):
                out.append(f"{s['id']}/{c}: no paired counter-measure")
            if level[c] >= 2 and not passed_evaluations(rec, c):
                out.append(f"{s['id']}/{c}: acts without per-action approval and has no passed evaluation")
    return out


def measured(d, rec, pol):
    """Level 4: evaluations are kept current and the return on automation is measured."""
    out = []
    for s in seats(d):
        for c, level in levels_of(rec, s).items():
            ev = passed_evaluations(rec, c) if level >= 2 else []
            if ev and (now() - ts(ev[-1]["ts"])).days > pol["revalidation_days"]:
                out.append(f"{s['id']}/{c}: evaluation not rerun within {pol['revalidation_days']} days")
    out += [
        f"{r['key']}: spend with no measured return"
        for r in compute(d)
        if r["cost"] > 0 and r["contribution"] == 0
    ]
    if not any(e["type"] == "outcome" for e in rec):
        out.append("no outcomes recorded, so return on automation is not measured")
    return out


def passed_evaluations(rec, category):
    return [e for e in of(rec, "evaluation", None, category) if e["passed"]]


def cmd_data(a):
    """The data dictionary: every kind of thing the folder holds, every file with
    its schema, and every kind of record entry. For whoever loads this elsewhere."""
    d = a.dir
    onto = (
        load(os.path.join(d, "ONTOLOGY.json"))
        if os.path.exists(os.path.join(d, "ONTOLOGY.json"))
        else load(os.path.join(KIT, "domains", "core.json"))
    )
    out = {
        "specification": SPEC_VERSION,
        "kinds": [
            {
                "kind": k["kind"],
                "personal_data": restricts(k, "personal_data"),
                "match": k.get("match", {}),
                "relates": k.get("relates", {}),
                **{f: k[f] for f in ("description", "also_called") if k.get(f)},
            }
            for k in onto["kinds"]
        ],
        "files": {
            os.path.basename(p)[:-12]: "schemas/" + os.path.basename(p)
            for p in sorted(glob.glob(os.path.join(KIT, "schemas", "*.schema.json")))
        },
        "record": {
            "envelope": load(os.path.join(KIT, "schemas", "record-types.json"))["envelope"],
            "types": record_types(),
        },
    }
    if a.json:
        print(json.dumps(out, indent=2))
        return
    print(
        f"{len(out['kinds'])} kinds of thing ({sum(k['personal_data'] for k in out['kinds'])} may hold personal data), "
        f"{len(out['files'])} file schemas, {len(out['record']['types'])} kinds of record entry. Use "
        "--json for the full dictionary."
    )


def close_evaluation_history(d):
    """Earlier versions of evaluation sets were once kept under history/, which is open to seats. They
    hold held-back cases, so they are moved inside evaluations/, which is closed. Returns how many."""
    old, new = os.path.join(d, "history", "evaluations"), os.path.join(d, "evaluations", ".history")
    names = sorted(os.listdir(old)) if os.path.isdir(old) else []
    for n in names:
        os.makedirs(new, exist_ok=True)
        target, k = os.path.join(new, n), 0
        while os.path.exists(target):  # never over a version already there
            k += 1
            target = os.path.join(new, f"{n}.moved{k}")
        os.replace(os.path.join(old, n), target)
    return len(names)


def into_the_record(d, by):
    """A folder begun before the record held a seat's budgets, or the stage, has them only in files.
    The person migrating vouches for the files as they stand, and from then on the record decides."""
    rec, out = read_record(d), []
    for s in seats(d):
        if recorded_limits(rec, s["id"]) is None:
            note = "budgets as the seat's file stated them at migration"
            append(d, "seat_registered", seat=s["id"], levels={}, limits=s["limits"], by=by, note=note)
            out.append(f"the budgets of {s['id']}")
    mark = os.path.join(d, "bdlc.json")
    staged = [e for e in rec if e["type"] in ("stage_entered", "stage_left")]
    if not staged and os.path.exists(mark) and load(mark).get("stage") == "foundation":
        append(d, "stage_entered", stage="foundation", by=by, note="as bdlc.json stated at migration")
        out.append("Stage 0")
    return out


def cmd_migrate(a):
    """Stamp or update the folder's specification version. Each future change to a
    file format adds its step here, so an older folder can always be brought forward."""
    d = a.dir
    person(d, a.by, "migrate the folder")
    mark = os.path.join(d, "bdlc.json")
    old = load(mark)["specification"] if os.path.exists(mark) else None
    moved = close_evaluation_history(d)
    if moved:
        e = append(d, "migrated", from_version=old, to_version=SPEC_VERSION, by=a.by, moved=moved)
        print(f"{e['id']}: {moved} earlier versions of evaluation sets moved inside the closed folder")
    brought = into_the_record(d, a.by)
    if brought:
        print("Now held by the record, where a change to a file cannot alter it: " + "; ".join(brought))
    if old == SPEC_VERSION:
        print(f"already at specification {SPEC_VERSION}")
        return
    kept = load(mark) if old else {}
    save(
        mark,
        {
            **{k: v for k, v in kept.items() if k not in ("specification", "created", "migrated")},
            "specification": SPEC_VERSION,
            "created": kept.get("created"),
            "migrated": today().isoformat(),
        },
    )
    print(
        append(d, "migrated", from_version=old, to_version=SPEC_VERSION, by=a.by)["id"]
        + f": folder is now at specification {SPEC_VERSION}"
    )


def cmd_conformance(a):
    level, L = conformance(a.dir)
    names = {0: "not yet conforming", 1: "Compass", 2: "Record", 3: "Governed", 4: "Compounding"}
    founding_now = stage(a.dir) == "foundation"
    if founding_now:
        left = len(L.get(0, []))
        print(
            "Stage 0, foundation: "
            + (
                f"{left} thing{'s' if left != 1 else ''} to put in place"
                if left
                else "everything is in place"
            )
            + ". Leave it with `foundation --leave` when ready"
        )
        for m in L.get(0, []):
            print(f"  to leave Stage 0: {m}")
    print(f"Conformance level {level}: {names[level]}")
    for n in (1, 2, 3, 4):
        for m in L[n]:
            print(f"  to reach level {n}: {m}")
    if not a.json:
        waiting = []
        for p_ in sorted(glob.glob(os.path.join(a.dir, "roles", "*.json"))):
            if not p_.endswith("role-map.json") and not load(p_).get("approval", {}).get("approved_by"):
                waiting.append("role:" + os.path.basename(p_)[:-5])
        empty = [
            os.path.basename(p_)[:-5]
            for p_ in sorted(glob.glob(os.path.join(a.dir, "evaluations", "*.json")))
            if not load(p_)["cases"]
        ]
        stale = skills_due(a.dir)
        if stale:
            n = len(stale)
            print(
                f"  {n} skill{'s' if n != 1 else ''} due for a bake off on the model now in use"
                + (": " + ", ".join(stale) if a.all else "  (--all lists them)")
            )
        out_of_place = strays(a.dir)
        if out_of_place:
            n = len(out_of_place)
            print(
                f"  {n} thing{'s' if n != 1 else ''} in this folder belong{'s' if n == 1 else ''} in another "
                "home, by the boundaries: " + ", ".join(out_of_place)
            )
        if waiting:
            print(
                f"  {len(waiting)} role pack{'s' if len(waiting) != 1 else ''} waiting for approval"
                + (
                    ": " + ", ".join(waiting) + "   approve with `sign role:<id>`"
                    if a.all
                    else "  (--all lists them)"
                )
            )
        if empty:
            print(
                f"  {len(empty)} kind{'s' if len(empty) != 1 else ''} of task "
                + ("wait until the work exists" if founding_now else "with no evaluation cases yet")
                + (
                    ": " + ", ".join(empty)
                    if a.all
                    else "  (--all lists them; a seat stays at draft and approve without them)"
                )
            )
    if a.json:
        print(
            json.dumps(
                {"level": level, "stage": stage(a.dir), "missing": L, "strays": strays(a.dir)}, indent=2
            )
        )


def cmd_foundation(a):
    """Stage 0 (spec §14.2): enter it, see what is left, or leave it. Entering and leaving are the
    decider's, and both are recorded."""
    d = a.dir
    mark = os.path.join(d, "bdlc.json")
    meta = load(mark) if os.path.exists(mark) else {"specification": SPEC_VERSION}
    now_in = stage(d)
    if not a.enter and not a.leave:
        if now_in != "foundation":
            print("This business is not in Stage 0. A business still being formed enters it with --enter")
            return
        left = conformance(d)[1].get(0, [])
        print("Stage 0, foundation. " + ("Still to put in place:" if left else "Everything is in place."))
        for m in left:
            print(f"  {m}")
        return
    person(d, a.by, "change the stage")
    decider = load(os.path.join(d, "roles", "role-map.json")).get("decider")
    if a.by != decider:
        fail(f"the stage is changed by {decider or 'the decider, and none is named'}")
    if a.enter:
        if now_in == "foundation":
            fail("this business is already in Stage 0")
        meta["stage"] = "foundation"
        save(mark, meta)
        print(append(d, "stage_entered", stage="foundation", by=a.by)["id"] + ": the business is in Stage 0")
        return
    if now_in != "foundation":
        fail("this business is not in Stage 0")
    left = conformance(d)[1].get(0, [])
    if left:
        fail("Stage 0 is not finished: " + "; ".join(left))
    meta.pop("stage", None)
    save(mark, meta)
    print(append(d, "stage_left", stage="foundation", by=a.by)["id"] + ": the business has left Stage 0")


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd("conformance", cmd_conformance, "report the adoption level and what is missing for the next")
    p.add_argument("--json", action="store_true")
    p.add_argument("--all", action="store_true")
    p = cmd(
        "foundation", cmd_foundation, "Stage 0, for a business being formed: enter, see what is left, leave"
    )
    p.add_argument("--enter", action="store_true")
    p.add_argument("--leave", action="store_true")
    p.add_argument("--by")
    p = cmd("data", cmd_data, "the data dictionary: kinds, file schemas and record entry types")
    p.add_argument("--json", action="store_true")
    p = cmd("migrate", cmd_migrate, "bring a business folder up to this kit's specification version")
    p.add_argument("--by", required=True)
