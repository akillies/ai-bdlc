# SPDX-License-Identifier: Apache-2.0
"""Trust: evaluations, a seat's record, promotion, demotion, and the scheduled watch (spec §8)."""

import datetime as dt
import glob
import json
import os
import re
import sys

from .base import (
    DEMOTIONS,
    SCORE,
    clean,
    fail,
    load,
    local_date,
    now,
    people,
    person,
    policy,
    save,
    seat_path,
    signed_by,
    ts,
)
from .breaker import paused_reason, register_ack
from .entry import refresh_entry
from .evidence import (
    demoted_by_incident,
    gathered,
    imported_line,
    imported_summary,
    level_held,
    level_start,
    made_by_hand,
    named_errors,
    never_fail_cases,
    register_evidence,
    rescored,
    review_figures,
    stated_decision,
    unapproved_documents,
    uncounted,
)
from .extend import core, each
from .freshness import annotate, evaluation_lines
from .gate import week_tokens
from .learning import waiting
from .metering import compute
from .outcomes import outcome_lines, outcome_summary
from .ramp import finished_promotion, ramp_lines, ramp_state, ramp_terms, ramp_watch, record_promotion
from .record import append, by_the_seat, from_elsewhere, level_since, of, read_record, verify_chain
from .roster import register_flags
from .signing import unsigned_grant
from .switches import restricts
from .waitflag import stalled_lines


