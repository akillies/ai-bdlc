# SPDX-License-Identifier: Apache-2.0
"""`wiring`: whether each thing a business wrote into its folder reaches anything.

`validate` checks each file against its schema and some references one at a time. This reads across the
files and lists what is declared and cannot be reached, or reaches nothing. It writes nothing. A fault
makes it exit 1, so it can run in a pipeline; a notice does not."""

import datetime as dt
import glob
import json
import os
import re
import sys

from .base import FORBIDDEN_KINDS, clean, fail, load, now, ts, wrong_seat_file
from .checks import near
from .deskfields import DeskRefusal
from .desktools import desk_harness
from .record import read_record
from .rights import FILE as RIGHTS_FILE
from .rights import decider_for
from .selectors import as_text, unprintable_selectors
from .zones import (
    READ_TOOLS,
    WRITE_TOOLS,
    catalogue_fault,
    nonprinting,
    personal_kinds,
    plain_name,
    tool_names,
)

# Fields a folder may carry that the kit stores and no command reads or acts on yet, as (file pattern, where in
# the file, field). Each was checked against the source by searching for a use. A field that is read only to be
# carried into `export` is listed with that said.
UNREAD_FIELDS = (
    ("policy.json", "", "portfolio_pass_fraction"),
    ("PLAN.json", "", "research_floor"),
    ("PLAN.json", "", "drift_margin"),
    ("ONTOLOGY.json", "kinds", "match"),
    ("ONTOLOGY.json", "kinds", "relates"),
    ("roles/*.json", "", "reads"),
    ("roles/*.json", "", "keeps_true"),
    ("roles/*.json", "handoffs", "passes"),
)


def _read(path):
    """A file's contents, or None where it is missing or not in its own form (`validate` reports that)."""
    try:
        return load(path) if os.path.lexists(path) else None
    except (ValueError, OSError):
        return None


def _item(kind, file, entry, text):
    return {"kind": kind, "file": file, "entry": entry, "message": f"{file}: {text}"}


def _is_path(text):
    return "/" in text or bool(re.fullmatch(r"\S*\.[A-Za-z0-9]{1,5}", text))


def _names_of(actions):
    """Every name the gate compares a `may_never` entry with, for one seat's catalogue."""
    out = {plain_name(k) for k in FORBIDDEN_KINDS}
    for x in actions:
        for v in (x.get("name"), x.get("kind")):
            if isinstance(v, str):
                out.add(plain_name(v))
        out |= {plain_name(t) for t in tool_names(x.get("tool"))}
    return out


def _catalogues(d, ids):
    out = {}
    for sid in ids:
        doc = _read(os.path.join(d, "actions", sid + ".json"))
        listed = doc.get("actions") if isinstance(doc, dict) else None
        out[sid] = (
            [x for x in listed if isinstance(x, dict) and isinstance(x.get("name"), str)]
            if isinstance(listed, list)
            else []
        )
    return out


def _people(d):
    rm = _read(os.path.join(d, "roles", "role-map.json"))
    ppl = rm.get("people") if isinstance(rm, dict) else None
    return rm, {p["name"] for p in ppl or [] if isinstance(p, dict) and isinstance(p.get("name"), str)}


def _tool_faults(d, sid, actions, out):
    wired = {}
    try:
        if actions:
            wired = desk_harness(d, sid)["bound"]
    except DeskRefusal as e:
        out.append(
            _item("harness-refused", f"actions/{sid}.json", sid, f"`harness` cannot write for '{sid}': {e}")
        )
        return
    except (
        OSError,
        ValueError,
    ) as e:  # a governed file it needs cannot be read; `_unreadable` names the file
        out.append(
            _item(
                "harness-refused",
                f"actions/{sid}.json",
                sid,
                f"`harness` cannot write for '{sid}' while a file it reads cannot be read ({clean(e, 120)})",
            )
        )
        return
    for x in actions:
        tool = x.get("tool")
        if isinstance(tool, str) and x["name"] not in wired:
            out.append(
                _item(
                    "tool-unreached",
                    f"actions/{sid}.json",
                    x["name"],
                    f"the action '{x['name']}' names the tool '{tool}', which no register entry and no hook-map "
                    "rule `harness` would write reaches. Enter the tool's server in the register with this seat "
                    "named, or change the tool",
                )
            )


