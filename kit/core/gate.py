# SPDX-License-Identifier: Apache-2.0
"""The gate: whether a proposed action may proceed, and the commands a seat uses to ask (spec §8)."""

import datetime as dt
import json
import os
import re
import secrets
import sys

from .base import (
    FORBIDDEN_KINDS,
    RANK,
    clean,
    declared_actor,
    fail,
    has_control,
    load,
    load_seat,
    now,
    people,
    person,
    policy,
    read_json,
    save,
    seat_path,
    ts,
    wrong_seat_file,
)
from .breaker import lifting, paused_reason
from .extend import core, each
from .learning import propose
from .ramp import ramp_judged
from .record import (
    above_record,
    append,
    edited_hash,
    is_level,
    pending,
    read_record,
    recorded_levels,
    recorded_limits,
    repair_level,
    request_hash,
    same_request,
    stopped_seats,
    verify_chain,
)
from .rights import agreement, decider_for, row_for
from .routes import HOOKED, taken
from .screen import carries_a_secret, names_someone
from .seal import TOKEN
from .selectors import wrong_action
from .signing import unsigned_grant
from .switches import restricts, seat_is_stopped
from .zones import (
    catalogue_fault,
    drafting,
    never,
    ontology_fault,
    out_of_bounds,
    overlay,
    personal_kind,
    reach_of,
    stated_kind,
)


def week_tokens(rec, seat):
    since = now() - dt.timedelta(days=7)
    total = 0
    for e in rec:
        if e.get("seat") != seat or ts(e["ts"]) < since:
            continue
        if e["type"] == "run" or (e["type"] == "review" and not e.get("ref")):
            total += e.get("tokens") or 0
        elif e["type"] == "gate" and e.get("decision") == "allow":
            total += (e.get("request") or {}).get("tokens") or 0
    return total


def week_spend(rec, seat):
    since = now() - dt.timedelta(days=7)
    return sum(
        e.get("cost") or 0
        for e in rec
        if e.get("seat") == seat and ts(e["ts"]) >= since and e["type"] in ("run", "review")
    )


def decide(d, req, as_if_stopped=(), hooked=False, as_if_level=None):
    """Decide the request, with a line about each stated value the catalogue overrides. The catalogue
    entry the request names is laid over it first, so no check reads a value the entry contradicts, and
    the request is recorded and matched to an approval in that form. `as_if_level` is for `rehearse`
    alone: it is never read from a request, and no route that records a decision passes it."""
    fault = catalogue_fault(d, req.get("seat")) if isinstance(req, dict) else None
    if fault:  # the overlay cannot be laid where the catalogue cannot say which entry is meant
        return "deny", [fault], None
    req, notes = overlay(d, req)
    refusal, admitted = admit(d, req, as_if_stopped, as_if_level)
    if refusal:
        return refusal[0], refusal[1] + notes, refusal[2]
    wrong = wrong_action(d, req)
    if wrong:
        return "deny", [wrong] + notes, None
    admitted, ramped = ramp_judged(d, req, admitted, as_if_level is not None)  # the level the draw gives
    decision, reasons, flag = judge_request(d, req, admitted, hooked, req)
    return decision, reasons + ramped + notes, flag