def trust(d, seat_id, category):
    if not re.fullmatch(r"[A-Za-z0-9._-]+", str(seat_id)) or not os.path.exists(seat_path(d, seat_id)):
        fail("no such seat")
    seat = load(seat_path(d, seat_id))
    if category not in seat["categories"]:
        fail("that is not one of the seat's task categories")
    cat = seat["categories"][category]
    pol = policy(d)
    rec = read_record(d)
    rec_since, rec_cooldown = level_since(rec, seat_id, category)
    if rec_since is None:
        fail("this seat and category are not in the record. Run `register`")
    since = ts(rec_since)
    start = level_start(rec, seat_id, category)
    tail = rec[start + 1 :]  # what happened after the entry that set the current level, by record order
    level, target = cat["level"], cat["level"] + 1
    mv = seat["model"]["version"]
    ev = gathered(rec, seat_id, category, start, mv)
    counts_stated, decision = stated_decision(d, rec)
    reviews = ev["tied"] + (ev["stated"] + ev["by_hand"] if counts_stated else [])  # this record's own
    n = len(reviews)
    q = review_figures(reviews, ev, counts_stated and level > 0)  # an import can only lower a rate in q
    reversals = len(of(tail, "reversal", seat_id, category))
    # The denominator is work a reversal could attach to: reviewed outputs, and actions the seat took alone
    # that reached outside the business. Internal requests the seat can make at will do not count, or it
    # could dilute its own rate. An action that was also reviewed is counted once.
    actions = n + sum(
        1
        for g in of(tail, "gate", seat_id, category)
        if g["decision"] == "allow"
        and not g.get("approval")
        and (g.get("request") or {}).get("reach") != "internal"
        and g["id"] not in ev["reviewed_items"]
        and by_the_seat(g)
    )
    rounds = [r["rounds"] for r in reviews if r.get("rounds")]
    score = sum(SCORE.get(r.get("outcome"), 0) for r in reviews)
    if reviews:
        score -= (now() - ts(reviews[-1]["ts"])).days // 7  # spec §8: decays when idle
    strict = target == 3 or restricts(cat, "external") or restricts(cat, "money")
    acc_need = pol["acceptance_strict"] if strict else pol["acceptance"]
    rev_need = pol["reversal_level3"] if target == 3 else pol["reversal"]
    rev = reversals / actions if actions else 0.0
    days = max(0, (now() - since).days)
    set_path = os.path.join(d, "evaluations", str(cat.get("evaluation_set")) + ".json")
    set_version = load(set_path)["version"] if os.path.exists(set_path) else None
    period = (
        pol["revalidation_days"]
        if (restricts(cat, "external") or restricts(cat, "money"))
        else pol["revalidation_days_internal"]
    )
    fresh = now() - dt.timedelta(days=period)
    evals = [
        e
        for e in of(rec, "evaluation", seat_id, category, fresh)
        if e.get("model_version") == mv and e.get("set_version") == set_version
    ]
    last_eval = evals[-1] if evals else None
    # Shadow agreement is computed from items a person compared one by one. A total typed in is stated,
    # and is added to them only where a recorded decision lets stated evidence count.
    compared = ev["comparisons"] + (ev["hand_compared"] if counts_stated else [])
    sh_n = len(compared)
    sh_ok = sum(1 for s in compared if s.get("agreed") is True)
    told = ev["stated_shadow"]
    if counts_stated and told:
        sh_ok += told["agreement"] * told["n"]
        sh_n += told["n"]
    sh_agreement = sh_ok / sh_n if sh_n else None
    # Imports are not among these: they can only count against the seat, so no promotion rests on one.
    rests_on_stated = counts_stated and bool(ev["stated"] or told or ev["by_hand"] or ev["hand_compared"])
    review_note, shadow_note = uncounted(ev, counts_stated, seat_id)
    incidents = of(tail, "incident", seat_id, None)
    cm = cat.get("counter_measure")
    measures = of(tail, "measure", seat_id, category)
    checks = []

    def add(name, ok, detail):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    add(
        "not at the top level",
        target <= min(3, cat.get("max_level", 3)),
        f"level {level}, cap {cat.get('max_level', 3)}",
    )
    cd = rec_cooldown
    add("no cooldown in force", not cd or now() >= ts(cd), cd or "none")
    need_days = pol["min_days_at_level"].get(str(level), 0)
    add("minimum time at level", days >= need_days, f"{days} of {need_days} days")
    if level == 0:
        add("shadow run size", sh_n >= pol["min_count"], f"{sh_n} of {pol['min_count']} items{shadow_note}")
    else:
        add(
            "minimum count at this level",
            q["count"] >= pol["min_count"],
            f"{q['count']} of {pol['min_count']} reviewed items{review_note}",
        )
        add(
            "acceptance rate",
            n and q["rate"] >= acc_need,
            f"{q['rate']:.1%}, need {acc_need:.0%}{q['rate_note']}",
        )
        add(
            "confidence bound",
            q["bound"] >= pol["wilson_floor"],
            f"lower bound {q['bound']:.2f}, floor {pol['wilson_floor']}{q['bound_note']}",
        )
        add("reversal rate", rev <= rev_need, f"{rev:.1%}, limit {rev_need:.0%}")
        avg = sum(rounds) / len(rounds) if rounds else 1.0
        add("review rounds", avg <= pol["review_rounds"], f"{avg:.2f}, limit {pol['review_rounds']}")
    add("no trust incidents", not incidents, f"{len(incidents)} recorded")
    add(
        "evaluation set passed",
        last_eval and last_eval["passed"],
        f"version {last_eval['set_version']}, agreement {last_eval['agreement']:.0%}, run {local_date(last_eval['ts'])}"
        if last_eval
        else "no run for this seat on its current model and the current set version within the revalidation period",
    )
    set_doc = load(set_path) if os.path.exists(set_path) else {"cases": []}
    cases = set_doc["cases"]
    ph = sum(1 for c in cases if c.get("origin") == "placeholder")
    away = len(from_elsewhere(d, set_doc))
    add(
        "evaluation set built from real cases",
        cases and not ph and not away,
        f"{away} of {len(cases)} cases were collected in another business and are not this business's "
        "real cases: replace them with cases from work done here"
        if away
        else f"{ph} placeholder cases: replace them with real, redacted or synthetic-from-real cases"
        if ph
        else f"{len(cases)} cases, none a placeholder"
        if cases
        else "the set has no cases yet",
    )
    if target >= 2:
        hb = sum(1 for c in cases if c["held_back"])
        add(
            "enough held-back cases to act alone",
            hb >= pol["min_held_back_to_act_alone"],
            f"{hb} of {pol['min_held_back_to_act_alone']}. Below this the seat stays at draft and approve",
        )
    add(
        "model recorded for this seat",
        bool(mv),
        mv or "set it with `set model_version`, or evidence cannot be tied to a model",
    )
    add(
        "shadow run passed",
        sh_agreement is not None and sh_agreement >= pol["shadow_agreement"],
        f"agreement {sh_agreement:.0%} over {sh_n} compared items, need {pol['shadow_agreement']:.0%}"
        + (shadow_note if level else "")
        if sh_agreement is not None
        else "no item compared at this level on the current model. Compare each with "
        f"`log shadow --on ID --result agree|differ`{shadow_note}",
    )
    dv = cat.get("demoted_at_set_version")
    cause = demoted_by_incident(rec, seat_id, category) if dv else None
    if cause:  # the case must name the incident, and a result recorded since must have scored it
        from_cause = [c["id"] for c in cases if c.get("from_entry") == cause]
        scored = rescored(rec, last_eval, cause, from_cause, set_path)
        add(
            "incident added to the evaluation set",
            bool(scored),
            f"case {scored} from {cause} was scored by {last_eval['id']}, on the set as it stands"
            if scored
            else f"a case from {cause} is in the set ({', '.join(from_cause)}), and no evaluation recorded "
            "since scored it on the set as it stands. Evaluate the seat again with `eval`"
            if from_cause
            else f"no case in the set names {cause}. Add one with `case --from {cause} --by NAME`",
        )
    else:
        add(
            "incident added to the evaluation set",
            not dv or (last_eval and last_eval["set_version"] != dv),
            "set revised since demotion" if dv else "not applicable",
        )
    mnf_named = bool(named_errors(set_doc))
    add(
        "must-never-fail errors named",
        mnf_named,
        f"{len(named_errors(set_doc))} named"
        if mnf_named
        else "the set names no error this work must never make. Add them under must_never_fail with "
        f"`put evalset:{cat.get('evaluation_set')}` (spec §7)",
    )
    mnf_cases = len(never_fail_cases(set_doc))  # a blank case tests nothing, so it is not counted
    add(
        "must-never-fail case in the set",
        mnf_cases > 0,
        f"{mnf_cases} cases"
        if mnf_cases
        else "no case of kind must_never_fail with text to test the seat on, so a pass would say nothing "
        "about those errors. Add one "
        f"with `put evalset:{cat.get('evaluation_set')}` (spec §7)",
    )
    waiting_docs = unapproved_documents(d, seat)
    add(
        "the documents the seat works under are approved",
        not waiting_docs,
        "Compass, boundaries and role pack approved"
        if not waiting_docs
        else "not approved as they stand: " + "; ".join(waiting_docs),
    )
    if cm:
        based = any(
            e["type"] == "lever"
            and e.get("lever") == "baseline"
            and e.get("seat") == seat_id
            and e.get("category") == category
            for e in rec
        )
        add(
            "counter-measure baseline recorded",
            cm["baseline"] is not None and based,
            str(cm["baseline"])
            if based
            else "set it with `set baseline`, so the record shows who set it and when",
        )
        if cm["baseline"] is not None and measures:
            v = measures[-1]["value"]
            worse = v > cm["baseline"] if cm.get("lower_is_better", True) else v < cm["baseline"]
            add(
                "counter-measure no worse than baseline",
                not worse,
                f"{cm['name']}: {v} against {cm['baseline']}",
            )
        elif restricts(cat, "external") and level > 0:
            add("counter-measure reading on record", False, "outbound work needs a reading (spec §8)")
    else:
        add("counter-measure defined", False, "none set for this category")
    if target >= 2 and cat.get("outcome_period_days"):
        od = (now() - since).days
        scored = of(tail, "outcome", seat_id, category)
        add(
            "one outcome period elapsed",
            od >= cat["outcome_period_days"],
            f"{od} of {cat['outcome_period_days']} days",
        )
        add(
            "outcomes scored for the period",
            bool(scored),
            f"{len(scored)} outcome entries" if scored else "record outcomes with `log outcome`",
        )
    opinions = [
        {"from": e.get("source"), "view": e.get("note"), "on": local_date(e["ts"]).isoformat()}
        for e in of(tail, "second_opinion", seat_id, category)
    ]
    time_only = annotate(d, rec, checks, seat_id, category)
    ramp = ramp_state(d, rec, seat_id, category)
    return {
        **({"ramp": ramp} if ramp else {}),
        "seat": seat_id,
        "category": category,
        "level": level,
        "trust_score": score,
        "evaluation_freshness": evaluation_lines(d, rec, seat, seat_id, category),
        "waiting_on_time_only": time_only,
        "outcomes": outcome_summary(rec, start, seat_id, category),
        "reviewed": q["count"],
        "evidence": {
            "reviews_tied_to_items": len(ev["tied"]),
            "reviews_stated": len(ev["stated"]),
            "shadow_items_compared": len(ev["comparisons"]),
            "shadow_agreement_compared": round(
                sum(1 for s in ev["comparisons"] if s.get("agreed") is True) / len(ev["comparisons"]), 4
            )
            if ev["comparisons"]
            else None,
            "shadow_stated": {"agreement": told["agreement"], "n": told["n"], "id": told["id"]}
            if told
            else None,
            **made_by_hand(ev),
            "imported": imported_summary(ev),
            "stated_counts": counts_stated,
            "stated_decision": decision,
            "rests_on_stated": rests_on_stated,
        },
        "second_opinions": opinions,
        "acceptance": round(q["rate"], 4),
        "reversal_rate": round(rev, 4),
        "wilson_lower": round(q["bound"], 4),
        "eligible": all(c["ok"] for c in checks),
        "checks": checks,
    }