def _never_faults(d, seat, actions, out):
    sid, names = seat["id"], _names_of(actions)
    known = [v for x in actions for v in (x.get("name"), x.get("kind")) if isinstance(v, str)]
    known += [t for x in actions for t in tool_names(x.get("tool"))]
    for e in seat.get("may_never") or []:
        if not isinstance(e, str) or plain_name(e) in names or _is_path(e):
            continue
        close = near(e, known)
        hint = f" These are close and do not match it: {', '.join(close[:6])}." if close else ""
        out.append(
            _item(
                "may-never-matches-nothing",
                f"seats/{sid}.json",
                e,
                f"may_never '{e}' matches no action, kind or tool name of the seat's catalogue and is not a "
                f"path, so the gate never refuses anything for it.{hint} Use an exact name",
            )
        )


def _closed_notices(d, out):
    doc = _read(os.path.join(d, "BOUNDARIES.json"))
    for c in (doc or {}).get("closed") or []:
        if isinstance(c, str) and not (os.path.exists(os.path.join(d, c)) or glob.glob(os.path.join(d, c))):
            out.append(
                _item(
                    "closed-path-missing",
                    "BOUNDARIES.json",
                    c,
                    f"closed location '{c}' does not exist. It closes nothing until something is made there",
                )
            )


def _hook_faults(d, stated, tools, out):
    """A hook map kept in the folder: each rule bound to an action names one the catalogues have,
    with the same selector. `stated` holds each action's name and the selectors catalogues give it."""
    for path in sorted(glob.glob(os.path.join(d, "*hook-map.json"))):
        rules = (_read(path) or {}).get("rules")
        for r in rules if isinstance(rules, list) else []:
            if not isinstance(r, dict):
                continue
            name, label = r.get("action"), os.path.basename(path)
            if isinstance(name, str) and name not in stated:
                out.append(
                    _item(
                        "hook-rule-matches-nothing",
                        label,
                        name,
                        f"a rule is bound to the action '{name}', which no seat's catalogue has. Write the "
                        "map again with `harness`",
                    )
                )
            elif isinstance(name, str) and as_text(r.get("select")) not in stated[name]:
                out.append(
                    _item(
                        "hook-rule-behind-catalogue",
                        label,
                        name,
                        f"the rule for the action '{name}' has another `select` than the catalogue, so the hook "
                        "refuses its calls. Write the map again with `harness`",
                    )
                )
            elif isinstance(r.get("tool"), str) and not r.get("skip") and not name:
                try:
                    hit = any(re.fullmatch(r["tool"], t) for t in tools)
                except re.error:
                    hit = False
                if not hit:
                    out.append(
                        _item(
                            "hook-rule-matches-nothing",
                            label,
                            r["tool"],
                            f"a rule for the tool '{r['tool']}' matches no tool this folder names. Remove it "
                            "or correct the pattern",
                        )
                    )


def _approver_faults(d, seat, actions, people, out):
    for cat in sorted({x.get("category") for x in actions if isinstance(x.get("category"), str)}):
        try:
            who = decider_for(d, seat, cat)
        except (KeyError, TypeError, ValueError, OSError):
            who = None
        if who not in people:
            out.append(
                _item(
                    "no-approver",
                    f"seats/{seat['id']}.json",
                    cat,
                    f"no listed person can approve the kind of task '{cat}': its decision-rights row and the "
                    f"seat's accountable person '{seat.get('accountable_person')}' do not resolve to anyone in "
                    "roles/role-map.json",
                )
            )


def _person_faults(d, rm, people, role_ids, seat_ids, out, notices):
    def check(file, entry, field, value, also=()):
        if isinstance(value, str) and value and value not in people and value not in also:
            out.append(
                _item(
                    "unknown-person",
                    file,
                    entry,
                    f"{field} '{value}' is not in the people file (roles/role-map.json)",
                )
            )

    for s in _seats_readable(d):
        check(f"seats/{s['id']}.json", s["id"], "accountable_person", s.get("accountable_person"))
    for p in sorted(glob.glob(os.path.join(d, "roles", "*.json"))):
        if p.endswith("role-map.json"):
            continue
        pack, label = _read(p), "roles/" + os.path.basename(p)
        if not isinstance(pack, dict):
            continue
        check(label, pack.get("role", label), "accountable_person", pack.get("accountable_person"))
        hand = pack.get("handoffs") if isinstance(pack.get("handoffs"), dict) else {}
        for way, key in (("receives", "from"), ("passes", "to")):
            for h in hand.get(way) or []:
                v = h.get(key) if isinstance(h, dict) else None
                if isinstance(v, str) and v.split("/")[0] not in role_ids | people | seat_ids:
                    notices.append(
                        _item(
                            "handoff-unknown-role",
                            label,
                            v,
                            f"handoff {key} '{v}' is no role, person or seat of this business. A pack may name a "
                            "role the business has not set up",
                        )
                    )
    if isinstance(rm, dict):
        check("roles/role-map.json", "decider", "decider", rm.get("decider"))
        for r in rm.get("roles") or []:
            if not isinstance(r, dict):
                continue
            check("roles/role-map.json", r.get("id", "?"), "reports_to", r.get("reports_to"), role_ids)
            for h in r.get("held_by") or []:
                check("roles/role-map.json", r.get("id", "?"), "held_by", h, seat_ids)
        for doc, names in (rm.get("approvers") or {}).items():
            for n in names if isinstance(names, list) else []:
                check("roles/role-map.json", doc, "approver", n)


