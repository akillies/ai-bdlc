# SPDX-License-Identifier: Apache-2.0
"""Work that waits on a person, and the flag raised when it waits too long.

A request in a person's brief is a queue. When nobody opens it, every seat behind it stalls, and nothing
says so. This module works out from the record who has items waiting, how many and for how long. It
records nothing: the answer is the same on each run until the person decides the items, so a scheduled
`watch` repeats it and the person who owns the work sees it in their own `brief`.
"""

import os

from .base import clean, load, now, people, seat_text, ts
from .gate import open_asks
from .record import pending


def queue_items(rec):
    """What waits on each person, oldest first: {name: [{id, kind, seat, summary, ts}]}. An approval
    waits on the approver it names, a question on the person it was put to."""
    out = {}
    for e in pending(rec):
        who = e.get("approver")
        if who:
            summary = (e.get("request") or {}).get("summary", "")
            out.setdefault(who, []).append(
                {"id": e["id"], "kind": "approval", "seat": e["seat"], "summary": summary, "ts": e["ts"]}
            )
    for e in open_asks(rec):
        out.setdefault(e["to"], []).append(
            {"id": e["id"], "kind": "question", "seat": e["seat"], "summary": e["question"], "ts": e["ts"]}
        )
    for items in out.values():
        items.sort(key=lambda x: x["ts"])
    return out


def age_days(item):
    return (now() - ts(item["ts"])).total_seconds() / 86400


def stalled_queues(rec, pol):
    """People with an item waiting longer than `waiting_days_before_flag`:
    [{person, count, oldest, days}] for the items past the figure, most days first."""
    limit = pol["waiting_days_before_flag"]
    rows = []
    for who, items in queue_items(rec).items():
        late = [x for x in items if age_days(x) > limit]
        if late:
            rows.append(
                {"person": who, "count": len(late), "oldest": late[0], "days": int(age_days(late[0]))}
            )
    return sorted(rows, key=lambda r: (-r["days"], r["person"]))


def stalled_lines(rec, pol, skip=()):
    """One plain line for each person whose queue has stalled, for `watch` and for another person's `brief`."""
    reason = pol["reasons"].get("waiting_days_before_flag", "")
    out = []
    for r in stalled_queues(rec, pol):
        if r["person"] in skip:
            continue
        n = r["count"]
        out.append(
            f"WAITING {clean(r['person'], 80)}: {n} item{'s' if n != 1 else ''} "
            f"{'have' if n != 1 else 'has'} waited more than {pol['waiting_days_before_flag']} days. "
            f"The oldest, {r['oldest']['id']}, has waited {r['days']} days. "
            f"Ask them to open `brief --person {clean(r['person'], 80)}`. {reason}".rstrip()
        )
    return out


def others_stalled(d, rec, pol, who):
    """Lines for the person who decides, about queues other than their own. Everyone else sees none."""
    try:
        decider = load(os.path.join(d, "roles", "role-map.json")).get("decider")
    except (OSError, ValueError):
        return []
    if who != decider or who not in people(d):
        return []
    return stalled_lines(rec, pol, skip=(who,))


def say_stalled(d, rec, pol, who):
    """Print those lines in a brief."""
    for line in others_stalled(d, rec, pol, who):
        print("\n" + line)


def say_item(item, limit=160):
    """One line for a message: the id and the summary the brief already shows."""
    return f"{item['id']}  {seat_text(item['summary'], limit)}"
