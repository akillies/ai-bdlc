#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Direction: goals, position, shares of effort, the score's computed inputs, drift, signals, experiments.

Optional. A business that has not written a plan is not held to any of this.
Once a plan exists, this layer connects the year to the day:

  goals        year, quarter, month and week goals, each naming its parent
  portfolios   shares of effort for run, grow, research and reserve
  allocation   where new money or compute goes when circumstances change
  drift        where effort went against where it was meant to go
  signals      vital signs with safe bands: cash, trust, brand, quality, voice
  experiments  split tests, campaigns and research bets, in one shape

It is loaded by bdlc.py when present and adds its own commands. Every rule it
applies is listed in spec/direction.md with the test that exercises it.
"""

import datetime as dt
import json
import os

RECORD_TYPES = {
    "checkpoint": "A person's decision on a goal's drift: continue, change, stop or pivot",
    "allocation": "A decision on where money or compute goes, by portfolio",
    "signal": "A reading of a vital sign or market signal",
    "experiment_result": "A result for one variant of an experiment",
    "experiment_decided": "A person's decision to keep, change or stop an experiment",
    "forecast_closed": "What an item was forecast to bring and what it brought",
}

PORTFOLIOS = ("run", "grow", "research", "reserve")
HORIZONS = ("year", "quarter", "month", "week")
UNALIGNED = ("lights-on", "obligation", "unplanned")
SIGNAL_KINDS = ("cash", "trust", "brand", "quality", "complaints", "voice", "pipeline", "custom")


def plan_path(d):
    return os.path.join(d, "PLAN.json")


def load_plan(core, d):
    return core.load(plan_path(d)) if os.path.exists(plan_path(d)) else None


def signed_plan(core, d):
    """The plan as a person approved it. A plan not yet approved, or edited since, does not weigh on the list."""
    plan = load_plan(core, d)
    approved = plan and (plan.get("approval") or {}).get("approved_by")
    return plan if approved and core.unchanged_since(d, plan_path(d), "document_approved", "plan") else None


def ancestors(goals, gid):
    """The chain from a goal up to its year goal."""
    by = {g["id"]: g for g in goals}
    out, seen = [], set()
    while gid in by and gid not in seen:
        seen.add(gid)
        out.append(by[gid])
        gid = by[gid].get("parent")
    return out


def dead(goals, gid):
    """A goal is dead when it, or any goal above it, was dropped or moved."""
    return any(g.get("status") in ("dropped", "moved") for g in ancestors(goals, gid))


# ---------------------------------------------------------------- validation


def validate(core, d, errs):
    def checked(name, schema):
        path = os.path.join(d, name)
        return core.validate_file(path, schema, errs) if os.path.exists(path) else None

    plan = checked("PLAN.json", "plan")
    checked("SIGNALS.json", "signals")
    experiments = checked("EXPERIMENTS.json", "experiments")
    voice = checked("VOICE.json", "voice")
    pos_doc = checked("POSITION.json", "position")
    names = set(core.people(d))
    signed_docs = (
        ("PLAN.json", "plan", plan),
        ("POSITION.json", "position", pos_doc),
        ("VOICE.json", "voice", voice),
    )
    for name, doc_name, doc in signed_docs:
        core.changed_since_signed(d, name, doc_name, doc, errs)
    econ = (pos_doc or {}).get("economics") or {}
    if econ.get("recurring_revenue", 0) > econ.get("revenue_run_rate", 0):
        errs.append(
            "POSITION: recurring revenue is larger than the revenue run rate it is part of. "
            "One of the two figures is wrong"
        )
    if plan:
        by = {g["id"]: g for g in plan["goals"]}
        if len(by) != len(plan["goals"]):
            errs.append("PLAN: goal ids must be unique")
        check_advantages(plan, pos_doc, errs)
        check_goals(core, d, plan, by, names, errs)
        check_portfolios(core, plan, names, errs)
        check_alignment(core, d, by, errs)
    if pos_doc:
        check_constraint(core, d, errs)
    for x in (experiments or {}).get("experiments", []):
        if x["owner"] not in names:
            errs.append(f"EXPERIMENTS: '{x['id']}' is owned by '{x['owner']}', who is not a listed person")
        if x.get("status") == "running" and not x.get("budget"):
            errs.append(f"EXPERIMENTS: '{x['id']}' is running with no budget")


def check_advantages(plan, pos_doc, errs):
    if not pos_doc:
        return
    advs = {x["id"] for x in pos_doc.get("advantages", [])}
    for g in plan["goals"]:
        if g.get("builds") and g["builds"] not in advs:
            errs.append(
                f"PLAN: goal '{g['id']}' says it builds advantage '{g['builds']}', "
                "which the position does not list"
            )


def check_goals(core, d, plan, by, names, errs):
    """Each goal sits under a longer one, a year goal under a Compass bet, with an owner and a target."""
    bets = len(core.load(os.path.join(d, "COMPASS.json"))["where_we_are_heading"]["bets"])
    for g in plan["goals"]:
        p = g.get("parent")
        if g["horizon"] == "year":
            # a year goal answers to a bet in the Compass, so direction starts from purpose
            is_bet = isinstance(p, str) and p.startswith("bet:") and p[4:].isdigit()
            if not (is_bet and int(p[4:]) < max(bets, 1)):
                errs.append(
                    f"PLAN: year goal '{g['id']}' must name a Compass bet as its parent, for example bet:0"
                )
        elif p not in by:
            errs.append(f"PLAN: goal '{g['id']}' names a parent that does not exist")
        elif HORIZONS.index(by[p]["horizon"]) >= HORIZONS.index(g["horizon"]):
            errs.append(f"PLAN: goal '{g['id']}' must sit under a goal of a longer horizon")
        if g["owner"] not in names:
            errs.append(f"PLAN: goal '{g['id']}' is owned by '{g['owner']}', who is not a listed person")
        if g["measure"].get("target") is None:
            errs.append(f"PLAN: goal '{g['id']}' has a measure with no target")


def check_portfolios(core, plan, names, errs):
    """Shares add up, research keeps its floor outside a declared emergency, and no portfolio is overcommitted."""
    shares = plan["portfolios"]
    if abs(sum(shares.get(k, 0) for k in PORTFOLIOS) - 1) > 0.001:
        errs.append("PLAN: the portfolio shares must add up to 1")
    em = plan.get("emergency")
    live = bool(
        em and em.get("declared_by") in names and em.get("until") and core.ts(em["until"]) > core.now()
    )
    if shares.get("research", 0) < plan.get("research_floor", 0) and not live:
        errs.append(
            f"PLAN: research is below its floor of {plan.get('research_floor')}. Only a declared emergency, "
            "with a named person and an end date, may breach it"
        )
    active = [g for g in plan["goals"] if g.get("status", "active") == "active"]
    for h in HORIZONS:
        for pf in PORTFOLIOS:
            total = sum(
                g.get("intended_share", 0) for g in active if g["horizon"] == h and g["portfolio"] == pf
            )
            if total > 1.001:
                errs.append(
                    f"PLAN: active {h} goals in '{pf}' intend {total:.0%} of that portfolio's effort, "
                    "more than there is"
                )


def as_approved(core, d, pos):
    """Approved by a person, and unchanged since: the file's hash is the one recorded when it was signed."""
    if not (pos.get("approval") or {}).get("approved_by"):
        return False
    return core.unchanged_since(d, os.path.join(d, "POSITION.json"), "document_approved", "position")