def _notices(d, actions_by_seat, scoped, out):
    """What is declared and reached by nothing, short of a fault."""
    all_actions = [x for xs in actions_by_seat.values() for x in xs]
    if not scoped:
        reg = _read(os.path.join(d, "REGISTER.json"))
        for e in (reg or {}).get("entries") or []:
            if isinstance(e, dict) and e.get("kind") == "system" and str(e.get("id", "")).startswith("mcp-"):
                server = e["id"][4:]
                if not any(str(x.get("tool", "")).startswith(f"mcp__{server}__") for x in all_actions):
                    out.append(
                        _item(
                            "tool-unused",
                            "REGISTER.json",
                            e["id"],
                            f"the tool '{e['id']}' is in the register and no catalogue action names a tool of "
                            f"the server '{server}'",
                        )
                    )
    cats = {c for s in _seats_readable(d) for c in (s.get("categories") or {})}
    action_names = {x["name"] for x in all_actions}
    for p in sorted(glob.glob(os.path.join(d, "evaluations", "*.json"))):
        s, label = _read(p), "evaluations/" + os.path.basename(p)
        if not isinstance(s, dict):
            continue
        if not any(x.get("category") == s.get("category") for x in all_actions):
            out.append(
                _item(
                    "evaluation-reaches-no-action",
                    label,
                    str(s.get("category")),
                    f"the set for '{s.get('category')}' is reached by no catalogue action of that category"
                    + ("" if s.get("category") in cats else " and by no seat"),
                )
            )
        named = [c for c in (s.get("cases") or []) + (s.get("must_never_fail") or []) if isinstance(c, dict)]
        for c in named:
            if isinstance(c.get("action"), str) and c["action"] not in action_names:
                out.append(
                    _item(
                        "evaluation-names-no-action",
                        label,
                        c["action"],
                        f"an entry names the action '{c['action']}', which no catalogue has",
                    )
                )
    onto = _read(os.path.join(d, "ONTOLOGY.json"))
    kinds = [k["kind"] for k in (onto or {}).get("kinds") or [] if isinstance(k, dict) and k.get("kind")]
    if kinds and not scoped:
        carried = {
            plain_name(v)
            for x in all_actions
            for v in (x.get("kind"), x.get("data_class"))
            if isinstance(v, str)
        }
        idle = sorted(v for k, v in personal_kinds(d).items() if k not in carried)
        if idle:
            out.append(
                _item(
                    "personal-kind-uncarried",
                    "ONTOLOGY.json",
                    ", ".join(idle),
                    f"{len(idle)} kind(s) are marked personal data and no catalogue action names them as its "
                    f"kind or data class: {', '.join(idle[:10])}{' and more' if len(idle) > 10 else ''}",
                )
            )
    have = {plain_name(k) for k in kinds}
    if have:
        for sid, xs in actions_by_seat.items():
            for x in xs:
                if isinstance(x.get("kind"), str) and plain_name(x["kind"]) not in have:
                    out.append(
                        _item(
                            "action-kind-not-in-ontology",
                            f"actions/{sid}.json",
                            x["name"],
                            f"the action '{x['name']}' has the kind '{x['kind']}', which ONTOLOGY.json lacks",
                        )
                    )


