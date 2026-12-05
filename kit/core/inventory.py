# SPDX-License-Identifier: Apache-2.0
"""How much of the business is written, tested and portable: an inventory a buyer or auditor can check."""

import glob
import hashlib
import json
import os

from .base import fail, load, people, person, policy, seats
from .learning import lessons
from .record import append, file_hash, read_record, unchanged_since, verify_chain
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


def skill_hash(skill):
    """A digest of a skill as written: what it does, its steps and its size. What it was last tested
    on is a note about the skill and not part of it."""
    body = {k: v for k, v in skill.items() if k != "tested_on"}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


def proved_on(d, rec, role, skill):
    """The model versions on which this skill, as it is written today, passed the benchmark as it
    stands today, newest last. A pass on other cases, or by an earlier wording, proves nothing here."""
    bench = benchmark_path(d, role, skill["id"])
    if not os.path.exists(bench):
        return []
    now = (file_hash(bench), skill_hash(skill))
    return [
        e["model_version"]
        for e in rec
        if e["type"] == "bakeoff"
        and e.get("role") == role
        and e.get("skill") == skill["id"]
        and e.get("passed")
        if (e.get("bench_hash"), e.get("skill_hash")) == now
    ]


def skills_due(d):
    """Skills decay (spec §7): a skill is due for a bake off when the model its role's seat runs on
    is not one the skill in use has been proved on. A skill with no benchmark and no note of what it
    was proved on makes no claim, and is not listed. A note of what a skill was tested on counts only
    in a pack a person approved as it stands."""
    rec, out = read_record(d), []
    for s in seats(d):
        now_on = (s.get("model") or {}).get("version") or ""
        path = os.path.join(d, "roles", s["role"] + ".json")
        signed = unchanged_since(d, path, "document_approved", "role:" + s["role"])
        for k in load(path).get("skills", []) if os.path.exists(path) else []:
            on = proved_on(d, rec, s["role"], k) + ([k["tested_on"]] if k.get("tested_on") and signed else [])
            has_cases = os.path.exists(benchmark_path(d, s["role"], k["id"]))
            if now_on and (on or has_cases or k.get("tested_on")) and now_on not in on:
                last = f"proved on {on[-1]}" if on else "not proved as it stands"
                out.append(f"{s['role']}/{k['id']} ({last}, seat runs {now_on})")
    return sorted(set(out))


def read_results(path, bench):
    """A results file, checked before anything is computed from it. Returns (scorer, model, variants)
    with each variant as {case id: passed}. A mistake in the file is the person's to correct, and is
    said as one."""
    try:
        results = load(path)
    except (OSError, ValueError) as e:
        fail(f"the results file cannot be read as JSON ({e})")
    if not isinstance(results, dict) or not isinstance(results.get("variants"), dict):
        fail('the results file must be an object with "scorer", "model_version" and "variants"')
    wanted, variants = [c["id"] for c in bench["cases"]], {}
    for name, scored in results["variants"].items():
        if not isinstance(scored, list) or not all(isinstance(r, dict) for r in scored):
            fail(f"variant '{name}' must be a list of scores, one for each case")
        got = {}
        for r in scored:
            if not isinstance(r.get("id"), str) or r.get("pass") not in (True, False) or r["id"] in got:
                fail(
                    f"variant '{name}': each score names a case once and says \"pass\": true or false. "
                    f"This one does not: {json.dumps(r)[:120]}"
                )
            got[r["id"]] = r["pass"]
        missing = [c for c in wanted if c not in got]
        if missing:
            fail(
                f"every case must be scored for every variant. '{name}' is missing: "
                + ", ".join(missing[:10])
            )
        variants[name] = got
    return results.get("scorer"), results.get("model_version"), variants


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
    person(d, a.by, "record a bake off")
    if not a.role or not a.skill:
        fail("give --role and --skill with --results")
    pack_path = os.path.join(d, "roles", a.role + ".json")
    pack = load(pack_path) if os.path.exists(pack_path) else fail("no such role")
    skill = next((k for k in pack.get("skills", []) if k["id"] == a.skill), None)
    if not skill:
        fail(f"the role '{a.role}' holds no skill called '{a.skill}'")
    errs = []
    bench_path = benchmark_path(d, a.role, a.skill)
    bench = validate_file(bench_path, "skill-benchmark", errs)
    if errs or not bench:
        fail(
            f"the skill has no benchmark that can be read at evaluations/skills/{a.role}.{a.skill}.json: "
            + ("; ".join(errs) or "the file is missing")
        )
    need, ids = policy(d)["min_skill_cases"], [c["id"] for c in bench["cases"]]
    if len(set(ids)) != len(ids):
        fail("the benchmark names a case more than once. Each case is a different real task")
    if len(ids) < need:
        fail(f"the benchmark has {len(ids)} cases; at least {need} are needed for a result that counts")
    mark = bench.get("pass_mark", 0.9)
    if isinstance(mark, bool) or not isinstance(mark, (int, float)) or not 0.5 <= mark <= 1:
        fail("the benchmark's pass_mark must be between 0.5 and 1")
    scorer, model, variants = read_results(a.results, bench)
    role_seats = {s["id"] for s in seats(d) if s["role"] == a.role}
    if not scorer or scorer in role_seats:
        fail("results must name a scorer, and a seat must not score its own role's skill (spec §7)")
    if scorer not in people(d) and scorer not in {x["id"] for x in seats(d)}:
        fail("the scorer must be a listed person or another seat")
    if not isinstance(model, str) or not model or INCUMBENT not in variants:
        fail(f"results must name the model_version and score the skill in use as the variant '{INCUMBENT}'")
    rates = {name: round(sum(got[c] for c in ids) / len(ids), 4) for name, got in variants.items()}
    best = max(rates.values())
    winner = INCUMBENT if rates[INCUMBENT] == best else sorted(k for k, v in rates.items() if v == best)[0]
    passed = rates[INCUMBENT] >= mark
    e = append(
        d,
        "bakeoff",
        role=a.role,
        skill=a.skill,
        model_version=model,
        n=len(ids),
        rates=rates,
        winner=winner,
        passed=passed,
        scorer=scorer,
        by=a.by,
        bench_hash=file_hash(bench_path),  # the result stands for these cases and this wording only
        skill_hash=skill_hash(skill),
    )
    table = ", ".join(f"{k} {v:.0%}" for k, v in sorted(rates.items(), key=lambda kv: -kv[1]))
    print(f"{e['id']}: {a.role}/{a.skill} on {model}, {len(ids)} cases: {table}")
    if winner != INCUMBENT:
        print(
            f"'{winner}' did better than the skill in use. Put its steps in the pack (`put role:{a.role}`), "
            "approve it, run the bake off again, and tell the people who use it what changed and why."
        )
    elif passed:
        print(f"The skill in use is proved on {model}, as it is written today and on these cases.")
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
    p.add_argument("--by", help="the listed person recording the result")
