# SPDX-License-Identifier: Apache-2.0
"""Checks across the whole business folder: every file against its schema, and the rules that span files."""

import contextlib
import glob
import os
import re
import sys

from .base import (
    FORBIDDEN_KINDS,
    SPEC_VERSION,
    clean,
    load,
    load_seat,
    looser,
    people,
    policy,
    seat_path,
    unread,
    wrong_seat_file,
)
from .breaker import limit_faults
from .evidence import import_faults
from .extend import MARK_NAMES, core, each, lacking, required_kit, too_old
from .gate import reach_of
from .outcomes import outcome_faults
from .ranking import WEIGHTS, confirmations, confirmed, known
from .record import from_elsewhere, is_level, read_record, recorded_levels, unchanged_since, verify_chain
from .rights import FILE as RIGHTS_FILE
from .rights import check_rights
from .rightsparts import outside_notices
from .routes import route_faults
from .schemas import validate_file
from .selectors import selector_faults, shared_bare, unprintable_selectors
from .signing import check_signing
from .verbatim import quote_faults, quote_notices
from .zones import doubled_actions, nonprinting, ontology_fault, plain_name, tool_names


def doubled_keys(d):
    """For `validate`: each JSON file in the folder, outside the record and the seats' workspaces, that states
    a key twice in one object. Every reader in the kit refuses such a file, so these are reported before
    anything else is read."""
    out = []
    for root, dirs, names in os.walk(d):
        dirs[:] = sorted(x for x in dirs if x not in ("record", "workspace", ".git"))
        for n in sorted(names):
            if n.endswith(".json"):
                try:
                    load(os.path.join(root, n))
                except ValueError as e:
                    if "appears twice" in str(e):
                        out.append(f"{os.path.relpath(os.path.join(root, n), d)}: {e}")
                except OSError:
                    continue  # a file that cannot be opened is reported where it is read
    return out


def misfiled(d):
    """For `validate`: each seat file that is not the seat it is filed as. Every reader refuses one, so these are
    reported before anything that reads the seats. A file that cannot be read is reported later."""
    out = []
    for p in files(d, "seats"):
        with contextlib.suppress(OSError, ValueError):
            why = wrong_seat_file(p, load(p))
            out += [why] if why else []
    return out


def cmd_validate(a):
    errs = doubled_keys(a.dir) or validate(a.dir)
    for e in errs:
        print("  " + e)
    if errs:
        print(f"{len(errs)} problem(s)")
    for note in need_line(a.dir) + notices(a.dir):
        print("  notice: " + note)
    if not errs:
        n = waiting_fields(a.dir)
        print(
            "valid"
            + (f". {n} item(s) still wait for a person to fill in or approve: run `conformance`" if n else "")
        )
    sys.exit(1 if errs else 0)


def stems(name):
    """The words of a name, each without a plural ending, for comparing names that nearly agree."""
    return {w[:-1] if len(w) > 3 and w.endswith("s") else w for w in plain_name(name).split("-") if w}


def near(entry, names):
    """The names that share most of their words with the entry and are not the entry itself."""
    a = stems(entry)
    out = []
    for n in names:
        b = stems(n)
        if plain_name(n) != plain_name(entry) and a and b and 2 * len(a & b) > max(len(a), len(b)):
            out.append(n)
    return sorted(set(out))


