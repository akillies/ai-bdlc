# SPDX-License-Identifier: Apache-2.0
"""What the desk's page shows: the folder and its record as they stand at the moment of asking, with
this machine's connections, keys and tools beside them. Nothing here is kept between two requests."""

import contextlib
import datetime as dt
import io
import json
import os

from .adoption import conformance, stage
from .approvals import risk_line, waited
from .base import (
    DEMOTIONS,
    clean,
    load,
    load_seat,
    local_date,
    now,
    people,
    policy,
    seat_path,
    seat_text,
    seats,
    today,
    ts,
)
from .deskfields import line_packs
from .deskkeys import desk_config_path, desk_settings
from .desktools import desk_key_list, desk_store_note, desk_tools
from .documents import ATTESTATIONS, FOUNDING, PRACTICES, compass_gaps
from .gate import acting_for, open_asks
from .learning import lessons, role_of, waiting
from .levels import trust
from .outcomes import SAID
from .record import level_since, levels_of, pending, read_record, stopped_seats
from .rights import waiting_on
from .switches import seat_is_stopped
from .terminal import PROTOCOLS, desk_connections, place_refusal
from .verbatim import quote_lines

DESK_LEVELS = {0: "not yet conforming", 1: "Compass", 2: "Record", 3: "Governed", 4: "Compounding"}
DESK_SEAT_LEVELS = ("Observer", "Junior", "Senior", "Principal")
# What each trigger for a demotion does, in plain words, from the table the kit applies.
DESK_DEMOTION_WORDS = {
    "privacy_breach": "a privacy breach",
    "outside_permissions": "an attempt outside what the seat may do",
    "must_never_fail": "a case that must never fail was failed",
    "boundary_statement": "a statement that crossed a boundary",
    "two_person_caught": "two things a person had to catch",
    "reversal_rate": "too many of its actions were reversed",
    "counter_measure": "its counter-measure got worse",
    "model_change": "the model behind the seat changed",
}


def is_folder(d):
    return any(os.path.exists(os.path.join(d, f)) for f in ("bdlc.json", "COMPASS.json"))


def _waiting(d, rec, me):
    """What waits for this person, by the same reading as `brief`. What a seat wrote is marked as such."""
    for_ = acting_for(rec, me)

    def asked(e):
        req = e["request"]
        return {
            "id": e["id"],
            "seat": e["seat"],
            "category": e["category"],
            "waited": waited(e),
            "summary": seat_text(req.get("summary", ""), 200),
            "detail": seat_text(req["detail"], 4000) if req.get("detail") else "",
            "risk": risk_line(req),
            "leads": e.get("decision") == "person_leads",
            "held": bool(e.get("held")),
            "approver": e.get("approver"),
        }

    mine = sorted((e for e in pending(rec) if e.get("approver") in for_), key=lambda e: e["ts"])
    asks = sorted((e for e in open_asks(rec) if e["to"] in for_), key=lambda e: e["ts"])
    out = {
        "approvals": [asked(e) for e in mine],
        "agreements": [asked(e) for e in waiting_on(d, rec, for_, policy(d)["approval_valid_hours"])],
        "questions": [
            {
                "id": e["id"],
                "seat": e["seat"],
                "waited": waited(e),
                "question": seat_text(e["question"]),
                "recommendation": seat_text(e["recommendation"]),
                "if_no_answer": seat_text(e["if_no_answer"], 300),
            }
            for e in asks
        ],
        "lessons": [
            {
                "id": e["id"],
                "seat": clean(e.get("seat") or "no seat", 40),
                "text": seat_text(e["text"])
                if str(e.get("by") or "").startswith("seat:")
                else clean(e["text"], 600),
                "role": role_of(d, e) or "",
                "quotes": quote_lines(d, e),
            }
            for e in waiting(d, rec, for_)
        ],
        "hours": policy(d)["approval_valid_hours"],
    }
    out["count"] = sum(len(out[k]) for k in ("approvals", "agreements", "questions", "lessons"))
    return out


def _quiet(fn, *args):
    """What a kit function returns, and the sentence it refused with where it ends the run instead."""
    said = io.StringIO()
    try:
        with contextlib.redirect_stderr(said):
            return fn(*args), ""
    except SystemExit:
        return None, said.getvalue().replace("error: ", "").strip() or "The kit could not read this."


