# SPDX-License-Identifier: Apache-2.0
"""Starting a business folder, and loading the packs that describe a line of business."""

import glob
import os
import re

from .base import (
    DEFAULT_POLICY,
    FORBIDDEN_KINDS,
    KIT,
    SPEC_VERSION,
    clean,
    fail,
    load,
    load_seat,
    now,
    reopened,
    save,
    seat_path,
    seats,
    today,
)
from .extend import API, KIND, LAYERS
from .record import append, business_id, read_record, record_path, recorded_levels
from .schemas import validate_file


def cmd_init(a):
    d = a.dir
    if not d.strip():
        fail("give the folder to create")
    if not a.owner:
        fail("--owner is required: a business has a named person who answers for it from the start")
    if os.path.exists(d) and os.listdir(d):
        fail(f"{d} is not empty")
    if a.lite and a.domain:
        fail("choose one: --lite starts with one role and one seat, --domain loads a whole line of business")
    chosen = [(ref, load_pack(ref)) for ref in a.domain or []]  # read first: a bad pack leaves no folder
    started = today().isoformat()
    blank = {"approved_by": "", "approved_on": ""}
    for sub in (
        "roles",
        "seats",
        "evaluations",
        "record",
        "workspace",
        "carry-forward",
        "entry",
        "to-engineering",
        "actions",
    ):
        os.makedirs(os.path.join(d, sub))
    open(record_path(d), "w").close()
    mark = {
        "apiVersion": API,
        "kind": KIND,
        "specification": SPEC_VERSION,
        "created": started,
        "modules": [m.LAYER for m in LAYERS],
    }
    if a.foundation:
        mark["stage"] = "foundation"  # a business still being formed (spec §14.2)
    save(os.path.join(d, "bdlc.json"), mark)
    save(
        os.path.join(d, "COMPASS.json"),
        {
            "version": 1,
            "why_we_exist": {"class": "core", "text": ""},
            "who_we_serve_best": {"class": "core", "traits": [], "needs": []},
            "what_we_offer": {"class": "evolving", "offers": []},
            "what_we_will_not_do": {"class": "core", "items": []},
            "where_we_are_heading": {"class": "evolving", "bets": []},
            "how_we_know": {"class": "evolving", "money_measure": "", "trust_measure": ""},
            "approval": dict(blank),
        },
    )
    save(
        os.path.join(d, "BOUNDARIES.json"),
        {
            # Held-back cases are never shown to a seat (spec §7), so no seat opens the sets.
            "closed": ["evaluations/"],
            "approved_record": ["COMPASS.json", "PRIORITIES.json", "roles/", "evaluations/"],
            "workspaces": {},
            "other_parties": [],
            "enforced_outside_agent": {"enforced": False, "mechanism": "", "attested_by": ""},
            "approval": dict(blank),
        },
    )
    save(
        os.path.join(d, "PRIORITIES.json"),
        {
            "mode": "tiered",
            "week_of": started,
            "reviewed_by": "",
            "reviewed_on": "",
            "runway_band": "steady",
            "scoreboard": {"money": None, "trust": None, "hours": None},
            "items": [],
        },
    )
    save(
        os.path.join(d, "roles", "role-map.json"),
        {"decider": "", "outside_person": "", "people": [], "roles": []},
    )
    save(os.path.join(d, "policy.json"), {})
    with open(os.path.join(d, "MAP.md"), "w") as f:
        f.write(
            f"# Map: {a.name}\n\nRead in this order.\n\n"
            "1. `MAP.md` (this file)\n2. `BOUNDARIES.json`: what may be read and written. Wins over everything below\n"
            "3. `COMPASS.json`: purpose, who we serve, what we will not do\n4. `PRIORITIES.json`: the current list\n"
            "5. `WORKING-KNOWLEDGE.md`: facts and corrections\n6. `roles/`: the role map and one pack "
            "per role, with routines\n"
            "7. `seats/`: one file per agent seat\n8. `evaluations/`: one set per task category\n\n"
            "The decision record is `record/decisions.jsonl`. Seats write drafts under `workspace/`.\n"
        )
    with open(os.path.join(d, "WORKING-KNOWLEDGE.md"), "w") as f:
        f.write(
            "# Working knowledge\n\nDurable facts and corrections. Append only. Each line: date, fact, "
            "source, approver.\n"
        )
    core = load(os.path.join(KIT, "domains", "core.json"))
    onto = {
        "vocabularies": core["vocabularies"],
        "industry": {},
        "kinds": [dict(k, status="preloaded") for k in core["kinds"]],
    }
    save(os.path.join(d, "ONTOLOGY.json"), onto)
    append(d, "init", name=a.name, packs=a.domain or [])
    if a.foundation:
        append(d, "stage_entered", stage="foundation", by=a.owner or "init")
    if a.domain:
        if not a.owner:
            fail("--owner is required with --domain: every seat needs a named accountable person")
        if not a.no_common:
            # A pack that brings a role of its own under a name `common` also uses is the one asked for.
            own = {r["id"] for _, pack in chosen for r in pack["roles"]}
            common = load_pack("common")
            chosen.insert(
                0, ("common", dict(common, roles=[r for r in common["roles"] if r["id"] not in own]))
            )
        for ref, pack in chosen:
            apply_pack(d, pack, a.owner, "init")
            if not shipped(ref):
                keep_pack(d, pack)
    elif a.lite:
        if not a.owner:
            fail("--owner is required: every seat needs a named accountable person")
        # The smallest start: one role, one seat, one kind of task that touches no client.
        common = load_pack("common")
        lead = next(r for r in common["roles"] if r["id"] == "leadership")
        lead = dict(lead, routines=[r for r in lead["routines"] if r["category"] == "weekly-review-prep"])
        apply_pack(
            d,
            {
                "pack": "lite",
                "layer": "common",
                "roles": [lead],
                "kinds": [],
                "extends": [],
                "categories": {"weekly-review-prep": common["categories"]["weekly-review-prep"]},
            },
            a.owner,
            "init",
        )
    if a.owner:  # with or without a pack, the owner is a listed person and decides
        path = os.path.join(d, "roles", "role-map.json")
        rm = load(path)
        if a.owner not in {p["name"] for p in rm["people"]}:
            rm["people"].append({"name": a.owner, "approval_cap": DEFAULT_POLICY["default_approval_cap"]})
        rm["decider"] = rm.get("decider") or a.owner
        save(path, rm)
    n_roles = len(load(os.path.join(d, "roles", "role-map.json"))["roles"])
    n_seats, n_sets = len(seats(d)), len(glob.glob(os.path.join(d, "evaluations", "*.json")))
    print(
        f"Created {a.name} in {d}: {n_roles} role{'s' if n_roles != 1 else ''}, {n_seats} agent "
        f"seat{'s' if n_seats != 1 else ''}, "
        f"{n_sets} kind{'s' if n_sets != 1 else ''} of task. Every seat starts as an Observer."
    )
    print("Nothing is approved yet." + (f" {a.owner} answers for all of it." if a.owner else ""))
    print(
        "This week: 1) write the Compass (`compass`, about two hours)  2) rank this week's work  3) "
        "tell your team (templates/staff-statement.md)"
    )
    print(f"Then: `bdlc.py conformance {d}` shows where you stand.")


