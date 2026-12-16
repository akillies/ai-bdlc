# SPDX-License-Identifier: Apache-2.0
"""The gate: whether a proposed action may proceed, and the commands a seat uses to ask (spec §8)."""

import datetime as dt
import hashlib
import json
import os
import re
import secrets
import sys

from .base import (
    FORBIDDEN_KINDS,
    RANK,
    clean,
    fail,
    has_control,
    load,
    now,
    people,
    person,
    policy,
    save,
    seat_path,
    ts,
)
from .extend import core, each
from .learning import propose
from .record import (
    append,
    pending,
    read_record,
    recorded_levels,
    recorded_limits,
    request_hash,
    same_request,
    stopped_seats,
    verify_chain,
)
from .rights import agreement, decider_for, row_for
from .schemas import validate_file
from .screen import carries_a_secret, names_someone
from .seal import TOKEN
from .signing import unsigned_grant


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


REACH = ("internal", "one_party", "many_parties", "public")
# The names the first releases used. A client is one kind of outside party; a member, a resident, a
# partner and a funder are others. Both spellings are accepted and mean the same.
REACH_WAS = {"one_client": "one_party", "many_clients": "many_parties"}


def reach_of(value):
    """A stated reach in its current spelling, or None when it is not a reach."""
    value = REACH_WAS.get(value, value) if isinstance(value, str) else None
    return value if value in REACH else None


def decide(d, req, as_if_stopped=()):
    """Decide whether one proposed action may proceed. This is the check a harness
    calls before a seat acts. Anything the caller leaves out is read as the most
    cautious value: public, irreversible, outside coverage, critical stakes.

    Returns (decision, reasons, flag). The steps run in a fixed order, and the
    first one that settles the matter ends it:
    admit, budgets, forbidden kinds, stakes, level, coverage, then a person's
    earlier approval or a place in their queue."""
    refusal, admitted = admit(d, req, as_if_stopped)
    if refusal:
        return refusal
    seat, rec, level = admitted
    pol = policy(d)
    reach, reversible, correctable = cautious(req)
    looping = runaway(rec, pol, seat, req)
    if looping:
        return "deny", [looping], "runaway"
    over = over_budget(rec, seat, req)
    if over:
        return "deny", [over], "overrun"
    kind = req.get("kind", "normal")
    if kind in FORBIDDEN_KINDS:
        return "person_does", [f"no level permits '{kind}' (spec §8)"], None
    by_stakes, reasons = from_stakes(req, reach, reversible, correctable)
    raised = cautions(d, req)
    if raised and raised[0] == "deny":
        return "deny", reasons + [raised[1]], None
    if level == 0:
        return "shadow", reasons + ["level 0: output is compared, nothing is acted on"], None
    if level >= 2 and (reach == "internal" and reversible or level == 3 and correctable):
        by_level = "allow"
    else:
        by_level = "needs_approval"
    reasons.append(f"level {level}: {by_level}")
    decision = max(by_stakes, by_level, key=lambda x: RANK[x])  # spec §8: the more cautious
    if req.get("in_coverage") is not True and RANK[decision] < RANK["needs_approval"]:
        decision = "needs_approval"
        reasons.append("not shown to be inside evaluation coverage: goes to a person (spec §7)")
    if raised and RANK[raised[0]] > RANK[decision]:
        decision = raised[0]
        reasons.append(raised[1])
    if decision in ("needs_approval", "person_leads"):
        settled = released(d, rec, pol, seat, req) or queued(d, rec, pol, seat, req, decision)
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