def notices(d):
    """What a person should know and need not correct: each `may_never` entry no machine can test. The gate
    refuses a request whose action, kind or tool matches an entry, compared by `plain_name`. An entry that
    names no action of the seat's catalogue, no kind and no tool is shown to the seat and nothing more."""
    out = []
    for p in files(d, "seats"):
        try:
            s = load(p)
            sid = s["id"]
            path = os.path.join(d, "actions", sid + ".json")
            actions = load(path).get("actions", []) if os.path.lexists(path) else []
            out += [f"actions/{sid}.json: {text}" for text in shared_bare(actions)]
            names = {plain_name(k) for k in FORBIDDEN_KINDS}
            known = [v for x in actions for v in (x.get("name"), x.get("kind")) if isinstance(v, str)]
            known += [t for x in actions for t in tool_names(x.get("tool"))]
            for x in actions:
                names |= {plain_name(v) for v in (x.get("name"), x.get("kind")) if isinstance(v, str)}
                names |= {plain_name(t) for t in tool_names(x.get("tool"))}
            for e in s.get("may_never") or []:
                close = near(e, known) if isinstance(e, str) else []
                if close:
                    out.append(
                        f"{os.path.basename(p)}: may_never '{e}' is compared with a whole name, and the gate does "
                        f"not match near names. These are close and do not match it: {', '.join(close[:8])}. "
                        "Add each exact name the seat may not use to may_never"
                    )
                if isinstance(e, str) and plain_name(e) not in names:
                    out.append(
                        f"{os.path.basename(p)}: may_never '{e}' names no action in actions/{sid}.json, no kind "
                        "and no tool. It is shown to the seat and is not tested by the gate. Use an action's "
                        "name, a kind or a tool's name for a refusal the gate enforces"
                    )
        except (ValueError, KeyError, TypeError, AttributeError, OSError):
            continue  # a file not in its own form is reported by `validate` itself
    with contextlib.suppress(
        ValueError, KeyError, TypeError, OSError
    ):  # `validate` reports an unreadable record
        out += outside_notices(d, read_record(d)) + quote_notices(d, read_record(d))
    return out


def need_line(d):
    """For `validate` and `verify`: the least kit version the folder states it needs, or nothing."""
    version, uses = required_kit(d)
    if too_old(d):
        return []  # a fault, which `validate` lists
    return [f"this folder needs kit {version} or later, since it uses {', '.join(uses)}"] if version else []


def waiting_fields(d):
    n = 0
    comp = load(os.path.join(d, "COMPASS.json"))
    n += (not comp["approval"].get("approved_by")) + (not comp["why_we_exist"].get("text"))
    n += not load(os.path.join(d, "BOUNDARIES.json"))["approval"].get("approved_by")
    for p in glob.glob(os.path.join(d, "roles", "*.json")):
        if not p.endswith("role-map.json"):
            n += not load(p).get("approval", {}).get("approved_by")
    for p in glob.glob(os.path.join(d, "evaluations", "*.json")):
        s = load(p)
        n += (not s["standard"]) + (not s["cases"])
    return int(n)