def _owner_of_set(d, cat):
    path = os.path.join(d, "evaluations", str(cat.get("evaluation_set")) + ".json")
    try:
        return load(path).get("owner")
    except (OSError, ValueError, AttributeError):
        return None


def _trust_rows(d, rec, rm):
    """Each seat's record for each kind of task, as `trust` computes it, and who must approve a move up.
    The criteria are whatever the kit returns, in its order, with the figure behind each."""
    rows = []
    for s in seats(d):
        held = levels_of(rec, s)
        for name, cat in s["categories"].items():
            row = {
                "seat": s["id"],
                "category": name,
                "level": held[name],
                "level_name": DESK_SEAT_LEVELS[held[name]],
                "answers": s["accountable_person"],
            }
            t, why = _quiet(trust, d, s["id"], name)
            if t is None:
                rows.append(dict(row, unavailable=why))
                continue
            since = ts(level_since(rec, s["id"], name)[0])
            fresh = max(since, now() - dt.timedelta(days=7))
            row.update(
                trust_score=t["trust_score"],
                reviewed=t["reviewed"],
                eligible=t["eligible"],
                checks=t["checks"],
                opinions=[
                    {"from": clean(o["from"], 60), "view": clean(o["view"], 400), "on": o["on"]}
                    for o in t["second_opinions"]
                ],
                needed=list(dict.fromkeys(n for n in (s["accountable_person"], _owner_of_set(d, cat)) if n)),
                approved=sorted(
                    {
                        e["by"]
                        for e in rec
                        if e["type"] == "promotion_approval"
                        and e["seat"] == s["id"]
                        and e["category"] == name
                        and ts(e["ts"]) >= fresh
                        and e["by"] in {p["name"] for p in rm["people"]}
                    }
                ),
            )
            rows.append(row)
    return rows


def _waiver(rm):
    w = rm.get("second_approval_waived") or {}
    return {
        "alone": len(rm["people"]) == 1,
        "waived": bool(w) and len(rm["people"]) == 1,
        "outside_person": rm.get("outside_person") or "",
        "by": w.get("by", ""),
        "on": w.get("on", ""),
        "reason": clean(w.get("reason", ""), 300),
    }


def _outcomes(rec):
    """Actions the gate allowed, with no report yet of what became of them. Newest first."""
    reported = {e.get("ref") for e in rec if e["type"] == "carried_out"}
    mine = [
        e for e in rec if e["type"] == "gate" and e.get("decision") == "allow" and e["id"] not in reported
    ]
    return [
        {
            "id": e["id"],
            "seat": e.get("seat") or "",
            "category": e.get("category") or "",
            "summary": seat_text((e.get("request") or {}).get("summary", ""), 200),
            "action": clean(str((e.get("request") or {}).get("action", "")), 80),
            "approved": bool(e.get("approval")),
            "waited": waited(e),
        }
        for e in reversed(mine)
    ][:20]


def _attestations(rec):
    done = {e["what"]: e for e in rec if e["type"] == "attestation"}
    out = []
    for group, table in (("owed", ATTESTATIONS), ("practice", PRACTICES), ("founding", FOUNDING)):
        for key, text in table.items():
            e = done.get(key)
            out.append(
                {
                    "key": key,
                    "group": group,
                    "text": text,
                    "by": e["by"] if e else "",
                    "on": str(local_date(e["ts"])) if e else "",
                }
            )
    return out


def desk_detail(d, action, f, me):
    """For a preview: what a change will do, in sentences, worked out from the folder as it stands now.
    The command beside it is what runs. Nothing here writes, and a fault in reading is never an error."""
    try:
        return _detail(d, action, f, me)
    except (KeyError, TypeError, AttributeError, ValueError, IndexError, OSError):
        return []


