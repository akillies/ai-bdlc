# SPDX-License-Identifier: Apache-2.0
"""Who and what the business has: seats, people, roles, and the things it depends on and who answers for each."""

import glob
import json
import os
import re

from .base import (
    DEFAULT_POLICY,
    FORBIDDEN_KINDS,
    KIT,
    fail,
    load,
    load_seat,
    now,
    people,
    person,
    reopened,
    save,
    seat_path,
    seats,
    today,
    ts,
)
from .gate import open_asks
from .packs import ACTIONS_NOTE, apply_pack, kept_packs, new_category, seat_actions
from .record import (
    append,
    business_id,
    levels_of,
    pending,
    read_record,
    recorded_levels,
    superseded,
    unchanged_since,
)
from .signing import root_handover


def cmd_seat(a):
    """Add a seat for a role, at Level 0, with its workspace, action catalogue and
    evaluation set outlines."""
    d = a.dir
    person(d, a.by, "add a seat")
    rm = load(os.path.join(d, "roles", "role-map.json"))
    if a.role not in {r["id"] for r in rm["roles"]}:
        fail(
            f"the role map has no role called '{a.role}'. Roles it has: "
            + ", ".join(sorted(r["id"] for r in rm["roles"]))
        )
    sid = a.id or a.role + "-seat"
    if not re.fullmatch(r"[A-Za-z0-9._-]+", sid) or os.path.exists(seat_path(d, sid)):
        fail(f"a seat called '{sid}' exists already, or the name is not usable. Name this one with --id")
    info = {
        c: {
            "external": bool(a.external),
            "money": bool(a.money),
            "outcome_period_days": a.outcome_days or 0,
            "counter_measure": a.counter_measure or "",
            "fixed_rule_checks": [],
            "must_never_fail": [],
        }
        for c in a.category
    }
    apply_pack(
        d,
        {
            "pack": "seat:" + sid,
            "layer": "common",
            "categories": info,
            "roles": [],
            "kinds": [],
            "extends": [],
        },
        a.by,
        a.by,
    )
    stamp = now().isoformat()
    save(
        seat_path(d, sid),
        {
            "id": sid,
            "role": a.role,
            "accountable_person": a.accountable or a.by,
            "purpose": a.purpose or "",
            "stopped": False,
            "model": {
                "provider": a.provider or "",
                "name": a.model or "",
                "version": a.model_version or "",
                "tier": a.tier or "mid",
            },
            "limits": {"tokens_per_run": 40000, "tokens_per_week": 400000, "spend_per_week": 25.0},
            "may_read": [],
            "may_never": sorted(FORBIDDEN_KINDS),
            "categories": {c: new_category(c, info[c], stamp) for c in a.category},
        },
    )
    for c in a.category:
        path = os.path.join(d, "evaluations", c + ".json")
        if not os.path.exists(path):
            save(
                path,
                {
                    "category": c,
                    "business": business_id(d),
                    "owner": a.by,
                    "version": "0.1",
                    "standard": "",
                    "fixed_rule_checks": [],
                    "must_never_fail": [],
                    "cases": [],
                    "pass_mark": 0.9,
                    "outside_coverage": [],
                },
            )
    save(
        os.path.join(d, "actions", sid + ".json"),
        {"note": ACTIONS_NOTE, "actions": seat_actions(a.category, info)},
    )
    bnd = load(os.path.join(d, "BOUNDARIES.json"))
    bnd["workspaces"][sid] = f"workspace/{sid}/"
    os.makedirs(os.path.join(d, "workspace", sid), exist_ok=True)
    save(os.path.join(d, "BOUNDARIES.json"), reopened(bnd, "BOUNDARIES.json", "a seat's workspace was added"))
    for r in rm["roles"]:
        if r["id"] == a.role and sid not in r["held_by"]:
            r["held_by"].append(sid)
    save(os.path.join(d, "roles", "role-map.json"), rm)
    limits = load_seat(d, sid)["limits"]
    e = append(d, "seat_registered", seat=sid, levels={c: 0 for c in a.category}, limits=limits, by=a.by)
    print(f"{e['id']}: added {sid} at Level 0 in {', '.join(a.category)}")


