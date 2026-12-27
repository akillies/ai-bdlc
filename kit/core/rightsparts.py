# SPDX-License-Identifier: Apache-2.0
"""What the decision rights say beyond who decides and who must agree: who is told of a decision, whose
input a decision calls for, and who carries a decision out (spec §6.5).

Each part is read in one place. A person named under is_told sees a recorded decision in their brief
until they acknowledge it. The decider's brief lists whose input the row calls for. A report that an
action was carried out by someone the row does not name is kept as a notice on the entry and shown by
`validate`. None of the three refuses anything, because a refusal could strand a folder that already
runs without the part being read."""

import os

from .base import clean, load, people
from .rights import row_for


def holders(d, role):
    """The listed people who hold a role, or nobody where the role is not in the map."""
    roles = load(os.path.join(d, "roles", "role-map.json")).get("roles", [])
    return [n for r in roles if r["id"] == role for n in r.get("held_by", [])]


def listed(d, names):
    """The listed people a list of parties reaches: a person by name, and each holder of a role.
    A seat is not a person and is never told."""
    known, out = people(d), []
    for n in names or []:
        kind, _, ident = n.partition(":")
        for who in holders(d, ident) if kind == "role" else [n]:
            if who in known and who not in out:
                out.append(who)
    return out


def stamp(d, category):
    """The fields a recorded decision in this kind of task carries: the people to tell, as the table
    names them at this moment. Empty where the table names none, so an entry gains nothing it does not use."""
    told = listed(d, (row_for(d, category) or {}).get("is_told"))
    return {"told": told} if told else {}


def input_called_for(d, category):
    """The parties the row for this kind of task names to give input, as the table writes them."""
    return list((row_for(d, category) or {}).get("gives_input") or [])


def to_tell(rec, for_):
    """Decisions that name one of these people as told and that one of them has not acknowledged, oldest
    first. An acknowledgement clears the item for the person who made it and no one else told of it."""
    cleared = {(e.get("ref"), e.get("by")) for e in rec if e["type"] == "acknowledged"}
    out = []
    for e in rec:
        told = e.get("told")
        if (
            e["type"] == "review"
            and isinstance(told, list)
            and any(n in for_ and (e["id"], n) not in cleared for n in told)
        ):
            out.append(e)
    return out


def say_told(rec, for_, who, k, n):
    """The decisions this person is told of, under one heading each, until they acknowledge them."""
    gates = {e["id"]: e for e in rec if e["type"] == "gate"}
    for e in to_tell(rec, for_):
        k += 1
        g = gates.get(e.get("ref")) or {}
        what = clean((g.get("request") or {}).get("summary") or "", 200)
        said = f"{e.get('outcome')} by {e.get('by')}" + (
            f" for {e['on_behalf_of']}" if e.get("on_behalf_of") else ""
        )
        print(f"\n{k} of {n}  DECISION YOU ARE TOLD OF  {e['id']}   {e.get('seat')} / {e.get('category')}")
        print(f"  {said}." + (f" The request was: {what}" if what else ""))
        if e.get("reason"):
            print("  Reason: " + clean(e["reason"], 300))
        print(f"  Reply: ack --id {e['id']} --by {who}  (clears it from your brief)")
    return k


def carried_by(d, by, seat):
    """Every name the person or seat that carried an action out answers to in the table: the name, each
    role the person holds, and the seat."""
    names = set()
    if by:
        names.add(by)
        roles = load(os.path.join(d, "roles", "role-map.json")).get("roles", [])
        names |= {"role:" + r["id"] for r in roles if by in r.get("held_by", [])}
    if not by and seat:
        names.add("seat:" + seat)
    return names


def outside(d, category, by, seat):
    """Whether the row for this kind of task names who carries it out and the one who did is not among them."""
    row = row_for(d, category) or {}
    named = row.get("carries_out") or []
    return bool(named) and not (set(named) & carried_by(d, by, seat))


def outside_notices(d, rec):
    """One line for each report that something was carried out by someone the table does not name."""
    return [
        f"{e['id']}: {e.get('ref')} in '{e.get('category')}' was reported carried out by "
        f"{e.get('by') or 'seat:' + str(e.get('seat'))}, who is not among those the decision rights name to "
        "carry it out. Nothing was refused. Add them to the row, or look at who did it"
        for e in rec
        if e["type"] == "carried_out" and e.get("outside_carries_out") is True
    ]
