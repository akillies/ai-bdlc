# SPDX-License-Identifier: Apache-2.0
"""The week of a briefcase. A seat has one and a person has one. A week is counted by the calendar
(ISO week), closed by a person with a retro and a carry forward, and opened by what was carried.
Above a person, work is rolled up by item, routine and lesson, never by person (spec §11, §12)."""

import collections
import datetime as dt
import os
import re

from .base import (
    SCORE,
    clean,
    fail,
    load,
    load_seat,
    local_date,
    now,
    people,
    person,
    policy,
    save,
    seat_path,
    seats,
    today,
    ts,
)
from .gate import acting_for
from .learning import failed_times, lessons, say_mechanisms, waiting
from .outcomes import corrected_reports, weekly_event
from .record import append, file_hash, pending, read_record

WEEK = re.compile(r"(\d{4})-W(\d{2})")
MONTH = re.compile(r"(\d{4})-(\d{2})")
FEW = 3  # a count that rests on fewer people than this is not shown above the person


def iso(day):
    y, w, _ = day.isocalendar()
    return f"{y}-W{w:02d}"


def bounds(week):
    """The first day of an ISO week and the first day of the next."""
    m = WEEK.fullmatch(week or "")
    try:
        start = dt.date.fromisocalendar(int(m[1]), int(m[2]), 1)
    except (TypeError, ValueError):
        fail("give the week as a year and an ISO week number, for example 2027-W02")
    return start, start + dt.timedelta(days=7)


def within(e, start, end):
    return start <= local_date(e["ts"]) < end


def briefcase(d, name):
    """A briefcase is a seat's or a person's. Returns its kind and the name inside it."""
    kind, _, who = str(name or "").partition(":")
    if kind == "seat" and os.path.exists(seat_path(d, who)):
        return kind, who
    if kind == "person" and who in people(d):
        return kind, who
    fail('--briefcase is "seat:" and an existing seat, or "person:" and a listed person')


def inside_folder(d, path):
    return os.path.abspath(path).startswith(os.path.abspath(d) + os.sep)


def folder(d, name, week):
    return os.path.join(d, "rhythm", re.sub(r"[^\w.-]+", "-", name).strip("-"), week)


def closes(rec, name):
    return [e for e in rec if e["type"] == "week_closed" and e["briefcase"] == name]


def carried(d, rec, name):
    """What the last closed week of this briefcase carried forward, as the person closed it. A carry
    forward that was changed after the close is passed to nobody."""
    done = closes(rec, name)
    if not done:
        return None
    last = done[-1]
    path = os.path.join(d, last["carry_file"]) if last.get("carry_file") else None
    intact = bool(path) and os.path.exists(path) and file_hash(path) == last["carry_hash"]
    body = load(path) if intact else {}
    # The retro is read the same way: only as it was when the person closed the week.
    retro_path = os.path.join(d, last["retro_file"]) if last.get("retro_file") else None
    retro_path = retro_path or os.path.join(folder(d, name, last["week"]), "retro.json")
    retro = {}
    if os.path.exists(retro_path) and file_hash(retro_path) == last.get("retro_hash"):
        retro = load(retro_path)
    return {
        "retro": retro,
        "week": last["week"],
        "by": last["by"],
        "intact": intact,
        "kept_elsewhere": not last.get("carry_file"),
        "take": body.get("take", []),
        "leave": body.get("leave", []),
    }


def seat_facts(d, rec, seat, start, end):
    """What the record holds about one seat's week. A seat's week is its role's to see."""
    mine = [e for e in rec if e.get("seat") == seat and within(e, start, end)]
    reviews = [e for e in mine if e["type"] == "review"]
    by_routine = collections.Counter(e.get("routine") or "no routine named" for e in reviews)
    replaced = corrected_reports(rec)
    return {
        "reviews": {k: sum(1 for r in reviews if r["outcome"] == k) for k in SCORE},
        "reviews_by_routine": dict(by_routine.most_common()),
        "done_without_approval": sum(1 for e in mine if e["type"] == "gate" and e["decision"] == "allow"),
        "events": [
            f"{weekly_event(e)}: {e.get('category') or ', '.join(e.get('categories') or [])} ({e['id']})"
            for e in mine
            if weekly_event(e, replaced)
        ],
        "waiting_on_a_person": [e["id"] for e in pending(rec) if e["seat"] == seat],
    }


