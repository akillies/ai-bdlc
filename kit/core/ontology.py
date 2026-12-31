# SPDX-License-Identifier: Apache-2.0
"""The ontology command: the kinds of thing a business knows about, proposed by a person or a seat and
decided by a person (spec §5)."""

import os

from .base import KIT, clean, fail, load, now, people, person, save, seats, speaker
from .record import append, append_many
from .schemas import check

PROPOSABLE = ("kind", "match", "relates", "personal_data", "description", "also_called", "source")
# What a file of kinds may carry about a decision. It is dropped: a kind from a file arrives undecided.
DECIDED = ("status", "pack", "proposed_by", "proposed_on", "decided_by", "decided_on", "replaced_by")


KIND_MAX, DESCRIPTION_MAX, ALSO_CALLED_MAX, NAMES_MAX = 120, 2000, 120, 50


def too_long(k):
    """What is over a limit in one kind that is proposed, in a sentence, or None."""
    if len(k["kind"]) > KIND_MAX:
        return f"a kind's name may be at most {KIND_MAX} characters"
    text = k.get("description")
    if isinstance(text, str) and len(text) > DESCRIPTION_MAX:
        return f"a description may be at most {DESCRIPTION_MAX} characters"
    names = k.get("also_called")
    names = names if isinstance(names, list) else []
    if len(names) > NAMES_MAX or any(isinstance(n, str) and len(n) > ALSO_CALLED_MAX for n in names):
        return f"a kind may have at most {NAMES_MAX} other names, each at most {ALSO_CALLED_MAX} characters"
    return None


def proposer(d, by):
    """Who may propose a kind: a listed person, or a seat of this business. Anyone else is refused.
    A process that runs as a seat proposes as that seat and as nobody else."""
    if os.environ.get("BDLC_ACTOR", "").startswith("seat:"):
        return speaker(d, by, "propose a kind")[5:]
    names = sorted(people(d))
    ids = sorted(s["id"] for s in seats(d))
    if not by or by not in names + ids:
        fail(
            "only a listed person or a seat of this business may propose a kind. Give --by with one of: "
            + ", ".join(names + ids)
        )
    return person(d, by, "propose a kind") if by in names else by


def proposed(given, by):
    """One kind as it is written when proposed. Nothing in what was given can make it approved."""
    k = {
        "kind": given["kind"],
        "match": given.get("match") or {"close": []},
        "relates": given.get("relates") or {},
    }
    k.update({f: given[f] for f in PROPOSABLE[3:] if given.get(f) not in (None, "", [])})
    return dict(k, status="proposed", proposed_by=by, proposed_on=now().isoformat())


def kinds_from(path):
    """The kinds in a file given to `ontology propose --from`: a JSON list, or an object with `kinds`."""
    try:
        got = load(path)
    except (OSError, ValueError) as e:
        fail(f"{path} could not be read as JSON ({e})")
    got = got.get("kinds") if isinstance(got, dict) else got
    if not isinstance(got, list) or not got:
        fail(f"{path} holds no kinds. It must be a JSON list with one object for each kind")
    for i, k in enumerate(got, 1):
        if not isinstance(k, dict) or not isinstance(k.get("kind"), str) or not k["kind"].strip():
            fail(f"{path}: entry {i} has no `kind`. Nothing was proposed")
        extra = sorted(set(k) - set(PROPOSABLE) - set(DECIDED))
        if extra:
            fail(
                f"{path}: '{extra[0]}' in entry {i} is not a field a kind has. Check the spelling. "
                "Nothing was proposed"
            )
    return got


def propose_kinds(d, path, onto, given, by):
    """Add each kind as proposed. A kind that exists is left as it is and reported."""
    by = proposer(d, by)
    have = {k["kind"] for k in onto["kinds"]}
    new, skipped = [], []
    for i, g in enumerate(given, 1):
        held = too_long(g)
        if held:
            fail(f"entry {i} ({clean(g['kind'], 40)}): {held}. Nothing was proposed")
        if g["kind"] in have:
            skipped.append(g["kind"])
            continue
        have.add(g["kind"])
        new.append(proposed(g, by))
    onto["kinds"] += new
    errs = []
    check(onto, load(os.path.join(KIT, "schemas", "ontology.schema.json")), "ONTOLOGY.json", errs)
    if errs:
        fail("nothing was proposed, because the file would not be valid: " + "; ".join(errs[:5]))
    if new:
        save(path, onto)
    entries = append_many(d, "ontology", [{"action": "propose", "kind": k["kind"], "by": by} for k in new])
    for e in entries:
        print(f"{e['id']}: propose {clean(e['kind'], 80)}")
    return new, skipped


