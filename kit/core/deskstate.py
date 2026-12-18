# SPDX-License-Identifier: Apache-2.0
"""What the desk's page shows: the folder and its record as they stand at the moment of asking, with
this machine's connections, keys and tools beside them. Nothing here is kept between two requests."""

import json
import os

from .adoption import conformance, stage
from .approvals import risk_line, waited
from .base import clean, load, people, policy, seat_text, seats, today, ts
from .deskfields import line_packs
from .deskkeys import desk_config_path, desk_settings
from .desktools import desk_key_list, desk_store_note, desk_tools
from .documents import compass_gaps
from .gate import acting_for, open_asks
from .learning import waiting
from .record import pending, read_record, stopped_seats
from .rights import waiting_on
from .terminal import PROTOCOLS, desk_connections, place_refusal

DESK_LEVELS = {0: "not yet conforming", 1: "Compass", 2: "Record", 3: "Governed", 4: "Compounding"}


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
            }
            for e in waiting(d, rec, for_)
        ],
        "hours": policy(d)["approval_valid_hours"],
    }
    out["count"] = sum(len(out[k]) for k in ("approvals", "agreements", "questions", "lessons"))
    return out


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
                "stopped": bool(s.get("stopped")) or s["id"] in halted,
                "runs_in": s["model"].get("runs_in", ""),
                "categories": {c: v["level"] for c, v in s["categories"].items()},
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
