# SPDX-License-Identifier: Apache-2.0
"""Conformance: the adoption level a business has reached, the data dictionary, and migration between versions."""

import datetime as dt
import glob
import json
import os

from .base import KIT, SPEC_VERSION, load, now, person, policy, save, seats, today, ts
from .checks import validate
from .documents import ATTESTATIONS
from .metering import compute
from .record import append, of, read_record, record_types, unchanged_since, verify_chain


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
    missing[1] += directed(comp, pri, rm, names, pol, changed)
    missing[2] += recorded(d, rec, pri, bnd)
    missing[3] += enforced(d, rec, bnd, names, pol)
    missing[4] += measured(d, rec, pol)
    level = 0
    for n in (1, 2, 3, 4):
        if missing[n]:
            break
        level = n
    return level, missing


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
    if not eo.get("enforced") or not eo.get("mechanism") or eo.get("attested_by") not in names:
        out.append(
            "no named person has attested that zones are enforced outside the agent, with the mechanism"
        )
    tests = of(rec, "stop_test")
    recent = tests and (now() - ts(tests[-1]["ts"])).days <= pol["stop_test_max_age_days"]
    if not tests or not tests[-1]["passed"] or not recent:
        out.append("no passed stop test on record within the stated interval")
    for s in seats(d):
        for c, cat in s["categories"].items():
            if not cat.get("counter_measure"):
                out.append(f"{s['id']}/{c}: no paired counter-measure")
            if cat["level"] >= 2 and not passed_evaluations(rec, c):
                out.append(f"{s['id']}/{c}: acts without per-action approval and has no passed evaluation")
    return out


def measured(d, rec, pol):
    """Level 4: evaluations are kept current and the return on automation is measured."""
    out = []
    for s in seats(d):
        for c, cat in s["categories"].items():
            ev = passed_evaluations(rec, c) if cat["level"] >= 2 else []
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
                "personal_data": bool(k.get("personal_data")),
                "match": k.get("match", {}),
                "relates": k.get("relates", {}),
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


def cmd_migrate(a):
    """Stamp or update the folder's specification version. Each future change to a
    file format adds its step here, so an older folder can always be brought forward."""
    d = a.dir
    person(d, a.by, "migrate the folder")
    mark = os.path.join(d, "bdlc.json")
    old = load(mark)["specification"] if os.path.exists(mark) else None
    if old == SPEC_VERSION:
        print(f"already at specification {SPEC_VERSION}")
        return
    save(
        mark,
        {
            "specification": SPEC_VERSION,
            "created": (load(mark).get("created") if old else None),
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
                f"  {len(empty)} kind{'s' if len(empty) != 1 else ''} of task with no evaluation cases yet"
                + (
                    ": " + ", ".join(empty)
                    if a.all
                    else "  (--all lists them; a seat stays at draft and approve without them)"
                )
            )
    if a.json:
        print(json.dumps({"level": level, "missing": L}, indent=2))


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd("conformance", cmd_conformance, "report the adoption level and what is missing for the next")
    p.add_argument("--json", action="store_true")
    p.add_argument("--all", action="store_true")
    p = cmd("data", cmd_data, "the data dictionary: kinds, file schemas and record entry types")
    p.add_argument("--json", action="store_true")
    p = cmd("migrate", cmd_migrate, "bring a business folder up to this kit's specification version")
    p.add_argument("--by", required=True)