def decision_allowed(a, kinds):
    """Refuse an approval or a retirement that names no real replacement, or that was made already."""
    if a.replaced_by and a.action != "retire":
        fail("--replaced-by is for `retire`")
    if a.replaced_by and (a.replaced_by == a.kind or a.replaced_by not in kinds):
        fail(f"'{clean(a.replaced_by, 80)}' is not another kind of this business. See `ontology list`")
    if a.replaced_by and kinds[a.replaced_by]["status"] == "retired":
        fail(f"'{clean(a.replaced_by, 80)}' is itself retired, so it cannot take the place of another kind")
    done = "retired" if a.action == "retire" else "approved"
    if kinds[a.kind]["status"] == done:
        fail(f"{clean(a.kind, 80)} is already {done}. Nothing was written")


def cmd_ontology(a):
    """spec §9: the ontology grows by approval. A seat or a person may
    propose a kind. Only a listed person approves, adapts or retires one."""
    d = a.dir
    path = os.path.join(d, "ONTOLOGY.json")
    onto = load(path)
    kinds = {k["kind"]: k for k in onto["kinds"]}
    if a.action == "list":
        for k in onto["kinds"]:
            m = "; ".join(f"{r} {', '.join(v)}" for r, v in k.get("match", {}).items())
            print(f"  {k['status']:<10} {k['kind']:<16} {m}")
            if k.get("description"):
                print(f"  {'':<10} {clean(k['description'], 200)}")
        return
    if a.source and a.action != "propose":
        fail("--from is for `propose`")
    if a.action == "propose" and a.source:
        if a.kind or a.description or a.also_called or a.close_match:
            fail("--from takes its kinds from the file. Give it alone, with --by")
        new, skipped = propose_kinds(d, path, onto, kinds_from(a.source), a.by)
        print(f"proposed {len(new)} kind(s). None is approved")
        if skipped:
            print(
                f"skipped {len(skipped)} that already exist and were left as they are: "
                + ", ".join(clean(s, 80) for s in skipped)
            )
        if new:
            print("A listed person approves each one: `ontology <folder> approve --kind KIND --by NAME`")
        return
    if not a.kind:
        fail("--kind is required")
    if a.action == "propose":
        if a.kind in kinds:
            fail("that kind already exists")
        given = {
            "kind": a.kind,
            "match": {"close": a.close_match or []},
            "description": a.description,
            "also_called": a.also_called,
        }
        propose_kinds(d, path, onto, [given], a.by)
        return
    if a.description or a.also_called:
        fail("--description and --also-called are for `propose`")
    person(d, a.by, "approve or retire a kind")
    if a.kind not in kinds:
        fail("no such kind")
    decision_allowed(a, kinds)
    kinds[a.kind]["status"] = "approved" if a.action == "approve" else "retired"
    kinds[a.kind]["decided_by"], kinds[a.kind]["decided_on"] = a.by, now().isoformat()
    if a.replaced_by:
        kinds[a.kind]["replaced_by"] = a.replaced_by
    if a.close_match:
        kinds[a.kind].setdefault("match", {})["close"] = a.close_match
    save(path, onto)
    e = append(d, "ontology", action=a.action, kind=a.kind, by=a.by)
    print(f"{e['id']}: {a.action} {a.kind}")


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd(
        "ontology", cmd_ontology, "list, propose, approve or retire a kind of thing the business knows about"
    )
    p.add_argument("action", choices=["list", "propose", "approve", "retire"])
    p.add_argument("--kind")
    p.add_argument(
        "--by",
        help="who acts. To approve or retire, a person listed in the role map. To propose, a listed "
        "person or a seat of this business, and nobody else",
    )
    p.add_argument(
        "--close-match", action="append", help="a term in an open vocabulary with nearly the same meaning"
    )
    p.add_argument(
        "--replaced-by", help="for retire: the kind that takes its place. It must exist and not be retired"
    )
    p.add_argument(
        "--description",
        help=f"for propose: what the kind means, in plain words (at most {DESCRIPTION_MAX} characters; "
        f"a kind's name at most {KIND_MAX})",
    )
    p.add_argument(
        "--also-called",
        action="append",
        help="for propose: another name for the same thing; once for each (at most 50, 120 characters each)",
    )
    p.add_argument(
        "--from",
        dest="source",
        metavar="FILE",
        help="for propose: a JSON list of kinds. Each one is proposed and none is approved. "
        "A kind that exists is skipped and reported",
    )
