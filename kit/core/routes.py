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

from .base import read_json
from .ramp import RAMP_LINE
from .record import file_hash, read_record, recorded_levels, state_need
from .zones import listed_action, listed_actions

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
    if any("select" in x for x in listed_actions(d, req["seat"])):
        state_need(d, "selectors")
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


def stated_lines(e):
    """What the reason lines of an entry say the request stated and the catalogue replaced, as {field: value}."""
    out = {}
    if "reasons" in (e.get("erased") or {}):
        return out
    for line in e.get("reasons") or []:
        found = REPLACED.match(str(line))
        try:
            out.update({found.group(1): read_json(found.group(2))} if found else {})
        except ValueError:
            continue  # the value itself holds the words a line goes on with, so it cannot be told apart
    return out


def kept_values(e):
    """The `stated` field of an entry where it is in the form the gate writes, or None."""
    x = e.get("stated")
    ok = isinstance(x, dict) and isinstance(x.get("values"), dict) and isinstance(x.get("left_out"), list)
    return x if ok else None


def route_fault(e):
    """How the route a gate entry states goes against the entry's own fields, or None. The chain shows that an
    entry is as it was written and not that it was written by the gate, so a route is believed only where the
    rest of the entry agrees with it."""
    route, lines, stated = e.get("route"), stated_lines(e), kept_values(e)
    if route is None:
        return (
            "it records no route beside fields written with one"
            if {"rules_hash", "stated"} & set(e)
            else None
        )
    if route not in (ACT, HOOK, GATE):
        return "its route is not one the gate writes"
    if (route == HOOK) != (e.get("origin") == HOOKED):
        return f"its route is '{route}' and its origin says otherwise"
    if route == HOOK and not (isinstance(e.get("tool"), str) and e["tool"]):
        return "its route is a tool call and it names no tool"
    if {"request", "stated"} & set(e.get("erased") or {}):
        return None  # what would show it is gone, and a replay counts the entry as one it cannot judge
    if route != GATE:
        req = e.get("request")
        if "stated" in e or lines:
            return f"its route is '{route}', which states no value of its own, and it shows one the catalogue replaced"
        if not isinstance(req, dict) or not {"action", "action_hash", "detail"} <= set(req):
            return f"its route is '{route}', and its request holds no arguments as that route records them"
        return None
    if "stated" in e and stated is None:
        return "what it says the request stated is not in the form the gate writes"
    for k, v in lines.items():
        given = (stated or {}).get("values", {})
        if not (
            given[k] == v if k in given else stated and k in stated["left_out"] and (v is None or k in NAMES)
        ):
            return f"its reasons say the request stated '{k}' and its other fields do not"
    return None


def route_faults(rec):
    """For `validate`: each gate entry whose route cannot be believed."""
    return [
        f"record: {e['id']} (gate) cannot be trusted for how the request came, since {why}. `replay` judges it by "
        "every route"
        for e in rec
        if e["type"] == "gate"
        for why in [route_fault(e)]
        if why
    ]


def as_stated(e, filled=True):
    """The request of a gate entry as it was put to the gate. Its reason lines are always read: they give each
    value the catalogue replaced, and not one it filled in. Where the route is not known, `filled` false leaves
    out the values it could have filled in, so a caller can judge the request both ways."""
    req, stated = e["request"], kept_values(e)
    out = {k: v for k, v in req.items() if filled or k not in FILLED}
    if stated:
        out = {**{k: v for k, v in out.items() if k not in stated["left_out"]}, **stated["values"]}
    for k, v in stated_lines(e).items():
        if v is not None:
            out[k] = v
        else:
            out.pop(k, None)
    return out


def route_of(e):
    """The route an entry records, or None where it records none that can be believed. An entry written before
    routes were kept says only whether a hook put it."""
    if route_fault(e):
        return None
    return e.get("route") or (HOOK if e.get("origin") == HOOKED else None)