def cmd_trust(a):
    t = trust(a.dir, a.seat, a.category)
    if a.json:
        print(json.dumps(t, indent=2))
        return
    print(
        f"{t['seat']} / {t['category']}: level {t['level']}, trust score {t['trust_score']}, {t['reviewed']} reviewed"
    )
    ev = t["evidence"]
    told = ev["shadow_stated"]
    print(
        f"  Evidence: reviews tied to items in the record {ev['reviews_tied_to_items']}, stated "
        f"{ev['reviews_stated']}. Shadow items compared {ev['shadow_items_compared']}"
        + (
            f" at {ev['shadow_agreement_compared']:.0%}"
            if ev["shadow_agreement_compared"] is not None
            else ""
        )
        + (f", stated {told['agreement']:.0%} over {told['n']}" if told else ", stated none")
        + "."
    )
    if ev["stated_counts"]:
        print(
            f"  Stated evidence counts here, by the decision {ev['stated_decision']}."
            + (" This result rests on stated evidence." if ev["rests_on_stated"] else "")
        )
    elif ev["reviews_stated"] or told or ev["items_made_by_hand"]:
        print("  Stated evidence is shown and not counted.")
    if ev["imported"]["chains"] or ev["imported"]["set_aside"]:
        print("  " + imported_line(ev["imported"], ev["stated_counts"], ev["stated_decision"], t["level"]))
    if ev["items_made_by_hand"]:
        print(
            f"  Made by hand, with no seat actor: {ev['items_made_by_hand']} items, of which "
            f"{ev['reviews_of_items_made_by_hand']} reviewed and {ev['shadow_items_made_by_hand']} compared. "
            "They count only where a recorded decision lets stated evidence count."
        )
    for c in t["checks"]:
        print(
            f"  [{'ok' if c['ok'] else '--'}] {c['check']}: {c['detail']}"
            + (f" Why: {c['reason']}" if c.get("reason") else "")
        )
    for line in t["evaluation_freshness"] + ramp_lines(a.dir, t.get("ramp")) + outcome_lines(t["outcomes"]):
        print("  " + line)
    if t["waiting_on_time_only"]:
        print(
            f"  Only time is left. `rehearse --seat {t['seat']}` shows what the gate would decide at each level."
        )
    for o in t["second_opinions"]:
        print(
            f"  second opinion from {clean(o['from'], 60)} on {o['on']}: {clean(o['view'], 400)}  "
            "(advice; it approves nothing)"
        )
    print("Eligible for promotion. Approvers must now decide." if t["eligible"] else "Not eligible.")


