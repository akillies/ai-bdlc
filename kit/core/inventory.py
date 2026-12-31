# SPDX-License-Identifier: Apache-2.0
"""How much of the business is written, tested and portable: an inventory a buyer or auditor can check."""

import glob
import hashlib
import json
import os
import re
from types import SimpleNamespace

from .base import fail, load, people, person, policy, seats
from .learning import lessons
from .record import append, file_hash, from_elsewhere, levels_of, read_record, unchanged_since, verify_chain
from .schemas import validate_file
from .stats import holm, mcnemar_exact, paired_difference, wilson_interval
from .switches import restricts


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
    cats = [(s_["id"], c, level) for s_ in seats(d) for c, level in levels_of(rec, s_).items()]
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
                    if s_["cases"]
                    and not any(c.get("origin") == "placeholder" for c in s_["cases"])
                    and not from_elsewhere(d, s_)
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
                str(n): sum(1 for _, _, level in cats if level == n) for n in range(4)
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
ALPHA = 0.05  # a challenger takes the place of the skill in use only below this, after correction
WORSE_BY = -0.10  # a new model is flagged when the paired difference may be worse than ten points
VARIANT = re.compile(r"[a-z0-9][a-z0-9_.-]{0,47}")


def benchmark_path(d, role, skill):
    return os.path.join(d, "evaluations", "skills", f"{role}.{skill}.json")


def skill_hash(skill):
    """A digest of a skill as written: what it does, its steps and its size. What it was last tested
    on is a note about the skill and not part of it."""
    body = {k: v for k, v in skill.items() if k != "tested_on"}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


def decision_cases(bench):
    """The cases a result is decided on. A case marked for development may be shown to whoever writes
    a variant, and so decides nothing."""
    return [c for c in bench["cases"] if c.get("use", "decision") == "decision"]


def set_hash(bench):
    """A digest of the decision cases and the mark. Adding or changing a decision case makes it a new
    set; a change to a development case does not."""
    body = [[c["id"], c["task"], c["good"], restricts(c, "must_pass")] for c in decision_cases(bench)]
    body = {"cases": sorted(body), "pass_mark": bench.get("pass_mark", 0.9)}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


def proved_on(d, rec, role, skill, place=None):
    """Where this skill, as it is written today, passed the benchmark as it stands today, newest last,
    as (model version, "proved" or "checked"). A pass on other cases, or by an earlier wording, proves nothing here,
    and neither does a pass in another place than the one the seat runs in."""
    bench = benchmark_path(d, role, skill["id"])
    if not os.path.exists(bench):
        return []
    now = (file_hash(bench), skill_hash(skill))
    return [
        (e["model_version"], "proved" if e.get("proved") else "checked")
        for e in rec
        if e["type"] == "bakeoff"
        and e.get("role") == role
        and e.get("skill") == skill["id"]
        and e.get("passed")
        and (e.get("bench_hash"), e.get("skill_hash")) == now
        and (not place or not e.get("runs_in") or e["runs_in"] == place)
    ]


def skills_due(d):
    """Skills decay (spec §7): a skill is due for a bake off when the model its role's seat runs on
    is not one the skill in use has passed on. A skill with no benchmark and no note of what it
    was proved on makes no claim, and is not listed. A note of what a skill was tested on counts only
    in a pack a person approved as it stands."""
    rec, out = read_record(d), []
    for s in seats(d):
        model = s.get("model") or {}
        now_on = model.get("version") or ""
        path = os.path.join(d, "roles", s["role"] + ".json")
        signed = unchanged_since(d, path, "document_approved", "role:" + s["role"])
        for k in load(path).get("skills", []) if os.path.exists(path) else []:
            on = proved_on(d, rec, s["role"], k, model.get("runs_in"))
            on += [(k["tested_on"], "tested")] if k.get("tested_on") and signed else []
            has_cases = os.path.exists(benchmark_path(d, s["role"], k["id"]))
            if now_on and (on or has_cases or k.get("tested_on")) and now_on not in [m for m, _ in on]:
                last = f"{on[-1][1]} on {on[-1][0]}" if on else "not proved as it stands"
                out.append(f"{s['role']}/{k['id']} ({last}, seat runs {now_on})")
    return sorted(set(out))


