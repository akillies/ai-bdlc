# SPDX-License-Identifier: Apache-2.0
"""Writing events to the decision record: reviews, runs, outcomes, incidents, effort, handovers."""

import os
import sys

from .base import (
    DEMOTIONS,
    SCORE,
    clean,
    declared_actor,
    fail,
    load,
    load_seat,
    person,
    read_json,
    runs_as_seat,
    seat_path,
    speaker,
)
from .demotion import demotable, demote
from .evidence import COMPARABLE, PRODUCED
from .learning import propose
from .outcomes import can_be_reversed, can_have_incident
from .record import append, by_the_seat, levels_of, pending, read_record

BY_A_PERSON = ("review", "outcome", "reversal", "measure", "shadow", "incident", "handoff")
REQUIRED = {
    "review": ("outcome",),
    "outcome": ("contribution",),
    "measure": ("value",),
    "incident": ("kind",),
    "run": ("tokens",),
}


def cmd_log(a):
    d = a.dir
    if a.what == "effort":
        return print(log_effort(d, a)["id"])
    if a.what == "second-opinion":
        return print(log_second_opinion(d, a)["id"])
    check_voice(d, a)
    check_subject(d, a)
    check_figures(d, a)
    f = {"seat": a.seat, "category": a.category, "by": a.by, "note": a.note}
    if a.what == "review":
        lvl = levels_of(read_record(d), load_seat(d, a.seat))[a.category]
        if a.on:
            reviewable(d, a)
        else:
            print(
                "Recorded as stated: it names no item the seat produced, so it does not count toward "
                "promotion. Name the item with --on ID.",
                file=sys.stderr,
            )
        e = append(
            d,
            "review",
            on=a.on,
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
        version = load_seat(d, a.seat)["model"]["version"]
        if a.on:
            comparable(d, a)
            e = append(d, "shadow", on=a.on, agreed=a.result == "agree", model_version=version, **f)
        else:
            e = append(d, "shadow", agreement=a.agreement, n=a.n, model_version=version, **f)
            print(
                "Recorded as stated: a total typed in does not count toward promotion. Compare each item "
                "with `log shadow --on ID --result agree|differ`.",
                file=sys.stderr,
            )
    elif a.what == "incident":
        if a.kind in DEMOTIONS:  # so no incident is recorded whose demotion is then refused
            demotable(d, a.seat, a.category, a.kind)
        e = append(d, "incident", kind=a.kind, on=a.on, **f)
        if a.kind in DEMOTIONS:
            demote(d, a.seat, a.category, a.kind, ref=e["id"])
    elif a.what == "handoff":
        e = handoff(d, a)
    else:  # reversal, note
        if a.on:
            can_be_reversed(read_record(d), a.on, a.seat, a.category)
        e = append(d, a.what, on=a.on, **f)
    print(e["id"])


def check_voice(d, a):
    """Who the entry is from: a listed person, or for a run or a note the seat this runs as."""
    if a.what in BY_A_PERSON:  # evidence about a seat is entered by a person, never by the seat
        person(d, a.by, f"record a {a.what}")
    elif a.what == "run" and not own_report(a):
        # A run is the seat's own report, made under its actor. Anyone else who records one is a listed
        # person, and the entry says who.
        person(d, a.by, "record a run for a seat. A seat reports its own runs under BDLC_ACTOR=seat:ID")
    elif a.by or a.what == "note" and runs_as_seat():
        a.by = speaker(d, a.by, f"record a {a.what}")  # a seat's own run or note is never in a person's name


def own_report(a):
    """True when the process writing this entry runs as the seat it is about."""
    return bool(a.seat) and declared_actor() == "seat:" + a.seat


def note_if_by_hand(item):
    """A note for a person who ties evidence to an item with no seat actor."""
    if by_the_seat(item):
        return
    print(
        f"{item['id']} was made with no seat actor, by a person or into the record by hand, so evidence "
        "about it is shown in `trust` and counted only where a recorded decision lets stated evidence count.",
        file=sys.stderr,
    )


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
    if a.what == "incident" and a.on:
        can_have_incident(read_record(d), a.on, a.seat, a.category)
    if a.what == "run" and not a.category or a.what == "incident" and a.category is None:
        return
    if a.category not in load_seat(d, a.seat)["categories"]:
        fail("--category must be one of the seat's task categories")


def produced_by(d, a, rec):
    """The entry --on names, where it is one the seat itself produced in this kind of task."""
    item = next((e for e in rec if e["id"] == a.on), None)
    if not item or item["type"] not in PRODUCED:
        fail(f"--on must name a request, an ask or a run the seat made, by its id. '{a.on}' is none of these")
    if item.get("seat") != a.seat or item.get("category") != a.category:
        fail(
            f"{a.on} was not produced by {a.seat} in {a.category}. An item counts only in the category it "
            "was made in, and one made in no category counts in none"
        )
    return item


def reviewable(d, a):
    """A review counts once for one item the seat produced. Work that waits on a person is reviewed by
    deciding it, so that the decision and the review are one act."""
    rec = read_record(d)
    item = produced_by(d, a, rec)
    if any(e["type"] == "review" and a.on in (e.get("ref"), e.get("on")) for e in rec):
        fail(f"{a.on} has already been reviewed. Each item counts once")
    if item.get("approval"):
        fail(
            f"{a.on} was released by the approval {item['approval']}, which is its review and already counts"
        )
    if item["type"] == "gate" and item["id"] in {e["id"] for e in pending(rec)}:
        fail(f"{a.on} waits on a decision. Decide it with `approve --id {a.on}`; that records the review")
    if item["type"] == "gate" and item.get("decision") == "shadow":
        fail(f"{a.on} is a shadow item. Compare it with `log shadow --on {a.on} --result agree|differ`")
    if item["type"] == "gate" and item.get("decision") != "allow":
        fail(f"{a.on} was decided '{item.get('decision')}', so the seat did no work under it to review")
    note_if_by_hand(item)


def comparable(d, a):
    """A person compares one request the seat made with what they did or would have done, once."""
    if a.result not in ("agree", "differ"):
        fail("give --result agree or --result differ: whether what the seat proposed matches what you did")
    rec = read_record(d)
    item = produced_by(d, a, rec)
    if item["type"] != "gate" or item.get("decision") not in COMPARABLE:
        fail(f"{a.on} is not a request the seat proposed work under, so there is nothing to compare")
    if any(e["type"] == "shadow" and e.get("on") == a.on for e in rec):
        fail(f"{a.on} has already been compared. Each item counts once")
    note_if_by_hand(item)


def check_figures(d, a):
    for x in REQUIRED.get(a.what, ()):
        if getattr(a, x) is None:
            fail(f"`log {a.what}` needs --{x}")
    for x in ("tokens", "cost", "n", "rounds"):
        v = getattr(a, x)
        if v is not None and (v != v or v < 0 or v == float("inf")):
            fail(f"--{x} must be a finite number, zero or more")
    if a.what == "run" and a.tokens > 10 * load_seat(d, a.seat)["limits"]["tokens_per_run"]:
        fail(
            "that is more than ten times the seat's per-run budget. Report it to a person; "
            "it is not recorded as a run"
        )
    if a.what == "shadow" and not a.on:
        if a.agreement is None or a.n is None:
            fail(
                "`log shadow` needs --on ID with --result agree|differ for one item, or --agreement and --n "
                "for a stated total, which does not count toward promotion"
            )
        if not 0 <= a.agreement <= 1 or a.n < 1:
            fail("agreement is a share between 0 and 1, and n is the number of items compared")
    if a.on and a.what not in ("review", "shadow", "reversal", "incident"):
        fail("--on goes with `log review`, `log shadow`, `log reversal` and `log incident`")


def handoff(d, a):
    """spec §6: a handoff missing a required field is returned, not guessed at."""
    pack_path = os.path.join(d, "roles", a.to_role + ".json")
    try:
        fields = read_json(a.fields or "{}")
    except ValueError as e:
        fail(f"--fields could not be read as JSON ({clean(e, 200)})")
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
    p.add_argument(
        "--on",
        help="for review and shadow: the id of the request, ask or run the seat made that this is about. "
        "Without it the entry is stated, and does not count toward promotion. For reversal: the allowed action "
        "that was undone, which then counts once. For incident: the request, or the report of what became of it",
    )
    p.add_argument(
        "--result",
        choices=["agree", "differ"],
        help="for shadow with --on: whether what the seat proposed matches what a person did or would do",
    )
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