def consumes(core, d, item):
    """Whether an item consumes the binding constraint. Only such items are compared by their yield."""
    try:
        pos = position(core, d)
    except (KeyError, TypeError, ValueError):
        return False
    c = pos and pos["approved"] and pos["constraint"]
    plan = signed_plan(core, d)
    if plan and dead(plan["goals"], item.get("serves")):
        return False  # work for a goal that was dropped will be parked, so it does not set the scale
    return bool(c and c["binding"] and item.get("lever") == c["lever"])


def notes(core, d):
    """What a person reading the ranked list has to know before they rely on it."""
    out = []
    if load_plan(core, d) and not signed_plan(core, d):
        out.append(
            "the plan is not approved as it stands, so its portfolios and advantages do not weigh on "
            "this list. Approve it with `sign <folder> plan`"
        )
    path = os.path.join(d, "POSITION.json")
    if os.path.exists(path) and not as_approved(core, d, core.load(path)):
        out.append(
            "the position is not approved as it stands, so the constraint and advantages do not weigh on "
            "this list. Approve it with `sign <folder> position`"
        )
    return out


def check_constraint(core, d, errs):
    """When a stage of the chain is over capacity, work on that stage is comparable only by its
    yield per unit of the stage. An item there states the units it consumes, or that it adds capacity."""
    pri = core.load(os.path.join(d, "PRIORITIES.json"))
    if pri["mode"] != "calculated":
        return
    try:
        pos = position(core, d)
    except (KeyError, TypeError, ValueError):
        return  # the position file has its own schema problems, already reported
    c = pos and pos["approved"] and pos["constraint"]
    if not c or not c["binding"]:
        return
    for it in pri["items"]:
        on_it = it.get("lever") == c["lever"] and not it.get("obligation")
        if not it.get("obligation") and it.get("lever") not in LEVERS:
            errs.append(
                f"PRIORITIES: '{it['id']}' does not say which lever it works on. With a constraint binding "
                f"({c['stage']}), every item must, so that leaving it out cannot outrank an honest label"
            )
        if it.get("constraint_units") and it.get("relieves_constraint"):
            errs.append(
                f"PRIORITIES: '{it['id']}' says both that it consumes the constraint and that it adds capacity "
                "there. State one"
            )
        if it.get("constraint_units") and not on_it:
            errs.append(
                f"PRIORITIES: '{it['id']}' states units of the constraint and is not on its lever "
                f"({c['lever']}). Only work that consumes the constraint is ranked by its yield per unit"
            )
        if on_it and not it.get("constraint_units") and not it.get("relieves_constraint"):
            errs.append(
                f"PRIORITIES: '{it['id']}' works on the constraint ({c['stage']}). It must state the units of "
                "it that it consumes (constraint_units), or that it adds capacity there (relieves_constraint)"
            )
        if not it.get("relieves_constraint"):
            continue
        if not on_it:
            errs.append(
                f"PRIORITIES: '{it['id']}' says it adds capacity at the constraint and is not on its lever "
                f"({c['lever']})"
            )
        if not it.get("scored_by") or it.get("scored_by") == it.get("proposed_by"):
            errs.append(
                f"PRIORITIES: '{it['id']}' says it adds capacity at the constraint. Someone other than its "
                "proposer must confirm that (scored_by)"
            )


def check_alignment(core, d, by, errs):
    """Every priority item serves a goal, or says plainly that it does not."""
    for it in core.load(os.path.join(d, "PRIORITIES.json"))["items"]:
        s = it.get("serves")
        if s == "obligation" and not it.get("obligation"):
            errs.append(
                f"PRIORITIES: '{it['id']}' serves an obligation and is not marked as one (obligation: true), "
                "so it would be ranked and not scheduled first"
            )
        if s is None and it.get("obligation") or s in by or s in UNALIGNED:
            continue
        errs.append(
            f"PRIORITIES: '{it['id']}' must say which goal it serves, or that it is one of: "
            f"{', '.join(UNALIGNED)}"
        )


# ---------------------------------------------------------------- position

LEVERS = ("product", "service", "marketing", "sales", "delivery", "operations", "research")