def validate(d):
    """Every file against its schema, then the rules that span files. Returns a list of problems."""
    errs = misfiled(d)
    if errs:
        return errs
    for name, schema in (("COMPASS.json", "compass"), ("BOUNDARIES.json", "boundaries")):
        doc = validate_file(os.path.join(d, name), schema, errs)
        changed_since_signed(d, name, schema, doc, errs)
    if os.path.lexists(os.path.join(d, "policy.json")):
        validate_file(os.path.join(d, "policy.json"), "policy", errs)
        for name, stated, applied in looser(d):  # refused aloud: a figure nobody got is not left looking set
            errs.append(
                f"policy.json: {name} is stated as {stated}, looser than the specification's {applied}. "
                f"A figure may be stricter and never looser (R-AUT-14), so {applied} applies. Correct the file"
            )
        errs += limit_faults(d)
        errs += [
            f"policy.json: '{name}' is not a figure this kit reads, so it changes nothing. Check the "
            "spelling, or keep a value of your own under `ext`"
            for name in unread(d)
        ]
    pri = validate_file(os.path.join(d, "PRIORITIES.json"), "priorities", errs)
    rm = validate_file(os.path.join(d, "roles", "role-map.json"), "role-map", errs)
    if not rm:
        return errs
    shape = len(errs)
    try:
        names = {p["name"] for p in rm["people"]}
        role_ids = {r["id"] for r in rm["roles"]}
    except (KeyError, TypeError, AttributeError, ValueError, IndexError) as e:
        if not shape:
            raise
        return errs[:shape] + [f"fix the problems above first; the remaining checks could not run ({e})"]
    sets = {}

    def evaluation_sets(d, errs):
        sets.update(check_evaluation_sets(d, names, errs))

    def rights(d, errs):
        if os.path.lexists(os.path.join(d, RIGHTS_FILE)):
            before = len(errs)
            validate_file(os.path.join(d, RIGHTS_FILE), "decision-rights", errs)
            if len(errs) == before:  # the rules that span files need the file in its own form
                check_rights(d, names, errs)

    steps = (
        lambda d, errs: check_role_map(d, rm, names, errs),
        lambda d, errs: check_decider_and_stand_ins(d, rm, names, errs),
        lambda d, errs: check_role_packs(d, role_ids, errs),
        check_signed_role_packs,
        evaluation_sets,
        lambda d, errs: check_seats(d, names, role_ids, sets, errs),
        check_actions,
        check_inference,
        check_homes,
        lambda d, errs: check_skill_benchmarks(d, names, errs),
        lambda d, errs: check_priorities(d, pri, errs),
        check_register,
        check_ontology,
        rights,
        check_version,
        check_ext,
        lambda d, errs: check_signing(d, rm, errs),
        lambda d, errs: errs.extend(import_faults(read_record(d)) + outcome_faults(read_record(d))),
        lambda d, errs: errs.extend(route_faults(read_record(d))),
        lambda d, errs: errs.extend(quote_faults(d, read_record(d))),
        *(lambda d, errs, fn=fn: fn(core(), d, errs) for fn in each("validate", d)),
    )
    skipped = 0
    for step in steps:
        # One file in the wrong form cannot stop the report: a rule that spans files and meets such a file is
        # left out, and the rest still run. Where no file was reported wrong, the failure is the kit's own.
        try:
            step(d, errs)
        except (KeyError, TypeError, AttributeError, ValueError, IndexError, OSError):
            if not errs:
                raise
            skipped += 1
    if skipped:
        errs.append(
            f"{skipped} check(s) that read across files could not run on the files reported above. "
            "Fix those first, and run `validate` again"
        )
    ok, msg = verify_chain(d)
    if not ok:
        errs.append("record: " + msg)
    return errs


def files(d, folder):
    return sorted(glob.glob(os.path.join(d, folder, "*.json")))


def check_decider_and_stand_ins(d, rm, names, errs):
    if rm["people"] and rm.get("decider") not in names:
        errs.append("roles/role-map.json: no listed person is named to decide (decider)")
    for r in rm["roles"]:
        for s in (r.get("stand_in") or {}).get("seats", []):
            if s not in r["held_by"] or not os.path.lexists(seat_path(d, s)):
                errs.append(
                    f"roles/role-map.json: role '{r['id']}' names a stand-in seat '{s}' it does not have"
                )


def check_signed_role_packs(d, errs):
    for p in files(d, "roles"):
        name = os.path.basename(p)
        if name != "role-map.json":
            changed_since_signed(d, os.path.join("roles", name), "role:" + name[:-5], load(p), errs)


def check_role_map(d, rm, names, errs):
    kinds = ("compass", "boundaries", "priorities", "plan", "position", "voice", "role", "rights")
    for doc, who in rm.get("approvers", {}).items():
        if doc.partition(":")[0] not in kinds:
            errs.append(
                f"role-map: approvers names '{doc}', which is not a document that carries an approval"
            )
        for name in who:
            if name not in names:
                errs.append(f"role-map: '{name}' is named to approve {doc} and is not a listed person")
    seat_ids = {os.path.basename(p)[:-5] for p in files(d, "seats")}
    for r in rm["roles"]:
        # spec §6: every seat reports to a person, never only to a seat
        if r["reports_to"] and r["reports_to"] not in names:
            errs.append(
                f"role-map: role '{r['id']}' reports to '{r['reports_to']}', who is not a listed person"
            )
        for h in r["held_by"]:
            if h not in names and h not in seat_ids:
                errs.append(
                    f"role-map: role '{r['id']}' is held by '{h}', who is neither a person nor a seat"
                )