def cmd_register(a):
    """Enter a seat file into the record. A seat starts at Level 0 or 1 in every
    category, and a higher start is rejected (spec §8)."""
    d = a.dir
    person(d, a.by, "register a seat")
    seat = load_seat(d, a.seat)
    have = recorded_levels(read_record(d))
    new = {c: v["level"] for c, v in seat["categories"].items() if (a.seat, c) not in have}
    if not new:
        fail("nothing to register: every category of this seat is already in the record")
    if any(type(v) is not int or v not in (0, 1) for v in new.values()):
        fail("a seat must start at Level 0 or 1 in every category")
    if any(v == 1 for v in new.values()) and not a.reason:
        fail("starting a seat at Level 1 skips the Observer period. Give --reason; it is recorded")
    e = append(d, "seat_registered", seat=a.seat, levels=new, limits=seat["limits"], by=a.by, reason=a.reason)
    print(f"{e['id']}: registered {a.seat} {new}")


REGISTER_KINDS = ("client", "commitment", "system", "supplier", "obligation")


def owned_by(d, name):
    """What a person answers for outside the role map: register entries, goals, experiments."""
    out = []
    for fn, key, label in (
        ("REGISTER.json", "entries", "register"),
        ("PLAN.json", "goals", "goal"),
        ("EXPERIMENTS.json", "experiments", "experiment"),
    ):
        path = os.path.join(d, fn)
        if os.path.exists(path):
            out += [f"{x.get('kind', label)} {x['id']}" for x in load(path)[key] if x.get("owner") == name]
    return out


def reassign(d, old, new):
    for fn, key in (
        ("REGISTER.json", "entries"),
        ("PLAN.json", "goals"),
        ("EXPERIMENTS.json", "experiments"),
    ):
        path = os.path.join(d, fn)
        if os.path.exists(path):
            doc = load(path)
            moved = [x for x in doc[key] if x.get("owner") == old]
            for x in moved:
                x["owner"] = new
            if moved:
                save(path, reopened(doc, fn, f"what {old} owned passed to {new}"))


def register_flags(d):
    path = os.path.join(d, "REGISTER.json")
    if not os.path.exists(path):
        return []
    return [
        f"REGISTER {x['kind']} {x['id']}: its review date {x['review_by'][:10]} has passed. {x['owner']} reviews it"
        for x in load(path)["entries"]
        if x.get("review_by") and ts(x["review_by"]) < now()
    ]


def reach_stated(d, a):
    """What an entry says it touches, whether it reaches outside the business, and which seats may use
    it, as far as the command states them. A seat named here must exist."""
    out = {"touches": a.touches, "outside": {"yes": True, "no": False}.get(a.outside)}
    if a.seats is not None:
        out["seats"] = [s for s in a.seats if s]  # `--seat ""` alone states that no seat may use it
        missing = [s for s in out["seats"] if not os.path.exists(seat_path(d, s))]
        if missing:
            fail("there is no seat called " + ", ".join(repr(s) for s in missing))
    return {k: v for k, v in out.items() if v is not None}


