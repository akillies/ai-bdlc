# SPDX-License-Identifier: Apache-2.0
"""Rehearsal: what the gate would decide if a seat stood at another level (spec §8).

An adopter cannot see what a higher level would change without first earning it, which takes weeks of
reviewed evidence. `rehearse` runs the gate's own decision path with only the level replaced. It reads
the folder and writes nothing: no gate entry, no queue place, no spent approval."""

import json
import os
import sys

from .base import fail, load_seat, read_json, seat_path
from .binding import catalogue
from .gate import decide
from .ramp import ramp_state
from .record import levels_of, read_record

# The catalogue fields that make a request, as `act` copies them from an entry.
FROM_ENTRY = (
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
    "moves_money",
)


def rehearsal_requests(d, a):
    """The (label, request) pairs to rehearse: the request file, or the named catalogue actions, or all."""
    if a.request:
        try:
            with open(a.request) as f:
                req = read_json(f.read())
        except (OSError, ValueError):
            fail(f"the request file '{a.request}' could not be read as JSON. Check the path and the file")
        if not isinstance(req, dict) or req.get("seat") not in (None, a.seat):
            fail("the request must be one JSON object, and it may name only the seat given with --seat")
        if a.action:
            fail("give a request file or action names, not both")
        req = dict(req, seat=a.seat)
        return [(str(req.get("action") or req.get("category") or "request"), req)]
    actions, why = catalogue(d, a.seat)
    if why:
        fail(why + ". Rehearse a request file instead, with --request")
    named = {x["name"]: x for x in actions}
    wanted = a.action or list(named)
    missing = [n for n in wanted if n not in named]
    if missing:
        fail("no such action in this seat's catalogue: " + ", ".join(missing))
    return [
        (n, dict({k: named[n][k] for k in FROM_ENTRY if k in named[n]}, seat=a.seat, action=n))
        for n in wanted
    ]


def rehearse_one(d, req, level, hooked=False):
    """One decision at one level, through the gate's own path. Returns {level, decision, reasons}."""
    decision, reasons, _flag = decide(d, req, hooked=hooked, as_if_level=level)
    return {"level": level, "decision": decision, "reasons": reasons}


def ramp_note(ramp, shown):
    """What a rehearsal says about a ramp in force. It never says which answer a request draws, since a
    rehearsal records nothing and a seat could otherwise try requests until one draws the new level."""
    old, new = ramp["from_level"], ramp["to_level"]
    both = old in shown and new in shown
    return (
        f"In its ramp until {ramp['ends_on']}: about {ramp['fraction']:.0%} of requests are judged at level {new} "
        f"and the rest at level {old}. "
        + (
            f"Both answers are shown above, at levels {old} and {new}."
            if both
            else f"Shown here is level {', '.join(map(str, shown))} only."
        )
        + " Which one a request gets is decided by the gate and not shown here."
        + ("" if ramp["drawn"] else f" For now every request is judged at level {old}: {ramp['why']}.")
    )


def cmd_rehearse(a):
    d = a.dir
    if not os.path.exists(seat_path(d, str(a.seat))):
        fail("no such seat. Check the name against `roster`")
    seat = load_seat(d, a.seat)
    rows = []
    for label, req in rehearsal_requests(d, a):
        cat = seat["categories"].get(req.get("category"))
        if cat is None:
            fail(
                f"'{label}' is in a category outside this seat's permitted work, so there is no level to rehearse"
            )
        cap = cat.get("max_level", 3)
        if a.level is not None and not 0 <= a.level <= cap:
            fail(
                f"level {a.level} is outside 0 to {cap}, the cap for '{req['category']}' in this seat's file"
            )
        levels = [a.level] if a.level is not None else list(range(cap + 1))
        ramp = ramp_state(d, read_record(d), a.seat, req["category"])
        rows.append(
            {
                "action": label,
                "category": req["category"],
                "current_level": levels_of(read_record(d), seat)[req["category"]],
                "answers": [rehearse_one(d, req, n) for n in levels],
                **({"ramp": ramp} if ramp else {}),
            }
        )
    out = {"rehearsal": True, "recorded": False, "seat": a.seat, "rows": rows}
    if a.json:
        print(json.dumps(out, indent=2))
        return
    print(
        "REHEARSAL. Nothing was recorded and no file was changed. No approval or allow shown here permits "
        "anything: only a real request through the gate does."
    )
    print(f"Seat {a.seat}. Each answer is the gate's own, with only the level replaced.\n")
    for r in rows:
        print(f"{r['action']}  (category {r['category']}, now at level {r['current_level']})")
        for x in r["answers"]:
            first = "; ".join(
                dict.fromkeys(r for r in x["reasons"] if r is x["reasons"][0] or r.startswith("level "))
            )
            print(f"  level {x['level']}: {x['decision']:<14} {first}")
        if r.get("ramp"):
            print("  " + ramp_note(r["ramp"], [x["level"] for x in r["answers"]]))
    sys.stdout.flush()


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd(
        "rehearse",
        cmd_rehearse,
        "show what the gate would decide for a seat at another level, recording nothing",
    )
    p.add_argument("--seat", required=True)
    p.add_argument(
        "--level", type=int, help="one level only; by default every level from 0 to the category's cap"
    )
    p.add_argument("--request", help="a JSON file holding one request, as `gate` takes it")
    p.add_argument(
        "--action", action="append", help="a catalogue action to rehearse (repeatable); default is all"
    )
    p.add_argument("--json", action="store_true")