def _stored(d):
    """Fields present in the folder that the kit keeps and does not act on."""
    out = []
    for pattern, where, field in UNREAD_FIELDS:
        for p in sorted(glob.glob(os.path.join(d, pattern))):
            doc, label = _read(p), os.path.relpath(p, d)
            if label == "roles/role-map.json" or not isinstance(doc, dict):
                continue
            holders = [doc] if not where else doc.get(where)
            holders = holders if isinstance(holders, list) else [holders]
            n = sum(1 for h in holders if isinstance(h, dict) and h.get(field) not in (None, "", [], {}))
            if n:
                out.append(
                    _item(
                        "stored-not-acted-on",
                        label,
                        field,
                        f"'{field}' is set{f' on {n} entries' if n > 1 else ''}",
                    )
                )
    return out


def _idle(d, actions_by_seat, scoped, days):
    """Seats, actions, packs and kinds that no record entry in the last `days` days names."""
    cutoff, seen, ever, first = (now() - dt.timedelta(days=days)), set(), set(), None
    for e in read_record(d):
        try:
            when = ts(e["ts"])
        except (KeyError, ValueError, TypeError):
            continue
        first = when if first is None else min(first, when)
        named = [v for v in e.values() if isinstance(v, str)]
        named += (
            [v for v in (e.get("request") or {}).values() if isinstance(v, str)]
            if isinstance(e.get("request"), dict)
            else []
        )
        ever.update(named)
        if when >= cutoff:
            seen.update(named)
    if first is None or first > cutoff:
        return None
    out = []
    for s in _seats_readable(d):
        if s["id"] not in seen:
            out.append(
                _item(
                    "idle",
                    f"seats/{s['id']}.json",
                    s["id"],
                    f"the seat '{s['id']}' is named by no record entry in {days} days",
                )
            )
    for sid, xs in actions_by_seat.items():
        for x in xs:
            if x["name"] not in seen:
                out.append(
                    _item(
                        "idle",
                        f"actions/{sid}.json",
                        x["name"],
                        f"the action '{x['name']}' is named by no record entry in {days} days",
                    )
                )
    if scoped:
        return out
    onto = _read(os.path.join(d, "ONTOLOGY.json")) or {}
    for pk in onto.get("packs") or []:
        if isinstance(pk, str) and pk not in seen:
            out.append(
                _item(
                    "idle", "ONTOLOGY.json", pk, f"the pack '{pk}' is named by no record entry in {days} days"
                )
            )
    quiet = sorted(
        k["kind"]
        for k in onto.get("kinds") or []
        if isinstance(k, dict) and k.get("kind") and k["kind"] in ever and k["kind"] not in seen
    )
    if quiet:
        out.append(
            _item(
                "idle",
                "ONTOLOGY.json",
                ", ".join(quiet),
                f"{len(quiet)} kind(s) are named by no record entry in {days} days: {', '.join(quiet[:10])}"
                + (" and more" if len(quiet) > 10 else ""),
            )
        )
    return out


def _unreadable(d, out):
    """A governed file that is there and cannot be read: a link to nothing, a folder, or text that is not JSON.
    The gate reads such a file the cautious way, so a person needs to know it is not in use."""
    named = ["ONTOLOGY.json", "BOUNDARIES.json", "policy.json", RIGHTS_FILE, "REGISTER.json"]
    named.append(os.path.join("roles", "role-map.json"))
    paths = [os.path.join(d, n) for n in named]
    paths += sorted(
        glob.glob(os.path.join(d, "seats", "*.json")) + glob.glob(os.path.join(d, "actions", "*.json"))
    )
    for path in paths:
        if os.path.lexists(path):
            try:
                doc = load(path)
                wrong = (
                    wrong_seat_file(path, doc) if os.path.basename(os.path.dirname(path)) == "seats" else None
                )
                if wrong:
                    out.append(_item("seat-misfiled", os.path.relpath(path, d), doc.get("id"), wrong))
            except (OSError, ValueError) as e:
                why = e.strerror if isinstance(e, OSError) and e.strerror else "it is not valid JSON"
                rel = os.path.relpath(path, d)
                out.append(
                    _item(
                        "file-unreadable",
                        rel,
                        rel,
                        f"cannot be read ({clean(why, 80)}), so it is not in use and the gate reads it the "
                        "cautious way. A person corrects or restores it",
                    )
                )


def _seats_readable(d):
    """The seats whose files can be read. A file that cannot be is reported by `_unreadable`."""
    found = []
    for path in sorted(glob.glob(os.path.join(d, "seats", "*.json"))):
        try:
            seat = load(path)
        except (OSError, ValueError):
            continue
        if not wrong_seat_file(path, seat):
            found.append(seat)
    return found