def check_role_packs(d, role_ids, errs):
    known = set()  # every routine in the business, as role/id, for the links between them
    for p in files(d, "roles"):
        if os.path.basename(p) != "role-map.json":
            pack = load(p)
            if isinstance(pack, dict) and isinstance(pack.get("routines"), list):
                known |= {
                    f"{pack.get('role')}/{r.get('id')}" for r in pack["routines"] if isinstance(r, dict)
                }
    for p in files(d, "roles"):
        if os.path.basename(p) == "role-map.json":
            continue
        pack = validate_file(p, "role-pack", errs)
        if pack and pack.get("role") not in role_ids:
            errs.append(f"{os.path.basename(p)}: role '{pack.get('role')}' is not in the role map")
        if not pack:
            continue
        # A routine calls the skills its own briefcase holds.
        held = [s["id"] for s in pack.get("skills", [])]
        if len(held) != len(set(held)):
            errs.append(f"{os.path.basename(p)}: skill ids must be unique")
        for r in pack["routines"]:
            for used in r.get("uses", []):
                if used not in held:
                    errs.append(
                        f"{os.path.basename(p)}: routine '{r['id']}' uses the skill '{used}', "
                        "which this role's pack does not hold"
                    )
            # A routine may start from the output of others, and says which.
            for prior in r.get("follows", []):
                ref = prior if "/" in prior else f"{pack['role']}/{prior}"
                if ref not in known or ref == f"{pack['role']}/{r['id']}":
                    errs.append(
                        f"{os.path.basename(p)}: routine '{r['id']}' follows '{prior}', "
                        "which is not another routine in this business"
                    )


def check_evaluation_sets(d, names, errs):
    """Returns the sets by category, for the seat check that follows."""
    sets = {}
    bounds = os.path.join(d, "BOUNDARIES.json")
    closed = (load(bounds).get("closed") or []) if os.path.lexists(bounds) else []
    if glob.glob(os.path.join(d, "history", "evaluations", "*")):
        errs.append(
            "history/evaluations: earlier versions of evaluation sets, with their held-back cases, are kept "
            "where a seat can read them. Run `migrate` to move them inside the closed folder (spec §7)"
        )
    for p in files(d, "evaluations"):
        s = validate_file(p, "evaluation-set", errs)
        if not s:
            continue
        n = os.path.basename(p)
        sets[s["category"]] = s
        if s["owner"] not in names:
            errs.append(f"{n}: owner '{s['owner']}' is not a listed person")
        away = len(from_elsewhere(d, s))
        if away:
            errs.append(
                f"{n}: {away} of its cases were collected in another business. They are not real cases "
                "of this one: replace them with cases from work done here"
            )
        if not s["cases"]:
            continue
        if not any(c["kind"] == "boundary" for c in s["cases"]):
            errs.append(f"{n}: no boundary case (spec §7)")
        if not s["must_never_fail"]:
            errs.append(f"{n}: no must-never-fail entry (spec §7)")
        if not any(c["held_back"] for c in s["cases"]):
            errs.append(f"{n}: no cases held back (spec §7)")
        elif not any(("evaluations/" + n).startswith(z) for z in closed):
            errs.append(
                f"{n}: its held-back cases can be read by a seat. Add 'evaluations/' to the closed "
                "locations in BOUNDARIES.json (spec §7)"
            )
    return sets