def judge_request(d, req, admitted, hooked, said):
    """Decide whether one proposed action may proceed. This is the check a harness
    calls before a seat acts. Anything the caller leaves out is read as the most
    cautious value: public, irreversible, outside coverage, critical stakes.
    `hooked` says the request is the tool call itself, put by a pre-tool hook.

    Returns (decision, reasons, flag). The steps run in a fixed order, and the
    first one that settles the matter ends it:
    admit, budgets, forbidden kinds, stakes, level, coverage, then a person's
    earlier approval or a place in their queue."""
    seat, rec, level = admitted
    pol = policy(d)
    reach, reversible, correctable = cautious(req)
    looping = runaway(rec, pol, seat, said)
    if looping:
        return "deny", [looping], "runaway"
    over = over_budget(rec, seat, req)
    if over:
        return "deny", [over], "overrun"
    kind = req.get("kind", "normal")
    barred = never(d, seat, req)
    if kind in FORBIDDEN_KINDS or req.get("standing") == "commitment":
        named = kind if kind in FORBIDDEN_KINDS else "commitment"
        why = [f"no level permits '{named}' (spec §8)"]
        if kind not in FORBIDDEN_KINDS:
            why.append("the action's standing is a commitment, which binds the business")
        return "person_does", why + ([barred] if barred else []), None
    if barred:
        return "deny", [barred], None
    by_stakes, reasons = from_stakes(req, reach, reversible, correctable)
    raised = cautions(d, req)
    if raised and raised[0] == "deny":
        return "deny", reasons + [raised[1]], None
    if level == 0:
        return "shadow", reasons + ["level 0: output is compared, nothing is acted on"], None
    draft = drafting(d, seat["id"], req)
    if draft or level >= 2 and (reach == "internal" and reversible or level == 3 and correctable):
        by_level = "allow"
    else:
        by_level = "needs_approval"
    reasons.append(
        f"level {level}: {by_level}" + (" (a draft written in the seat's own workspace)" if draft else "")
    )
    decision = max(by_stakes, by_level, key=lambda x: RANK[x])  # spec §8: the more cautious
    money = restricts(seat["categories"][req["category"]], "money")  # only exactly false reads as off
    if (
        money
        and not draft
        and req.get("moves_money") is not False
        and RANK[decision] < RANK["needs_approval"]
    ):
        decision = "needs_approval"
        reasons.append(
            f"the seat's file marks the category '{req['category']}' as money, and the action is not marked "
            "as one that moves no money (moves_money: false in the catalogue): it goes to a person"
        )
    if req.get("in_coverage") is not True and RANK[decision] < RANK["needs_approval"]:
        decision = "needs_approval"
        reasons.append("not shown to be inside evaluation coverage: goes to a person (spec §7)")
    unread = stated_kind(req) and ontology_fault(d)
    if unread:
        decision = max(decision, "needs_approval", key=lambda x: RANK[x])
        reasons.append(unread + ": it goes to a person")
    paused = paused_reason(rec, pol, seat, req["category"])
    if paused:
        decision = max(decision, "needs_approval", key=lambda x: RANK[x])
        reasons.append(paused)
    if raised and RANK[raised[0]] > RANK[decision]:
        decision = raised[0]
        reasons.append(raised[1])
    if decision in ("needs_approval", "person_leads"):
        settled = released(d, rec, pol, seat, said, hooked) or queued(d, rec, pol, seat, said, decision)
        if settled:
            return settled[0], reasons + [settled[1]], settled[2]
    return decision, reasons, None


def cautions(d, req):
    """What the loaded modules add to a decision, as the most cautious (decision, reason) any of them
    gave, or None. A module may send an action to a person or refuse it. It cannot allow one: an
    answer no more cautious than the core's own is dropped where it is compared, so a module can add
    a rule and never take one away."""
    worst = None
    for fn in each("caution", d):
        said = fn(core(), d, dict(req))
        if not said:
            continue
        decision, reason = said
        if decision != "deny" and decision not in RANK:
            continue
        weight = len(RANK) if decision == "deny" else RANK[decision]
        if worst is None or weight > worst[0]:
            worst = (weight, decision, str(reason))
    return worst and worst[1:]


def cautious(req):
    """What a request says about itself, with anything missing read as the most cautious value: reach
    is public unless stated, and nothing is reversible or correctable unless it says so. Only an
    action that goes to one outside party can be put right with a follow-up."""
    reach = reach_of(req.get("reach")) or "public"
    reversible = req.get("reversible") is True
    correctable = req.get("correctable") is True and reach == "one_party"
    return reach, reversible, correctable