def draft(d, rec, kind, who, week):
    """A retro and a carry forward drafted from the record, for a person to decide."""
    start, end = bounds(week)
    name = f"{kind}:{who}"
    retro = {"briefcase": name, "week": week, "keep": [], "change": [], "correct": []}
    if kind == "seat":
        retro["from_the_record"] = seat_facts(d, rec, who, start, end)
        for x in lessons(rec):
            if x.get("seat") != who or not within(x, start, end) or x.get("repeats_was") == "proposed":
                continue
            if x.get("repeats_was") == "accepted":
                retro["change"].append(
                    {
                        "text": f"Guidance did not hold: corrected again after {x['repeats']}. "
                        f"Written guidance has now failed {failed_times(rec, x['repeats'])} "
                        f"time{'s' if failed_times(rec, x['repeats']) != 1 else ''} for it.",
                        "lesson": x["id"],
                    }
                )
            else:
                retro["correct"].append({"text": x["text"], "lesson": x["id"], "from": x.get("by")})
    else:
        mine = [e for e in rec if e.get("by") == who and within(e, start, end)]
        retro["from_the_record"] = {
            "reviews_you_made": sum(1 for e in mine if e["type"] == "review"),
            "questions_you_answered": sum(1 for e in mine if e["type"] == "answer"),
            "lessons_waiting_for_you": [x["id"] for x in waiting(d, rec, {who})],
        }
    before = carried(d, rec, name)
    take = [
        dict(i, weeks_carried=int(i.get("weeks_carried", 1)) + 1)
        for i in (before["take"] if before and before["intact"] else [])
    ]
    return retro, {"briefcase": name, "week": week, "take": take, "leave": []}


def checked(path, lists, need):
    """Read a retro or a carry forward and refuse one that is not in the form a close records."""
    try:
        body = load(path)
    except (OSError, ValueError):
        fail(f"{path} is missing or is not JSON. Write it with `week draft`, then edit it")
    for key in lists:
        rows = body.get(key) if isinstance(body, dict) else None
        if not isinstance(rows, list) or any(
            not isinstance(r, dict) or not all(isinstance(r.get(f), str) and r[f].strip() for f in need[key])
            for r in rows
        ):
            fail(f'{path}: "{key}" is a list of entries, each with {" and ".join(need[key])} in words')
    return body


def say_retro_mechanisms(d, rec, retro):
    """For each lesson that written guidance has failed to hold, the ways to make it checked."""
    by_id = {e["id"]: e for e in rec}
    for root in dict.fromkeys(by_id[x["lesson"]]["repeats"] for x in retro["change"] if x.get("lesson")):
        say_mechanisms(d, rec, root)


