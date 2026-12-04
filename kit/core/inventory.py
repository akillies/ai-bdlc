# SPDX-License-Identifier: Apache-2.0
"""How much of the business is written, tested and portable: an inventory a buyer or auditor can check."""

import glob
import json
import os

from .base import fail, load, people, policy, seats
from .learning import lessons
from .record import append, read_record, verify_chain
from .schemas import validate_file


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


INCUMBENT = "current"  # the variant of a skill that is in the role's pack today


def benchmark_path(d, role, skill):
    return os.path.join(d, "evaluations", "skills", f"{role}.{skill}.json")


def proved_on(rec, role, skill):
    """The model versions on which the skill in use passed its benchmark, newest last."""
    return [
        e["model_version"]
        for e in rec
        if e["type"] == "bakeoff" and e.get("role") == role and e.get("skill") == skill and e.get("passed")
    ]


def skills_due(d):
    """Skills decay (spec §7): a skill is due for a bake off when the model its role's seat runs on
    is not one the skill in use has been proved on. A skill with no benchmark and no note of what it
    was proved on makes no claim, and is not listed."""
    rec, out = read_record(d), []
    for s in seats(d):
        now_on = (s.get("model") or {}).get("version") or ""
        path = os.path.join(d, "roles", s["role"] + ".json")
        for k in load(path).get("skills", []) if os.path.exists(path) else []:
            on = proved_on(rec, s["role"], k["id"]) + ([k["tested_on"]] if k.get("tested_on") else [])
            has_cases = os.path.exists(benchmark_path(d, s["role"], k["id"]))
            if now_on and (on or has_cases) and now_on not in on:
                last = f"proved on {on[-1]}" if on else "never run"
                out.append(f"{s['role']}/{k['id']} ({last}, seat runs {now_on})")
    return sorted(set(out))


def cmd_bakeoff(a):
    """Run of a skill's benchmark, recorded. A person or a separate model scores each variant of the
    skill on every case; this checks the result, names the variant that did best, and refuses a seat
    scoring its own skill. With no results it lists what is due (spec §7)."""
    d = a.dir
    if not a.results:
        due = skills_due(d)
        print(
            "Skills due for a bake off on the model now in use:" if due else "No skill is due for a bake off."
        )
        for x in due:
            print("  " + x)
        return
    if os.environ.get("BDLC_ACTOR", "").startswith("seat:"):
        fail("a bake off is recorded by a person, never by a seat")
    if not a.role or not a.skill:
        fail("give --role and --skill with --results")
    pack_path = os.path.join(d, "roles", a.role + ".json")
    pack = load(pack_path) if os.path.exists(pack_path) else fail("no such role")
    if not any(k["id"] == a.skill for k in pack.get("skills", [])):
        fail(f"the role '{a.role}' holds no skill called '{a.skill}'")
    errs = []
    bench = validate_file(benchmark_path(d, a.role, a.skill), "skill-benchmark", errs)
    if errs or not bench:
        fail(
            f"the skill has no benchmark that can be read at evaluations/skills/{a.role}.{a.skill}.json: "
            + ("; ".join(errs) or "the file is missing")
        )
    need = policy(d)["min_skill_cases"]
    if len(bench["cases"]) < need:
        fail(
            f"the benchmark has {len(bench['cases'])} cases; at least {need} are needed for a result that counts"
        )
    results = load(a.results)
    scorer, model, variants = results.get("scorer"), results.get("model_version"), results.get("variants")
    role_seats = {s["id"] for s in seats(d) if s["role"] == a.role}
    if not scorer or scorer in role_seats:
        fail("results must name a scorer, and a seat must not score its own role's skill (spec §7)")
    if scorer not in people(d) and scorer not in {x["id"] for x in seats(d)}:
        fail("the scorer must be a listed person or another seat")
    if not model or not isinstance(variants, dict) or INCUMBENT not in variants:
        fail(f"results must name the model_version and score the skill in use as the variant '{INCUMBENT}'")
    rates = {}
    for name, scored in variants.items():
        got = {r["id"]: bool(r["pass"]) for r in scored}
        missing = [c["id"] for c in bench["cases"] if c["id"] not in got]
        if missing:
            fail(
                f"every case must be scored for every variant. '{name}' is missing: "
                + ", ".join(missing[:10])
            )
        rates[name] = round(sum(got[c["id"]] for c in bench["cases"]) / len(bench["cases"]), 4)
    best = max(rates.values())
    winner = INCUMBENT if rates[INCUMBENT] == best else sorted(k for k, v in rates.items() if v == best)[0]
    passed = rates[INCUMBENT] >= bench.get("pass_mark", 0.9)
    e = append(
        d,
        "bakeoff",
        role=a.role,
        skill=a.skill,
        model_version=model,
        n=len(bench["cases"]),
        rates=rates,
        winner=winner,
        passed=passed,
        scorer=scorer,
    )
    table = ", ".join(f"{k} {v:.0%}" for k, v in sorted(rates.items(), key=lambda kv: -kv[1]))
    print(f"{e['id']}: {a.role}/{a.skill} on {model}, {len(bench['cases'])} cases: {table}")
    if winner != INCUMBENT:
        print(
            f"'{winner}' did better than the skill in use. Put its steps in the pack (`put role:{a.role}`), "
            "approve it, run the bake off again, and tell the people who use it what changed and why."
        )
    elif passed:
        print(f"The skill in use is proved on {model}.")
    else:
        print(f"The skill in use fell short of its mark on {model}. It stays due until a variant passes.")


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd(
        "quality",
        cmd_quality,
        "how much of the business is written, tested and portable: an inventory a buyer or auditor can check",
    )
    p.add_argument("--json", action="store_true")
    p = cmd("bakeoff", cmd_bakeoff, "run a skill's benchmark: list what is due, or record a scored result")
    p.add_argument("--role")
    p.add_argument("--skill")
    p.add_argument("--results", help="a file of scores for each variant of the skill, on every case")
