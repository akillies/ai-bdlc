# SPDX-License-Identifier: Apache-2.0
"""What `trust` says about time: when each evaluation last ran, and why a time-based wait exists."""

import hashlib
import os

from .base import DEMOTIONS, local_date, policy
from .record import of

# The criteria `trust` checks that wait on the clock and on nothing a person can do.
TIME_CHECKS = ("no cooldown in force", "minimum time at level")


def reason_key(lever):
    """The name under `reasons` in policy.json that a lever's reason is kept against."""
    return "min_days_at_level" if lever.startswith("min_days_at_level_") else lever


def wait_reason(d, rec, check, seat_id, category):
    """The one sentence that says why this time-based criterion exists."""
    reasons = policy(d)["reasons"]
    if check == "minimum time at level":
        return reasons.get("min_days_at_level", "")
    last = [e for e in of(rec, "demotion", seat_id) if category in e.get("categories", [])]
    key = (DEMOTIONS.get(last[-1].get("trigger")) or (0, 0, "cooldown_days_level0"))[2] if last else None
    return reasons.get(key or "cooldown_days_level0", "")


def annotate(d, rec, checks, seat_id, category):
    """Add the reason to each unmet time-based check. True when those are the only checks unmet."""
    unmet = [c for c in checks if not c["ok"]]
    for c in unmet:
        if c["check"] in TIME_CHECKS:
            c["reason"] = wait_reason(d, rec, c["check"], seat_id, category)
    return bool(unmet) and all(c["check"] in TIME_CHECKS for c in unmet)


def last_changed(rec, doc):
    """Where in the record a governed document was last changed or approved, or -1."""
    at = [
        i
        for i, e in enumerate(rec)
        if e["type"] in ("document_changed", "document_approved") and e.get("doc") == doc
    ]
    return at[-1] if at else -1


def evaluation_lines(d, rec, seat, seat_id, category):
    """One or two lines on when the seat's evaluation set last ran against the set as it stands now.
    Promotion already requires a run on the current model and set version, in the check named
    'evaluation set passed'. These lines add the date and say what has changed since."""
    name = str(seat["categories"][category].get("evaluation_set"))
    path = os.path.join(d, "evaluations", name + ".json")
    if not os.path.exists(path):
        return [f"Evaluation set {name}: the file is missing, so it has never run."]
    with open(path, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    runs = of(rec, "evaluation", seat_id, category)
    at = {e["id"]: i for i, e in enumerate(rec)}
    if not runs:
        return [f"Evaluation set {name}: never run for this seat. Run `eval`."]
    now_runs = [e for e in runs if e.get("set_hash") == digest]
    if not now_runs:
        return [
            f"Evaluation set {name}: last run {local_date(runs[-1]['ts'])}, on an earlier form of the set. "
            "The set has changed since. Run `eval` again."
        ]
    run = now_runs[-1]
    out = [f"Evaluation set {name}: last run {local_date(run['ts'])} on the set as it stands ({run['id']})."]
    for doc, label in (("role:" + str(seat.get("role")), "role pack"), ("evalset:" + name, "set")):
        if last_changed(rec, doc) > at[run["id"]]:
            out.append(f"  The {label} was changed after that run. Run `eval` again.")
    return out