def read_results(path, bench):
    """A results file, checked before anything is computed from it. Returns (scorer, model, place,
    variants) with each variant as {case id: [passed on each run]}. A mistake in the file is the
    person's to correct, and is said as one."""
    try:
        results = load(path)
    except (OSError, ValueError) as e:
        fail(f"the results file cannot be read as JSON ({e})")
    if not isinstance(results, dict) or not isinstance(results.get("variants"), dict):
        fail('the results file must be an object with "scorer", "model_version" and "variants"')
    wanted, variants = [c["id"] for c in decision_cases(bench)], {}
    known = {c["id"] for c in bench["cases"]}
    for name, scored in results["variants"].items():
        if not VARIANT.fullmatch(name):
            fail(
                f"a variant's name is a short word in lower case, such as 'current' or 'rewrite'. Not: {name[:60]}"
            )
        if not isinstance(scored, list) or not all(isinstance(r, dict) for r in scored):
            fail(f"variant '{name}' must be a list of scores, one for each case")
        got = {}
        for r in scored:
            runs = r.get("pass")
            runs = [runs] if runs in (True, False) else runs
            ok = isinstance(runs, list) and runs and all(x is True or x is False for x in runs)
            if not isinstance(r.get("id"), str) or not ok or r["id"] in got or len(runs) > 50:
                fail(
                    f"variant '{name}': each score names a case once and says \"pass\": true or false, "
                    f"or a list of them, one for each run. This one does not: {json.dumps(r)[:120]}"
                )
            if r["id"] in known:
                got[r["id"]] = runs
        missing = [c for c in wanted if c not in got]
        if missing:
            fail(
                f"every case must be scored for every variant. '{name}' is missing: "
                + ", ".join(missing[:10])
            )
        variants[name] = {c: got[c] for c in wanted}
    return results.get("scorer"), results.get("model_version"), results.get("runs_in"), variants


def majority(runs):
    return sum(runs) * 2 > len(runs)


def export_cases(a, bench, bench_path):
    """The benchmark written one case to a line, with `id`, `input` and `target`, the form evaluation
    tools read. The cases are still closed to seats wherever the file is put."""
    person(a.dir, a.by, "export a benchmark")
    with open(a.export, "w") as f:
        for c in bench["cases"]:
            line = {
                "id": c["id"],
                "input": c["task"],
                "target": c["good"],
                "metadata": {"use": c.get("use", "decision"), "must_pass": restricts(c, "must_pass")},
            }
            f.write(json.dumps(line) + "\n")
    e = append(
        a.dir,
        "benchmark_exported",
        role=a.role,
        skill=a.skill,
        by=a.by,
        n=len(bench["cases"]),
        bench_hash=file_hash(bench_path),
    )
    print(
        f"{e['id']}: {len(bench['cases'])} cases written to {a.export}, one to a line. "
        "Keep the file where no seat can read it."
    )


