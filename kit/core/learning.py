# SPDX-License-Identifier: Apache-2.0
"""The feedback loop: corrections become guidance when a person accepts them (spec §9, §10)."""

import collections
import glob
import json
import os
import re

from .base import (
    clean,
    fail,
    load,
    now,
    person,
    policy,
    save,
    seat_file,
    seat_path,
    seat_text,
    seats,
    speaker,
    today,
)
from .record import append, file_hash, levels_of, read_record
from .verbatim import checked_quotes, say_quotes

WORD = re.compile(r"[a-z0-9]+")
COMMON = frozenset(
    [
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "for",
        "from",
        "in",
        "is",
        "it",
        "of",
        "on",
        "or",
        "that",
        "the",
        "this",
        "to",
        "with",
    ]
)
ALIKE = 0.6  # the share of words two lessons must have in common to be shown as the same lesson


def lessons(rec):
    """Every lesson, with how it was decided and whether it was left behind. A lesson that repeats one
    still waiting is decided when that one is."""
    done = {e["ref"]: e for e in rec if e["type"] == "lesson_decided"}
    left = {e["ref"]: e for e in rec if e["type"] == "left_behind"}
    out = []
    for e in rec:
        if e["type"] != "lesson":
            continue
        decided = done.get(e["id"])
        if not decided and e.get("repeats_was") == "proposed":
            decided = done.get(e.get("repeats"))
        out.append(dict(e, decided=decided, left=left.get(e["id"])))
    return out


def failed_times(rec, root):
    """How many times a lesson was corrected again after it was accepted. Nothing is stored for this:
    each such correction names the first lesson it repeats."""
    return sum(
        1
        for e in rec
        if e["type"] == "lesson" and e.get("repeats") == root and e.get("repeats_was") == "accepted"
    )


def mechanism_lines(d, rec, root):
    """What to say when written guidance has failed more than once: the commands that turn the lesson
    into something the kit checks. Each is offered where the lesson's own fields allow it."""
    n = failed_times(rec, root)
    first = next((x for x in rec if x["id"] == root), None)
    if not n or not first:
        return []
    seat, category = first.get("seat"), first.get("category")
    out = [
        f"Written guidance has now failed {n} time{'s' if n != 1 else ''} for {root}. "
        "Turn it into something that is checked:"
    ]
    if not seat or not os.path.exists(seat_path(d, seat)):
        return out + [
            f"  Name the seat this lesson is about first, then {root} can become a case, a may_never entry or a rule."
        ]
    where = "" if category else " --category CATEGORY"
    out.append(
        f"  A case the seat is tested on: `case --from {root} --kind must_never_fail --by NAME{where}`, then `eval`."
    )
    out.append(
        f"  A thing the seat may never do: add its exact action, kind or tool name to may_never in seats/{seat}.json."
    )
    out.append(
        f"  A rule at the hook: add one for the tool to the hook map, or `harness --seat {seat} --out DIR` "
        "writes the rules from the catalogue. A tool with no rule is refused."
    )
    return out


def say_mechanisms(d, rec, root, indent=""):
    for line in mechanism_lines(d, rec, root):
        print(indent + line)


def words(text):
    return {w for w in WORD.findall(str(text).lower()) if w not in COMMON}


def alike(a, b):
    """Whether two lessons say the same thing, by the words they share. The comparison is plain on
    purpose: it is shown to a person, who decides, and it never decides anything itself."""
    x, y = words(a), words(b)
    if min(len(x), len(y)) < 3:
        return bool(x) and x == y
    return len(x & y) / len(x | y) >= ALIKE


def earlier(rec, text, seat):
    """The earlier lesson this text repeats, and how that one stands: left behind, accepted, or still
    proposed. One left behind is found first, so nothing dropped is relearned by accident."""
    found = {}
    for x in lessons(rec):
        apart = seat is not None and x.get("seat") is not None and x["seat"] != seat
        if x.get("repeats") or apart:
            continue
        state = "left_behind" if x["left"] else (x["decided"] or {}).get("decision", "proposed")
        if state != "declined" and alike(x["text"], text):
            found.setdefault(state, x)
    for state in ("left_behind", "accepted", "proposed"):
        if state in found:
            return found[state], state
    return None, None


