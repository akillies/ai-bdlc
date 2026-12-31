# SPDX-License-Identifier: Apache-2.0
"""A pause after repeated failure.

When the allowed actions a seat reports as failed (`done --outcome failed`) run to the policy's
`failures_before_pause` in one category with no success between, the gate sends that seat's next requests in the
category to a person. The pause is not a stop and not a demotion. A listed person lifts it by recording that they
have looked (`ack`, naming the last failure). It is worked out from the record on each request and kept in no
other file. The scan runs backward from the end of the record and ends at the first success that may end the
run, or at an acknowledged failure, for the seat and category, so it reads only that seat's recent reports.

A success ends a run of failures only where it has at least the standing of the failures in it. A report the
pre-tool hook made (origin `hook`), or one a listed person made under their own name outside the seat's actor,
ends any run. A report the seat made of itself (`report_done`, or `done` under its own actor) ends only a run
made wholly of reports the seat made of itself, so a seat cannot report its own successes between the failures
the hook reports and keep them from adding up. A report that an action was cancelled, was reversed or is
not known neither adds to a run nor ends one.

Where a listed person corrects a report of the seat or the hook, the person's is read and the other is not, and
where the seat reported a call before the hook did, the hook's is read and the seat's is not. A success corrected
to a failure adds to the run when that is recorded, since that is when it is known. A failure corrected to a
success is a success at the place of the first report it corrects, so it takes away that
failure and leaves the ones after it. A failure a person or the hook confirms is one failure, at the place it was
first reported. The hook's standing rests on the hook map: a seat that may run
the kit's own `done --tool` through a rule could report as the hook does."""

import os

from .base import DEFAULT_POLICY, clean, fail, load, person
from .outcomes import corrected_reports
from .record import append, by_the_seat, read_record

LEAST, MOST = 2, 20


def failure_limit(pol):
    """The run of failures that pauses a seat. A figure that is absent, zero, or not a whole number is the
    default. One outside the range is brought to its nearest end, which for a low figure is the more cautious."""
    v = pol.get("failures_before_pause")
    if isinstance(v, bool) or not isinstance(v, int) or v == 0:
        return DEFAULT_POLICY["failures_before_pause"]
    return max(LEAST, min(MOST, v))


def failed_report(e):
    """Whether a record entry is a report that an allowed action failed."""
    return e["type"] == "carried_out" and e.get("outcome") == "failed"


def standing(e):
    """Whether a report has the standing of the hook or a person (True), or is the seat's own (False). A
    report with no person named and no hook origin is read as the seat's own, the more cautious reading."""
    from .gate import HOOKED  # the gate reads this module, so its name is taken when first needed

    return e.get("origin") == HOOKED or (bool(e.get("by")) and not by_the_seat(e))


def confirmed_failures(rec, replaced):
    """The first report of each failure a later report repeats, as {its id: the report that stands}."""
    out, seen = {}, set()
    for e in rec:
        stands = replaced.get(e["id"])
        if stands and failed_report(e) and failed_report(stands) and stands["id"] not in seen:
            seen.add(stands["id"])
            out[e["id"]] = stands
    return out


def scan(rec, seat_id, category):
    """Read the record backward for this seat and category. Returns the failed reports at its end, latest first,
    since the last success that may end them or the last failure a person acknowledged, and the id of the
    acknowledgement that cleared the scan, if one did. A success the seat reported of itself is passed over
    while the run holds a failure of higher standing."""
    acks, run, replaced = {}, [], corrected_reports(rec)
    first = confirmed_failures(rec, replaced)
    confirming = {x["id"] for x in first.values()}
    for e in reversed(rec):
        if e["type"] == "acknowledged":
            acks.setdefault(e.get("ref"), e["id"])
        elif e["type"] == "carried_out" and e.get("seat") == seat_id and e.get("category") == category:
            if e["id"] in replaced:  # a report of higher standing is read in its place
                if e["id"] in acks:
                    return run, acks[e["id"]]
                if e["id"] in first:  # a failure confirmed later is one failure, at the place it was reported
                    if first[e["id"]]["id"] in acks:
                        return run, acks[first[e["id"]]["id"]]
                    run.append(first[e["id"]])
                    continue
                if e.get("supersedes"):
                    continue  # the first report of the action is the place, and this is a later one
                if (replaced[e["id"]] or {}).get("outcome") == "ok":
                    return run, None
                continue
            if e["id"] in confirming:
                continue
            if e.get("supersedes") and e.get("outcome") == "ok":
                continue  # a success where the report it corrects stands, and none now
            if e.get("outcome") not in ("ok", "failed") or e.get("adds_to"):
                continue  # neither a success nor a failure of the seat, or a later word on a report already read
            if e["outcome"] == "ok":
                if standing(e) or not any(standing(f) for f in run):
                    return run, None
                continue
            if e["id"] in acks:
                return run, acks[e["id"]]
            run.append(e)
    return run, None