def position(core, d):
    """Where the business stands and what it would take to reach its target.

    Works backward. The target is the larger of what the business needs to sustain
    itself and the share of its market it has chosen to win. The target becomes a
    number of sales a month, and that number is walked back through the chain the
    business sells through (for example attention, proposals, delivery). The stage
    with the least room is the constraint: effort spent anywhere else does not
    raise what the whole chain produces.
    """
    path = os.path.join(d, "POSITION.json")
    if not os.path.exists(path):
        return None
    pos = core.load(path)
    econ, mk = pos["economics"], pos.get("market") or {}
    run, cost = econ["revenue_run_rate"], econ["cost_to_run"]
    serviceable = mk.get("serviceable")
    growth = (
        round(mk["share_target"] * serviceable, 2)
        if serviceable and mk.get("share_target") is not None
        else None
    )
    # To sustain itself a business covers its costs, what it owes its lenders, and the profit it
    # has said it needs. Share of a market is one way to state a larger ambition.
    sustain = cost + econ.get("required_profit", 0) + econ.get("debt_service", 0)
    target = max(sustain, growth or 0)
    net_month = (run - cost - econ.get("debt_service", 0)) / 12  # cash, after what lenders are owed
    runway = None if net_month >= 0 else round(econ.get("cash", 0) / -net_month, 1)
    floor = econ.get("runway_floor_months", 3)
    if runway is not None and runway < floor:
        mode, why = "survive", f"runway is {runway} months, below the floor of {floor}"
    elif run < sustain:
        mode, why = "sustain", "revenue does not yet cover what the business needs to sustain itself"
    elif growth and growth > run:
        mode, why = "grow", "the business sustains itself and has chosen a larger share of its market"
    else:
        mode, why = "sustain", "the business sustains itself and has stated no larger target"
    pace = None
    if growth and mk.get("by") and growth > run > 0:
        months = max(1, round((core.ts(mk["by"]) - core.now()).days / 30.4))
        pace = {
            "months_left": months,
            "growth_needed_per_month": round((growth / run) ** (1 / months) - 1, 4),
        }
    out = {
        "approved": as_approved(core, d, pos),
        "pace": pace,
        "mode": mode,
        "why": why,
        "revenue_run_rate": run,
        "sustain_target": sustain,
        "recurring_revenue": econ.get("recurring_revenue", 0),
        "growth_target": growth,
        "target": target,
        "gap": round(target - run, 2),
        "runway_months": runway,
        "share_now": round(run / serviceable, 4) if serviceable else None,
        "share_target": mk.get("share_target"),
        "chain": [],
        "constraint": None,
    }
    chain = pos.get("chain") or []
    if chain and econ.get("average_sale"):
        # Only revenue that must be sold anew is walked back through the chain.
        need = max(0.0, target - econ.get("recurring_revenue", 0)) / econ["average_sale"] / 12
        rows = []
        for st in reversed(chain):
            need = need / st["converts"] if st["converts"] else float("inf")
            rows.append(
                {
                    "stage": st["stage"],
                    "lever": st["lever"],
                    "unit": st.get("unit", "units"),
                    "needed_per_month": round(need, 1),
                    "needed_per_week": round(need * 12 / 52, 1),
                    "capacity_per_month": st["capacity_per_month"],
                    "load": round(need / st["capacity_per_month"], 2)
                    if st["capacity_per_month"]
                    else float("inf"),
                }
            )
        rows.reverse()
        out["chain"] = rows
        worst = max(rows, key=lambda r: r["load"])
        out["constraint"] = {
            "stage": worst["stage"],
            "lever": worst["lever"],
            "load": worst["load"],
            "binding": worst["load"] > 1,
            "upstream": [r["lever"] for r in rows[: rows.index(worst)]],
        }
    return out


def lever_returns(core, d, days=None):
    """What each lever cost and what it brought back, from the record: the business's metabolism."""
    plan = load_plan(core, d) or {}
    pri = core.load(os.path.join(d, "PRIORITIES.json"))
    lever = {it["id"]: it.get("lever") for it in pri["items"]}
    since = core.now() - dt.timedelta(days=days or plan.get("window_days", 30))
    rate = (
        core.load(os.path.join(d, "POSITION.json"))["economics"].get("hour_cost", 0)
        if os.path.exists(os.path.join(d, "POSITION.json"))
        else 0
    )
    rows = {}
    for e in core.read_record(d):
        lv = lever.get(e.get("item"))
        if not lv or core.ts(e["ts"]) < since:
            continue
        r = rows.setdefault(lv, {"hours": 0.0, "tokens": 0, "spend": 0.0, "contribution": 0.0})
        if e["type"] == "effort":
            r["hours"] += e.get("hours") or 0
        elif e["type"] in ("run", "review"):
            r["tokens"] += e.get("tokens") or 0
            r["spend"] += e.get("cost") or 0
        elif e["type"] == "outcome":
            r["contribution"] += e.get("contribution") or 0
    for r in rows.values():
        r["cost"] = round(r["spend"] + r["hours"] * rate, 2)
        r["return"] = round(r["contribution"] / r["cost"], 2) if r["cost"] else None
    return rows


def position_flags(core, d):
    pos = position(core, d)
    if not pos:
        return []
    out = []
    plan = load_plan(core, d)
    if pos["mode"] == "survive" and plan:
        em = plan.get("emergency")
        live = bool(em and em.get("until") and core.ts(em["until"]) > core.now())
        if not live:
            out.append(
                f"SURVIVE: {pos['why']}. The plan still funds growth and research as if it were not. A listed person "
                f"declares an emergency in the plan with an end date, or records why the shares stand"
            )
    if pos["share_now"] is not None and pos["share_now"] > 1:
        out.append(
            "POSITION: revenue is larger than the serviceable market stated. One of the two figures is wrong"
        )
    for a in core.load(os.path.join(d, "POSITION.json")).get("advantages", []):
        if a.get("erodes_by") and core.ts(a["erodes_by"]) < core.now():
            out.append(
                f"ADVANTAGE {a['id']}: the date it was expected to erode by has passed. Review whether it still holds"
            )
    for lv, r in lever_returns(core, d).items():
        if r["cost"] and r["contribution"] < r["cost"]:
            out.append(
                f"LEVER {lv}: cost {r['cost']:.2f} and brought back {r['contribution']:.2f} in the window"
            )
    return out