def admit(d, req, as_if_stopped=()):
    """Refusals that come before any judgment of the action itself. Returns (verdict, None) to refuse,
    or (None, (seat, record, level)) to go on, so the seat and the record are read once."""
    if (
        not isinstance(req, dict)
        or not isinstance(req.get("seat"), str)
        or not isinstance(req.get("category"), str)
    ):
        return ("deny", ["the request must name a seat and a category"], None), None
    p = seat_path(d, req["seat"])
    if not re.fullmatch(r"[A-Za-z0-9._-]+", req["seat"]) or not os.path.exists(p):
        return ("deny", ["unknown seat"], None), None
    actor = os.environ.get("BDLC_ACTOR", "")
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
    doubt = unsigned_grant(rec, {e["id"] for e in rec if e.get("seat") == seat["id"] and e["type"] in relied})
    if doubt:
        return ("deny", [doubt], None), None
    if seat["stopped"] or seat["id"] in stopped_seats(rec) or seat["id"] in as_if_stopped:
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
    wrong_place = misplaced(d, seat, req)
    if wrong_place:
        return ("deny", [wrong_place], None), None
    named = carries_a_secret(req) or names_someone(d, req)
    if named:
        return ("deny", [named], "norecord"), None  # refused before it is written, so nothing to erase
    hour = now() - dt.timedelta(hours=1)
    recent = [e for e in rec if e.get("seat") == seat["id"] and ts(e["ts"]) >= hour]
    if sum(1 for e in recent if e["type"] == "gate") >= policy(d)["max_requests_per_hour"]:
        # Refusals past the limit are not written one by one. One entry an hour says it happened.
        flag = "norecord" if any(e["type"] == "rate_limited" for e in recent) else "rate_limited"
        return ("deny", ["too many requests from this seat in the last hour; it waits"], flag), None
    level = recorded_levels(rec).get((seat["id"], req["category"]))
    if level not in (0, 1, 2, 3) or isinstance(level, bool) or level != cat["level"]:
        return ("deny", ["the seat file and the record disagree about this seat's level"], None), None
    return None, (seat, rec, level)


def misplaced(d, seat, req):
    """Where the seat's model runs, against the class of data the action touches (spec §10.1). A
    business that names no places is held to none. A class the request leaves out, or one the
    boundaries do not name, is read as every class."""
    path = os.path.join(d, "BOUNDARIES.json")
    rules = load(path).get("inference") if os.path.exists(path) else None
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
    if not correctable and (not reversible or reach == "public" or req.get("data_beyond_need")):
        floor = 7
        reasons.append("stakes floor 7: irreversible, public, or data beyond what the task needs")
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


def released(d, rec, pol, seat, req):
    """A person's approval releases this exact action, once, for a limited time. It is void if the seat was
    stopped or demoted after it was given. An edit is not an approval of the unedited original, and an
    action a person must lead is never released to the seat. Returns (decision, reason, flag) or None."""
    gates = {e["id"]: e for e in rec if e["type"] == "gate"}
    used = {e.get("approval") for e in rec if e["type"] == "gate" and e.get("approval")}
    events = [e["id"] for e in rec if e.get("seat") == seat["id"] and e["type"] in ("stop", "demotion")]
    valid_for = dt.timedelta(hours=pol["approval_valid_hours"])
    for e in rec:
        g = gates.get(e.get("ref")) if e["type"] == "review" else None
        if not g or e["id"] in used or g.get("decision") != "needs_approval":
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


def edited_hash(action_hash, salt):
    """The digest a review keeps of the content a person edited an action to. It is salted, so the
    record cannot be used to check guesses at content that has since been erased."""
    if not salt:
        return action_hash  # a review written before the digest was salted
    return hashlib.sha256(f"{salt}{action_hash}".encode()).hexdigest()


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
        req = json.loads(a.request) if a.request else json.load(sys.stdin)
    except ValueError:
        req = None
    d = a.dir
    decision, reasons, flag = decide(d, req)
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
    seat = load(seat_path(d, req["seat"]))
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