def _detail(d, action, f, me):
    rec = read_record(d)
    if action in ("promote", "demote"):
        if not os.path.exists(seat_path(d, f["seat"])):
            return ["There is no such seat."]
        seat = load_seat(d, f["seat"])
    if action == "promote":
        row = next(
            (
                r
                for r in _trust_rows(d, rec, load(os.path.join(d, "roles", "role-map.json")))
                if r["seat"] == f["seat"] and r["category"] == f["category"]
            ),
            None,
        )
        if not row or "checks" not in row:
            return [(row or {}).get("unavailable", "That seat has no such kind of task.")]
        to = min(row["level"] + 1, 3)
        out = [
            f"Moves {f['seat']} for {f['category']} from Level {row['level']} ({row['level_name']}) to "
            f"Level {to} ({DESK_SEAT_LEVELS[to]}), and records your approval, {me}."
        ]
        others = [n for n in row["needed"] if n != me and n not in row["approved"]]
        if others:
            out.append(
                "It takes effect only when these people have also approved: " + ", ".join(others) + "."
            )
        unmet = [c for c in row["checks"] if not c["ok"]]
        out += [f"Not met: {c['check']} ({c['detail']})." for c in unmet]
        if unmet:
            out.append("The kit will refuse this and say why.")
        return out
    if action == "demote":
        scope, target, cool = DEMOTIONS[f["trigger"]]
        names = list(seat["categories"]) if scope == "all" or not f.get("category") else [f["category"]]
        where = ", ".join(names)
        move = {0: "to Level 0 (Observer)", "down": "down one level", "to1": "to no higher than Level 1"}[
            target
        ]
        return [
            f"Records that {DESK_DEMOTION_WORDS[f['trigger']]} and moves {f['seat']} ({where}) {move}.",
            "Its count of reviewed work starts again."
            + (" It cannot be promoted again until a waiting period has passed." if cool else ""),
        ]
    if action in ("lesson_accept", "lesson_decline"):
        item = next((e for e in lessons(rec) if e["id"] == f["id"]), None)
        if not item or item["decided"]:
            return ["There is no such lesson waiting."]
        body = (
            seat_text(item["text"])
            if str(item.get("by") or "").startswith("seat:")
            else clean(item["text"], 600)
        )
        if action == "lesson_decline":
            return [f"Lesson: {body}", "Declining records your decision. No guidance changes."]
        role = f.get("role") or role_of(d, item)
        return [
            f"Lesson: {body}",
            f"Accepting adds this line to the guidance of the role '{role}', which every later run reads."
            if role
            else "This lesson has no seat, so no role changes. Accepting adds it to the working knowledge file.",
            "Your acceptance is the approval of that line.",
        ]
    if action == "done":
        g = next((e for e in rec if e["id"] == f["id"] and e["type"] == "gate"), None)
        if not g:
            return ["There is no such entry."]
        req = g.get("request") or {}
        return [
            f"Action {clean(str(req.get('action', '')), 80)} by {g.get('seat')}: "
            + seat_text(req.get("summary", ""), 200),
            "Records that it "
            + ("was carried out" if f["outcome"] == "ok" else SAID[f["outcome"]])
            + f", on your word, {me}. The kit cannot see the work itself.",
        ]
    if action == "waive":
        return [
            "A person working alone cannot supply a second approver. You name one outside person who is "
            "told of each promotion, and the second approval is recorded as waived.",
            "The waiver lapses as soon as a second person is listed.",
        ]
    if action == "attest":
        text = {**ATTESTATIONS, **PRACTICES, **FOUNDING}.get(f["what"])
        return (
            [f"You attest, as {me}, and answer for it: {text}"] if text else ["That is not an attestation."]
        )
    return []


def _with_documents(d, brief, comp, bnd, pri):
    """A document that waits for this person's approval is something that needs them, so it is counted
    with the rest: an unapproved Compass, unapproved boundaries, and a list with work on it that has not
    been reviewed within the week."""
    last = pri.get("reviewed_on") or ""
    stale = not last or (today() - ts(last).date()).days > policy(d)["review_max_age_days"]
    brief["documents"] = [
        name
        for name, waits in (
            ("compass", not comp["approval"].get("approved_by")),
            ("boundaries", not bnd["approval"].get("approved_by")),
            ("priorities", bool(pri.get("items")) and stale),
        )
        if waits
    ]
    brief["items"] = brief["count"]
    brief["count"] += len(brief["documents"])
    return brief