def cmd_position(core, a):
    """Where the business stands, what its target takes each month and week, where
    the constraint is, and what each lever cost and returned."""
    d = a.dir
    pos = position(core, d)
    if not pos:
        core.fail(
            "there is no position yet. Write one with `put <folder> position` (see templates/position.md)"
        )
    rets = lever_returns(core, d)
    if a.json:
        print(json.dumps({**pos, "levers": rets}, indent=2))
        return
    if not pos["approved"]:
        print(
            "This position is not yet approved, so it does not weigh on the list. Approve it with "
            "`sign <folder> position`."
        )
    print(f"Mode: {pos['mode'].upper()}. {pos['why'][0].upper() + pos['why'][1:]}.")
    print(
        f"Revenue now {pos['revenue_run_rate']:,.0f} a year.  To sustain: {pos['sustain_target']:,.0f}."
        + (
            f"  Chosen share of market {pos['share_target']:.1%} (now {pos['share_now']:.1%}): "
            f"{pos['growth_target']:,.0f}."
            if pos["growth_target"]
            else ""
        )
        + f"  Gap: {pos['gap']:,.0f}."
    )
    if pos["pace"]:
        print(
            f"Pace: {pos['pace']['growth_needed_per_month']:.1%} growth a month for "
            f"{pos['pace']['months_left']} months reaches the target on time."
        )
    if pos["chain"]:
        print("What the target takes:")
        for r in pos["chain"]:
            print(
                f"  {r['stage']:<14}{r['needed_per_month']:>8} {r['unit']} a month ({r['needed_per_week']} a week)   "
                f"capacity {r['capacity_per_month']}   load {r['load']:.0%}   lever: {r['lever']}"
            )
        c = pos["constraint"]
        print(
            f"Constraint: {c['stage']} ({c['lever']}), at {c['load']:.0%} of capacity. "
            + (
                "The next unit of effort goes here. More effort upstream of it adds work that cannot get through."
                if c["binding"]
                else "Nothing in the chain is over capacity: the target is a matter of doing the work."
            )
        )
    for lv, r in rets.items():
        print(
            f"  lever {lv:<11} cost {r['cost']:>10,.2f}   brought back {r['contribution']:>10,.2f}   "
            f"return {r['return'] if r['return'] is not None else '-'}"
        )


# ---------------------------------------------------------------- derived inputs


def derived_inputs(core, d, item):
    """The inputs to the score that are computed from what the business has recorded, unless a
    person has stated them. Each returns its value and where it came from.

    customer voice  a customer signal the item responds to is outside its band
    market force    a market or competitor signal the item responds to is outside its band;
                    neutral when the item's value already carries its urgency
    advantage       the item's goal builds an advantage the approved position lists
    focus           the item adds capacity at the constraint, or adds work upstream of it
    entropy tax     the share of the owner's decision cap already waiting, halved
    calibration     realized value over forecast value on the item's lever; reported beside the
                    item and not applied
    """
    pos = position(core, d)
    approved = bool(pos and pos["approved"])
    # A figure a person states counts only with a second listed person behind it (core §5).
    ok = core.confirmed(d, item)
    by = f"stated, confirmed by {item.get('scored_by')}"
    # The signals an item answers are its proposer's choice, so they count under the same rule.
    sigs = answered_signals(core, d, item) if ok else []
    out = {}
    if "customer_voice" in item and ok:
        out["customer_voice"] = (item["customer_voice"], by)
    else:
        out["customer_voice"] = from_signals(sigs, "customer_voice", 1.5, 1.0, 1.5)
    if "environment" in item and ok:
        out["market_force"] = (item["environment"], by)
    else:
        out["market_force"] = from_signals(sigs, "environment", 1.25, 0.5, 1.5)
    if (item.get("urgency_per_week") or 0) > 0 and out["market_force"][0] > 1.0:
        # The cost of waiting is already in the item's value. A tailwind would count it again.
        out["market_force"] = (1.0, "neutral: urgency is already counted in this item's value")
    unapproved = "neutral: the position is not approved as it stands" if pos and not approved else "neutral"
    out["advantage"] = advantage_of(core, d, item) if approved else (1.0, unapproved)
    out["focus"] = focus_of(item, pos["constraint"], ok) if approved else (1.0, unapproved)
    out["entropy_tax"] = (
        (item["entropy_tax"], by) if "entropy_tax" in item and ok else owner_load(core, d, item)
    )
    out["calibration"] = track_record(core, d, item)
    return out


def answered_signals(core, d, item):
    path = os.path.join(d, "SIGNALS.json")
    answers = item.get("responds_to") or []
    answers = [answers] if isinstance(answers, str) else answers
    if not answers or not os.path.exists(path):
        return []
    return [x for x in core.load(path)["signals"] if x["id"] in answers]


def from_signals(sigs, moves, default, least, most):
    """A signal outside its band moves the one dimension it is declared to move. Where an item answers
    several, the most cautious applies, so a tailwind cannot erase a headwind."""
    outside, why = [], "neutral"
    for sig in sigs:
        if sig.get("moves", "customer_voice") != moves or sig.get("reading") is None:
            continue
        band, r = sig.get("band") or {}, sig["reading"]
        low, high = band.get("low"), band.get("high")
        if (low is not None and r < low) or (high is not None and r > high):
            outside.append((max(least, min(most, sig.get("factor", default))), sig["id"]))
        elif why == "neutral":
            why = f"signal {sig['id']} is inside its band"
    if not outside:
        return 1.0, why
    v, name = min(outside)
    return v, f"signal {name} is outside its band"


def advantage_of(core, d, item):
    """Work that builds something a competitor cannot copy quickly is worth more than its first return."""
    plan = signed_plan(core, d)
    if not plan:
        return 1.0, "neutral"
    built = next((g["builds"] for g in ancestors(plan["goals"], item.get("serves")) if g.get("builds")), None)
    listed = core.load(os.path.join(d, "POSITION.json")).get("advantages", [])
    adv = next((x for x in listed if x["id"] == built), None)
    if not adv or (adv.get("erodes_by") and core.ts(adv["erodes_by"]) < core.now()):
        return 1.0, "neutral"
    return (1.3 if adv["kind"] == "structural" else 1.1), f"builds {adv['kind']} advantage '{adv['id']}'"


def focus_of(item, c, ok):
    """After the theory of constraints. Work that adds capacity at the constraint raises what the whole
    chain produces. Work that consumes the constraint is ranked by its yield per unit, which its value
    already carries. Work upstream of the constraint adds to a queue that cannot get through."""
    if not c or not c["binding"]:
        return 1.0, "neutral"
    on_it = item.get("lever") == c["lever"]
    if item.get("constraint_units") and on_it and ok:  # counted once, in the item's value
        return 1.0, "neutral: the constraint is already counted in this item's value"
    if item.get("relieves_constraint") and on_it and ok:
        return 1.5, f"adds capacity at the constraint ({c['stage']})"
    if item.get("lever") in c["upstream"] and item.get("adds_volume"):
        return 0.75, f"adds volume upstream of the constraint ({c['stage']}), which cannot get through"
    return 1.0, "neutral"