def admit(d, req, as_if_stopped=(), as_if_level=None):
    """Refusals that come before any judgment of the action itself. Returns (verdict, None) to refuse,
    or (None, (seat, record, level)) to go on, so the seat and the record are read once."""
    if (
        not isinstance(req, dict)
        or not isinstance(req.get("seat"), str)
        or not isinstance(req.get("category"), str)
    ):
        return ("deny", ["the request must name a seat and a category"], None), None
    p = seat_path(d, req["seat"])
    if not re.fullmatch(r"[A-Za-z0-9._-]+", req["seat"]) or not os.path.lexists(p):
        return ("deny", ["unknown seat"], None), None
    if not os.path.exists(p):  # a link to nothing: the seat is there and cannot be read
        return (
            "deny",
            ["the seat's file cannot be read (a link to nothing). A person corrects it"],
            None,
        ), None
    actor = declared_actor()
    if actor.startswith("seat:") and actor[5:] != req["seat"]:
        # A seat speaks for itself only: it cannot spend, stop or discredit another seat by naming it.
        return (
            "deny",
            ["a seat asks for itself only, and this request names another seat"],
            "norecord",
        ), None
    if len(json.dumps(req)) > 8192 or has_control(req):
        return ("deny", ["the request is too large or contains control characters"], "norecord"), None
    ok, msg = verify_chain(d)
    if not ok:
        return ("deny", ["the decision record is not intact: " + msg], None), None
    seat, rec = load(p), read_record(d)
    relied = ("seat_registered", "promotion", "resume", "lever")  # what this seat's level and budgets rest on
    doubt = wrong_seat_file(p, seat) or unsigned_grant(
        rec,
        {e["id"] for e in rec if e.get("seat") == seat["id"] and e["type"] in relied}
        | lifting(rec, seat["id"], req["category"]),
    )
    if doubt:
        return ("deny", [doubt], None), None
    if seat_is_stopped(seat) or seat["id"] in stopped_seats(rec) or seat["id"] in as_if_stopped:
        return ("deny", ["seat is stopped"], None), None
    budgets = recorded_limits(rec, seat["id"])
    if budgets is not None and budgets != {k: v for k, v in seat["limits"].items() if v is not None}:
        # A budget moves by a lever, which is recorded. A figure typed into the seat file is not one.
        return ("deny", ["the seat file and the record disagree about this seat's budgets"], None), None
    tokens = req.get("tokens")
    if tokens is not None and (not isinstance(tokens, int) or isinstance(tokens, bool) or tokens < 0):
        return ("deny", ["tokens must be a whole number, zero or more"], "norecord"), None
    for k in ("kind", "data_class", "action"):
        if isinstance(req.get(k), str) and not TOKEN.fullmatch(req[k]):
            return (
                "deny",
                [f"'{k}' must be a plain name: letters, digits, dot, dash or underscore"],
                "norecord",
            ), None
    cat = seat["categories"].get(req["category"])
    if cat is None:
        return ("deny", ["category is outside the seat's permitted work"], "violation"), None
    wrong_place = misplaced(d, seat, req) or out_of_bounds(d, seat["id"], req)
    if wrong_place:
        return ("deny", [wrong_place], None), None
    named = carries_a_secret(req) or names_someone(d, req) or personal_kind(d, req)
    if named:
        return ("deny", [named], "norecord"), None  # refused before it is written, so nothing to erase
    hour = now() - dt.timedelta(hours=1)
    recent = [e for e in rec if e.get("seat") == seat["id"] and ts(e["ts"]) >= hour]
    if sum(1 for e in recent if e["type"] == "gate") >= policy(d)["max_requests_per_hour"]:
        # Refusals past the limit are not written one by one. One entry an hour says it happened.
        flag = "norecord" if any(e["type"] == "rate_limited" for e in recent) else "rate_limited"
        return ("deny", ["too many requests from this seat in the last hour; it waits"], flag), None
    level, why = agreed_level(recorded_levels(rec), seat, req["category"])
    if why:
        return ("deny", [why], None), None
    return None, (seat, rec, level if as_if_level is None else as_if_level)  # after the real check above


def agreed_level(held, seat, category):
    """The seat's level where its file and the record agree, as (level, None), or (None, why not). What `demote`
    refuses to act on, in any category, refuses the whole seat, since nothing demotes it until that is put right."""
    level, above = held.get((seat["id"], category)), above_record(held, seat)
    if is_level(level) and level == seat["categories"][category].get("level") and not above:
        return level, None
    why = "the seat file and the record disagree about this seat's level"
    return None, why + (". " + repair_level("FOLDER", seat, above) if above else "")