def cmd_register_list(a):
    """What the business depends on and who answers for each: clients, commitments,
    systems, suppliers and obligations, in one list."""
    d = a.dir
    path = os.path.join(d, "REGISTER.json")
    doc = load(path) if os.path.exists(path) else {"entries": []}
    if a.action == "list":
        for x in doc["entries"]:
            if a.kind and x["kind"] != a.kind:
                continue
            print(
                f"  {x['kind']:<11}{x['id']:<20}{x['name']}   owner {x['owner']}"
                + (f"   review by {x['review_by'][:10]}" if x.get("review_by") else "")
            )
        for f in register_flags(d):
            print("  " + f)
        return
    person(d, a.by, "change the register")
    if a.action == "add":
        if not (a.id and a.kind and a.name and a.owner):
            fail("give --id, --kind, --name and --owner")
        if a.owner not in people(d):
            fail("the owner must be a listed person")
        if any(x["id"] == a.id for x in doc["entries"]):
            fail("that id is already in the register")
        doc["entries"].append(
            {
                k: v
                for k, v in (
                    ("id", a.id),
                    ("kind", a.kind),
                    ("name", a.name),
                    ("owner", a.owner),
                    ("line", a.line),
                    ("review_by", ts(a.review_by).isoformat() if a.review_by else None),
                    ("note", a.note),
                )
                if v
            }
        )
        doc["entries"][-1].update(reach_stated(d, a))
    elif not any(x["id"] == a.id for x in doc["entries"]):
        fail("no such entry")
    elif a.action == "change":  # who answers for it, or what it reaches, without removing the entry
        entry = next(x for x in doc["entries"] if x["id"] == a.id)
        if a.owner and a.owner not in people(d):
            fail("the owner must be a listed person")
        stated = {"name": a.name, "owner": a.owner, "note": a.note} | reach_stated(d, a)
        entry.update({k: v for k, v in stated.items() if v is not None})
        a.kind = entry["kind"]
    else:
        doc["entries"] = [x for x in doc["entries"] if x["id"] != a.id]
    save(path, doc)
    print(
        append(d, "register_changed", action=a.action, entry=a.id, kind=a.kind, owner=a.owner, by=a.by)["id"]
        + f": {a.action} {a.id}"
    )


def add_person(d, a, rm, path, names):
    """Add a person, and where a role is named, put them in it and end any stand-in."""
    if not a.name:
        fail("give --name to add a person, or --remove")
    if rm["people"]:
        person(d, a.by, "add a person")
        if rm.get("decider") and a.by != rm["decider"]:
            fail(f"people are added by {rm['decider']}, who decides for this business")
    elif os.environ.get("BDLC_ACTOR", "").startswith("seat:"):  # the first person, whom nobody can vouch for
        fail("a seat may not add a person")
    if re.search(r"[\x00-\x1f\x7f]", a.name) or not a.name.strip() or len(a.name) > 80:
        fail("a person's name is one line of up to 80 characters")
    listed = a.name in names
    title = a.title.strip() if a.title else None
    if title and (re.search(r"[\x00-\x1f\x7f]", title) or len(title) > 80):
        fail("a title is one line of up to 80 characters")
    if listed and not a.role and not title:
        fail(
            "that person is already listed. To put them in a role, give --role; to state their title, --title"
        )
    role = next((r for r in rm["roles"] if r["id"] == a.role), None) if a.role else None
    if a.role and not role:
        fail(f"the role map has no role called '{a.role}'")
    if not listed:
        rm["people"].append({"name": a.name, "approval_cap": a.approval_cap})
    if title:
        next(p for p in rm["people"] if p["name"] == a.name)["title"] = title
    ended = role.pop("stand_in", None) if role else None
    if role and a.name not in role["held_by"]:
        role["held_by"].insert(0, a.name)
    save(path, rm)
    kind = "person_added" if not listed else "role_taken" if a.role else "title_stated"
    e = append(d, kind, name=a.name, by=a.by, role=a.role, title=title)
    took = f", who now holds the role '{a.role}'" if role else ""
    print(f"{e['id']}: {'added ' if not listed else ''}{a.name}{', ' + title if title else ''}{took}")
    if ended:
        append(d, "stand_in_ended", role=a.role, seats=ended.get("seats", []), person=a.name, by=a.by)
        print("The role's seats no longer stand in for it. They keep their routines and their levels.")