def wiring_report(d, seat=None, idle_days=90):
    """The report as data: faults, notices, fields the kit stores without acting on, and candidates to retire."""
    rm, people = _people(d)
    every = _seats_readable(d)
    ids = [s["id"] for s in every]
    mine = [s for s in every if seat in (None, s["id"])]
    actions = _catalogues(d, [s["id"] for s in mine])
    faults, notices = [], []
    _unreadable(d, faults)
    for s in mine:
        xs = actions[s["id"]]
        for x in xs:
            if nonprinting(x["name"]):
                faults.append(
                    _item(
                        "action-name-nonprinting",
                        f"actions/{s['id']}.json",
                        x["name"],
                        f"the action name '{clean(x['name'], 80)}' holds an invisible or non-printing character, "
                        "so the gate refuses every request that names it. Retype the name with plain characters",
                    )
                )
        faults += [
            _item("selector-nonprinting", f"actions/{s['id']}.json", name, text)
            for name, text in unprintable_selectors(xs)
        ]
        unusable = catalogue_fault(d, s["id"])
        if unusable:
            faults.append(_item("catalogue-unusable", f"actions/{s['id']}.json", s["id"], unusable))
        _tool_faults(d, s["id"], xs, faults)
        _never_faults(d, s, xs, faults)
        if people:
            _approver_faults(d, s, xs, people, faults)
    if seat is None:
        roles = {r["id"] for r in (rm or {}).get("roles") or [] if isinstance(r, dict) and "id" in r}
        names = {}
        for x in (x for xs in _catalogues(d, ids).values() for x in xs):
            names.setdefault(x["name"], []).append(as_text(x.get("select")))
        tools = {t for xs in actions.values() for x in xs for t in tool_names(x.get("tool"))}
        tools |= set(READ_TOOLS) | set(WRITE_TOOLS) | {"mcp__bdlc__x"}
        reg = _read(os.path.join(d, "REGISTER.json"))
        tools |= {
            f"mcp__{e['id'][4:]}__x"
            for e in (reg or {}).get("entries") or []
            if isinstance(e, dict) and str(e.get("id", "")).startswith("mcp-")
        }
        _hook_faults(d, names, tools, faults)
        if people:
            _person_faults(d, rm, people, roles, set(ids), faults, notices)
        _closed_notices(d, notices)
    _notices(d, actions, seat is not None, notices)
    idle = _idle(d, actions, seat is not None, idle_days)
    return {
        "faults": faults,
        "notices": notices,
        "stored_not_acted_on": _stored(d) if seat is None else [],
        "candidates_to_retire": idle or [],
        "idle_note": ""
        if idle is not None
        else f"The record is younger than {idle_days} days, so nothing is judged idle yet.",
    }


def cmd_wiring(a):
    """Print what is declared in the folder and reaches nothing. Writes nothing."""
    if a.seat and a.seat not in {s["id"] for s in _seats_readable(a.dir)}:
        fail(
            f"there is no seat called '{a.seat}'. Use one of: "
            + ", ".join(s["id"] for s in _seats_readable(a.dir))
        )
    got = wiring_report(a.dir, a.seat, a.idle_days)
    if a.json:
        print(json.dumps(got, indent=2))
        sys.exit(1 if got["faults"] else 0)
    heads = (
        ("faults", "Faults: declared, and nothing can reach it (this command exits 1)"),
        ("notices", "Notices: worth a look, and no fault"),
        ("stored_not_acted_on", "The kit stores these and does not act on them yet"),
        (
            "candidates_to_retire",
            f"Candidates to retire: nothing in the record names them in {a.idle_days} days",
        ),
    )
    for key, head in heads:
        if got[key]:
            print(f"\n{head}")
            for i in got[key]:
                print("  " + i["message"])
    if got["idle_note"]:
        print("\n" + got["idle_note"])
    if not any(v for k, v in got.items() if k != "idle_note"):
        print("Every declared thing reaches something.")
    elif not got["faults"]:
        print("\nNo faults.")
    sys.exit(1 if got["faults"] else 0)


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd(
        "wiring", cmd_wiring, "list what the folder declares that nothing reaches, or that reaches nothing"
    )
    p.add_argument("--seat", help="only this seat's files")
    p.add_argument("--json", action="store_true")
    p.add_argument(
        "--idle-days", type=int, default=90, help="days without a record entry before a candidate to retire"
    )