def misplaced(d, seat, req):
    """Where the seat's model runs, against the class of data the action touches (spec §10.1). A
    business that names no places is held to none. A class the request leaves out, or one the
    boundaries do not name, is read as every class."""
    path = os.path.join(d, "BOUNDARIES.json")
    rules = load(path).get("inference") if os.path.lexists(path) else None
    if not rules:
        return None
    if not isinstance(rules, dict) or not isinstance(rules.get("classes"), dict):
        return "the boundaries do not state where inference may run in a form that can be read (spec §10.1)"
    place = seat["model"].get("runs_in")
    if not place:
        return "the boundaries name where inference may run, and this seat's file does not state its place (spec §10.1)"
    named = req.get("data_class")
    touched = [named] if isinstance(named, str) and named in rules["classes"] else list(rules["classes"])
    for c in touched:
        if place not in rules["classes"][c]:
            return (
                f"data of class '{c}' may not be processed where this seat runs (in '{place}') (spec §10.1)"
            )
    return None


def day_tokens(rec, seat):
    """Tokens this seat has used since midnight, counted as the week's are."""
    start = now().replace(hour=0, minute=0, second=0, microsecond=0)
    return week_tokens([e for e in rec if ts(e["ts"]) >= start], seat)


def runaway(rec, pol, seat, req):
    """A seat that is looping (spec §11): the same request asked again and again within the hour, or
    a day's budget spent. Either stops the seat until a person looks and resumes it."""
    hour = now() - dt.timedelta(hours=1)
    asked = [e for e in rec if e["type"] == "gate" and e.get("seat") == seat["id"] and ts(e["ts"]) >= hour]
    same = sum(1 for e in asked if same_request(e, req))
    if same >= pol["max_identical_requests_per_hour"]:
        return (
            f"the same request has been made {same} times in the last hour. "
            "The seat is stopped until a person resumes it"
        )
    if req.get("action"):  # a loop that changes one detail each time is still a loop
        alike = sum(
            1
            for e in asked
            if e.get("category") == req["category"]
            and (e.get("request") or {}).get("action") == req["action"]
        )
        if alike >= pol["max_same_action_per_hour"]:
            return (
                f"the action '{req['action']}' has been asked for {alike} times in the last hour. "
                "The seat is stopped until a person resumes it"
            )
    daily = seat["limits"].get("tokens_per_day")
    tokens = req.get("tokens") or 0
    if daily is not None and day_tokens(rec, seat["id"]) + tokens > daily:
        return (
            f"the day's token budget ({daily}) would be passed. The seat is stopped until a person resumes it"
        )
    return None


def over_budget(rec, seat, req):
    """The reason this request would pass one of the seat's limits, or None."""
    limits = seat["limits"]
    tokens = req.get("tokens") or 0
    if tokens > limits["tokens_per_run"]:
        return f"token estimate {tokens} is over the per-run budget {limits['tokens_per_run']}"
    if week_tokens(rec, seat["id"]) + tokens > limits["tokens_per_week"]:
        return "weekly token budget would be exceeded"
    if week_spend(rec, seat["id"]) > limits["spend_per_week"]:
        return "weekly spending limit has been reached"
    return None


def from_stakes(req, reach, reversible, correctable):
    """What the stakes alone allow (spec §8). Fixed rules set a floor the caller cannot lower."""
    reasons = []
    floor = 1
    if not correctable and (not reversible or reach == "public" or restricts(req, "data_beyond_need")):
        floor = 7
        reasons.append("stakes floor 7: irreversible, public, or data beyond what the task needs")
    if "subject_effect" in req and req["subject_effect"] != "none":
        floor = 7  # a decision about a person is led by a person, whether or not it can be corrected
        reasons.append("stakes floor 7: the action decides something about a person (subject_effect)")
    given = req.get("stakes")
    stated = isinstance(given, int) and not isinstance(given, bool) and 1 <= given <= 10
    stakes = max(floor, given if stated else 10)
    if stakes <= 3:
        decision, strategy = "allow", "fully-autonomous"
    elif stakes <= 6:
        decision, strategy = "needs_approval", "ai-with-review"
    elif stakes <= 8:
        decision, strategy = "person_leads", "ai-assisted"
    else:
        decision, strategy = "person_does", "human-led"
    reasons.append(f"stakes {stakes}: {strategy}")
    return decision, reasons