def remove_person(d, a, rm, path, names):
    """Remove a person: their approvals stop counting, what they owned and answered for passes on,
    and a role left with no person is carried by its seats."""
    person(d, a.by, "remove a person")
    decider = rm.get("decider")
    if decider and a.by != decider:
        fail(f"people are removed by {decider}, who decides for this business")
    if a.remove not in names:
        fail("that person is not listed")
    if a.successor and (a.successor not in names or a.successor == a.remove):
        fail("--successor must be another listed person")
    if a.remove == decider and not a.successor:
        fail("the person who decides hands on to a named person: give --successor")
    root_handover(read_record(d), a.remove, a.successor)
    # Nothing a business depends on is left without a named owner when someone leaves.
    owed = owned_by(d, a.remove)
    if owed and not a.successor:
        fail(
            f"{a.remove} still owns: "
            + "; ".join(owed[:8])
            + (f"; and {len(owed) - 8} more" if len(owed) > 8 else "")
            + ". Name who takes them with --successor, or reassign each first"
        )
    if owed:
        reassign(d, a.remove, a.successor)
    rm["people"] = [p for p in rm["people"] if p["name"] != a.remove]
    left = {p["name"] for p in rm["people"]}
    standing = []
    for r in rm["roles"]:
        held = a.remove in r["held_by"]
        r["held_by"] = [h for h in r["held_by"] if h != a.remove]
        if r["reports_to"] == a.remove:
            r["reports_to"] = a.successor or ""
        # A role left with no person keeps running through its seats. Each answers to its own
        # accountable person, which is the successor where the person leaving held that too.
        covered = [
            h
            for h in r["held_by"]
            if os.path.exists(seat_path(d, h))
            and (a.successor or load_seat(d, h)["accountable_person"] in left)
        ]
        if held and not left.intersection(r["held_by"]) and covered:
            r["stand_in"] = {"seats": covered, "for": a.remove, "since": today().isoformat()}
            standing.append(r)
        elif held and not left.intersection(r["held_by"]):
            print(
                f"Role '{r['id']}' now has no person and no seat that answers to anyone. Name who holds it."
            )
    if rm.get("decider") == a.remove:
        rm["decider"] = a.successor or ""
    save(path, rm)
    moved, stopped = [], []
    for s_ in seats(d):
        if s_["accountable_person"] == a.remove:
            if a.successor:
                s_["accountable_person"] = a.successor
                moved.append(s_["id"])
            else:
                s_["stopped"] = True  # a seat with no accountable person stops
                stopped.append(s_["id"])
            save(seat_path(d, s_["id"]), s_)
    for p_ in glob.glob(os.path.join(d, "evaluations", "*.json")):
        es = load(p_)
        if es["owner"] == a.remove:
            es["owner"] = a.successor or ""
            save(p_, es)
    e = append(
        d,
        "person_removed",
        name=a.remove,
        by=a.by,
        successor=a.successor,
        seats_moved=moved,
        seats_stopped=stopped,
    )
    for r in standing:
        answer = sorted({load_seat(d, s)["accountable_person"] for s in r["stand_in"]["seats"]})
        append(d, "stand_in", role=r["id"], seats=r["stand_in"]["seats"], answers_to=answer, by=a.by)
        print(
            f"Role '{r['id']}' has no person. Its seat{'s' if len(r['stand_in']['seats']) > 1 else ''} "
            f"{', '.join(r['stand_in']['seats'])} stand{'' if len(r['stand_in']['seats']) > 1 else 's'} in: "
            f"the role's routines run at the level each has earned, answering to {' and '.join(answer)}. "
            f"The decisions the role owns pass to them until a person holds the role "
            f"(`briefcase --role {r['id']}`)."
        )
    print(
        f"{e['id']}: removed {a.remove}. Their unspent approvals no longer count. "
        f"Seats moved to {a.successor or 'nobody'}: {moved or 'none'}. Seats stopped: {stopped or 'none'}."
    )


def cmd_people(a):
    """Add or remove a person. approval_cap is how many decisions may wait on them
    at once before seats pause (spec §8). Removing a person voids their
    unspent approvals, and their seats pass to a successor or stop
    (spec §6)."""
    d = a.dir
    path = os.path.join(d, "roles", "role-map.json")
    rm = load(path)
    names = {p["name"] for p in rm["people"]}
    if a.remove:
        remove_person(d, a, rm, path, names)
        return
    add_person(d, a, rm, path, names)