def propose(d, rec, text, by, seat=None, category=None, ref=None, quoted=None):
    """Keep a correction as a proposed lesson, whichever command it came through, and say so when it
    repeats one already known. Returns the entry and a line for the person, or None."""
    was, state = earlier(rec, text, seat)
    e = append(
        d,
        "lesson",
        ref=ref,
        seat=seat,
        category=category,
        text=clean(text, 600),
        by=by,
        status="proposed",
        repeats=was["id"] if was else None,
        repeats_was=state,
        quoted=quoted,
    )
    said = {
        "left_behind": "was left behind: {why}. Accepting it now is recorded as a reversal",
        "accepted": "is already accepted guidance, so that guidance did not hold",
        "proposed": "is still waiting for a person",
    }
    note = None
    if was:
        why = clean((was["left"] or {}).get("reason") or "", 200)
        note = f"{e['id']} repeats {was['id']}, which " + said[state].format(why=why)
    return e, note


def guidance_changed(d, role, by, change, reason):
    """Change a role's guidance on a person's authority. An approved pack is approved again as changed."""
    path = os.path.join(d, "roles", str(role) + ".json")
    if not role or not os.path.exists(path):
        return
    pack = load(path)
    change(pack["guidance"])
    approved = (pack.get("approval") or {}).get("approved_by")
    if approved:  # a person's change to an approved pack is an approval of the pack as changed
        pack["approval"] = {"approved_by": by, "approved_on": today().isoformat(), "reason": reason}
    save(path, pack)
    if approved:
        append(
            d, "document_approved", doc="role:" + str(role), by=by, file_hash=file_hash(path), reason=reason
        )


def waiting(d, rec, for_=None):
    """Lessons no person has decided, each once with the times it was proposed, oldest first. With
    `for_`, only those from seats that answer to one of these people, and those from no seat."""
    answers_to = {s["id"]: s["accountable_person"] for s in seats(d)}
    out = []
    for x in lessons(rec):
        if x["decided"] or x["left"] or x.get("repeats_was") == "proposed":
            continue
        if for_ is not None and x.get("seat") and answers_to.get(x["seat"]) not in for_:
            continue
        times = 1 + sum(1 for y in rec if y["type"] == "lesson" and y.get("repeats") == x["id"])
        out.append(dict(x, times=times, answers_to=answers_to.get(x.get("seat"))))
    return out


def role_of(d, item):
    sp = seat_path(d, item["seat"]) if item.get("seat") else None
    return seat_file(sp)["role"] if sp and os.path.exists(sp) else None


def leave(d, a, item):
    """A person decides a lesson no longer applies. It leaves the guidance, and the record keeps the
    decision and its reason, so a later proposal of the same thing is shown with why it was dropped."""
    if not a.reason:
        fail("give --reason: why this no longer applies. A later proposal of the same thing is shown with it")
    if not item or item["left"]:
        fail("no such lesson, or it is already left behind")
    decided = item["decided"]
    if decided and decided["decision"] != "accepted":
        fail("that lesson was declined, so it is not in use and there is nothing to leave behind")
    if not decided:
        append(d, "lesson_decided", ref=item["id"], decision="declined", by=a.by, role=a.role, text=None)
    else:
        text = decided.get("text") or item["text"]
        guidance_changed(
            d,
            decided.get("role") or role_of(d, item),
            a.by,
            lambda g: g.remove(text) if text in g else None,
            "lesson left behind",
        )
        with open(os.path.join(d, "WORKING-KNOWLEDGE.md"), "a") as f:
            f.write(f"- {today()}: no longer applies: {text} ({item['id']}; left behind by {a.by})\n")
    y, w, _ = now().isocalendar()
    e = append(
        d,
        "left_behind",
        ref=item["id"],
        subject="lesson",
        seat=item.get("seat"),
        category=item.get("category"),
        reason=clean(a.reason, 300),
        by=a.by,
        week=f"{y}-W{w:02d}",
    )
    print(f"{e['id']}: {item['id']} left behind by {a.by}")