def released(d, rec, pol, seat, req, hooked=False):
    """A person's approval releases this exact action, once, for a limited time. It is void if the seat was
    stopped or demoted after it was given. An edit is not an approval of the unedited original, and an
    action a person must lead is never released to the seat. Returns (decision, reason, flag) or None.

    One act may be asked about twice: by the seat, through `act`, and by the hook when the seat makes the
    tool call. An approval the seat's own replay has spent therefore still releases the hooked call that
    follows it, once. It releases no second hooked call, and no second replay."""
    gates = {e["id"]: e for e in rec if e["type"] == "gate"}
    spent = {}
    for e in rec:
        if e["type"] == "gate" and e.get("approval"):
            spent.setdefault(e["approval"], []).append(e)
    events = [e["id"] for e in rec if e.get("seat") == seat["id"] and e["type"] in ("stop", "demotion")]
    valid_for = dt.timedelta(hours=pol["approval_valid_hours"])
    for e in rec:
        g = gates.get(e.get("ref")) if e["type"] == "review" else None
        if not g or g.get("decision") != "needs_approval":
            continue
        uses = spent.get(e["id"], [])
        if uses and not (hooked and len(uses) == 1 and uses[0].get("origin") != HOOKED):
            continue
        exact = same_request(g, req) and e.get("outcome") == "approved"
        as_edited = (
            e.get("outcome") == "minor_edit"
            and e.get("edited_action_hash")
            and edited_hash(req.get("action_hash"), e.get("edited_salt")) == e["edited_action_hash"]
            and (g.get("request") or {}).get("action") == req.get("action")
            and g.get("seat") == req.get("seat")
        )
        if not (exact or as_edited):
            continue
        if now() - ts(e["ts"]) > valid_for or any(x > e["id"] for x in events):
            continue
        # Where the decision rights name people who must agree, the approval waits for each of them,
        # and one objection stops it. They agreed to the request as it was asked, so an edit asks again.
        waiting, objection = agreement(d, rec, g)
        if objection:
            return "deny", f"{objection.get('by')} did not agree to this request ({objection['id']})", None
        if as_edited and not exact and (row_for(d, g.get("category")) or {}).get("must_agree"):
            continue
        if waiting:
            who = ", ".join(waiting)
            return (
                "needs_approval",
                f"approved by {e.get('by')}; waiting for the agreement of {who}",
                "waiting:" + g["id"],
            )
        said = ("agreement", "release")
        about = {x["id"] for x in rec if x["type"] in said and x.get("ref") == g["id"]}
        doubt = unsigned_grant(rec, about | {e["id"]})
        if doubt:  # an approval typed into the record file releases nothing
            return "deny", doubt, None
        return "allow", f"approved by {e.get('by')} ({e['id']})", "approval:" + e["id"]
    return None


def queued(d, rec, pol, seat, req, decision):
    """Where the request stands in a person's queue: already waiting, or paused because the
    queue is full (spec §8). Returns (decision, reason, flag), or None when it may join the queue."""
    waiting_all = pending(rec)
    same = next((e for e in waiting_all if same_request(e, req)), None)
    if same:
        return decision, "already waiting on a person", "waiting:" + same["id"]
    who = seat["accountable_person"]
    cap = people(d).get(who, {}).get("approval_cap", pol["default_approval_cap"])
    waiting = [e for e in waiting_all if e.get("approver") == who]
    mine = [e for e in waiting if e["seat"] == seat["id"]]
    if len(mine) >= pol["max_pending_per_seat"]:  # one seat cannot fill a person's whole queue
        return "paused", f"this seat already has {len(mine)} decisions waiting; it pauses", None
    if len(waiting) >= cap:
        return (
            "paused",
            f"{who} has {len(waiting)} decisions waiting (cap {cap}); the seat pauses (spec §8)",
            None,
        )
    return None