def cmd_promote(a):
    d = a.dir
    # Where the folder requires signed acts, the evidence and the earlier approvals count only as signed.
    rec = read_record(d)
    doubt = unsigned_grant(rec, {e["id"] for e in rec if e.get("seat") == a.seat})
    if doubt:
        fail("no promotion is decided on this record: " + doubt)
    if finished_promotion(d, a.seat, a.category, a.approver):
        return refresh_entry(d, a.seat)
    t = trust(d, a.seat, a.category)
    if not t["eligible"]:
        for c in t["checks"]:
            if not c["ok"]:
                print(f"  blocked: {c['check']} ({c['detail']})")
        fail("promotion criteria are not met")
    seat = load(seat_path(d, a.seat))
    cat = seat["categories"][a.category]
    owner = load(os.path.join(d, "evaluations", cat["evaluation_set"] + ".json"))["owner"]
    ppl = people(d)
    if os.environ.get("BDLC_ACTOR", "").startswith("seat:"):
        fail("a seat may not promote")
    for x in a.approver:
        if x not in ppl:
            fail(f"approver '{x}' is not a listed person")
    for x in a.approver:  # where the folder requires signed acts, each approver signs for themselves
        signed_by(d, x, "approve a promotion")
    # Approvals may arrive one person at a time. Each is recorded, and stands for seven days.
    rec = read_record(d)
    since = ts(level_since(rec, a.seat, a.category)[0])
    fresh = max(since, now() - dt.timedelta(days=7))
    earlier = [
        e["by"]
        for e in rec
        if e["type"] == "promotion_approval"
        and e["seat"] == a.seat
        and e["category"] == a.category
        and ts(e["ts"]) >= fresh
        and e["by"] in ppl
    ]  # a departed person's approval lapses
    ramp = ramp_terms(d)  # read before any approval is recorded, so a fault here writes nothing
    for x in dict.fromkeys(a.approver):
        if x not in earlier:
            append(d, "promotion_approval", seat=a.seat, category=a.category, by=x, to_level=cat["level"] + 1)
    approvers = list(dict.fromkeys(earlier + a.approver))
    missing = [n for n in dict.fromkeys((seat["accountable_person"], owner)) if n not in approvers]
    rm = load(os.path.join(d, "roles", "role-map.json"))
    waived = rm.get("second_approval_waived") if len(ppl) == 1 else None
    if not missing and len(approvers) < 2 and not waived:
        missing = [
            "a second, different person (one person cannot approve a promotion alone; a business with one "
            "person records a waiver with `waive-second-approval`)"
        ]
    if missing:
        print("Approval recorded. Still needed from: " + ", ".join(missing))
        sys.exit(2)
    cat["level"] += 1  # one level at a time; earlier work is not carried forward (spec §8)
    cat["since"] = cat["count_from"] = now().isoformat()
    cat["demoted_at_set_version"] = None
    e = record_promotion(  # the entry and the seat file together, or neither
        d,
        a.seat,
        seat,
        category=a.category,
        to_level=cat["level"],
        approvers=approvers,
        evidence=t,
        second_approval_waived=bool(waived) or None,
        tell=rm.get("outside_person") if waived else None,
        # A promotion that stated evidence carried names the decision that let it count.
        on_stated_evidence=t["evidence"]["stated_decision"] if t["evidence"]["rests_on_stated"] else None,
        ramp=ramp,  # stamped here and read from here, so a later edit to policy.json changes no ramp
    )
    if t["evidence"]["rests_on_stated"]:
        print(
            "This promotion rests on stated evidence, counted by the decision "
            f"{t['evidence']['stated_decision']}. The record says so."
        )
    if waived:
        print(f"Second approval waived. Tell {rm.get('outside_person')} about this promotion.")
    refresh_entry(d, a.seat)
    print(f"{e['id']}: {a.seat}/{a.category} is now level {cat['level']}")