def shipped(ref):
    """Whether a pack is named as one of the kit's own, and not given as a file."""
    return not os.path.exists(ref) and os.path.exists(os.path.join(KIT, "domains", ref + ".json"))


def kept_packs(d):
    """The packs this business loaded from a file of its own, by name. A copy of each is kept in the
    folder under packs/, so the pack can be named later wherever the file it came from has gone."""
    found = {}
    for p in sorted(glob.glob(os.path.join(d, "packs", "*.json"))) if d else []:
        try:
            pack = load(p)
        except ValueError:
            continue
        if isinstance(pack, dict) and isinstance(pack.get("pack"), str):
            found.setdefault(pack["pack"], p)
    return found


def keep_pack(d, pack):
    """Keep a copy of a pack given as a file, as it was when it was loaded."""
    kept = kept_packs(d)
    slug = re.sub(r"[^A-Za-z0-9._-]+", "-", pack["pack"]).strip(".-") or "pack"
    path, n = os.path.join(d, "packs", slug + ".json"), 1
    while os.path.exists(path) and path != kept.get(pack["pack"]):
        n += 1
        path = os.path.join(d, "packs", f"{slug}-{n}.json")
    save(kept.get(pack["pack"], path), pack)


PACK_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")


def pack_name_refused(name, what="the pack's name"):
    """Refuse a pack name a business could not later use or keep. The rule: 1 to 64 characters, letters
    and digits of the English alphabet, dots, dashes and underscores, starting with a letter or digit,
    and not the name of a pack shipped with the kit, in any case."""
    if not isinstance(name, str) or not PACK_NAME.fullmatch(name):
        fail(
            f"{what} '{clean(str(name), 60)}' is not allowed. Use 1 to 64 characters: letters a to z and "
            "digits, with dots, dashes or underscores inside, starting with a letter or digit"
        )
    taken = {os.path.basename(x)[:-5].lower() for x in glob.glob(os.path.join(KIT, "domains", "*.json"))}
    if name.lower() in taken:
        fail(f"{what} '{name}' is the name of a pack shipped with the kit. Give the pack a name of its own")