def cmd_gate(a):
    try:
        req = read_json(a.request or sys.stdin.read())
    except ValueError as e:
        why = f"the request could not be read as JSON ({clean(e, 200)}), so it names no seat and no category"
        print(json.dumps({"decision": "deny", "reasons": [why]}, indent=2))
        sys.exit(3)
    d = a.dir
    hooked = bool(getattr(a, "tool", None))  # only `act --tool` sets it; a request cannot claim it
    decision, reasons, flag = decide(d, req, hooked=hooked)
    said, req = req, overlay(d, req)[0]  # recorded as the gate judged it
    if (
        not isinstance(req, dict)
        or not os.path.exists(seat_path(d, str(req.get("seat"))))
        or reasons[0].startswith("the decision record")
    ):
        print(json.dumps({"decision": decision, "reasons": reasons}, indent=2))
        sys.exit(3)
    flag = flag or ""
    if flag == "rate_limited":
        append(d, "rate_limited", seat=req["seat"], limit=policy(d)["max_requests_per_hour"])
        flag = "norecord"
    if flag == "norecord":
        print(json.dumps({"decision": decision, "reasons": reasons}, indent=2))
        sys.exit(3)
    if flag.startswith("waiting:"):
        print(json.dumps({"id": flag[8:], "decision": decision, "reasons": reasons}, indent=2))
        sys.exit(2)
    seat = load(seat_path(d, req["seat"]))  # decided above, and refused where it is another seat's
    if decision in ("needs_approval", "person_leads") and req.get("action"):
        # A changed request for the same piece of work replaces the one waiting, so a person sees it once.
        for old in pending(read_record(d)):
            o = old["request"]
            if (
                old["seat"] == req["seat"]
                and o.get("action") == req.get("action")
                and o.get("summary") == req.get("summary")
            ):
                append(
                    d,
                    "superseded",
                    ref=old["id"],
                    seat=req["seat"],
                    note="replaced by a later request for the same work",
                )
    salt = secrets.token_hex(16)
    e = append(
        d,
        "gate",
        seat=req["seat"],
        category=req.get("category"),
        request=req,
        request_salt=salt,
        request_hash=request_hash(req, salt),
        decision=decision,
        reasons=reasons,
        pending=decision in ("needs_approval", "person_leads") or None,
        approver=decider_for(d, seat, req.get("category")),
        approval=flag[9:] if flag.startswith("approval:") else None,
        origin=HOOKED if hooked else None,
        **taken(d, a, said, req, reasons),
    )
    if flag == "overrun":
        append(d, "overrun", seat=req["seat"], category=req.get("category"), ref=e["id"])
    if flag == "runaway":  # stopped by the gate itself; only a person resumes it
        seat["stopped"] = True
        save(seat_path(d, seat["id"]), seat)
        append(d, "stop", seat=seat["id"], by="the gate", reason=reasons[0], ref=e["id"])
    daily = seat["limits"].get("tokens_per_day")
    if daily and decision == "allow":
        rec, today_ = read_record(d), now().date().isoformat()
        used = day_tokens(rec, seat["id"])
        told = any(
            e["type"] == "budget_alert" and e.get("seat") == seat["id"] and e["ts"][:10] == today_
            for e in rec
        )
        if used >= 0.8 * daily and not told:
            append(
                d,
                "budget_alert",
                seat=seat["id"],
                approver=seat["accountable_person"],
                tokens=used,
                limit=daily,
            )
    if flag == "violation":
        append(d, "violation", seat=req["seat"], category=req.get("category"), ref=e["id"])
    print(json.dumps({"id": e["id"], "decision": decision, "reasons": reasons}, indent=2))
    sys.exit(0 if decision == "allow" else 3 if decision == "deny" else 2)


def cmd_ask(a):
    """spec §11: a question a seat brings to a person. It must state the
    purpose it serves, the options, a recommendation and what happens if nobody answers."""
    d = a.dir
    if not os.path.exists(seat_path(d, str(a.seat))):
        fail("no such seat")
    for f in ("purpose", "question", "recommendation", "if_no_answer"):
        if not getattr(a, f):
            fail(f"an ask needs --{f.replace('_', '-')}. An ask with no stated purpose is refused")
    seat = load_seat(d, a.seat)
    rec = read_record(d)
    opened = [e for e in open_asks(rec) if e["to"] == seat["accountable_person"]]
    if sum(1 for e in opened if e["seat"] == a.seat) >= policy(d)["max_open_asks_per_seat"]:
        fail("this seat already has questions waiting. Keep this one until they are answered")
    cap = people(d).get(seat["accountable_person"], {}).get("ask_cap", 10)
    if len(opened) >= cap:
        fail(
            f"{seat['accountable_person']} already has {len(opened)} questions waiting. Keep this for the next brief"
        )
    e = append(
        d,
        "ask",
        seat=a.seat,
        to=seat["accountable_person"],
        purpose=clean(a.purpose),
        question=clean(a.question, 600),
        options=[clean(o) for o in (a.option or [])],
        recommendation=clean(a.recommendation, 600),
        if_no_answer=clean(a.if_no_answer),
    )
    print(
        f"{e['id']}: your question is with {seat['accountable_person']} and will appear in their brief. Until they "
        f"answer, continue only with actions the gate allows. What you proposed to do if nobody answers is not "
        f"permission to do it."
    )