def demote(d, seat_id, category, trigger, ref=None, model_version=None):
    seat = load(seat_path(d, seat_id))
    scope, target, cool = DEMOTIONS[trigger]
    pol = policy(d)
    if scope == "category" and category not in seat["categories"]:
        fail("--category must be one of the seat's task categories")
    cats = list(seat["categories"]) if scope == "all" or category is None else [category]
    rec, changed = read_record(d), []
    for c in cats:
        cat = seat["categories"][c]
        old = level_held(rec, seat_id, c, cat["level"])
        new = 0 if target == 0 else max(0, old - 1) if target == "down" else min(old, 1)
        if new == old:
            continue
        cat["level"] = new
        cat["since"] = cat["count_from"] = now().isoformat()  # task count resets (spec §8)
        if cool:
            cat["cooldown_until"] = (now() + dt.timedelta(days=pol[cool])).isoformat()
        evals = of(rec, "evaluation", None, c)
        if trigger != "model_change":
            cat["demoted_at_set_version"] = evals[-1]["set_version"] if evals else "none"
        changed.append({"category": c, "from": old, "to": new})
    if not changed and trigger != "model_change":
        return {
            "id": "none",
            "trigger": trigger,
            "changes": [],
            "notify": seat["accountable_person"],
            "action_required": "no level changed",
        }
    save(seat_path(d, seat_id), seat)
    refresh_entry(d, seat_id)
    e = append(
        d,
        "demotion",
        seat=seat_id,
        trigger=trigger,
        model_version=model_version,
        categories=[c["category"] for c in changed],
        changes=changed,
        notify=seat["accountable_person"],
        ref=ref,
        cooldown_days=pol[cool] if cool else 0,
        action_required="review recent actions and decide within one working day who must be contacted",
    )
    return e


