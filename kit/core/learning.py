# SPDX-License-Identifier: Apache-2.0
"""The feedback loop: corrections become guidance when a person accepts them (spec §9, §10)."""

import os

from .base import clean, fail, load, person, policy, save, seat_path, seat_text, today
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


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd(
        "lessons", cmd_lessons, "the feedback loop: corrections become guidance when a person accepts them"
    )
    p.add_argument("action", choices=["list", "propose", "accept", "decline"])
    for f in ("id", "by", "text", "seat", "category", "role"):
        p.add_argument("--" + f)
