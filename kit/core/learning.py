# SPDX-License-Identifier: Apache-2.0
"""The feedback loop: corrections become guidance when a person accepts them (spec §9, §10)."""

import collections
import glob
import json
import os

from .base import clean, fail, load, person, policy, save, seat_path, seat_text, seats, today
from .record import append, file_hash, read_record


def lessons(rec):
    done = {e["ref"]: e for e in rec if e["type"] == "lesson_decided"}
    return [dict(e, decided=done.get(e["id"])) for e in rec if e["type"] == "lesson"]


def cmd_lessons(a):
    """The feedback loop. Every correction a person makes, with its reason, is held
    as a proposed lesson. A person accepts it into the role's guidance, where every
    later run of that role reads it, or declines it. Nothing a seat proposes becomes
    guidance without that step (spec §9, spec §10)."""
    d = a.dir
    rec = read_record(d)
    if a.action == "list":
        for e in lessons(rec):
            state = e["decided"]["decision"] if e["decided"] else "proposed"
            who = str(e.get("by") or "")
            body = seat_text(e["text"]) if who.startswith("seat:") else clean(e["text"], 600)
            print(
                f"  {e['id']}  {state:<9} {clean(e.get('seat') or '', 40):<18} "
                f"{clean(e.get('category') or '', 40):<22} {body}  (from {clean(who, 60)})"
            )
        return
    if a.action == "propose":
        if not a.text:
            fail("--text is required")
        if (
            a.seat
            and sum(1 for e in lessons(rec) if not e["decided"] and e.get("seat") == a.seat)
            >= policy(d)["max_open_lessons_per_seat"]
        ):
            fail("this seat already has many lessons waiting for a person. Wait until some are decided")
        e = append(
            d, "lesson", seat=a.seat, category=a.category, text=clean(a.text, 600), by=a.by, status="proposed"
        )
        print(e["id"])
        return
    person(d, a.by, "accept or decline a lesson")
    item = next((e for e in lessons(rec) if e["id"] == a.id), None)
    if not item or item["decided"]:
        fail("no such open lesson")
    if a.action == "accept":
        seat = (
            load(seat_path(d, item["seat"]))
            if item.get("seat") and os.path.exists(seat_path(d, item["seat"]))
            else None
        )
        role = a.role or (seat["role"] if seat else None)
        text = a.text or item["text"]
        path = os.path.join(d, "roles", str(role) + ".json")
        if role and os.path.exists(path):
            pack = load(path)
            pack["guidance"].append(text)
            approved = (pack.get("approval") or {}).get("approved_by")
            if approved:  # accepting a lesson into an approved pack is an approval of the pack as changed
                pack["approval"] = {
                    "approved_by": a.by,
                    "approved_on": today().isoformat(),
                    "reason": "lesson accepted",
                }
            save(path, pack)
            if approved:
                append(
                    d,
                    "document_approved",
                    doc="role:" + str(role),
                    by=a.by,
                    file_hash=file_hash(path),
                    reason="lesson accepted",
                )
        with open(os.path.join(d, "WORKING-KNOWLEDGE.md"), "a") as f:
            f.write(f"- {today()}: {text} (source: {item.get('by')}, {item['id']}; accepted by {a.by})\n")
    e = append(
        d,
        "lesson_decided",
        ref=item["id"],
        decision="accepted" if a.action == "accept" else "declined",
        by=a.by,
        role=a.role,
        text=a.text,
    )
    print(f"{e['id']}: {a.action} {item['id']}")
    if a.action == "accept":
        print(
            f"Added to the role's guidance and to WORKING-KNOWLEDGE.md on {a.by}'s authority. The "
            "acceptance is the approval of that line."
        )


