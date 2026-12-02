# SPDX-License-Identifier: Apache-2.0
"""Who and what the business has: seats, people, roles, and the things it depends on and who answers for each."""

import glob
import os
import re

from .base import (
    DEFAULT_POLICY,
    FORBIDDEN_KINDS,
    fail,
    load,
    now,
    people,
    person,
    save,
    seat_path,
    seats,
    today,
    ts,
)
from .gate import open_asks
from .packs import ACTIONS_NOTE, apply_pack, new_category, seat_actions
from .record import append, pending, read_record, recorded_levels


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
    save(os.path.join(d, "BOUNDARIES.json"), bnd)
    for r in rm["roles"]:
        if r["id"] == a.role and sid not in r["held_by"]:
            r["held_by"].append(sid)
    save(os.path.join(d, "roles", "role-map.json"), rm)
    e = append(d, "seat_registered", seat=sid, levels={c: 0 for c in a.category}, by=a.by)
    print(f"{e['id']}: added {sid} at Level 0 in {', '.join(a.category)}")


def cmd_register(a):
    """Enter a seat file into the record. A seat starts at Level 0 or 1 in every
    category, and a higher start is rejected (spec §8)."""
    d = a.dir
    person(d, a.by, "register a seat")
    seat = load(seat_path(d, a.seat))
    have = recorded_levels(read_record(d))
    new = {c: v["level"] for c, v in seat["categories"].items() if (a.seat, c) not in have}
    if not new:
        fail("nothing to register: every category of this seat is already in the record")
    if any(v > 1 for v in new.values()):
        fail("a seat must start at Level 0 or 1 in every category")
    if any(v == 1 for v in new.values()) and not a.reason:
        fail("starting a seat at Level 1 skips the Observer period. Give --reason; it is recorded")
    e = append(d, "seat_registered", seat=a.seat, levels=new, by=a.by, reason=a.reason)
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
            if moved and (doc.get("approval") or {}).get("approved_by"):
                # The kit changed an approved document, so it waits for a person's approval again.
                doc["approval"] = {"approved_by": "", "approved_on": ""}
                print(f"{fn}: what {old} owned passed to {new}, so it waits for approval again (`sign`)")
            if moved:
                save(path, doc)


def register_flags(d):
    path = os.path.join(d, "REGISTER.json")
    if not os.path.exists(path):
        return []
    return [
        f"REGISTER {x['kind']} {x['id']}: its review date {x['review_by'][:10]} has passed. {x['owner']} reviews it"
        for x in load(path)["entries"]
        if x.get("review_by") and ts(x["review_by"]) < now()
    ]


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
    else:
        if not any(x["id"] == a.id for x in doc["entries"]):
            fail("no such entry")
        doc["entries"] = [x for x in doc["entries"] if x["id"] != a.id]
    save(path, doc)
    print(
        append(d, "register_changed", action=a.action, entry=a.id, kind=a.kind, owner=a.owner, by=a.by)["id"]
        + f": {a.action} {a.id}"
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
        person(d, a.by, "remove a person")
        if a.remove not in names:
            fail("that person is not listed")
        if a.successor and (a.successor not in names or a.successor == a.remove):
            fail("--successor must be another listed person")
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
        for r in rm["roles"]:
            r["held_by"] = [h for h in r["held_by"] if h != a.remove]
            if r["reports_to"] == a.remove:
                r["reports_to"] = a.successor or ""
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
        print(
            f"{e['id']}: removed {a.remove}. Their unspent approvals no longer count. "
            f"Seats moved to {a.successor}: {moved or 'none'}. Seats stopped: {stopped or 'none'}."
        )
        return
    if not a.name:
        fail("give --name to add a person, or --remove")
    if rm["people"]:
        person(d, a.by, "add a person")
    if a.name in names:
        fail("that person is already listed")
    rm["people"].append({"name": a.name, "approval_cap": a.approval_cap})
    save(path, rm)
    e = append(d, "person_added", name=a.name, by=a.by)
    print(f"{e['id']}: added {a.name}")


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
    for s in gone:
        bnd["workspaces"].pop(s, None)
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
    p.add_argument("--approval-cap", type=int, default=DEFAULT_POLICY["default_approval_cap"])
    p = cmd(
        "waive-second-approval",
        cmd_waive,
        "for a one-person business: record that the second approval is waived",
    )
    for f in ("by", "outside-person", "reason"):
        p.add_argument("--" + f)
    p = cmd(
        "owns", cmd_register_list, "what the business depends on and who answers for each: list, add, remove"
    )
    p.add_argument("action", choices=["list", "add", "remove"])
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