def load_pack(ref, d=None):
    """A pack is one JSON file: roles, routines, task categories and kinds for one
    layer of a business. Name a pack shipped with the kit, give the path to
    your own file, or name a pack this business loaded from a file before. Packs
    stack: `common` first, then one line pack per line of business."""
    path = ref if os.path.exists(ref) else os.path.join(KIT, "domains", ref + ".json")
    if not os.path.exists(path):
        path = kept_packs(d).get(ref, path)
    if not os.path.exists(path):
        have = sorted(
            os.path.basename(x)[:-5]
            for x in glob.glob(os.path.join(KIT, "domains", "*.json"))
            if "core" not in x
        )
        mine = sorted(kept_packs(d))
        fail(
            f"no such pack '{ref}'. Shipped packs: "
            + ", ".join(have)
            + (". Packs this business loaded from a file: " + ", ".join(mine) if mine else "")
            + ". Or give the path to a pack file"
        )
    errs = []
    pack = validate_file(path, "pack", errs)
    if errs:
        fail("that pack is not valid:\n  " + "\n  ".join(errs))
    homes = [os.path.join(KIT, "domains")] + ([os.path.join(d, "packs")] if d else [])
    if os.path.dirname(os.path.realpath(path)) not in map(
        os.path.realpath, homes
    ):  # the kit's own, or kept here
        pack_name_refused(pack["pack"])
    return pack


def seat_actions(categories, info):
    acts = []
    for c in categories:
        acts.append(
            {
                "name": "draft-" + c,
                "description": f"Write a draft for {c} into the seat's workspace",
                "category": c,
                "reach": "internal",
                "reversible": True,
                "in_coverage": False,
                "stakes": 2,
            }
        )
        if info[c]["external"]:
            acts.append(
                {
                    "name": "send-" + c,
                    "description": f"Send one {c} item to one existing client or contact",
                    "category": c,
                    "reach": "one_party",
                    "reversible": False,
                    "correctable": False,
                    "in_coverage": False,
                    "stakes": 5,
                }
            )
    return acts


ACTIONS_NOTE = (
    "What this seat may ask to do. A person writes and changes these entries. The seat names an action; it "
    "never supplies reach, stakes or coverage. Set in_coverage to true only for kinds of case the evaluation "
    "set has tested, and correctable only where spec §8 holds."
)


def new_category(c, info, stamp):
    return {
        "level": 0,
        "since": stamp,
        "count_from": stamp,
        "evaluation_set": c,
        "external": info["external"],
        "money": info["money"],
        "outcome_period_days": info["outcome_period_days"],
        "cooldown_until": None,
        "demoted_at_set_version": None,
        "counter_measure": {
            "name": info["counter_measure"],
            "baseline": None,
            "margin": 0,
            "lower_is_better": True,
        },
    }


def new_set(c, info, owner, here):
    """An evaluation set for a kind of task as a pack describes it: the standard, the fixed checks and
    what must never fail. It has no cases. Those come from this business's own work."""
    return {
        "category": c,
        "business": here,
        "owner": owner,
        "version": "0.1",
        "standard": info.get("standard", ""),
        "fixed_rule_checks": [{"check": x, "source_of_truth": ""} for x in info["fixed_rule_checks"]],
        "must_never_fail": [
            {"error": x, "why": ""} if isinstance(x, str) else {"error": x["error"], "why": x.get("why", "")}
            for x in info["must_never_fail"]
        ],
        "cases": [],
        "pass_mark": info.get("pass_mark", 0.9),
        "outside_coverage": list(info.get("outside_coverage", [])),
        **({"case_kinds": info["case_kinds"]} if info.get("case_kinds") else {}),
    }