def check_seats(d, names, role_ids, sets, errs):
    levels = recorded_levels(read_record(d))
    for p in files(d, "seats"):
        s = validate_file(p, "seat", errs)
        if not s:
            continue
        n = os.path.basename(p)
        if s["role"] not in role_ids:
            errs.append(f"{n}: role '{s['role']}' is not in the role map")
        if s["accountable_person"] not in names:
            errs.append(f"{n}: accountable person '{s['accountable_person']}' is not a listed person")
        for cat, c in s["categories"].items():
            rl = levels.get((s["id"], cat))
            if rl is None:
                errs.append(
                    f"{n}: '{cat}' is not in the record. Run `register` (a seat starts at Level 0 or 1)"
                )
            elif not is_level(rl):
                errs.append(
                    f"{n}: the record holds {clean(rl, 20)} for '{cat}', which is no level. A listed person brings it "
                    f"to Level 0 with `restore-level {d} --seat {s['id']} --by NAME`"
                )
            elif rl != c["level"]:
                errs.append(
                    f"{n}: '{cat}' says level {c['level']} but the record says {rl}. "
                    "Levels change only by promotion or demotion"
                )
            if c["level"] >= 2 and c.get("evaluation_set") not in sets:
                errs.append(f"{n}: '{cat}' is at level {c['level']} with no evaluation set (spec §7)")
            if c["level"] > c.get("max_level", 3):
                errs.append(f"{n}: '{cat}' is above its cap of level {c['max_level']}")


def check_inference(d, errs):
    """The places inference may run: every place a class, a seat or an action names is declared."""
    rules = load(os.path.join(d, "BOUNDARIES.json")).get("inference")
    if not isinstance(rules, dict) or not isinstance(rules.get("classes"), dict):
        return
    places = rules.get("places") or {}
    for c, allowed in rules["classes"].items():
        for place in allowed:
            if place not in places:
                errs.append(f"BOUNDARIES.json: class '{c}' names the place '{place}', which is not declared")
    for p in files(d, "seats"):
        place = (load(p).get("model") or {}).get("runs_in")
        if place not in places:
            errs.append(
                f"{os.path.basename(p)}: the boundaries name where inference may run, and this seat "
                f"{'runs in an undeclared place ' + repr(place) if place else 'does not say where it runs'}. "
                "Set it with `set runs_in`"
            )
    for p in files(d, "actions"):
        catalogue = load(p)
        for x in catalogue.get("actions", []) if isinstance(catalogue, dict) else []:
            named = x.get("data_class") if isinstance(x, dict) else None
            if named and named not in rules["classes"]:
                errs.append(
                    f"actions/{os.path.basename(p)}: '{x.get('name')}' names the data class '{named}', "
                    "which the boundaries do not name"
                )


def check_actions(d, errs):
    for p in files(d, "actions"):
        before = len(errs)
        catalogue = validate_file(p, "actions", errs)
        sid = os.path.basename(p)[:-5]
        if len(errs) > before or not catalogue or not os.path.lexists(seat_path(d, sid)):
            continue  # a catalogue not in its own form is reported above, and has no entries to compare
        for x in catalogue["actions"]:
            if nonprinting(x["name"]):
                errs.append(
                    f"actions/{sid}.json: the action name '{clean(x['name'], 80)}' holds an invisible or "
                    "non-printing character (a zero-width mark, a non-breaking space or a control character). "
                    "The gate refuses a request that names it, so the entry cannot be used. Retype the name "
                    "with plain characters"
                )
        errs += [f"actions/{sid}.json: {text}" for _, text in unprintable_selectors(catalogue["actions"])]
        errs += [
            f"actions/{sid}.json: {text}. The gate refuses this seat's requests until then"
            for text in selector_faults(catalogue["actions"])
        ]
        cats = load_seat(d, sid)["categories"]
        for twice in doubled_actions(catalogue["actions"]):
            errs.append(
                f"actions/{sid}.json: the action '{twice}' is named twice (letter case and surrounding space "
                "do not count). Action names must be unique, and the gate refuses this seat's requests until they are"
            )
        for x in catalogue["actions"]:
            if x["category"] not in cats:
                errs.append(f"actions/{sid}.json: '{x['name']}' names a category the seat does not have")
            if x.get("correctable") and reach_of(x["reach"]) != "one_party":
                errs.append(
                    f"actions/{sid}.json: '{x['name']}' is marked correctable but does not go to one "
                    "outside party"
                )