def own_record(d, me):
    """What the record shows about one person's work, and the judgment work it places them to take on.
    Built for that person to read (spec §12): it carries no score and compares them with nobody."""
    rec = read_record(d)
    reviews = [e for e in rec if e["type"] == "review" and e.get("by") == me]
    by_kind = collections.Counter(e.get("category") for e in reviews)
    taught = [
        x for x in lessons(rec) if x.get("by") == me and (x["decided"] or {}).get("decision") == "accepted"
    ]
    sets = {}
    for p in sorted(glob.glob(os.path.join(d, "evaluations", "*.json"))):
        s = load(p)
        sets[s["category"]] = (s.get("owner"), len(s.get("cases", [])))
    mine = [s for s in seats(d) if s["accountable_person"] == me]
    with_a_seat = {
        c: (s["id"], v["level"]) for s in mine for c, v in s["categories"].items() if v["level"] >= 2
    }
    rm = load(os.path.join(d, "roles", "role-map.json"))
    need = policy(d)["min_held_back_to_act_alone"]
    next_work = []
    for kind, (sid, level) in sorted(with_a_seat.items()):
        next_work.append(
            f"{kind} is now done by {sid} at level {level}. What it needs from you is the approvals and the "
            "cases, and no longer the routine."
        )
    for kind, n in by_kind.most_common():
        owner, cases = sets.get(kind, (None, 0))
        if n >= 10 and owner != me:
            next_work.append(
                f"You have reviewed {n} pieces of {kind}. You are placed to add cases to its evaluation set"
                + (
                    f", which has {cases} of the {need} it needs before a seat may act alone."
                    if cases < need
                    else "."
                )
            )
    if taught:
        kinds = sorted({x.get("category") or "the work" for x in taught})
        next_work.append(
            f"{len(taught)} of your corrections are now guidance a seat reads on every run ({', '.join(kinds)}). "
            "You are placed to teach this work to others."
        )
    return {
        "person": me,
        "roles": [r["id"] for r in rm["roles"] if me in r["held_by"]],
        "reviews_by_kind_of_task": dict(by_kind.most_common()),
        "questions_answered": sum(1 for e in rec if e["type"] == "answer" and e.get("by") == me),
        "lessons_taught": [{"id": x["id"], "category": x.get("category"), "text": x["text"]} for x in taught],
        "evaluation_sets_owned": sorted(k for k, (owner, _) in sets.items() if owner == me),
        "seats_answered_for": [s["id"] for s in mine],
        "next_judgment_work": next_work,
    }


def cmd_mine(a):
    """A person's own record, shown to that person. It is theirs to read and to use: the record is
    never used to rate, rank or pay (spec §12)."""
    person(a.dir, a.by, "read your own record")
    out = own_record(a.dir, a.by)
    if a.json:
        print(json.dumps(out, indent=2))
        return
    print(
        f"{out['person']}: what the record shows about your work. It is yours, and it compares you with nobody."
    )
    print("Roles you hold: " + (", ".join(out["roles"]) or "none listed"))
    print("Seats that answer to you: " + (", ".join(out["seats_answered_for"]) or "none"))
    print("Evaluation sets you own: " + (", ".join(out["evaluation_sets_owned"]) or "none"))
    print("Work you have reviewed")
    for kind, n in out["reviews_by_kind_of_task"].items():
        print(f"  {kind}: {n}")
    print(f"Questions from seats you have answered: {out['questions_answered']}")
    print(f"Corrections of yours now kept as guidance: {len(out['lessons_taught'])}")
    for x in out["lessons_taught"]:
        print(f"  {x['id']}  {clean(x['text'], 200)}")
    print("Where this places you next")
    for line in out["next_judgment_work"] or [
        "  Nothing yet. This fills in as you review work and seats earn their levels."
    ]:
        print("  " + line.strip())
    print("This record is never used to rate, rank or pay you (specification §12).")


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd(
        "mine",
        cmd_mine,
        "your own record: what you have taught and reviewed, and what it places you to do next",
    )
    p.add_argument("--by", required=True)
    p.add_argument("--json", action="store_true")
    p = cmd(
        "lessons", cmd_lessons, "the feedback loop: corrections become guidance when a person accepts them"
    )
    p.add_argument("action", choices=["list", "propose", "accept", "decline"])
    for f in ("id", "by", "text", "seat", "category", "role"):
        p.add_argument("--" + f)