def cmd_week(a):
    d = a.dir
    rec = read_record(d)
    if a.action == "show":
        return show(d, rec, a)
    if a.action == "month":
        return month(d, rec, a)
    kind, who = briefcase(d, a.briefcase)
    name = f"{kind}:{who}"
    week = a.week or iso(today())
    start, _ = bounds(week)
    if start > today():
        fail("that week has not started")
    person(d, a.by, "draft, open or close a week")
    owner = load_seat(d, who)["accountable_person"] if kind == "seat" else who
    if kind == "person" and a.by != who:
        fail("a person's week is their own. Only they draft, open or close it")
    if kind == "seat" and owner not in acting_for(rec, a.by):
        fail(
            f"this seat answers to {owner}. Only they, or a deputy recorded while they are away, close its week"
        )
    home = folder(d, name, week)
    retro_path = a.retro or os.path.join(home, "retro.json")
    carry_path = a.carry or os.path.join(home, "carry.json")
    if a.action == "open":
        return say_open(d, rec, name, week)
    if a.action == "draft":
        retro, carry = draft(d, rec, kind, who, week)
        for path, body in ((retro_path, retro), (carry_path, carry)):
            if os.path.exists(path):  # what a person wrote is never written over
                print(f"{path}: kept as it is")
                continue
            os.makedirs(os.path.dirname(path), exist_ok=True)
            save(path, body)
            print(path)
        say_retro_mechanisms(d, rec, retro)
        print(f'Edit both, then: week close --briefcase {name} --by "{a.by}" --week {week}')
        return
    if any(e["week"] == week for e in closes(rec, name)):
        fail(f"{week} is already closed for {name}")
    text = {"keep": ("text",), "change": ("text",), "correct": ("text",)}
    checked(retro_path, text, text)
    need = {"take": ("text",), "leave": ("text", "reason")}
    carry = checked(carry_path, need, need)
    pol = policy(d)
    cap = pol["max_carry_items_seat" if kind == "seat" else "max_carry_items_person"]
    if len(carry["take"]) > cap:
        fail(
            f"{len(carry['take'])} items are carried and the most is {cap}. Do some, park some with a "
            'reason, or leave some behind, and say which under "leave"'
        )
    for i in carry["take"]:
        n = i.get("weeks_carried", 1)
        if not isinstance(n, int) or isinstance(n, bool) or n < 1:
            fail('"weeks_carried" is a whole number, one or more')
        if n > pol["max_weeks_carried"]:
            fail(
                f'"{clean(i["text"], 80)}" has been carried {n} weeks and the most is '
                f"{pol['max_weeks_carried']}. Do it, park it with its reason, or leave it behind"
            )
    inside = inside_folder(d, carry_path)
    e = append(
        d,
        "week_closed",
        briefcase=name,
        week=week,
        retro_hash=file_hash(retro_path),
        retro_file=os.path.relpath(retro_path, d) if inside_folder(d, retro_path) else None,
        carry_hash=file_hash(carry_path),
        carry_file=os.path.relpath(carry_path, d) if inside else None,
        carried=len(carry["take"]),
        left=len(carry["leave"]),
        by=a.by,
    )
    print(
        f"{e['id']}: {week} closed for {name} by {a.by}. "
        f"{len(carry['take'])} carried, {len(carry['leave'])} left behind"
    )
    for i in carry["take"]:  # the person sees what they have signed to be carried
        print(f"  carried: {clean(i['text'], 240)}")
    if kind == "seat":
        from .entry import refresh_entry

        refresh_entry(d, who)


def say_open(d, rec, name, week):
    """What this briefcase starts the week with."""
    start, _ = bounds(week)
    before = carried(d, rec, name)
    last = iso(start - dt.timedelta(days=7))
    print(f"{name}, {week}")
    if not before or before["week"] != last:
        print(f"  {last} is not closed. Close it with `week draft` and `week close`.")
    if not before:
        return
    # What the person decided to change and to correct comes up again here, so the retro is read once more.
    for kind in ("change", "correct"):
        for i in before["retro"].get(kind, []):
            print(f"  From the retro of {before['week']}, to {kind}: {clean(i['text'], 240)}")
    if before["kept_elsewhere"]:
        print(
            f"  {before['week']} was closed with a carry forward kept outside this folder. It is yours to read."
        )
        return
    if not before["intact"]:
        print(
            f"  The carry forward of {before['week']} was changed after it was closed. It is not passed on."
        )
        return
    print(f"  Carried from {before['week']}, as {before['by']} closed it:")
    for i in before["take"] or [{"text": "nothing"}]:
        n = i.get("weeks_carried", 1)
        print(f"    - {clean(i['text'], 240)}" + (f" (week {n})" if n > 1 else ""))
    for i in before["leave"]:
        print(f"    - left behind: {clean(i['text'], 160)}: {clean(i['reason'], 160)}")