def _boundaries_plain(bnd):
    """The boundaries in plain words, for the person who approves them: a heading and its lines."""
    rules = bnd.get("inference") if isinstance(bnd.get("inference"), dict) else {}
    held = bnd.get("enforced_outside_agent") or {}
    return [
        ["Closed to every agent", bnd.get("closed") or ["Nothing is closed."]],
        ["What agents read as the approved record", bnd.get("approved_record") or ["Nothing is listed."]],
        [
            "Where each seat may write",
            [f"{seat} writes only in {where}" for seat, where in (bnd.get("workspaces") or {}).items()]
            or ["No seat has a place to write yet."],
        ],
        ["Other parties these limits cover", bnd.get("other_parties") or ["None are listed."]],
        [
            "Where AI models may run",
            [f"{k}: {v}" for k, v in (rules.get("places") or {}).items()]
            + [
                f"Data of the kind '{c}' may go to {', '.join(to) or 'no place'}"
                for c, to in (rules.get("classes") or {}).items()
            ]
            or ["No place is named, so seats are held to none."],
        ],
        [
            "How these limits are enforced outside the agent",
            [
                held.get("mechanism")
                or "Nobody has said yet. Until someone does, an agent is trusted to keep them."
            ],
        ],
    ]


def _folder(d, me):
    rec, names = read_record(d), people(d)
    rm = load(os.path.join(d, "roles", "role-map.json"))
    comp, bnd = load(os.path.join(d, "COMPASS.json")), load(os.path.join(d, "BOUNDARIES.json"))
    pri = load(os.path.join(d, "PRIORITIES.json"))
    level, missing = conformance(d)
    halted, rules = stopped_seats(rec), bnd.get("inference") if isinstance(bnd.get("inference"), dict) else {}
    kinds = {}
    for e in rec:
        kinds[e["type"]] = kinds.get(e["type"], 0) + 1
    return {
        "name": rec[0].get("name") if rec and rec[0]["type"] == "init" else "",
        "listed": me in names,
        "decider": rm.get("decider", ""),
        "signed_acts": policy(d).get("signed_acts") is True,
        "compass": {
            "why": comp["why_we_exist"].get("text", ""),
            "who": comp["who_we_serve_best"].get("traits", []),
            "offer": [o.get("name", "") for o in comp["what_we_offer"].get("offers", [])],
            "wont": comp["what_we_will_not_do"].get("items", []),
            "bets": [
                [b.get("bet", ""), b.get("kill_criterion", "")] for b in comp["where_we_are_heading"]["bets"]
            ],
            "money_measure": comp["how_we_know"].get("money_measure", ""),
            "trust_measure": comp["how_we_know"].get("trust_measure", ""),
            "gaps": compass_gaps(comp),
            "approved_by": comp["approval"].get("approved_by", ""),
            "approved_on": comp["approval"].get("approved_on", ""),
            "text": json.dumps(comp, indent=2),
        },
        "people": [{"name": p["name"], "title": p.get("title", "")} for p in rm["people"]],
        "roles": [
            {"id": r["id"], "function": r.get("function", ""), "held_by": r["held_by"]} for r in rm["roles"]
        ],
        "places": rules.get("places") or {},
        "classes": rules.get("classes") or {},
        # Each declared place: whether the boundaries allow a conversation there, and how this machine
        # reaches it. A connection names its key by label. No key is ever part of this.
        "refused": {k: place_refusal(d, k) for k in rules.get("places") or {} if place_refusal(d, k)},
        "connections": {
            k: {
                "base_url": v.get("base_url", ""),
                "protocol": v.get("protocol", "openai-chat"),
                "models": [m for m in v.get("models") or [] if isinstance(m, str)],
                "key": v.get("key", ""),
            }
            for k, v in desk_connections(d).items()
        },
        "protocols": {k: v["title"] for k, v in PROTOCOLS.items()},
        "keys": desk_key_list(d),
        "key_store": desk_store_note(),
        "tools": desk_tools(d),
        "needle": {
            "show": desk_settings(d).get("needle", True) is not False,
            "joked": desk_settings(d).get("needle_joked") is True,
        },
        "seats": [
            {
                "id": s["id"],
                "role": s["role"],
                "accountable": s["accountable_person"],
                "stopped": seat_is_stopped(s) or s["id"] in halted,
                "runs_in": s["model"].get("runs_in", ""),
                "categories": levels_of(rec, s),
            }
            for s in seats(d)
        ],
        "boundaries": {
            "approved_by": bnd["approval"].get("approved_by", ""),
            "plain": _boundaries_plain(bnd),
            "text": json.dumps({k: v for k, v in bnd.items() if k != "approval"}, indent=2),
        },
        "priorities": {
            "text": json.dumps(pri, indent=2),
            "items": [clean(i.get("title", i.get("id", "")), 200) for i in pri.get("items", [])],
            "reviewed_by": pri.get("reviewed_by", ""),
            "reviewed_on": pri.get("reviewed_on", ""),
        },
        "conformance": {
            "level": level,
            "name": DESK_LEVELS[level],
            "stage": stage(d, rec),
            "missing": {str(n): missing.get(n, []) for n in (0, 1, 2, 3, 4)},
        },
        "trust": {"rows": _trust_rows(d, rec, rm), "waiver": _waiver(rm), "demotions": DESK_DEMOTION_WORDS},
        "outcomes": _outcomes(rec),
        "attestations": _attestations(rec),
        "brief": _with_documents(d, _waiting(d, rec, me), comp, bnd, pri) if me in names else {"count": 0},
        "record": {"count": len(rec), "kinds": kinds, "entries": rec[::-1][:200]},
    }