def judge(d, a, bench, variants, mark, model, place):
    """What a scored bake off shows: each variant's rate, the paired comparison with the skill in
    use, whether the pass counts as checked or proved, and how it compares with the last model."""
    pol, ids = policy(d), [c["id"] for c in decision_cases(bench)]
    n = len(ids)
    runs = min(len(r) for got in variants.values() for r in got.values())
    won = {name: [majority(got[c]) for c in ids] for name, got in variants.items()}
    count = {name: sum(v) for name, v in won.items()}
    steady = {name: sum(all(got[c]) for c in ids) for name, got in variants.items()}
    rates = {name: round(k / n, 4) for name, k in count.items()}
    must = [c["id"] for c in decision_cases(bench) if restricts(c, "must_pass")]
    failed_must = {name: [c for c in must if not all(got[c])] for name, got in variants.items()}
    low, high = wilson_interval(count[INCUMBENT], n)

    # The skill in use against each challenger, on the cases where they differ.
    paired, raw = {}, {}
    for name in sorted(variants):
        if name == INCUMBENT:
            continue
        wins = sum(1 for x, y in zip(won[name], won[INCUMBENT], strict=True) if x and not y)
        losses = sum(1 for x, y in zip(won[name], won[INCUMBENT], strict=True) if y and not x)
        paired[name], raw[name] = (wins, losses), mcnemar_exact(wins, losses)
    adjusted = holm(raw)
    better = sorted((p, name) for name, p in adjusted.items() if p < ALPHA and not failed_must[name])
    winner = better[0][1] if better else INCUMBENT

    # How often these same decision cases have already chosen between variants.
    sha, rec = set_hash(bench), read_record(d)
    earlier = [
        e for e in rec if e["type"] == "bakeoff" and e.get("role") == a.role and e.get("skill") == a.skill
    ]
    decided_before = sum(1 for e in earlier if e.get("set_sha") == sha and e.get("decided"))
    limit = pol["max_decisions_per_case_set"]
    worn = decided_before >= limit

    passed = rates[INCUMBENT] >= mark and not failed_must[INCUMBENT]
    short = []
    if n < pol["min_skill_cases_proved"]:
        short.append(f"{n} decision cases, and proof needs {pol['min_skill_cases_proved']}")
    if runs < pol["min_runs_per_case"]:
        short.append(
            f"{runs} run{'s' if runs != 1 else ''} of each case, and proof needs {pol['min_runs_per_case']}"
        )
    if low < pol["wilson_floor"]:
        short.append(f"lower bound {low:.0%} is under the floor of {pol['wilson_floor']:.0%}")
    if worn:
        short.append(f"these cases have already decided {decided_before} bake offs")
    proved = passed and not short

    # Against the last model these same cases were run on.
    before = next(
        (
            e
            for e in reversed(earlier)
            if e.get("set_sha") == sha
            and (e.get("model_version"), e.get("runs_in")) != (model, place)
            and isinstance((e.get("cases") or {}).get(INCUMBENT), dict)
            and set(e["cases"][INCUMBENT]) == set(ids)
        ),
        None,
    )
    regressed, against = None, None
    if before:
        old = [majority(before["cases"][INCUMBENT][c]) for c in ids]
        diff, d_low, _ = paired_difference(won[INCUMBENT], old)
        regressed, against = d_low < WORSE_BY and diff < 0, (before["model_version"], sum(old), d_low)

    return SimpleNamespace(
        n=n,
        runs=runs,
        won=won,
        count=count,
        steady=steady,
        rates=rates,
        failed_must=failed_must,
        low=low,
        paired=paired,
        adjusted=adjusted,
        winner=winner,
        sha=sha,
        decided_before=decided_before,
        limit=limit,
        passed=passed,
        short=short,
        proved=proved,
        regressed=regressed,
        against=against,
    )


def say_bakeoff(e, a, r, variants, model, place, scorer):
    """The result as a person reads it: each rate with its interval, the paired comparison, and what
    the pass does and does not show."""
    where = f"{model} in {place}" if place else model
    times = f"{r.runs} run{'s' if r.runs != 1 else ''}"
    print(
        f"{e['id']}: {a.role}/{a.skill} on {where} · {r.n} decision cases (set {r.sha[:4]}) × {times}"
        f" · scorer {scorer}"
    )
    for name in sorted(variants, key=lambda k: (k != INCUMBENT, -r.count[k], k)):
        lo, hi = wilson_interval(r.count[name], r.n)
        print(
            f"  {name:<10} {r.count[name]}/{r.n}  {r.rates[name]:.0%}  95% interval {lo:.0%} to {hi:.0%}"
            f"  passes every run: {r.steady[name]}/{r.n}"
        )
    for name, (wins, losses) in sorted(r.paired.items()):
        print(
            f"  paired: {name} better on {wins}, worse on {losses}, same on {r.n - wins - losses}"
            f" · exact McNemar p = {r.adjusted[name]:.2f}" + (" (Holm)" if len(r.paired) > 1 else "")
        )
    if r.failed_must[INCUMBENT]:
        print("  The skill in use failed a case it must pass: " + ", ".join(r.failed_must[INCUMBENT]))
    if r.winner != INCUMBENT:
        print(
            f"  '{r.winner}' beat the skill in use on the cases where they differ. Put its steps in the pack "
            f"(`put role:{a.role}`), approve it, and tell the people who use it what changed and why. "
            "Prove it on fresh cases, not on the ones that chose it."
        )
    elif r.paired:
        print("  NO DETECTABLE DIFFERENCE. The skill in use keeps its place.")
        if any(r.rates[k] > r.rates[INCUMBENT] for k in r.paired):
            print(
                "  A person may still adopt a variant on judgment. Say so in the reason when the pack is approved."
            )
    if r.proved:
        print(f"  On {where}: PROVED, as the skill is written today and on these cases.")
    elif r.passed:
        print(f"  On {where}: CHECKED, not PROVED ({'; '.join(r.short)}).")
    else:
        print(f"  The skill in use fell short of its mark on {where}. It stays due until it passes.")
    if r.against:
        verdict = (
            "WORSE beyond the ten-point margin" if r.regressed else "not worse beyond the ten-point margin"
        )
        print(f"  Against {r.against[0]}, same cases: {r.against[1]} → {r.count[INCUMBENT]}, {verdict}.")
    if r.paired and r.decided_before + 1 >= r.limit:
        print(
            f"  These cases have now decided {r.decided_before + 1} bake offs since they last changed. "
            "Add fresh decision cases."
        )