def show(d, rec, a):
    """A role's week, from its seats' weeks. Work facts only: by routine, item and lesson."""
    week = a.week or iso(today())
    start, end = bounds(week)
    mine = [s["id"] for s in seats(d) if s["role"] == a.role]
    if not a.role or not mine:
        fail("--role must name a role with at least one seat")
    print(f"{a.role}, {week} ({start} to {end - dt.timedelta(days=1)})")
    for s in mine:
        f = seat_facts(d, rec, s, start, end)
        closed = any(e["week"] == week for e in closes(rec, "seat:" + s))
        print(
            f"  {s}: "
            + ", ".join(f"{k} {v}" for k, v in f["reviews"].items())
            + ("" if closed else "   week not closed")
        )
        for routine, n in f["reviews_by_routine"].items():
            print(f"    {clean(routine, 60)}: {n} reviewed")
    got = [x for x in lessons(rec) if x.get("seat") in mine and within(x, start, end)]
    again = sum(1 for x in got if x.get("repeats_was") == "accepted")
    print(f"  Lessons proposed: {len(got)}. Corrected again after guidance was accepted: {again}.")
    effort = collections.defaultdict(lambda: [0.0, set()])
    for e in rec:
        if e["type"] == "effort" and within(e, start, end):
            effort[e["item"]][0] += e["hours"]
            effort[e["item"]][1].add(e["by"])
    for item, (hours, who) in sorted(effort.items()):
        # Hours are a fact about people. They go up only where no one person can be read out of them.
        shown = f"{hours:g} hours" if len(who) >= FEW else f"not shown: it rests on fewer than {FEW} people"
        print(f"  People's hours on {clean(item, 60)}: {shown}")
    print("  This is rolled up by routine, item and lesson. It is never rolled up by person.")


def month(d, rec, a):
    """The monthly check: did what was accepted hold, and what has waited too long."""
    m = MONTH.fullmatch(a.month or today().strftime("%Y-%m"))
    try:
        start = dt.date(int(m[1]), int(m[2]), 1)
    except (TypeError, ValueError):
        fail("give the month as a year and a month, for example 2027-01")
    end = (start + dt.timedelta(days=32)).replace(day=1)
    person(d, a.by, "run the monthly check")
    done = [
        x
        for x in lessons(rec)
        if (x["decided"] or {}).get("decision") == "accepted"
        and not x["left"]
        and not x.get("repeats")
        and within(x["decided"], start, end)
    ]
    rows = []
    for x in done:
        again = [
            y["id"]
            for y in rec
            if y["type"] == "lesson" and y.get("repeats") == x["id"] and y.get("repeats_was") == "accepted"
        ]
        rows.append((x, again))
    held = sum(1 for _, again in rows if not again)
    print(f"Monthly check, {start.strftime('%Y-%m')}: {len(rows)} lessons accepted, {held} held so far.")
    for x, again in rows:
        state = f"corrected again {len(again)} times ({', '.join(again[:5])})" if again else "held so far"
        print(
            f"  {x['id']}  {clean(x.get('seat') or 'no seat', 40)} / {clean(x.get('category') or 'any', 40)}: {state}"
        )
        say_mechanisms(d, rec, x["id"], "    ")
    stale = [x for x in waiting(d, rec) if (now() - ts(x["ts"])).days > 28]
    for x in stale:
        print(
            f"  {x['id']}: proposed {(now() - ts(x['ts'])).days} days ago and undecided. "
            "Accept, decline or leave behind"
        )
    e = append(
        d,
        "month_checked",
        month=start.strftime("%Y-%m"),
        accepted=len(rows),
        held=held,
        not_held=len(rows) - held,
        waiting=len(stale),
        by=a.by,
    )
    print(f"{e['id']}: checked by {a.by}. Rework or leave behind what did not hold.")


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd(
        "week",
        cmd_week,
        "the week of a briefcase: draft, close and open it; a role's week; the monthly check",
    )
    p.add_argument("action", choices=["draft", "close", "open", "show", "month"])
    p.add_argument("--briefcase", help='"seat:" and a seat, or "person:" and a listed person')
    p.add_argument("--by")
    p.add_argument("--week", help="an ISO week, for example 2027-W02. Defaults to this week")
    p.add_argument("--retro", help="where the retro is kept, if not in the folder")
    p.add_argument("--carry", help="where the carry forward is kept, if not in the folder")
    p.add_argument("--role", help="for show: the role")
    p.add_argument("--month", help="for month: a year and month, for example 2027-01")