def owner_load(core, d, item):
    """Work aimed at a person who already has decisions waiting costs more."""
    owner, ppl = item.get("owner"), core.people(d)
    if owner not in ppl:
        return 0.0, "neutral"
    rec = core.read_record(d)
    waiting = sum(1 for e in core.pending(rec) if e.get("approver") == owner)
    waiting += sum(1 for e in core.open_asks(rec) if e["to"] == owner)
    cap = ppl[owner].get("approval_cap", core.DEFAULT_POLICY["default_approval_cap"])
    tax = round(min(0.5, 0.5 * waiting / cap), 3) if cap else 0.0
    return tax, f"{waiting} of {cap} decisions already waiting on {owner}"


def track_record(core, d, item):
    """How forecasts on this lever have turned out, for the people reviewing the list. Kept by kind
    of work and never by person (core R-PPL-3). It is shown beside the item and does not move the
    score: what a forecast realized is entered by hand, and that is not yet evidence to rank on."""
    lever = item.get("lever")
    pairs = [
        (e["forecast"], e["realized"])
        for e in (core.read_record(d) if lever else [])
        if e["type"] == "forecast_closed" and e.get("lever") == lever and e.get("forecast")
    ]
    forecast, realized, n = sum(f for f, _ in pairs), sum(r for _, r in pairs), len(pairs)
    if not pairs or forecast <= 0:
        return 1.0, "neutral: no closed forecasts on this lever yet"
    count = f"{n} closed forecast{'s' if n != 1 else ''}"
    said = f"{count} on {lever} realized {realized / forecast:.0%} of what was forecast"
    return 1.0, f"reported, not applied: {said}"


def cmd_close_forecast(core, a):
    """When an item's outcome is known, record what was forecast and what was realized, by lever.
    The item is on the priority list, the forecast is the item's own, the person closing it is not
    its proposer, and an item is closed once. The record keeps the lever and not the proposer."""
    d = a.dir
    core.person(d, a.by, "close a forecast")
    pri = core.load(os.path.join(d, "PRIORITIES.json"))
    it = next((x for x in pri["items"] if x["id"] == a.item), None)
    if not it or it.get("proposed_by") not in core.known(d) or not (it.get("contribution") or 0) > 0:
        core.fail(
            f"'{a.item}' must be on the priority list with a listed proposer and a forecast of its value"
        )
    if it["proposed_by"] == a.by:
        core.fail("a forecast is closed by someone other than the person who made it")
    if not 0 <= a.realized < float("inf"):
        core.fail("--realized is what the item brought: a finite number, zero or more")
    if any(e["type"] == "forecast_closed" and e.get("item") == a.item for e in core.read_record(d)):
        core.fail(f"the forecast for '{a.item}' is already closed")
    forecast = it["contribution"]
    e = core.append(
        d,
        "forecast_closed",
        item=a.item,
        lever=it.get("lever"),
        forecast=forecast,
        realized=a.realized,
        by=a.by,
    )
    print(f"{e['id']}: {a.item}: forecast {forecast}, realized {a.realized}")


def score(core, d, item):
    """The layer's one multiplier on an item, and the inputs it covers."""
    src = derived_inputs(core, d, item)
    m = 1.0
    for k, (v, _) in src.items():
        m *= (1 - v) if k == "entropy_tax" else v
    return m, {k: {"value": v, "from": why} for k, (v, why) in src.items()}


def brief(core, d, people):
    return [
        f"Goal {r['goal']}: effort {r['actual']:.0%} against {r['intended']:.0%} intended. Decide at "
        "the checkpoint: continue, change, stop or pivot."
        for r in drift(core, d)
        if r["flag"] and r["owner"] in people | {""}
    ]


def levers(core, d):
    return [
        f"Goal {r['goal']}: effort {r['actual']:.0%} of {r['intended']:.0%} intended"
        + ("   DRIFT: needs a decision" if r["flag"] else "")
        for r in drift(core, d)
    ]


# ---------------------------------------------------------------- ranking


def order(core, d, first, ranked, parked):
    """Park what serves a goal that has been dropped, and give every other item its portfolio.

    A share of effort is a budget. Items are ranked inside their portfolio, and the flat list
    interleaves the portfolios in proportion to their shares, so that at any point down the
    list each portfolio holds about its share of the places. An item that serves no goal is
    run work if it keeps the business operating and reserve work if it was unplanned."""
    plan = signed_plan(core, d)
    if not plan:
        return first, ranked, parked
    goals, shares = plan["goals"], plan["portfolios"]
    by = {g["id"]: g for g in goals}
    queues = {p: [] for p in PORTFOLIOS}
    for it in ranked:
        g = by.get(it.get("serves"))
        if g and dead(goals, g["id"]):
            parked.append({**it, "why": f"serves goal '{g['id']}', which was dropped or moved"})
            continue
        portfolio = g["portfolio"] if g else "run" if it.get("serves") == "lights-on" else "reserve"
        queues[portfolio].append(
            {**it, "portfolio": portfolio, "portfolio_share": shares.get(portfolio, 0), "goal": g and g["id"]}
        )
    for q in queues.values():
        q.sort(key=lambda it: -(it.get("priority") or 0))
    out, taken = [], dict.fromkeys(PORTFOLIOS, 0)
    funded = [p for p in PORTFOLIOS if shares.get(p, 0) > 0]
    passes = core.policy(d)["portfolio_pass_fraction"]
    while any(queues[p] for p in funded):
        # The next place goes to the portfolio that has had least for its share (Sainte-Lague). Only
        # portfolios with work waiting take part, so an empty one does not distort the rest. A share
        # is a ceiling: a portfolio passes its turn while its best item is worth less than a stated
        # fraction of the best item waiting anywhere, so a label cannot buy a place. Research keeps
        # its turn: its return falls outside the period, so its figures are small by definition.
        best = max(queues[p][0].get("priority") or 0 for p in funded if queues[p])
        behind = min(
            (
                p
                for p in funded
                if queues[p] and (p == "research" or (queues[p][0].get("priority") or 0) >= passes * best)
            ),
            key=lambda p: ((taken[p] + 0.5) / shares[p], -shares[p]),
        )
        out.append(queues[behind].pop(0))
        taken[behind] += 1
    for p in PORTFOLIOS:  # work in a portfolio given no share comes last
        out += queues[p]
    return first, out, parked


# ---------------------------------------------------------------- effort and drift