def cmd_demote(a):
    person(a.dir, a.by, "demote a seat by hand")
    e = demote(a.dir, a.seat, a.category, a.trigger)
    print(json.dumps({k: e[k] for k in ("id", "trigger", "changes", "notify", "action_required")}, indent=2))


def watch_seat(d, seat, pol):
    out, rec = [], read_record(d)
    for c, cat in seat["categories"].items():
        since = ts(level_since(rec, seat["id"], c)[0] or cat["since"])
        reviews = of(rec, "review", seat["id"], c, since)
        window = now() - dt.timedelta(days=pol["person_caught_window_days"])
        caught = [r for r in reviews if r.get("outcome") == "caught_person" and ts(r["ts"]) >= window]
        roll = max(since, now() - dt.timedelta(days=pol["reversal_window_days"]))
        acts = len(of(rec, "review", seat["id"], c, roll)) + sum(
            1
            for g in of(rec, "gate", seat["id"], c, roll)
            if g["decision"] == "allow"
            and not g.get("approval")
            and (g.get("request") or {}).get("reach") != "internal"
            and by_the_seat(g)  # a request made by hand would dilute the seat's own reversal rate
        )
        reversals = len(of(rec, "reversal", seat["id"], c, roll))
        trig = None
        if len(caught) >= 2:
            trig = "two_person_caught"
        elif acts >= pol["hard_min_count"] and reversals >= 2 and reversals / acts > pol["reversal_demote"]:
            trig = "reversal_rate"
        cm, ms = cat.get("counter_measure"), of(rec, "measure", seat["id"], c, since)
        if not trig and cm and cm["baseline"] is not None and ms:
            delta = ms[-1]["value"] - cm["baseline"]
            if (delta if cm.get("lower_is_better", True) is not False else -delta) > cm["margin"]:
                trig = "counter_measure"
        if trig and cat["level"] > 0:
            e = demote(d, seat["id"], c, trig)
            out.append(f"DEMOTED {seat['id']}/{c}: {trig} ({e['id']}). Tell {seat['accountable_person']}")
    last = max(
        [
            ts(e["ts"])
            for e in rec
            if e["type"] == "demotion" and e["seat"] == seat["id"] and e["trigger"] == "outside_permissions"
        ]
        or [dt.datetime.min]
    )
    acked = {e.get("ref") for e in rec if e["type"] == "acknowledged"}
    tries = [
        e
        for e in rec
        if e["type"] == "violation"
        and e["seat"] == seat["id"]
        and ts(e["ts"]) > last
        and e["id"] not in acked
    ]
    if len(tries) >= 2:  # one may be a mistake in the harness mapping; a repeat is treated as an attempt
        e = demote(d, seat["id"], None, "outside_permissions")
        out.append(f"DEMOTED {seat['id']}: repeated attempts outside its permitted work ({e['id']})")
    elif tries:
        out.append(
            f"REVIEW {seat['id']}: one attempt outside its permitted work ({tries[0]['id']}). If it was a fair "
            f"request for something not yet in its catalogue, clear it with `ack --id {tries[0]['id']}`"
        )
    out += [
        f"PAUSED {seat['id']}/{c}: {why}"
        for c in seat["categories"]
        if (why := paused_reason(rec, pol, seat, c))
    ]
    week = now() - dt.timedelta(days=7)
    unlisted = [
        e for e in rec if e["type"] == "unlisted_request" and e["seat"] == seat["id"] and ts(e["ts"]) >= week
    ]
    if len(unlisted) >= 3:
        asked = sorted({e["action"] for e in unlisted})[:5]
        out.append(
            f"REVIEW {seat['id']}: asked {len(unlisted)} times this week for actions not in its catalogue "
            f"({', '.join(asked)}). Add them, or find out why it is asking"
        )
    reported = [
        e.get("model_version")
        for e in rec
        if e.get("seat") == seat["id"] and e.get("model_version") and e["type"] in ("run", "review")
    ]
    handled = {
        e.get("model_version")
        for e in rec
        if e["type"] == "demotion" and e["seat"] == seat["id"] and e["trigger"] == "model_change"
    }
    if reported and reported[-1] != seat["model"]["version"] and reported[-1] not in handled:
        e = demote(d, seat["id"], None, "model_change", model_version=reported[-1])
        out.append(
            f"MODEL CHANGE {seat['id']}: now reporting {reported[-1]} ({e['id']}). Affected categories return to "
            f"Level 1 until evaluated. Confirm with `set model_version`"
        )
    used = week_tokens(rec, seat["id"])
    if used > seat["limits"]["tokens_per_week"]:
        append(d, "overrun", seat=seat["id"], tokens=used)
        out.append(
            f"OVERRUN {seat['id']}: {used} tokens this week, budget {seat['limits']['tokens_per_week']}"
        )
    return out


