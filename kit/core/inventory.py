# SPDX-License-Identifier: Apache-2.0
"""How much of the business is written, tested and portable: an inventory a buyer or auditor can check."""

import glob
import json
import os

from .base import load, seats
from .learning import lessons
from .record import read_record, verify_chain


def quality(d):
    """An inventory of how much of the business is written down, tested and
    portable. Every figure is counted from the folder and the record, so a buyer
    or an auditor can check it. It is an inventory and not a valuation."""
    rec = read_record(d)
    rm = load(os.path.join(d, "roles", "role-map.json"))
    names = {p["name"] for p in rm["people"]}
    packs = [
        load(p_)
        for p_ in sorted(glob.glob(os.path.join(d, "roles", "*.json")))
        if not p_.endswith("role-map.json")
    ]
    sets = [load(p_) for p_ in sorted(glob.glob(os.path.join(d, "evaluations", "*.json")))]
    cats = [(s_["id"], c, v) for s_ in seats(d) for c, v in s_["categories"].items()]
    routines = [r for pk in packs for r in pk["routines"]]
    passed = {(e["seat"], e["category"]) for e in rec if e["type"] == "evaluation" and e.get("passed")}
    lessons_ = lessons(rec)
    ok, msg = verify_chain(d)

    def share(n, total):
        return {"count": n, "of": total, "share": round(n / total, 3) if total else None}

    one_holder = [r["id"] for r in rm["roles"] if len([h for h in r["held_by"] if h in names]) <= 1]
    return {
        "written": {
            "compass_approved": bool(load(os.path.join(d, "COMPASS.json"))["approval"].get("approved_by")),
            "role_packs_approved": share(
                sum(1 for pk in packs if pk.get("approval", {}).get("approved_by")), len(packs)
            ),
            "routines_with_a_playbook": share(sum(1 for r in routines if r.get("playbook")), len(routines)),
            "guidance_entries": sum(len(pk["guidance"]) for pk in packs),
            "lessons_accepted": sum(
                1 for x in lessons_ if x["decided"] and x["decided"]["decision"] == "accepted"
            ),
        },
        "tested": {
            "task_categories": len({c for _, c, _ in cats}),
            "with_real_cases": share(
                sum(
                    1
                    for s_ in sets
                    if s_["cases"] and not any(c.get("origin") == "placeholder" for c in s_["cases"])
                ),
                len(sets),
            ),
            "with_thirty_held_back": share(
                sum(1 for s_ in sets if sum(1 for c in s_["cases"] if c["held_back"]) >= 30), len(sets)
            ),
            "seat_categories_with_a_passed_evaluation": share(
                sum(1 for sid, c, _ in cats if (sid, c) in passed), len(cats)
            ),
            "seat_categories_by_level": {
                str(n): sum(1 for _, _, v in cats if v["level"] == n) for n in range(4)
            },
        },
        "dependence_on_individuals": {
            "roles_with_one_person_or_none": share(len(one_holder), len(rm["roles"])),
            "roles": one_holder,
        },
        "record": {
            "entries": len(rec),
            "intact": ok,
            "detail": msg,
            "anchored": bool(os.environ.get("BDLC_ANCHOR")),
            "decisions_by_people": sum(
                1
                for e in rec
                if e["type"] in ("review", "answer", "promotion", "document_approved", "lesson_decided")
            ),
        },
        "portable": {
            "format": "plain JSON and Markdown files",
            "packs": load(os.path.join(d, "ONTOLOGY.json")).get("packs", []),
        },
        "note": (
            "Counted from the folder and the record. An inventory of what is written, tested and "
            "portable; not a valuation."
        ),
    }


def cmd_quality(a):
    q = quality(a.dir)
    if a.json:
        print(json.dumps(q, indent=2))
        return

    def pct(x):
        return f"{x['count']} of {x['of']}" + (f" ({x['share']:.0%})" if x["share"] is not None else "")

    w, t, dep, r = q["written"], q["tested"], q["dependence_on_individuals"], q["record"]
    print("How much of this business is in its model")
    print(
        f"  Written   Compass approved: {'yes' if w['compass_approved'] else 'no'}; role packs "
        f"approved: {pct(w['role_packs_approved'])}; "
        f"routines with a playbook: {pct(w['routines_with_a_playbook'])}; guidance entries: "
        f"{w['guidance_entries']}; lessons accepted: {w['lessons_accepted']}"
    )
    print(
        f"  Tested    {t['task_categories']} task categories; with real cases: "
        f"{pct(t['with_real_cases'])}; with thirty held back: "
        f"{pct(t['with_thirty_held_back'])}; seat categories with a passed evaluation: "
        f"{pct(t['seat_categories_with_a_passed_evaluation'])}"
    )
    print(
        "            seat categories by level: "
        + ", ".join(f"L{k}: {v}" for k, v in t["seat_categories_by_level"].items())
    )
    print(f"  People    roles resting on one person or none: {pct(dep['roles_with_one_person_or_none'])}")
    print(
        f"  Record    {r['entries']} entries; {r['detail']}; decisions by people: {r['decisions_by_people']}"
    )
    print("  " + q["note"])


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd(
        "quality",
        cmd_quality,
        "how much of the business is written, tested and portable: an inventory a buyer or auditor can check",
    )
    p.add_argument("--json", action="store_true")