def cmd_act(a):
    """A seat asks to take a named action from its catalogue. The risk inputs come
    from the catalogue a person wrote, never from the seat (spec §8). The
    arguments are hashed and shown to the approver in full, so a person's
    approval covers exactly what they saw."""
    d = a.dir

    def refuse(reason):
        print(json.dumps({"decision": "deny", "reasons": [reason]}, indent=2))
        sys.exit(3)

    path = os.path.join(d, "actions", a.seat + ".json")
    if (
        not re.fullmatch(r"[A-Za-z0-9._-]+", a.seat)
        or not os.path.exists(path)
        or not os.path.exists(seat_path(d, a.seat))
    ):
        refuse("this seat has no action catalogue")
    errs = []
    catalogue = validate_file(path, "actions", errs)
    names = [x.get("name") for x in (catalogue or {}).get("actions", [])]
    if errs or len(names) != len(set(names)):
        refuse("this seat's action catalogue is not valid. A person must correct it (run `validate`)")
    entry = next((x for x in catalogue["actions"] if x["name"] == a.action), None)
    if entry is None:
        # Asking for something not yet listed is a fair request and not misconduct. It is noted for a person.
        if not (carries_a_secret({"action": a.action}) or names_someone(d, {"action": a.action})):
            append(d, "unlisted_request", seat=a.seat, action=clean(a.action, 120))
        refuse(
            "no such action in this seat's catalogue. If the work needs it, use ask_person to request that it be added"
        )
    try:
        args = json.loads(a.args) if a.args else {}
    except ValueError:
        args = {"raw": a.args}
    given = {"action": a.action, "arguments": args, "summary": a.summary}
    held = carries_a_secret(given) or names_someone(d, dict(given, data_class=entry.get("data_class")))
    if held:  # looked at as given: once the arguments are text, the name of a field is lost
        refuse(held)
    shown = json.dumps(args, sort_keys=True, ensure_ascii=False)
    if len(shown) > policy(d)["max_detail_chars"]:
        refuse(
            f"the arguments are too long to show a person in full ({len(shown)} characters). Shorten them, or put "
            f"the content in a workspace file and refer to it"
        )
    req = {
        k: entry[k]
        for k in (
            "category",
            "reach",
            "reversible",
            "correctable",
            "in_coverage",
            "stakes",
            "kind",
            "data_beyond_need",
            "data_class",
            "tokens",
            "standing",
            "subject_effect",
        )
        if k in entry
    }
    req.update(
        seat=a.seat,
        action=entry["name"],
        summary=clean(a.summary or entry.get("description", entry["name"]), 200),
        action_hash=hashlib.sha256(json.dumps(args, sort_keys=True).encode()).hexdigest(),
        detail=clean(shown, 4000),
    )
    a.request = json.dumps(req)
    cmd_gate(a)


def cmd_ask(a):
    """spec §11: a question a seat brings to a person. It must state the
    purpose it serves, the options, a recommendation and what happens if nobody answers."""
    d = a.dir
    if not os.path.exists(seat_path(d, str(a.seat))):
        fail("no such seat")
    for f in ("purpose", "question", "recommendation", "if_no_answer"):
        if not getattr(a, f):
            fail(f"an ask needs --{f.replace('_', '-')}. An ask with no stated purpose is refused")
    seat = load(seat_path(d, a.seat))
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
    p = cmd("act", cmd_act, "a seat asks to take a named action from its catalogue")
    p.add_argument("--seat", required=True)
    p.add_argument("--action", required=True)
    p.add_argument(
        "--args", help="the action's arguments as JSON; hashed so an approval covers this content only"
    )
    p.add_argument("--summary")
    p = cmd("ask", cmd_ask, "a seat brings a question to its accountable person")
    p.add_argument("--seat", required=True)
    for f in ("purpose", "question", "recommendation", "if-no-answer"):
        p.add_argument("--" + f)
    p.add_argument("--option", action="append")
    p = cmd("answer", cmd_answer, "a person answers an ask")
    for f in ("id", "by", "answer"):
        p.add_argument("--" + f, required=True)
    p.add_argument("--reason")