def effort(core, d, days=None):
    """Effort by goal, counted from the record: people's hours, agents' tokens,
    money spent. Each entry is tied to a priority item, and each item to a goal."""
    plan = load_plan(core, d)
    if not plan:
        return None
    pri = core.load(os.path.join(d, "PRIORITIES.json"))
    serves = {it["id"]: it.get("serves") for it in pri["items"]}
    since = core.now() - dt.timedelta(days=days or plan.get("window_days", 30))
    rows = {g["id"]: {"hours": 0.0, "tokens": 0, "money": 0.0} for g in plan["goals"]}
    rows["(unaligned)"] = {"hours": 0.0, "tokens": 0, "money": 0.0}
    for e in core.read_record(d):
        if core.ts(e["ts"]) < since or not e.get("item"):
            continue
        key = serves.get(e["item"])
        row = rows.get(key) if key in rows else rows["(unaligned)"]
        if e["type"] == "effort":
            row["hours"] += e.get("hours") or 0
        elif e["type"] in ("run", "review"):
            row["tokens"] += e.get("tokens") or 0
            row["money"] += e.get("cost") or 0
    return rows


def drift(core, d):
    """Intended share against actual share, per goal, in the currency the business
    has recorded: hours where people log them, tokens otherwise."""
    plan = load_plan(core, d)
    rows = effort(core, d)
    if not plan or rows is None:
        return []
    currency = "hours" if any(r["hours"] for r in rows.values()) else "tokens"
    total = sum(r[currency] for r in rows.values())
    margin = plan.get("drift_margin", 0.15)
    decided = {e.get("goal"): e for e in core.read_record(d) if e["type"] == "checkpoint"}
    out = []
    for g in plan["goals"]:
        if g.get("status", "active") != "active" or g["horizon"] not in ("quarter", "year"):
            continue
        kids = [
            x["id"]
            for x in plan["goals"]
            if any(a["id"] == g["id"] for a in ancestors(plan["goals"], x["id"]))
        ]
        spent = sum(rows[k][currency] for k in kids if k in rows)
        actual = spent / total if total else 0.0
        intended = g.get("intended_share", 0)
        gap = actual - intended
        last = decided.get(g["id"])
        flagged = total > 0 and abs(gap) > margin
        answered = bool(
            last and core.ts(last["ts"]) >= core.now() - dt.timedelta(days=plan.get("window_days", 30))
        )
        out.append(
            {
                "goal": g["id"],
                "title": g["title"],
                "owner": g["owner"],
                "portfolio": g["portfolio"],
                "intended": intended,
                "actual": round(actual, 3),
                "gap": round(gap, 3),
                "currency": currency,
                "measure": g["measure"],
                "flag": flagged and not answered,
                "decision": last.get("decision") if last else None,
            }
        )
    if total and rows["(unaligned)"][currency] / total > margin:
        out.append(
            {
                "goal": "(unaligned)",
                "title": "Effort on items that serve no goal",
                "owner": "",
                "portfolio": "",
                "intended": 0,
                "actual": round(rows["(unaligned)"][currency] / total, 3),
                "gap": round(rows["(unaligned)"][currency] / total, 3),
                "currency": currency,
                "measure": {},
                "flag": True,
                "decision": None,
            }
        )
    return out


# ---------------------------------------------------------------- signals and experiments


def signal_flags(core, d):
    path = os.path.join(d, "SIGNALS.json")
    if not os.path.exists(path):
        return []
    out = []
    for s in core.load(path)["signals"]:
        r, band = s.get("reading"), s.get("band") or {}
        if r is None:
            out.append(f"SIGNAL {s['id']}: no reading yet from {s.get('source') or 'its source'}")
            continue
        age = (core.now() - core.ts(s["read_on"])).days if s.get("read_on") else None
        if age is not None and age > s.get("stale_after_days", 14):
            out.append(f"SIGNAL {s['id']}: silent for {age} days. A source that should have spoken has not")
        low, high = band.get("low"), band.get("high")
        if (low is not None and r < low) or (high is not None and r > high):
            out.append(
                f"SIGNAL {s['id']} ({s['kind']}): reading {r} is outside its band "
                f"{low if low is not None else '-'} to {high if high is not None else '-'}. Review the plan's shares"
            )
    return out


def experiment_flags(core, d):
    path = os.path.join(d, "EXPERIMENTS.json")
    if not os.path.exists(path):
        return []
    out = []
    for x in core.load(path)["experiments"]:
        if x.get("status") == "running" and x.get("ends") and core.ts(x["ends"]) < core.now():
            out.append(
                f"EXPERIMENT {x['id']}: past its end date with no decision. {x['owner']} decides: keep, change or stop"
            )
    return out


def watch(core, d):
    out = position_flags(core, d) + [
        f"DRIFT {r['goal']}: intended {r['intended']:.0%}, actual {r['actual']:.0%} of {r['currency']}. "
        f"{r['owner'] or 'The weekly review'} decides: continue, change or stop"
        for r in drift(core, d)
        if r["flag"]
    ]
    return out + signal_flags(core, d) + experiment_flags(core, d)


# ---------------------------------------------------------------- commands


def cmd_plan(core, a):
    """The cascade, read from the top: each goal, who owns it, its measure, and
    where effort went against where it was meant to go."""
    d = a.dir
    plan = load_plan(core, d)
    if not plan:
        core.fail("there is no plan yet. Write one with `put <folder> plan` (see templates/plan.md)")
    rows = {r["goal"]: r for r in drift(core, d)}
    pri = core.load(os.path.join(d, "PRIORITIES.json"))
    if a.json:
        print(
            json.dumps(
                {"period": plan["period"], "portfolios": plan["portfolios"], "drift": list(rows.values())},
                indent=2,
            )
        )
        return
    sh = plan["portfolios"]
    print(f"Plan for {plan['period']}.  Effort: " + ", ".join(f"{p} {sh.get(p, 0):.0%}" for p in PORTFOLIOS))

    def show(g, depth):
        r = rows.get(g["id"])
        m = g["measure"]
        line = (
            f"{'  ' * depth}{g['horizon']:<8}{g['id']:<16}{g['title']}  [{g['owner']}]  "
            f"{m['name']}: {m.get('actual', '-')} of {m.get('target')}"
        )
        if r:
            line += f"   effort {r['actual']:.0%} of {r['intended']:.0%} intended" + (
                "  <-- DRIFT" if r["flag"] else ""
            )
        if g.get("status", "active") != "active":
            line += f"   ({g['status']})"
        print(line)
        for k in plan["goals"]:
            if k.get("parent") == g["id"]:
                show(k, depth + 1)
        for it in pri["items"]:
            if it.get("serves") == g["id"]:
                print(f"{'  ' * (depth + 1)}this week  {it['id']}: {it['title']}")

    for g in plan["goals"]:
        if g["horizon"] == "year":
            show(g, 0)
    loose = [it["id"] for it in pri["items"] if it.get("serves") in UNALIGNED]
    if loose:
        print("Not serving a goal, by choice: " + ", ".join(loose))
    if "(unaligned)" in rows:
        print(f"Effort on work that serves no goal: {rows['(unaligned)']['actual']:.0%}  <-- DRIFT")