def failure_run(rec, seat_id, category):
    """The failed reports at the end of the record for this seat and category, latest first."""
    return scan(rec, seat_id, category)[0]


def lifting(rec, seat_id, category):
    """The acknowledgement, as a set of one id or none, that a pause on this seat and category rests on being
    lifted. The gate checks that it is signed where signed acts are required."""
    lifted = scan(rec, seat_id, category)[1]
    return {lifted} if lifted else set()


def paused_reason(rec, pol, seat, category):
    """Why this seat's requests in the category go to a person, or None when they do not."""
    run = failure_run(rec, seat["id"], category)
    if len(run) < failure_limit(pol):
        return None
    return (
        f"the last {len(run)} reported actions by this seat in '{category}' failed with no success between "
        f"them that ends the run (latest {run[0]['id']}). The seat's requests here go to a person until "
        f"{seat['accountable_person']} or another listed person looks and runs "
        f"`ack --id {run[0]['id']} --by <name>`"
    )


def paused_now(rec, pol, seats, people_for):
    """For `brief`: (seat id, category, reason, last failure id) for each seat whose accountable person is
    among `people_for`, in a pause now."""
    out = []
    for s in seats:
        if s.get("accountable_person") not in people_for:
            continue
        for c in s.get("categories", {}):
            why = paused_reason(rec, pol, s, c)
            if why:
                out.append((s["id"], c, why, failure_run(rec, s["id"], c)[0]["id"]))
    return out


def say_paused(paused, k, n, who):
    """For `brief`: each pause as an item to look at, with the command that lifts it. Returns the count so far."""
    for seat_id, category, why, last in paused:
        k += 1
        print(f"\n{k} of {n}  PAUSED    {seat_id} / {category}")
        print("  " + clean(why, 600))
        print(f"  After you have looked: ack --id {last} --by {who}")
    return k


def limit_faults(d):
    """For `validate`: what is wrong with the figure as policy.json states it."""
    try:
        stated = load(os.path.join(d, "policy.json"))
    except (OSError, ValueError):
        return []  # the file itself is reported elsewhere
    v = stated.get("failures_before_pause") if isinstance(stated, dict) else None
    if isinstance(v, int) and not isinstance(v, bool) and v == 1:
        return [
            f"policy.json: failures_before_pause is 1, below the least of {LEAST}. {LEAST} applies. "
            "Zero or no entry means the default"
        ]
    return []


def cmd_ack(a):
    d = a.dir
    person(d, a.by, "acknowledge a flag")
    found = next(
        (
            e
            for e in read_record(d)
            if e["id"] == a.id
            and (
                e["type"] in ("violation", "overrun", "from_engineering", "review", "reconciliation")
                or failed_report(e)
            )
        ),
        None,
    )
    if not found:
        fail("no such flag, return from engineering, decision or reconciliation")
    if found["type"] == "review" and a.by not in (found.get("told") or []):
        fail(
            f"{a.id} is a decision {a.by} was not told of. Each person told of a decision acknowledges it "
            "for themselves, and their brief shows it until they do"
        )
    if any(
        x["type"] == "acknowledged" and x.get("ref") == a.id and x.get("by") == a.by for x in read_record(d)
    ):
        fail(f"{clean(a.id, 80)} was already acknowledged by {clean(a.by, 80)}. Nothing was written")
    e = append(d, "acknowledged", ref=a.id, by=a.by, note=a.note)
    print(f"{e['id']}: acknowledged {a.id}")


def register_ack(cmd):
    """The `ack` command, registered by the module that holds the flags it clears."""
    p = cmd("ack", cmd_ack, "a person clears a flag after looking at it")
    p.add_argument("--id", required=True)
    p.add_argument("--by", required=True)
    p.add_argument("--note")