def routine_entry(x):
    return {
        "id": x["id"],
        "category": x["category"],
        "token_budget": x["token_budget"],
        "playbook": x.get("playbook", ""),
        "uses": x.get("uses", []),
        "on_failure": x.get("on_failure", ""),
        **({"follows": x["follows"]} if x.get("follows") else {}),
        "when": {k: x[k] for k in ("cadence", "day", "event") if k in x},
    }


def new_role_pack(r, owner, here):
    """A role pack for a role as a pack describes it. It arrives unapproved and with no guidance:
    guidance is what this business's own people teach."""
    return {
        "role": r["id"],
        "business": here,
        "accountable_person": owner,
        "purpose": r["purpose"],
        "decisions": {
            "owns": r["owns"],
            "proposes": r.get("proposes", []),
            "hands_up": r.get("hands_up", []),
        },
        "routines": [routine_entry(x) for x in r["routines"]],
        "skills": r.get("skills", []),
        "guidance": [],
        "reads": [],
        "keeps_true": r.get("keeps_true", []),
        "handoffs": {"receives": r.get("receives", []), "passes": r.get("passes", [])},
        "measure": r["measure"],
        "counter_measure": r["counter_measure"],
        "approval": {"approved_by": "", "approved_on": ""},
    }


def add_line(d, pack):
    """Declare the line of business a line pack describes, where the business does not have it yet."""
    name = pack["pack"]
    lp = os.path.join(d, "lines.json")
    lines = (
        load(lp)
        if os.path.exists(lp)
        else {
            "note": "One entry per line of business. Each line states its own "
            "binding constraint and its own money and trust measures.",
            "lines": [],
        }
    )
    if name not in {x["id"] for x in lines["lines"]}:
        lines["lines"].append(
            {
                "id": name,
                "pack": name,
                "title": pack.get("title", name),
                "industry": pack.get("industry", {}),
                **pack.get("line", {}),
                "capacity_share": None,
            }
        )
        save(lp, lines)