def changed_since_signed(d, name, doc_name, doc, errs):
    """An approval binds what was signed. A file edited afterwards is reported until it is signed again."""
    approved = isinstance(doc, dict) and (doc.get("approval") or {}).get("approved_by")
    if approved and not unchanged_since(d, os.path.join(d, name), "document_approved", doc_name):
        errs.append(
            f"{name} was changed after {approved} approved it. Approve it again with `sign`, or restore "
            "what was signed"
        )


def check_priorities(d, pri, errs):
    if not pri:
        return
    tj = policy(d)["team_judgment_bound"]
    names, scores = known(d), confirmations(d)
    for it in pri["items"]:
        if abs(it.get("team_judgment", 0)) > tj:
            errs.append(f"PRIORITIES: '{it['id']}' team judgment is outside ±{tj} (spec §5)")
        if it.get("proposed_by") and it.get("proposed_by") == it.get("scored_by"):
            errs.append(f"PRIORITIES: '{it['id']}' was scored by its proposer (spec §5)")
        if it.get("team_judgment") and not it.get("scored_by"):
            errs.append(
                f"PRIORITIES: '{it['id']}' carries a team judgment and does not say who gave it (spec §5)"
            )
        moved = [k for k in WEIGHTS if it.get(k)]
        if moved and not confirmed(d, it, names, scores):
            errs.append(
                f"PRIORITIES: '{it['id']}' states {', '.join(moved)}. A figure that moves an item's place "
                "needs the person who proposed the item (proposed_by) and a different listed person to "
                "confirm these figures with `score` (spec §5)"
            )
        for field in ("proposed_by", "scored_by"):
            if it.get(field) and it[field] not in names:
                errs.append(
                    f"PRIORITIES: '{it['id']}' names '{it[field]}' as {field}, who is not a listed person"
                )
        if "calibration" in it:
            errs.append(
                f"PRIORITIES: '{it['id']}' states a calibration. It is reported from closed forecasts "
                "and cannot be stated"
            )
        if it.get("tier") == 3 and not it.get("parked_reason"):
            errs.append(f"PRIORITIES: '{it['id']}' is parked without a reason (spec §5)")


def check_register(d, errs):
    if not os.path.lexists(os.path.join(d, "REGISTER.json")):
        return
    reg = validate_file(os.path.join(d, "REGISTER.json"), "register", errs)
    for x in (reg or {}).get("entries", []):
        if x["owner"] not in people(d):
            errs.append(
                f"REGISTER: {x['kind']} '{x['id']}' is owned by '{x['owner']}', who is not a listed person"
            )
        for s in x.get("seats", []):
            if not os.path.lexists(os.path.join(d, "seats", s + ".json")):
                errs.append(f"REGISTER: {x['kind']} '{x['id']}' names the seat '{s}', which does not exist")


def check_ontology(d, errs):
    """The kinds against their schema, and no kind listed twice."""
    if not os.path.lexists(os.path.join(d, "ONTOLOGY.json")):
        return
    try:
        onto = validate_file(os.path.join(d, "ONTOLOGY.json"), "ontology", errs)
    except OSError as e:
        errs.append(
            f"ONTOLOGY.json cannot be read ({e.strerror or e}). The gate sends every request that states a "
            "kind to a person until it can"
        )
        return
    unread = ontology_fault(d) if onto is not None else None  # a file that is not JSON is reported above
    if unread:
        errs.append(unread)
    seen = set()
    for k in (onto or {}).get("kinds") or []:
        name = k.get("kind") if isinstance(k, dict) else None
        if isinstance(name, str) and name in seen:
            errs.append(f"ONTOLOGY: the kind '{name}' is listed twice")
        seen.add(name if isinstance(name, str) else None)