def skill_library(role_id, d=None):
    """Skills a role could take up and does not yet hold: the shared ones every role may use, and the
    ones the kit's packs, and the packs this business loaded from a file, give that role. Each is a
    template until a person adds it and the pack is approved (spec §6.2)."""
    found = {}
    shared = os.path.join(os.path.dirname(KIT), "community", "skills")
    for p in sorted(glob.glob(os.path.join(shared, "*", "role-pack-entry.json"))):
        entry = load(p)
        if isinstance(entry, dict) and entry.get("id") and entry.get("does"):
            found[entry["id"]] = {**entry, "origin": "shared skill: " + entry["id"]}
    for p in sorted(glob.glob(os.path.join(KIT, "domains", "*.json"))) + sorted(kept_packs(d).values()):
        pack = load(p)
        for r in pack.get("roles", []) if isinstance(pack, dict) else []:
            if isinstance(r, dict) and r.get("id") == role_id:
                for k in r.get("skills", []):
                    name = os.path.basename(p)[:-5]
                    found.setdefault(k["id"], {**k, "origin": f"pack: {name}"})
    return found


def fill_skill(d, a, role_path, pack):
    """Add one skill from the library to a role's briefcase. It is a person's act, the pack waits
    for approval again, and no seat is handed the skill until it is approved. Until then the seat goes
    on with the pack as it was last approved."""
    person(d, a.by, "add a skill to a role")
    library = skill_library(a.role, d)
    if a.add not in library:
        fail(
            f"no skill called '{a.add}' is on offer for this role. `briefcase --role {a.role} --suggest` "
            "lists what is"
        )
    if any(k["id"] == a.add for k in pack.get("skills", [])):
        fail(f"the role already holds the skill '{a.add}'")
    pack.setdefault("skills", []).append(library[a.add])
    superseded(d, role_path, os.path.join("roles", a.role + ".json"))  # the approved version is kept
    save(role_path, reopened(pack, f"roles/{a.role}.json", f"the skill '{a.add}' was added"))
    e = append(d, "skill_added", role=a.role, skill=a.add, origin=library[a.add]["origin"], by=a.by)
    print(
        f"{e['id']}: '{a.add}' is in the briefcase of {a.role}. Approve the pack with `sign role:{a.role}`."
    )


