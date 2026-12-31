# SPDX-License-Identifier: Apache-2.0
"""Demotion, and the repair of a seat file that states a level the record does not hold (spec §8).

The record holds a seat's level and the seat file repeats it. Nothing here writes a level, to the file or to the
record, above the one the record held before. A demotion starts from the record's level. Where the file is above
the record it is refused, since the figure in the file was given by nobody, and `restore-level` puts the file
back. Where the file is below the record, as after a promotion the file did not take, a demotion brings the record
down to the file at least, and only `promote` brings the file up, with its own checks."""

import datetime as dt
import json

from .base import DEMOTIONS, fail, load_seat, now, person, policy, save, seat_path
from .entry import refresh_entry
from .record import above_record, append, is_level, levels_of, of, read_record, recorded_levels, repair_level


def levels_differ(d, seat, category, rec):
    """For `trust`: how the seat file and the record differ in this category and what puts it right, or None."""
    held, said = recorded_levels(rec).get((seat["id"], category)), seat["categories"][category].get("level")
    above = above_record({(seat["id"], category): held}, seat)
    if above:
        return repair_level(d, seat, above)
    if said == held:
        return None
    return (
        f"the seat file says level {said} and the record holds {held}. Run `promote` again to finish a promotion the "
        "file did not take, or bring the record back with `demote`"
    )


def demotable(d, seat_id, category, trigger):
    """What a demotion would act on, as (seat, record, the categories it covers), or a refusal that writes
    nothing. A category the record does not hold has no level to lower, and is left out of a wider demotion."""
    seat, rec = load_seat(d, seat_id), read_record(d)
    held = recorded_levels(rec)
    if DEMOTIONS[trigger][0] == "category" and category not in seat["categories"]:
        fail("--category must be one of the seat's task categories")
    above = above_record(held, seat)
    if above:
        fail("nothing is recorded: " + repair_level(d, seat, above))
    if DEMOTIONS[trigger][0] == "all" or category is None:
        return seat, rec, [c for c in seat["categories"] if (seat_id, c) in held]
    if (seat_id, category) not in held:
        fail(
            f"the record holds no level for {seat_id} in '{category}', so there is none to lower. Run `register`"
        )
    return seat, rec, [category]


def demote(d, seat_id, category, trigger, ref=None, model_version=None):
    seat, rec, cats = demotable(d, seat_id, category, trigger)
    _, target, cool = DEMOTIONS[trigger]
    pol, held, changed = policy(d), levels_of(rec, seat), []
    for c in cats:
        cat, old = seat["categories"][c], held[c]
        new = 0 if target == 0 else max(0, old - 1) if target == "down" else min(old, 1)
        new = max(
            0, min(new, cat["level"])
        )  # the file is never raised here, so the two agree after any trigger
        if new == old:
            continue
        cat["level"] = new
        cat["since"] = cat["count_from"] = now().isoformat()  # task count resets (spec §8)
        if cool:
            cat["cooldown_until"] = (now() + dt.timedelta(days=pol[cool])).isoformat()
        evals = of(rec, "evaluation", None, c)
        if trigger != "model_change":
            cat["demoted_at_set_version"] = evals[-1]["set_version"] if evals else "none"
        changed.append({"category": c, "from": old, "to": new})
    if not changed and trigger != "model_change":
        return {
            "id": "none",
            "trigger": trigger,
            "changes": [],
            "notify": seat["accountable_person"],
            "action_required": "no level changed",
        }
    save(seat_path(d, seat_id), seat)
    e = append(
        d,
        "demotion",
        seat=seat_id,
        trigger=trigger,
        model_version=model_version,
        categories=[c["category"] for c in changed],
        changes=changed,
        notify=seat["accountable_person"],
        ref=ref,
        cooldown_days=pol[cool] if cool else 0,
        action_required="review recent actions and decide within one working day who must be contacted",
    )
    refresh_entry(d, seat_id)
    return e


def cmd_demote(a):
    person(a.dir, a.by, "demote a seat by hand")
    e = demote(a.dir, a.seat, a.category, a.trigger)
    print(json.dumps({k: e[k] for k in ("id", "trigger", "changes", "notify", "action_required")}, indent=2))


def cmd_restore_level(a):
    """Set a seat file back to the levels the record holds, where it states higher ones or none that can be
    read, and leave an entry, since somebody typed the figure. Where the record itself holds a value that is no
    level, both go to Level 0, as a demotion in the record by the person named."""
    d = a.dir
    person(d, a.by, "set a seat file back to the record")
    seat = load_seat(d, a.seat)
    above = above_record(recorded_levels(read_record(d)), seat)
    if not above:
        fail(
            f"seats/{a.seat}.json states no level above the record, so nothing is changed. Where it is below, run "
            "`promote` again to finish a promotion the file did not take, or `demote`"
        )
    changes, broken = [], []
    for c, (said, held) in above.items():
        seat["categories"][c]["level"] = held if is_level(held) else 0
        changes.append({"category": c, "file_said": str(said)[:20], "record_holds": held})
        if not is_level(held):
            broken.append({"category": c, "from": held, "to": 0})
    save(seat_path(d, a.seat), seat)
    if broken:
        e = append(
            d,
            "demotion",
            seat=a.seat,
            trigger="level_repair",
            by=a.by,
            categories=[x["category"] for x in broken],
            changes=broken,
            notify=seat["accountable_person"],
            cooldown_days=policy(d)["cooldown_days_one_level"],
            action_required="the record held a value that is no level. Find out how it came there",
        )
        print(f"{e['id']}: the record held no level that can be read in {', '.join(e['categories'])}")
    e = append(d, "level_restored", seat=a.seat, by=a.by, changes=changes)
    refresh_entry(d, a.seat)
    for x in changes:
        print(f"{e['id']}: {a.seat}/{x['category']} is at level {seat['categories'][x['category']]['level']}")
    print("Find out who changed the file. Then run `watch`, which demoted nothing for this seat until now.")


def register_demotion(cmd):
    """The `demote` and `restore-level` commands, registered with the trust commands."""
    p = cmd("demote", cmd_demote, "apply a demotion trigger")
    p.add_argument("--seat", required=True)
    p.add_argument("--category")
    p.add_argument("--trigger", required=True, choices=list(DEMOTIONS))
    p.add_argument("--by", required=True)
    p = cmd(
        "restore-level",
        cmd_restore_level,
        "set a seat file back to the record's level, where it states a higher one or none that can be read",
    )
    p.add_argument("--seat", required=True)
    p.add_argument("--by", required=True)