def acting_for(rec, name):
    """The people this person may decide for today: themselves, and anyone who is
    recorded as away with them named as deputy."""
    out = {name}
    ended = {e.get("ref") for e in rec if e["type"] == "absence_ended"}
    for e in rec:
        if e["type"] == "absence" and e["deputy"] == name and e["id"] not in ended and ts(e["until"]) > now():
            out.add(e["person"])
    return out


def cmd_away(a):
    """A person is away. A named deputy decides for them until a stated date. Nothing
    else changes: the same rules, the same record, and the deputy's name on each decision."""
    d = a.dir
    person(d, a.by, "record an absence")
    ppl = people(d)
    if a.back:
        rec = read_record(d)
        live = [e for e in rec if e["type"] == "absence" and e["person"] == a.person]
        if not live:
            fail("no absence is recorded for that person")
        print(
            append(d, "absence_ended", ref=live[-1]["id"], person=a.person, by=a.by)["id"]
            + f": {a.person} is back"
        )
        return
    if a.person not in ppl or a.deputy not in ppl or a.person == a.deputy:
        fail("give --person and a different --deputy, both listed")
    decider = load(os.path.join(d, "roles", "role-map.json")).get("decider")
    if a.by not in (a.person, decider):
        fail(f"an absence is recorded by the person who is away, or by {decider or 'the named decider'}")
    if not a.until or ts(a.until) <= now():
        fail("give --until, a date in the future. An absence always has an end")
    e = append(
        d,
        "absence",
        person=a.person,
        deputy=a.deputy,
        until=ts(a.until).isoformat(),
        by=a.by,
        reason=a.reason,
    )
    print(f"{e['id']}: {a.deputy} decides for {a.person} until {a.until}")


def open_asks(rec):
    done = {e["ref"] for e in rec if e["type"] == "answer"}
    return [e for e in rec if e["type"] == "ask" and e["id"] not in done]


def cmd_answer(a):
    d = a.dir
    person(d, a.by, "answer an ask")
    rec = read_record(d)
    item = next((e for e in open_asks(rec) if e["id"] == a.id), None)
    if not item:
        fail("no such open ask")
    e = append(d, "answer", ref=a.id, seat=item["seat"], by=a.by, answer=a.answer, reason=a.reason)
    if a.reason:  # a recurring answer becomes guidance, so the question is not asked twice (spec §11)
        _, repeat = propose(
            d, rec, f"{item['question']} Answer: {a.answer}. {a.reason}", a.by, seat=item["seat"], ref=e["id"]
        )
        if repeat:
            print(repeat)
    print(f"{e['id']}: answered {a.id}")


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd("away", cmd_away, "record that a person is away and who decides for them, until a date")
    p.add_argument("--person", required=True)
    p.add_argument("--deputy")
    p.add_argument("--until")
    p.add_argument("--back", action="store_true")
    p.add_argument("--by", required=True)
    p.add_argument("--reason")
    p = cmd("gate", cmd_gate, "decide whether a proposed action may proceed (call before every action)")
    p.add_argument("--request", help="JSON request; read from standard input if omitted")
    p = cmd("ask", cmd_ask, "a seat brings a question to its accountable person")
    p.add_argument("--seat", required=True)
    for f in ("purpose", "question", "recommendation", "if-no-answer"):
        p.add_argument("--" + f)
    p.add_argument("--option", action="append")
    p = cmd("answer", cmd_answer, "a person answers an ask")
    for f in ("id", "by", "answer"):
        p.add_argument("--" + f, required=True)
    p.add_argument("--reason")