def cmd_briefcase(a):
    """A role's briefcase: what the role is for, the decisions that stay with a person, its routines
    and the skills they call, and who or what is carrying it today."""
    d = a.dir
    rm = load(os.path.join(d, "roles", "role-map.json"))
    role = next((r for r in rm["roles"] if r["id"] == a.role), None) or fail(
        "no such role. Roles: " + ", ".join(sorted(r["id"] for r in rm["roles"]))
    )
    path = os.path.join(d, "roles", a.role + ".json")
    pack = load(path) if os.path.exists(path) else fail(f"the role '{a.role}' has no pack yet")
    if a.add:
        fill_skill(d, a, path, pack)
        return
    if a.suggest:
        has = {k["id"] for k in pack.get("skills", [])}
        offer = [k for i, k in skill_library(a.role, d).items() if i not in has]
        if a.json:
            print(json.dumps(offer, indent=2))
            return
        print(
            f"Skills on offer for {a.role} that its briefcase does not hold:"
            if offer
            else "Nothing on offer."
        )
        for k in offer:
            print(f"  {k['id']}  ({k['origin']})\n      {k['does']}")
        if offer:
            print(f"Add one with `briefcase --role {a.role} --add <skill> --by NAME`, then approve the pack.")
        return
    names = {p["name"] for p in rm["people"]}
    held = [h for h in role["held_by"] if h in names]
    seat_ids = [h for h in role["held_by"] if os.path.exists(seat_path(d, h))]
    levels = {}
    for sid in seat_ids:
        for c, level in levels_of(read_record(d), load_seat(d, sid)).items():
            levels[c] = (sid, level)
    approved = (pack.get("approval") or {}).get("approved_by")
    as_signed = bool(approved) and unchanged_since(d, path, "document_approved", "role:" + a.role)
    standing = role.get("stand_in") if not held else None
    if standing:
        standing = {
            **standing,
            "answers_to": sorted(
                {
                    load_seat(d, x)["accountable_person"]
                    for x in standing.get("seats", [])
                    if os.path.exists(seat_path(d, x))
                }
            ),
        }
    out = {
        "role": a.role,
        "purpose": pack["purpose"],
        "held_by": held,
        "seats": seat_ids,
        "stand_in": standing,
        "approved_by": approved if as_signed else None,
        "changed_since_approved": bool(approved) and not as_signed,
        "decisions_a_person_keeps": pack["decisions"]["owns"],
        "routines": [
            {
                **r,
                "seat": levels.get(r["category"], (None, None))[0],
                "level": levels.get(r["category"], (None, None))[1],
            }
            for r in pack["routines"]
        ],
        "skills": pack.get("skills", []),
        "guidance": pack["guidance"],
    }
    if a.json:
        print(json.dumps(out, indent=2))
        return
    lv = ["Observer", "Junior", "Senior", "Principal"]
    print(f"{a.role}: {pack['purpose']}")
    print("Held by: " + (", ".join(held) or "no person"))
    if out["stand_in"]:
        s_in = out["stand_in"]
        print(
            f"Standing in: {', '.join(s_in['seats'])}, answering to {' and '.join(s_in['answers_to'])}, "
            f"since {s_in.get('since', '')}"
        )
    state = f"approved by {approved}" if as_signed else "not yet approved"
    print("Pack " + (f"changed since {approved} approved it" if out["changed_since_approved"] else state))
    print("Decisions a person keeps: " + ("; ".join(out["decisions_a_person_keeps"]) or "none listed"))
    print("Routines")
    for r in out["routines"]:
        when = r["when"].get("cadence", "") + (f", {r['when']['day']}" if r["when"].get("day") else "")
        who = f"{r['seat']} at level {r['level']} ({lv[r['level']]})" if r["seat"] else "no seat"
        print(f"  {r['id']:<18} {when:<22} {r['category']:<24} {who}")
        if r.get("uses"):
            print(f"      uses: {', '.join(r['uses'])}")
        if r.get("follows"):
            print(f"      starts from: {', '.join(r['follows'])}")
    print("Skills")
    for k in out["skills"]:
        size = k.get("model") or {}
        sized = f"  [{size.get('tier', '')} model, {size.get('effort', '')} effort]" if size else ""
        proved = f"  [last proved on {k['tested_on']}]" if k.get("tested_on") else ""
        print(f"  {k['id']}: {k['does']}{sized}{proved}")
        for n, step in enumerate(k.get("steps", []), 1):
            print(f"      {n}. {step}")
    print(f"Guidance: {len(out['guidance'])} lesson(s) accepted into this role")


def cmd_waive(a):
    """spec §8: a person working alone cannot supply a second approver. They name
    one outside person who is told of each promotion, and record that the second
    approval is waived. The waiver lapses as soon as a second person is listed."""
    d = a.dir
    person(d, a.by, "record a waiver")
    path = os.path.join(d, "roles", "role-map.json")
    rm = load(path)
    if len(rm["people"]) != 1:
        fail("the waiver is only for a business with one listed person. Use the second person as approver")
    if not a.outside_person or not a.reason:
        fail("name the --outside-person who is told of each promotion, and give a --reason")
    rm["outside_person"] = a.outside_person
    rm["second_approval_waived"] = {"by": a.by, "on": today().isoformat(), "reason": a.reason}
    save(path, rm)
    e = append(d, "second_approval_waived", by=a.by, outside_person=a.outside_person, reason=a.reason)
    print(f"{e['id']}: second approval waived. {a.outside_person} is to be told of every promotion.")