def cmd_lessons(a):
    """The feedback loop. Every correction a person makes, with its reason, is held
    as a proposed lesson. A person accepts it into the role's guidance, where every
    later run of that role reads it, or declines it. Nothing a seat proposes becomes
    guidance without that step (spec §9, spec §10)."""
    d = a.dir
    if a.action != "propose" and (a.quote or a.source or a.said_by or a.at):
        fail("--quote, --source, --said-by and --at go with `lessons propose`")
    rec = read_record(d)
    if a.action == "list":
        for e in lessons(rec):
            state = "left" if e["left"] else e["decided"]["decision"] if e["decided"] else "proposed"
            who = str(e.get("by") or "")
            body = seat_text(e["text"]) if who.startswith("seat:") else clean(e["text"], 600)
            print(
                f"  {e['id']}  {state:<9} {clean(e.get('seat') or '', 40):<18} "
                f"{clean(e.get('category') or '', 40):<22} {body}  (from {clean(who, 60)})"
                + (f"  repeats {e['repeats']}" if e.get("repeats") else "")
            )
            say_quotes(d, e, "      ")
        return
    if a.action == "propose":
        if not a.text:
            fail("--text is required")
        by = speaker(d, a.by, "propose a lesson")
        speaking = by[5:] if by.startswith("seat:") else None  # the seat this runs as, whatever --by said
        a.seat = a.seat or speaking
        if (
            a.seat
            and sum(1 for e in lessons(rec) if not e["decided"] and e.get("seat") == a.seat)
            >= policy(d)["max_open_lessons_per_seat"]
        ):
            fail("this seat already has many lessons waiting for a person. Wait until some are decided")
        proof = checked_quotes(d, a.quote, a.source, speaking, a.said_by, a.at)
        e, note = propose(d, rec, a.text, by, seat=a.seat, category=a.category, quoted=proof)
        print(e["id"])
        say_quotes(d, e, "")
        if note:
            print(note)
        return
    person(d, a.by, "accept, decline or leave behind a lesson")
    item = next((e for e in lessons(rec) if e["id"] == a.id), None)
    if a.action == "leave":
        return leave(d, a, item)
    if not item or item["decided"]:
        fail("no such open lesson")
    reverses = None
    if a.action == "accept":
        if item.get("repeats_was") == "left_behind":
            reverses = next(
                (e["id"] for e in rec if e["type"] == "left_behind" and e["ref"] == item["repeats"]), None
            )
        role = a.role or role_of(d, item)
        text = a.text or item["text"]
        guidance_changed(d, role, a.by, lambda g: g.append(text), "lesson accepted")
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
        reverses=reverses,
    )
    print(f"{e['id']}: {a.action} {item['id']}")
    if reverses:
        print(f"This reverses {reverses}, where the same lesson was left behind. The reversal is recorded.")
    if a.action == "accept":
        reach_seats(d, role, a.by)


def reach_seats(d, role, by):
    """An accepted lesson reaches the role's seats at once: their entry files are written again. Where
    the role pack is not approved as it stands, a seat reads no guidance from it, and the person is told
    the lesson waits for the pack to be signed."""
    from .entry import refresh_entry  # the entry file reads lessons from this module

    path = os.path.join(d, "roles", str(role) + ".json")
    for s in seats(d):
        if s.get("role") == role:
            refresh_entry(d, s["id"])
    if not role or not os.path.exists(path):
        print(
            f"Added to WORKING-KNOWLEDGE.md on {by}'s authority. No role pack was found for it, so no "
            "seat's guidance changed. Give --role to place it in a role's guidance."
        )
    elif (load(path).get("approval") or {}).get("approved_by"):
        print(
            f"Added to the role's guidance and to WORKING-KNOWLEDGE.md on {by}'s authority. The "
            "acceptance is the approval of that line, and the role's seats read it from now on."
        )
    else:
        print(
            f"Saved to the guidance of {role} and to WORKING-KNOWLEDGE.md on {by}'s authority. The role "
            f"pack is not approved as it stands, so its seats will read this once it is signed: "
            f"`sign role:{role} --by NAME`."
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
    with_a_seat = {c: (s["id"], level) for s in mine for c, level in levels_of(rec, s).items() if level >= 2}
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
    p.add_argument("action", choices=["list", "propose", "accept", "decline", "leave"])
    for f in ("id", "by", "text", "seat", "category", "role", "reason"):
        p.add_argument("--" + f)
    p.add_argument(
        "--quote",
        action="append",
        help="with propose: words quoted from --source, checked word for word before anything is recorded. "
        "Repeat it for separate parts",
    )
    p.add_argument("--source", help="with --quote: the text file in the business folder that holds the words")
    p.add_argument("--said-by", help="with --quote: who said it, as you state it. Not checked")
    p.add_argument(
        "--at", help="with --quote: a page, line or time in the source, as you state it. Not checked"
    )