def apply_pack(d, pack, owner, by):
    """Lay one pack onto a business folder. Nothing that exists is overwritten: a
    pack only adds what is missing, so it can be applied to a new folder or to a
    running business. Everything it adds arrives unapproved and at Level 0."""
    stamp = now().isoformat()
    name = pack["pack"]
    onto = load(os.path.join(d, "ONTOLOGY.json"))
    have = {k["kind"] for k in onto["kinds"]}
    onto["kinds"] += [
        dict(k, status="preloaded", pack=name) for k in pack.get("kinds", []) if k["kind"] not in have
    ]
    onto.setdefault("packs", [])
    if name not in onto["packs"]:
        onto["packs"].append(name)
    save(os.path.join(d, "ONTOLOGY.json"), onto)
    if pack.get("layer") == "line":
        add_line(d, pack)
    rm_path = os.path.join(d, "roles", "role-map.json")
    rm = load(rm_path)
    if owner not in {p["name"] for p in rm["people"]}:
        rm["people"].append({"name": owner, "approval_cap": DEFAULT_POLICY["default_approval_cap"]})
    rm["decider"] = rm.get("decider") or owner
    info = dict(pack.get("categories", {}))
    bnd = load(os.path.join(d, "BOUNDARIES.json"))
    added = {"roles": [], "categories": []}
    left = []  # roles the business already has, which a pack never overwrites
    here = business_id(d)
    levels = recorded_levels(read_record(d))

    def ensure_eval(c):
        path = os.path.join(d, "evaluations", c + ".json")
        if not os.path.exists(path):
            save(path, new_set(c, info[c], owner, here))

    def ensure_seat(role_id, function, routines):
        sid = role_id + "-seat"
        cats = [x["category"] for x in routines if x["category"] in info]
        path = seat_path(d, sid)
        if os.path.exists(path):
            seat = load_seat(d, sid)
        else:
            seat = {
                "id": sid,
                "role": role_id,
                "accountable_person": owner,
                "purpose": f"Do the routine share of the {function.lower()} role and draft the rest.",
                "stopped": False,
                "model": {"provider": "", "name": "", "version": "", "tier": "mid"},
                "limits": {"tokens_per_run": 40000, "tokens_per_week": 400000, "spend_per_week": 25.0},
                "may_read": [],
                "may_never": sorted(FORBIDDEN_KINDS),
                "categories": {},
            }
            bnd["workspaces"][sid] = f"workspace/{sid}/"
            reopened(bnd, "BOUNDARIES.json", "a seat's workspace was added")
            os.makedirs(os.path.join(d, "workspace", sid), exist_ok=True)
        new = [c for c in cats if c not in seat["categories"]]
        for c in new:
            seat["categories"][c] = new_category(c, info[c], stamp)
            ensure_eval(c)
        save(path, seat)
        ap = os.path.join(d, "actions", sid + ".json")
        acts = load(ap) if os.path.exists(ap) else {"note": ACTIONS_NOTE, "actions": []}
        names = {x["name"] for x in acts["actions"]}
        # A pack may carry entries of its own for a role. Each arrives with its reach and stakes as the
        # pack states them and outside coverage, because coverage is what this business's own set tested.
        for x in [
            dict(x, in_coverage=False) for x in pack.get("actions", {}).get(role_id, [])
        ] + seat_actions(new, info):
            if x["name"] not in names and x["category"] in new:
                acts["actions"].append(x)
                names.add(x["name"])
        save(ap, acts)
        fresh = {c: 0 for c in new if (sid, c) not in levels}
        if fresh:
            append(
                d,
                "seat_registered",
                seat=sid,
                levels=fresh,
                limits=seat["limits"],
                by="pack:" + name,
                note="added by a pack at Level 0; a registration and not a person's approval",
            )
        added["categories"] += [c for c in new if c not in added["categories"]]
        return sid

    for r in pack.get("roles", []):
        rp = os.path.join(d, "roles", r["id"] + ".json")
        if r["id"] not in {x["id"] for x in rm["roles"]}:
            rm["roles"].append(
                {
                    "id": r["id"],
                    "function": r["function"],
                    "held_by": [owner, r["id"] + "-seat"],
                    "reports_to": owner,
                    "line": name if pack.get("layer") == "line" and r.get("layer") != "common" else None,
                    "occupation": {"onet_soc": r.get("onet", "")},
                    "process": {"apqc_pcf": r.get("pcf", "")},
                }
            )
            added["roles"].append(r["id"])
        else:
            left.append(r["id"])
        if not os.path.exists(rp):
            save(rp, new_role_pack(r, owner, here))
        ensure_seat(r["id"], r["function"], r["routines"])
    for e in pack.get("extends", []):  # a line pack may give an existing role further routines
        rp = os.path.join(d, "roles", e["role"] + ".json")
        if not os.path.exists(rp):
            continue
        rolep = load(rp)
        got = {x["id"] for x in rolep["routines"]}
        extra = [routine_entry(x) for x in e["routines"] if x["id"] not in got]
        if extra:
            rolep["routines"] += extra
            rolep["approval"] = {
                "approved_by": "",
                "approved_on": "",
            }  # changed, so it waits for approval again
            save(rp, rolep)
        fn = next((x.get("function", e["role"]) for x in rm["roles"] if x["id"] == e["role"]), e["role"])
        ensure_seat(e["role"], fn, e["routines"])
    save(rm_path, rm)
    save(os.path.join(d, "BOUNDARIES.json"), bnd)
    append(d, "pack_applied", pack=name, by=by, added=added)
    return dict(added, left=left)


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd("init", cmd_init, "create a business folder from nothing")
    p.add_argument("--name", default="My business")
    p.add_argument(
        "--domain",
        action="append",
        help="a line pack to load, by name or by path to your own pack file. "
        "Repeat for a business with more than one line, for example --domain software-subscription "
        "--domain professional-services",
    )
    p.add_argument("--no-common", action="store_true", help="do not load the roles every business has")
    p.add_argument(
        "--foundation",
        action="store_true",
        help="for a business still being formed: start at Stage 0, where the work is the Compass, "
        "the founders, formation and the first paying customer",
    )
    p.add_argument(
        "--lite",
        action="store_true",
        help="the smallest start: one role, one seat, one kind of task. Add more "
        "later with `pack` and `seat`",
    )
    p.add_argument("--owner", help="the named person accountable until roles are assigned")
