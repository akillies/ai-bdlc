# SPDX-License-Identifier: Apache-2.0
"""Writing events to the decision record: reviews, runs, outcomes, incidents, effort, handovers."""

import json
import os
import sys

from .base import DEMOTIONS, SCORE, fail, load, person, seat_path
from .learning import propose
from .levels import demote
from .record import append, read_record

BY_A_PERSON = ("review", "outcome", "reversal", "measure", "shadow", "incident", "handoff")
REQUIRED = {
    "review": ("outcome",),
    "outcome": ("contribution",),
    "measure": ("value",),
    "shadow": ("agreement", "n"),
    "incident": ("kind",),
    "run": ("tokens",),
}


def cmd_log(a):
    d = a.dir
    if a.what == "effort":
        return print(log_effort(d, a)["id"])
    if a.what == "second-opinion":
        return print(log_second_opinion(d, a)["id"])
    if a.what in BY_A_PERSON:  # evidence about a seat is entered by a person, never by the seat
        person(d, a.by, f"record a {a.what}")
    check_subject(d, a)
    check_figures(d, a)
    f = {"seat": a.seat, "category": a.category, "by": a.by, "note": a.note}
    if a.what == "review":
        lvl = load(seat_path(d, a.seat))["categories"][a.category]["level"]
        e = append(
            d,
            "review",
            outcome=a.outcome,
            rounds=a.rounds,
            tokens=a.tokens,
            cost=a.cost,
            routine=a.routine,
            level=lvl,
            model_version=a.model_version,
            item=a.item,
            reason=a.reason,
            **f,
        )
        if a.reason and a.outcome != "approved":
            # A correction teaches the seat by whichever command it is recorded (R-LRN-2).
            _, repeat = propose(
                d, read_record(d), a.reason, a.by, seat=a.seat, category=a.category, ref=e["id"]
            )
            if repeat:
                print(repeat, file=sys.stderr)
    elif a.what == "run":
        e = append(
            d,
            "run",
            tokens=a.tokens,
            cost=a.cost,
            routine=a.routine,
            model_version=a.model_version,
            item=a.item,
            **f,
        )
    elif a.what == "outcome":
        e = append(d, "outcome", contribution=a.contribution, routine=a.routine, item=a.item, **f)
    elif a.what == "measure":
        e = append(d, "measure", value=a.value, **f)
    elif a.what == "shadow":
        version = load(seat_path(d, a.seat))["model"]["version"]
        e = append(d, "shadow", agreement=a.agreement, n=a.n, model_version=version, **f)
    elif a.what == "incident":
        e = append(d, "incident", kind=a.kind, **f)
        if a.kind in DEMOTIONS:
            demote(d, a.seat, a.category, a.kind, ref=e["id"])
    elif a.what == "handoff":
        e = handoff(d, a)
    else:  # reversal, note
        e = append(d, a.what, **f)
    print(e["id"])


def log_effort(d, a):
    """A person's hours on a priority item. With the plan, this is what shows where effort went."""
    person(d, a.by, "record effort")
    if not a.item or a.hours is None or not 0 <= a.hours < float("inf"):
        fail("give --item (a priority item) and --hours")
    if a.item not in {i["id"] for i in load(os.path.join(d, "PRIORITIES.json"))["items"]}:
        fail(f"'{a.item}' is not on the priority list. Effort is counted against items on the list")
    return append(d, "effort", item=a.item, hours=a.hours, by=a.by, note=a.note)


def log_second_opinion(d, a):
    """An independent read of a seat's record, from another model or an adviser. It informs the
    people who approve. It is not an approval and never counts as one."""
    person(d, a.by, "record a second opinion")
    if not a.source or not a.note:
        fail("give --source (who or what gave the opinion) and --note (what it said)")
    if a.source == a.seat:
        fail("a seat's opinion of itself is not a second opinion")
    return append(
        d, "second_opinion", seat=a.seat, category=a.category, source=a.source, note=a.note, by=a.by
    )


def check_subject(d, a):
    """Every entry but a handoff or a note is about an existing seat and one of its categories."""
    if a.what in ("handoff", "note"):
        return
    if not a.seat or not os.path.exists(seat_path(d, a.seat)):
        fail("--seat must name an existing seat")
    if a.what == "run" and not a.category or a.what == "incident" and a.category is None:
        return
    if a.category not in load(seat_path(d, a.seat))["categories"]:
        fail("--category must be one of the seat's task categories")


def check_figures(d, a):
    for x in REQUIRED.get(a.what, ()):
        if getattr(a, x) is None:
            fail(f"`log {a.what}` needs --{x}")
    for x in ("tokens", "cost", "n", "rounds"):
        v = getattr(a, x)
        if v is not None and (v != v or v < 0 or v == float("inf")):
            fail(f"--{x} must be a finite number, zero or more")
    if a.what == "run" and a.tokens > 10 * load(seat_path(d, a.seat))["limits"]["tokens_per_run"]:
        fail(
            "that is more than ten times the seat's per-run budget. Report it to a person; "
            "it is not recorded as a run"
        )
    if a.what == "shadow" and (not 0 <= a.agreement <= 1 or a.n < 1):
        fail("agreement is a share between 0 and 1, and n is the number of items compared")


def handoff(d, a):
    """spec §6: a handoff missing a required field is returned, not guessed at."""
    pack_path = os.path.join(d, "roles", a.to_role + ".json")
    fields = json.loads(a.fields or "{}")
    need = []
    if os.path.exists(pack_path):
        for r in load(pack_path).get("handoffs", {}).get("receives", []):
            if r["from"] == a.from_role:
                need = r["fields"]
    missing = [x for x in need if not fields.get(x)]
    e = append(
        d,
        "handoff",
        from_role=a.from_role,
        to_role=a.to_role,
        fields=fields,
        by=a.by,
        status="returned" if missing else "accepted",
        missing=missing or None,
        attribution_key=fields.get("attribution_key"),
    )
    if missing:
        print("returned: missing " + ", ".join(missing), file=sys.stderr)
    return e


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd("log", cmd_log, "write an event to the decision record")
    p.add_argument(
        "what",
        choices=[
            "review",
            "run",
            "outcome",
            "reversal",
            "measure",
            "shadow",
            "incident",
            "handoff",
            "note",
            "second-opinion",
            "effort",
        ],
    )
    p.add_argument("--item", help="the priority item this work was for, so effort can be counted by goal")
    p.add_argument("--hours", type=float, help="for effort: a person's hours on an item")
    p.add_argument(
        "--source",
        help="for second-opinion: who or what gave it, for example a different model or an adviser",
    )
    for f in (
        "seat",
        "category",
        "by",
        "note",
        "routine",
        "model-version",
        "kind",
        "from-role",
        "to-role",
        "fields",
    ):
        p.add_argument("--" + f)
    p.add_argument("--reason", help="for review: why the work was corrected. Kept as a proposed lesson")
    p.add_argument("--outcome", choices=list(SCORE))
    for f, t in (
        ("rounds", int),
        ("tokens", int),
        ("n", int),
        ("cost", float),
        ("contribution", float),
        ("value", float),
        ("agreement", float),
    ):
        p.add_argument("--" + f, type=t)