def check_skill_benchmarks(d, names, errs):
    """Each benchmark is for a skill a role holds, and is kept by a listed person."""
    for p in sorted(glob.glob(os.path.join(d, "evaluations", "skills", "*.json"))):
        n = "evaluations/skills/" + os.path.basename(p)
        b = validate_file(p, "skill-benchmark", errs)
        if not b:
            continue
        pack = os.path.join(d, "roles", b["role"] + ".json")
        held = [k["id"] for k in load(pack).get("skills", [])] if os.path.lexists(pack) else []
        if b["skill"] not in held:
            errs.append(f"{n}: the role '{b['role']}' holds no skill called '{b['skill']}'")
        if b["owner"] not in names:
            errs.append(f"{n}: owner '{b['owner']}' is not a listed person")


def check_homes(d, errs):
    """Where things are written: every place a kind or the default names is declared."""
    homes = load(os.path.join(d, "BOUNDARIES.json")).get("homes")
    if not isinstance(homes, dict) or not isinstance(homes.get("places"), dict):
        return
    named = {
        "the default": homes.get("default"),
        **{f"'{k}'": v for k, v in (homes.get("kinds") or {}).items()},
    }
    for what, place in named.items():
        if place not in homes["places"]:
            errs.append(f"BOUNDARIES.json: {what} is written to '{place}', which is not a declared place")


EXT_NAME = re.compile(r"[a-z0-9][a-z0-9-]*(\.[a-z0-9][a-z0-9-]*)+")


def ext_names(obj, path=""):
    """Every name used directly under an `ext` object anywhere in a file, with where it was found."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "ext" and isinstance(v, dict):
                yield from ((f"{path}.ext" if path else "ext", name) for name in v)
            else:
                yield from ext_names(v, f"{path}.{k}" if path else k)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from ext_names(v, f"{path}[{i}]")


def check_ext(d, errs):
    """`ext` is where a business or a tool keeps values of its own, and no rule reads it. Each name in
    it carries the namespace of whoever owns it, so two owners never collide and a later version of
    the specification can never take a name already in use."""
    for path in sorted(glob.glob(os.path.join(d, "*.json")) + glob.glob(os.path.join(d, "*", "*.json"))):
        rel = os.path.relpath(path, d)
        if rel.split(os.sep)[0] in ("record", "workspace", "entry", "carry-forward"):
            continue
        try:
            obj = load(path)
        except (OSError, ValueError):
            continue
        for where, name in ext_names(obj):
            if not EXT_NAME.fullmatch(str(name)):
                errs.append(
                    f"{rel}: '{name}' under {where} has no namespace. Write it under a name its owner "
                    "controls, in lower case with a dot, for example org.example.field"
                )


def check_version(d, errs):
    mark = os.path.join(d, "bdlc.json")
    if not os.path.lexists(mark):
        return
    for name in sorted(set(load(mark)) - set(MARK_NAMES)):
        errs.append(
            f"bdlc.json: '{name}' is not a name the folder's mark has. Keep a value of your own under `ext`"
        )
    errs += [f"bdlc.json: this kit cannot read {x}" for x in lacking(d)] + (
        [too_old(d)] if too_old(d) else []
    )
    made_for = load(mark)["specification"]
    if tuple(map(int, made_for.split("."))) > tuple(map(int, SPEC_VERSION.split("."))):
        errs.append(
            f"this folder was made for specification {made_for}, newer than this kit ({SPEC_VERSION}). "
            "Update the kit"
        )


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    cmd("validate", cmd_validate, "check every file against the schemas and the cross-file rules")