def cmd_bakeoff(a):
    """Run of a skill's benchmark, recorded. A person or a separate model scores each variant of the
    skill on every decision case, on each run; this checks the result, compares the variants case by
    case, and refuses a seat scoring its own skill. With no results it lists what is due (spec §7).

    A bake off is a guard against a skill getting worse. The skill in use keeps its place unless a
    challenger beats it in a paired test, and a small set of cases can show a skill was checked but
    not that it is proved."""
    d = a.dir
    if not a.results and not a.export:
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
    pol = policy(d)
    if len({c["id"] for c in bench["cases"]}) != len(bench["cases"]):
        fail("the benchmark names a case more than once. Each case is a different real task")
    if a.export:
        return export_cases(a, bench, bench_path)
    need, ids = pol["min_skill_cases"], [c["id"] for c in decision_cases(bench)]
    if len(ids) < need:
        fail(
            f"the benchmark has {len(ids)} decision cases; at least {need} are needed for a result that counts"
        )
    mark = bench.get("pass_mark", 0.9)
    if isinstance(mark, bool) or not isinstance(mark, (int, float)) or not 0.5 <= mark <= 1:
        fail("the benchmark's pass_mark must be between 0.5 and 1")
    scorer, model, place, variants = read_results(a.results, bench)
    role_seats = {s["id"] for s in seats(d) if s["role"] == a.role}
    if not scorer or scorer in role_seats:
        fail("results must name a scorer, and a seat must not score its own role's skill (spec §7)")
    if scorer not in people(d) and scorer not in {x["id"] for x in seats(d)}:
        fail("the scorer must be a listed person or another seat")
    if not isinstance(model, str) or not model or INCUMBENT not in variants:
        fail(f"results must name the model_version and score the skill in use as the variant '{INCUMBENT}'")
    if place is not None and (not isinstance(place, str) or not VARIANT.fullmatch(place)):
        fail('"runs_in" names the place the model ran, as the boundaries name it')
    b_path = os.path.join(d, "BOUNDARIES.json")
    declared = ((load(b_path).get("inference") or {}).get("places") or {}) if os.path.exists(b_path) else {}
    if place and declared and place not in declared:
        fail(f"'{place}' is not a place the boundaries declare under inference")

    r = judge(d, a, bench, variants, mark, model, place)
    e = append(
        d,
        "bakeoff",
        role=a.role,
        skill=a.skill,
        model_version=model,
        runs_in=place,
        n=r.n,
        runs=r.runs,
        rates=r.rates,
        cases=variants,  # every case, every run: the result can be analysed again from the record
        p_values={k: round(v, 4) for k, v in r.adjusted.items()} or None,
        winner=r.winner,
        passed=r.passed,
        proved=r.proved,
        decided=bool(r.paired),
        regressed=r.regressed,
        scorer=scorer,
        by=a.by,
        bench_hash=file_hash(bench_path),  # the result stands for these cases and this wording only
        skill_hash=skill_hash(skill),
        set_sha=r.sha,
    )

    say_bakeoff(e, a, r, variants, model, place, scorer)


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
    p.add_argument("--results", help="a file of scores for each variant of the skill, on every case and run")
    p.add_argument(
        "--export", help="write the benchmark's cases to this file, one to a line, for an evaluation tool"
    )
    p.add_argument("--by", help="the listed person recording the result")