def cmd_retire(a):
    """Remove a role the business does not have, with its seats. Files move to
    retired/ and the record keeps what happened; nothing is deleted."""
    d = a.dir
    person(d, a.by, "retire a role")
    path = os.path.join(d, "roles", "role-map.json")
    rm = load(path)
    if a.role not in {r["id"] for r in rm["roles"]}:
        fail("no such role")
    rm["roles"] = [r for r in rm["roles"] if r["id"] != a.role]
    gone = [s["id"] for s in seats(d) if s["role"] == a.role]
    for r in rm["roles"]:
        r["held_by"] = [h for h in r["held_by"] if h not in gone]
    os.makedirs(os.path.join(d, "retired"), exist_ok=True)
    stamp = now().strftime("%Y%m%dT%H%M%S")
    moves = [(os.path.join(d, "roles", a.role + ".json"), f"role-{a.role}")]
    moves += [(seat_path(d, s), f"seat-{s}") for s in gone]
    for src, name in moves:
        if os.path.exists(src):
            os.rename(src, os.path.join(d, "retired", f"{name}.{stamp}.json"))
    bnd = load(os.path.join(d, "BOUNDARIES.json"))
    had = [s for s in gone if bnd["workspaces"].pop(s, None)]
    if had:
        reopened(bnd, "BOUNDARIES.json", "a retired seat's workspace was removed")
    save(os.path.join(d, "BOUNDARIES.json"), bnd)
    save(path, rm)
    rec = read_record(d)
    for item in pending(rec):
        if item["seat"] in gone:
            append(d, "superseded", ref=item["id"], seat=item["seat"], note="the seat was retired")
    for item in open_asks(rec):
        if item["seat"] in gone:
            append(
                d, "answer", ref=item["id"], seat=item["seat"], by=a.by, answer="closed: the seat was retired"
            )
    e = append(d, "role_retired", role=a.role, seats=gone, by=a.by, reason=a.reason)
    print(
        f"{e['id']}: retired role {a.role} and seats {gone}. Evaluation sets are kept in case another "
        "role takes the work"
    )


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd("people", cmd_people, "add a person to the role map")
    p.add_argument("--name")
    p.add_argument("--remove")
    p.add_argument(
        "--successor",
        help="with --remove: the person who takes over their seats, reports and evaluation sets",
    )
    p.add_argument("--by")
    p.add_argument("--role", help="with --name: the role this person takes up")
    p.add_argument("--title", help="with --name: the title the business gives this person, for example CEO")
    p.add_argument("--approval-cap", type=int, default=DEFAULT_POLICY["default_approval_cap"])
    p = cmd("briefcase", cmd_briefcase, "a role's routines, skills and decisions, and who carries it")
    p.add_argument("--role", required=True)
    p.add_argument("--json", action="store_true")
    p.add_argument("--suggest", action="store_true", help="skills on offer that the role does not hold")
    p.add_argument("--add", help="add a skill from those on offer; the pack then waits for approval")
    p.add_argument("--by")
    p = cmd(
        "waive-second-approval",
        cmd_waive,
        "for a one-person business: record that the second approval is waived",
    )
    for f in ("by", "outside-person", "reason"):
        p.add_argument("--" + f)
    p = cmd(
        "owns",
        cmd_register_list,
        "what the business depends on and who answers for each: list, add, change, remove",
    )
    p.add_argument("action", choices=["list", "add", "change", "remove"])
    p.add_argument("--touches", help="what it touches, in plain words")
    p.add_argument(
        "--outside",
        type=lambda x: x.strip().lower(),
        choices=["yes", "no"],
        help="whether it reaches outside the business",
    )
    p.add_argument("--seat", dest="seats", action="append", help="a seat that may use it; once for each")
    p.add_argument("--kind", choices=list(REGISTER_KINDS))
    for f in ("id", "name", "owner", "line", "review-by", "note", "by"):
        p.add_argument("--" + f)
    p = cmd("seat", cmd_seat, "add a seat for a role, at Level 0")
    p.add_argument("--role", required=True)
    p.add_argument("--category", action="append", required=True)
    p.add_argument("--by", required=True)
    for f in ("id", "accountable", "purpose", "provider", "model", "model-version", "counter-measure"):
        p.add_argument("--" + f)
    p.add_argument("--tier", choices=["small", "mid", "capable"])
    p.add_argument("--external", action="store_true")
    p.add_argument("--money", action="store_true")
    p.add_argument("--outcome-days", type=int)
    p = cmd("retire", cmd_retire, "remove a role the business does not have, with its seats (files are kept)")
    p.add_argument("--role", required=True)
    p.add_argument("--by", required=True)
    p.add_argument("--reason")
    p = cmd("register", cmd_register, "enter a hand-made seat file into the record, at Level 0 or 1")
    p.add_argument("--seat", required=True)
    p.add_argument("--by", required=True)
    p.add_argument("--reason")