def cmd_checkpoint(core, a):
    """The monthly checkpoint. A goal whose effort has drifted from what was
    intended needs a named person's decision: continue, change or stop."""
    d = a.dir
    core.person(d, a.by, "decide at a checkpoint")
    plan = load_plan(core, d)
    if not plan or a.goal not in {g["id"] for g in plan["goals"]} | {"(unaligned)"}:
        core.fail("no such goal in the plan")
    if not a.reason:
        core.fail("give --reason. The decision and its reason are the record of the checkpoint")
    if a.decision == "pivot":
        # A pivot is drift chosen on purpose: effort moves to a goal the business now prefers,
        # for example a market that is more desirable or more attainable.
        ids = {g["id"] for g in plan["goals"]}
        if a.goal == "(unaligned)" or a.to not in ids or a.to == a.goal:
            core.fail(
                "a pivot names the goal being left and, with --to, a different goal already in the plan"
            )
        old = next(g for g in plan["goals"] if g["id"] == a.goal)
        new = next(g for g in plan["goals"] if g["id"] == a.to)
        new["intended_share"] = round(new.get("intended_share", 0) + old.get("intended_share", 0), 3)
        old["intended_share"], old["status"] = 0, "moved"
        plan["approval"] = {"approved_by": "", "approved_on": ""}
        core.save(plan_path(d), plan)
        e = core.append(
            d, "checkpoint", goal=a.goal, decision="pivot", to=a.to, by=a.by, reason=a.reason, signal=a.signal
        )
        core.append(
            d,
            "checkpoint",
            goal=a.to,
            decision="continue",
            by=a.by,
            reason=f"pivot from {a.goal}: {a.reason}",
        )
        core.append(
            d,
            "lesson",
            ref=e["id"],
            text=core.clean(f"Pivot from '{old['title']}' to '{new['title']}'. {a.reason}", 600),
            by=a.by,
            status="proposed",
        )
        print(
            f"{e['id']}: pivot from {a.goal} to {a.to}. Its intended effort moves with it, work serving "
            "the old goal is parked, "
            f"and the plan waits for approval again. Review the position if the market has changed."
        )
        return
    e = core.append(d, "checkpoint", goal=a.goal, decision=a.decision, by=a.by, reason=a.reason)
    if a.decision == "stop" and a.goal != "(unaligned)":
        for g in plan["goals"]:
            if g["id"] == a.goal:
                g["status"] = "dropped"
        plan["approval"] = {"approved_by": "", "approved_on": ""}
        core.save(plan_path(d), plan)
        print("The goal is marked dropped. Work that serves it is parked. The plan waits for approval again.")
    print(f"{e['id']}: {a.goal}: {a.decision}")


def cmd_allocate(core, a):
    """Something changed: an investment, a large contract, a bad quarter. Propose
    where the money or the compute goes by the plan's shares, and, once a named
    person says so, record it and set each seat's budget."""
    d = a.dir
    plan = load_plan(core, d)
    if not plan:
        core.fail("there is no plan to allocate against")
    shares = dict(plan["portfolios"])
    if a.share:
        for s in a.share:
            k, _, v = s.partition("=")
            if k not in PORTFOLIOS:
                core.fail("shares are given as run=0.5 grow=0.2 research=0.2 reserve=0.1")
            shares[k] = float(v)
        if abs(sum(shares.get(k, 0) for k in PORTFOLIOS) - 1) > 0.001:
            core.fail("the shares must add up to 1")
        if shares.get("research", 0) < plan.get("research_floor", 0):
            core.fail(
                f"research may not fall below its floor of {plan.get('research_floor')} without a "
                "declared emergency in the plan"
            )
    split = {k: round(a.amount * shares.get(k, 0), 2) for k in PORTFOLIOS}
    rm = core.load(os.path.join(d, "roles", "role-map.json"))
    role_pf = {r["id"]: r.get("portfolio", "run") for r in rm["roles"]}
    seats = core.seats(d)
    budgets = {}
    if a.currency == "tokens":
        for pf in PORTFOLIOS:
            mine = [s for s in seats if role_pf.get(s["role"], "run") == pf and not core.seat_is_stopped(s)]
            for s in mine:
                budgets[s["id"]] = int(split[pf] / len(mine))
    proposal = {
        "amount": a.amount,
        "currency": a.currency,
        "by_portfolio": split,
        "seat_tokens_per_week": budgets,
    }
    if not a.decide:
        print(
            json.dumps(
                {
                    "proposal": proposal,
                    "note": "Nothing has changed. A named person records it with --decide --by NAME --reason",
                },
                indent=2,
            )
        )
        return
    core.person(d, a.by, "decide an allocation")
    if not a.reason:
        core.fail("an allocation needs --reason")
    for sid, n in budgets.items():
        s = core.load(core.seat_path(d, sid))
        was = dict(s["limits"])
        s["limits"]["tokens_per_week"] = n
        s["limits"]["tokens_per_run"] = min(s["limits"]["tokens_per_run"], n)
        core.save(core.seat_path(d, sid), s)
        for k in ("tokens_per_week", "tokens_per_run"):  # a budget moves by a lever, and a lever is recorded
            if s["limits"][k] != was[k]:
                core.append(
                    d, "lever", lever=k, seat=sid, old=was[k], new=s["limits"][k], by=a.by, reason=a.reason
                )
    if a.share:
        plan["portfolios"] = shares
        plan["approval"] = {"approved_by": "", "approved_on": ""}
        core.save(plan_path(d), plan)
    e = core.append(d, "allocation", by=a.by, reason=a.reason, event=a.event, **proposal)
    print(f"{e['id']}: allocated {a.amount} {a.currency}: " + ", ".join(f"{k} {v}" for k, v in split.items()))
    if a.share:
        print("The plan's shares changed, so the plan waits for approval again.")