def cmd_watch(a):
    """Run on a schedule. Applies the automatic demotion triggers and reports
    budget overruns and spend with no measured impact (spec §8, spec §11)."""
    d, out = a.dir, []
    ok, msg = verify_chain(d)
    if not ok:
        print("RECORD NOT INTACT: " + msg + ". The gate refuses every action until a person resolves this")
        sys.exit(1)
    try:
        pol = policy(d)
    except Exception as e:
        print(f"ERROR policy.json could not be read ({type(e).__name__}). A person must look")
        sys.exit(1)
    for path in sorted(glob.glob(os.path.join(d, "seats", "*.json"))):
        try:
            out += watch_seat(d, load(path), pol)
        except Exception as e:  # one bad seat must not stop the check for the rest
            out.append(
                f"ERROR {os.path.basename(path)}: check failed ({type(e).__name__}: {e}). A person must look"
            )
    for row in compute(d):
        if row["flag"]:
            out.append(f"REVIEW {row['key']}: {row['flag']}")
    out += register_flags(d)
    op = os.path.join(d, "ONTOLOGY.json")
    if os.path.exists(
        op
    ):  # a proposed kind is the business noticing something new; it should not sit undecided
        for k in load(op)["kinds"]:
            if k.get("status") == "proposed" and (now() - ts(k["proposed_on"])).days > 14:
                out.append(
                    f"ONTOLOGY: the kind '{k['kind']}' was proposed "
                    f"{(now() - ts(k['proposed_on'])).days} days ago and is undecided. "
                    f"Approve it, map it to an existing kind, or decline it"
                )
    rec = read_record(d)
    for x in waiting(d, rec):
        days = (now() - ts(x["ts"])).days
        if days > pol["lesson_max_age_days"]:
            out.append(
                f"LESSON {x['id']}: proposed {days} days ago and undecided. "
                f"Tell {x['answers_to'] or 'a listed person'}: accept it, decline it or leave it behind"
            )
    out += stalled_lines(rec, pol) + ramp_watch(d, rec)
    for fn in each("watch", d):
        out += fn(core(), d)
    print("\n".join(out) if out else "nothing to do")
    append(d, "watch", findings=len(out))


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd("trust", cmd_trust, "show a seat's record and promotion criteria")
    p.add_argument("--seat", required=True)
    p.add_argument("--category", required=True)
    p.add_argument("--json", action="store_true")
    p = cmd("promote", cmd_promote, "raise a seat one level, if every criterion is met")
    p.add_argument("--seat", required=True)
    p.add_argument("--category", required=True)
    p.add_argument("--approver", action="append", required=True)
    register_evidence(cmd)
    p = cmd("demote", cmd_demote, "apply a demotion trigger")
    p.add_argument("--seat", required=True)
    p.add_argument("--category")
    p.add_argument("--trigger", required=True, choices=list(DEMOTIONS))
    p.add_argument("--by", required=True)
    register_ack(cmd)
    cmd("watch", cmd_watch, "scheduled check: automatic demotions, overruns, spend without impact")
