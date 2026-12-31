# SPDX-License-Identifier: Apache-2.0
"""What a gate entry says of how the request came, so that `replay` need not infer it (spec §8).

A request reaches the gate by one of three routes: the seat names a catalogue action with `act`, a tool hook
puts the call itself (`act --tool`), or a request is put to `gate` as it stands. Each entry records the route,
the tool where there is one, the level the seat was judged at, and a hash of the rule files in force. Where the
catalogue replaced a value the request stated, `stated` keeps what it stated, so the same request can be put
again under other rules. None of this is taken from the request: a request that claims a route is ignored."""

import hashlib
import json
import os
import re

from .ramp import RAMP_LINE
from .record import file_hash, read_record, recorded_levels
from .zones import listed_action

ACT, HOOK, GATE = "act", "hook", "gate"
# How `origin` in a gate entry says that a pre-tool hook put the request, as the tool call itself. The field is
# one the record never erases, so an approval cannot be made to release a second call by erasing text.
HOOKED = HOOK
# The files whose content the gate reads as rules, beside the seat's own and its catalogue. `replay` takes a
# proposed change to any of these. RIGHTS.json is read as well, for who must agree, and counts only once signed.
RULES = (
    "policy.json",
    "BOUNDARIES.json",
    "ONTOLOGY.json",
    "bdlc.json",
    os.path.join("roles", "role-map.json"),
)
RULE_FOLDERS = ("seats", "actions")
NAMES = ("category", "data_class", "kind")  # what the overlay replaces with the catalogue's own text


def rules_hash(d, seat_id):
    """One hash over the rule files the gate reads for this seat, by name and content. A file that is not
    there, or cannot be read, counts as such, so putting one there changes the hash."""
    held = []
    for rel in (*RULES, "RIGHTS.json", *(os.path.join(f, seat_id + ".json") for f in RULE_FOLDERS)):
        try:
            held.append([rel, file_hash(os.path.join(d, rel))])
        except OSError:
            held.append([rel, None])
    return hashlib.sha256(json.dumps(held).encode()).hexdigest()


def level_judged(rec, req, reasons):
    """The level the seat stood at for this request: the recorded one, or in a ramp the earlier one where the
    gate judged the request at that. None where the record gives the seat no level in the category."""
    level = recorded_levels(rec).get((req.get("seat"), req.get("category")))
    return level - 1 if level and any(str(r).startswith(RAMP_LINE) for r in reasons) else level


def replaced_values(said, judged):
    """What a request stated where the gate judged it on another value, as {values, left_out}, or None where
    the two are the same. A category, class or kind that is not text means what leaving it out means."""
    if not isinstance(said, dict) or said == judged:
        return None
    changed = sorted(k for k in {*said, *judged} if k not in said or k not in judged or said[k] != judged[k])
    kept = {k: said[k] for k in changed if k in said and (k not in NAMES or isinstance(said[k], str))}
    return {"values": kept, "left_out": [k for k in changed if k not in kept]}


def taken(d, a, said, req, reasons):
    """The fields a gate entry records of the route. `a` is the command as it was run, `said` the request as
    it came and `req` as the gate judged it."""
    route = getattr(a, "route", GATE)
    tool = getattr(a, "tool", None) or (listed_action(d, req["seat"], req.get("action")) or {}).get("tool")
    return {
        "route": route,
        "tool": tool,
        "level": level_judged(read_record(d), req, reasons),
        "rules_hash": rules_hash(d, req["seat"]),
        "stated": replaced_values(said, req) if route == GATE else None,
    }


# How a reason line of the gate gives a value the catalogue replaced (`overlay` writes them).
REPLACED = re.compile(
    r"the request stated '(\w+)' as (.+?), (?:which would lower the answer, and |and the catalogue entry )"
)
FILLED = ("kind", "data_class", "tokens", "moves_money")  # what the catalogue fills in without a line


def as_stated(e, filled=True):
    """The request of a gate entry as it was put to the gate. An entry that records no route is read from its
    reason lines, which give each value the catalogue replaced and not one it filled in. With `filled` false
    the values it could have filled in are left out, so a caller can judge the request both ways."""
    req, stated = e["request"], e.get("stated")
    if e.get("route"):
        if not stated:
            return req
        return {**{k: v for k, v in req.items() if k not in stated["left_out"]}, **stated["values"]}
    out = {k: v for k, v in req.items() if filled or k not in FILLED}
    for line in e.get("reasons") or []:
        found = REPLACED.match(str(line))
        try:
            value = json.loads(found.group(2)) if found else None
        except ValueError:
            continue
        if value is not None:
            out[found.group(1)] = value
        elif found:
            out.pop(found.group(1), None)
    return out


def route_of(e):
    """The route an entry records. An entry written before routes were kept says only whether a hook put it,
    and gives None where no hook did."""
    route = e.get("route")
    return route if route in (ACT, HOOK, GATE) else HOOK if e.get("origin") == HOOK else None