def cmd_signal(core, a):
    """Record a reading of a vital sign. Readings come from people or from a named
    source. A seat reads signals and never records one."""
    d = a.dir
    path = os.path.join(d, "SIGNALS.json")
    if not os.path.exists(path):
        core.fail("there are no signals yet. Write them with `put <folder> signals`")
    doc = core.load(path)
    if a.action == "list":
        for s in doc["signals"]:
            band = s.get("band") or {}
            print(
                f"  {s['id']:<18}{s['kind']:<11}reading {s.get('reading')}  band {band.get('low', '-')} "
                f"to {band.get('high', '-')}  "
                f"read {str(s.get('read_on'))[:10]}  from {s.get('source', '')}"
            )
        for f in signal_flags(core, d):
            print("  " + f)
        return
    core.person(d, a.by, "record a signal reading")
    s = next((x for x in doc["signals"] if x["id"] == a.id), None)
    if not s or a.value is None:
        core.fail("give --id of an existing signal and --value")
    s["reading"], s["read_on"] = a.value, core.now().isoformat()
    core.save(path, doc)
    e = core.append(d, "signal", signal=a.id, value=a.value, by=a.by, note=a.note)
    print(f"{e['id']}: {a.id} = {a.value}")
    for f in signal_flags(core, d):
        if f.startswith(f"SIGNAL {a.id}"):
            print(f)


def cmd_experiment(core, a):
    """A split test, a campaign and a research bet share one shape: a hypothesis,
    variants, one measure with a counter-measure, a budget, a stop rule and an end
    date. The decision is a person's, and what was learned becomes a lesson."""
    d = a.dir
    path = os.path.join(d, "EXPERIMENTS.json")
    if not os.path.exists(path):
        core.fail("there are no experiments yet. Write them with `put <folder> experiments`")
    doc = core.load(path)
    if a.action == "list":
        for x in doc["experiments"]:
            print(
                f"  {x['id']:<16}{x['kind']:<11}{x.get('status', 'planned'):<9}ends "
                f"{x.get('ends', '-')}  {x['hypothesis']}"
            )
        for f in experiment_flags(core, d):
            print("  " + f)
        return
    x = next((y for y in doc["experiments"] if y["id"] == a.id), None)
    if not x:
        core.fail("no such experiment")
    core.person(d, a.by, "record or decide an experiment")
    if a.action == "result":
        if not a.variant or a.value is None:
            core.fail("give --variant and --value")
        x.setdefault("results", []).append(
            {"variant": a.variant, "value": a.value, "counter": a.counter, "on": core.now().isoformat()}
        )
        core.save(path, doc)
        print(
            core.append(
                d,
                "experiment_result",
                experiment=a.id,
                variant=a.variant,
                value=a.value,
                counter=a.counter,
                by=a.by,
            )["id"]
        )
        return
    if not a.decision or not a.reason:
        core.fail("give --decision keep|change|stop and --reason")
    x["status"], x["decision"] = (
        "decided",
        {"decision": a.decision, "by": a.by, "reason": a.reason, "on": core.now().isoformat()},
    )
    core.save(path, doc)
    e = core.append(d, "experiment_decided", experiment=a.id, decision=a.decision, by=a.by, reason=a.reason)
    core.append(
        d,
        "lesson",
        ref=e["id"],
        text=core.clean(f"{x['hypothesis']} Decision: {a.decision}. {a.reason}", 600),
        by=a.by,
        status="proposed",
    )
    print(f"{e['id']}: {a.id}: {a.decision}. What was learned is waiting as a proposed lesson.")


def register(core, cmd):
    def wrap(fn):
        return lambda a: fn(core, a)

    p = cmd(
        "plan",
        wrap(cmd_plan),
        "the cascade from the year to this week, with effort intended against effort spent",
    )
    p.add_argument("--json", action="store_true")
    p = cmd(
        "position",
        wrap(cmd_position),
        "mode, target, what it takes each month and week, the constraint, and each lever's return",
    )
    p.add_argument("--json", action="store_true")
    p = cmd(
        "checkpoint",
        wrap(cmd_checkpoint),
        "a named person decides a goal that has drifted: continue, change or stop",
    )
    p.add_argument("--goal", required=True)
    p.add_argument("--decision", required=True, choices=["continue", "change", "stop", "pivot"])
    p.add_argument("--to", help="for a pivot: the goal effort moves to")
    p.add_argument("--signal", help="for a pivot: the signal that prompted it")
    p.add_argument("--by", required=True)
    p.add_argument("--reason")
    p = cmd("allocate", wrap(cmd_allocate), "propose, then record, where new money or compute goes")
    p.add_argument("--amount", type=float, required=True)
    p.add_argument("--currency", choices=["money", "tokens"], default="money")
    p.add_argument("--event", help="what changed: for example an investment, a contract, a shortfall")
    p.add_argument("--share", action="append", help="change the plan's shares, for example research=0.25")
    p.add_argument("--decide", action="store_true")
    p.add_argument("--by")
    p.add_argument("--reason")
    p = cmd(
        "close-forecast",
        wrap(cmd_close_forecast),
        "record what an item was forecast to bring and what it brought",
    )
    p.add_argument("--item", required=True)
    p.add_argument("--realized", type=float, required=True)
    p.add_argument("--by", required=True)
    p = cmd("signal", wrap(cmd_signal), "vital signs with safe bands: list them, or record a reading")
    p.add_argument("action", choices=["list", "read"])
    for f in ("id", "by", "note"):
        p.add_argument("--" + f)
    p.add_argument("--value", type=float)
    p = cmd(
        "experiment",
        wrap(cmd_experiment),
        "split tests, campaigns and research bets: list, record a result, decide",
    )
    p.add_argument("action", choices=["list", "result", "decide"])
    for f in ("id", "by", "variant", "reason"):
        p.add_argument("--" + f)
    p.add_argument("--decision", choices=["keep", "change", "stop"])
    p.add_argument("--value", type=float)
    p.add_argument("--counter", type=float)