def desk_state(d, me):
    """Everything the page shows, read from the folder and the record at the moment of asking."""
    out = {
        "person": me,
        "dir": d,
        "exists": is_folder(d),
        "packs": line_packs(),
        "config": desk_config_path(),
    }
    if not out["exists"]:
        out["needle"] = {"show": True, "joked": False}
        return dict(out, next=desk_next(out))
    try:
        out.update(_folder(d, me))
    except (KeyError, TypeError, AttributeError, ValueError, IndexError, OSError) as e:
        out["fault"] = (
            "A file in this folder is not in the form the kit expects "
            f"({type(e).__name__}: {e}). Open Check, then correct what it reports."
        )
    except SystemExit:  # the kit refused to read the record; its own sentence went to the terminal
        out["fault"] = (
            "The kit could not read this folder's record. Ask whoever runs the kit for you to run verify."
        )
    return dict(out, next=desk_next(out))


def _count(n, one, many):
    return f"{n} {one if n == 1 else many}"


def desk_next(st):
    """One next step for the person, worked out by rule from the folder's state and with no model. The
    order is the order Setup follows, then what waits in Brief, a stopped seat, and what Check reports."""

    def step(program, says):
        titles = {
            "setup": "Setup",
            "connections": "Connections",
            "brief": "Brief",
            "stop": "Stop",
            "check": "Check",
        }
        return {"open": program, "button": f"Open {titles[program]}" if program else "", "says": says}

    if not st.get("exists"):
        return step(
            "setup", "Your business is not set up in this folder yet. Setup asks one question at a time."
        )
    if st.get("fault"):
        return step("check", "A file in your business folder needs attention before anything else.")
    compass, seats = st["compass"], st["seats"]
    if compass["gaps"]:
        n = len(compass["gaps"])
        left = _count(n, "part of your Compass is", "parts of your Compass are")
        return step("setup", f"{left} still empty, starting with {compass['gaps'][0]}.")
    if not compass["approved_by"]:
        return step("setup", "Your Compass is written but nobody has approved it.")
    if not st["places"]:
        return step("connections", "You have not yet said where AI models may run for your business.")
    usable = [
        k
        for k, v in st["connections"].items()
        if v["models"] and k in st["places"] and k not in st["refused"]
    ]
    if not usable:
        return step(
            "connections",
            "This computer is not connected to a model yet, so the AI Terminal has nobody to ask.",
        )
    unplaced = [s for s in seats if not s["runs_in"]]
    if unplaced:
        n = _count(len(unplaced), "seat has", "seats have")
        return step(
            "connections", f"{n} not said which place it runs in, and the gate refuses a seat until it does."
        )
    if st["brief"].get("count"):
        n = _count(st["brief"]["count"], "thing is", "things are")
        return step("brief", f"{n} waiting for you in Brief.")
    stopped = [s["id"] for s in seats if s["stopped"]]
    if stopped:
        which = f"The seat {stopped[0]} is" if len(stopped) == 1 else f"{len(stopped)} seats are"
        return step("stop", f"{which} stopped, and stays stopped until a person resumes it.")
    missing = st["conformance"]["missing"]
    level = next((n for n in ("1", "2", "3", "4") if missing[n]), None)
    if level:
        return step("check", f"To reach level {level}, this comes next: {missing[level][0]}.")
    return step("", "Nothing needs you right now.")
