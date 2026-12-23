# SPDX-License-Identifier: Apache-2.0
"""Governed documents: read, replaced, signed and attested by named people, with every change recorded."""

import datetime as dt
import json
import os
import re
import sys

from .base import KIT, clean, fail, load, local_date, now, people, person, save, seats, today
from .checks import validate
from .record import append, append_many, business_id, file_hash, from_elsewhere, read_record, superseded
from .schemas import check


def doc_ref(d, ref):
    """Every governed document is reached the same way: a short reference, a file,
    a schema, and whether it carries a person's approval."""
    kind, _, name = ref.partition(":")
    table = {
        "compass": ("COMPASS.json", "compass", True),
        "boundaries": ("BOUNDARIES.json", "boundaries", True),
        "priorities": ("PRIORITIES.json", "priorities", False),
        "lines": ("lines.json", "lines", False),
        "role-map": (os.path.join("roles", "role-map.json"), "role-map", False),
        "policy": ("policy.json", "policy", False),
        "plan": ("PLAN.json", "plan", True),
        "position": ("POSITION.json", "position", True),
        "voice": ("VOICE.json", "voice", True),
        "signals": ("SIGNALS.json", "signals", False),
        "experiments": ("EXPERIMENTS.json", "experiments", False),
        "rights": ("RIGHTS.json", "decision-rights", True),
    }
    named = {
        "role": ("roles", "role-pack", True),
        "evalset": ("evaluations", "evaluation-set", False),
        "actions": ("actions", "actions", False),
    }
    if kind in table and not name:
        rel, schema, approved = table[kind]
    elif kind in named and re.fullmatch(r"[A-Za-z0-9._-]+", name or ""):
        folder, schema, approved = named[kind]
        rel = os.path.join(folder, name + ".json")
    else:
        fail(
            "unknown document. Use compass, boundaries, priorities, plan, voice, signals, experiments, "
            "lines, role-map, rights, "
            "policy, role:<id>, evalset:<category> or actions:<seat>"
        )
    return os.path.join(d, rel), rel, schema, approved


def cmd_get(a):
    path, rel, schema, _ = doc_ref(a.dir, a.doc)
    if not os.path.exists(path):
        fail(f"{rel} does not exist yet")
    if schema == "evaluation-set" and os.environ.get("BDLC_ACTOR", "").startswith("seat:"):
        # A seat may read the standard and the cases it learns from, never the ones it is tested on.
        doc = load(path)
        kept = [c for c in doc.get("cases", []) if not c.get("held_back")]
        doc["withheld"] = len(doc.get("cases", [])) - len(kept)
        doc["cases"] = kept
        print(json.dumps(doc, indent=2))
        return
    with open(path) as f:
        print(f.read())


def cmd_put(a):
    """Replace a governed document. The new content is checked against its schema,
    the version it replaces is kept under history/, any approval is cleared so a
    person must approve again, and the change is written to the record."""
    d = a.dir
    person(d, a.by, "change a governed document")
    path, rel, schema, approved = doc_ref(d, a.doc)
    try:
        if a.file:
            with open(a.file) as f:
                new = json.load(f)
        else:
            new = json.load(sys.stdin)
    except ValueError as e:
        fail(f"the new content is not valid JSON ({e})")
    errs = []
    check(new, load(os.path.join(KIT, "schemas", schema + ".schema.json")), rel, errs)
    if schema == "evaluation-set":
        for c in new.get("cases", []):
            if c.get("origin") in ("synthetic", "redacted") and not c.get("origin_note"):
                errs.append(
                    f"{rel}: case '{c.get('id')}' is {c['origin']} and needs an origin_note naming the "
                    "real work it stands for"
                )
    if errs:
        fail("not saved:\n  " + "\n  ".join(errs))
    if schema in ("evaluation-set", "role-pack"):
        belongs_here(d, new, rel, schema)
    if rel == os.path.join("roles", "role-map.json") and os.path.exists(path):
        old = load(path)
        before, after = ({p["name"] for p in x["people"]} for x in (old, new))
        if before != after:
            fail("add or remove people with the `people` command, so that approvals and seats are handled")
        if old.get("approvers", {}) != new.get("approvers", {}) and a.by != old.get("decider"):
            fail(
                f"who may approve each document is changed only by {old.get('decider') or 'the named decider'}"
            )
        if old.get("decider") and new.get("decider") != old["decider"] and a.by != old["decider"]:
            fail(f"the decider is changed only by {old['decider']}")
    if schema == "seat":
        fail("seat files change only by promotion, demotion and levers")
    old_hash = superseded(d, path, rel)
    if approved:
        new["approval"] = {"approved_by": "", "approved_on": ""}
    if schema == "compass" and old_hash:
        new["version"] = int(new.get("version", 1)) + 1
    save(path, new)
    e = append(
        d,
        "document_changed",
        doc=a.doc,
        by=a.by,
        reason=a.reason,
        replaced=old_hash,
        file_hash=file_hash(path),
    )
    if schema == "compass" and compass_gaps(new):
        print(
            f"{e['id']}: saved. It cannot be signed yet. Still empty: " + ", ".join(compass_gaps(new)) + "."
        )
        return
    print(f"{e['id']}: saved {rel}." + (" It now waits for approval: `sign`." if approved else ""))


def belongs_here(d, new, rel, schema):
    """An evaluation set and a role pack hold what one business learned from its own work: its cases,
    its lessons and the person who answers for the role. One brought from another business folder is
    refused, and what is saved here is marked as this business's."""
    here = business_id(d)
    stated = new.get("business")
    if schema == "evaluation-set":
        away = from_elsewhere(d, new)
        if (here and stated and stated != here) or away:
            fail(
                f"not saved: {rel} comes from another business"
                + (f" ({len(away)} of its cases were collected there)" if away else "")
                + ". Cases collected in one business are not real cases of another, so they are not "
                "counted here. To reuse the standard, run `pack FOLDER export` in the folder it came from "
                "and load the pack here with `pack FOLDER add`. Then collect the cases from work done here"
            )
        if new.get("owner") and new["owner"] not in people(d):
            fail(
                f"not saved: {rel} names '{clean(new['owner'], 80)}' as its owner, who is not a listed "
                "person here. Name a listed person. If the set was copied from another business, its cases "
                "are not real cases of this one: carry the standard with `pack FOLDER export` and collect "
                "the cases here"
            )
        for c in new.get("cases", []) if here else []:
            c.setdefault("business", here)
    else:
        if here and stated and stated != here:
            fail(
                f"not saved: {rel} comes from another business. It carries that business's accountable "
                "person and the lessons its people taught. To reuse the role, its routines, skills and "
                "playbooks, run `pack FOLDER export` in the folder it came from and load the pack here "
                "with `pack FOLDER add`"
            )
        if new.get("accountable_person") and new["accountable_person"] not in people(d):
            fail(
                f"not saved: {rel} names '{clean(new['accountable_person'], 80)}' as the accountable "
                "person, who is not a listed person here. Name a listed person. If the pack was copied "
                "from another business, carry it with `pack FOLDER export`, which leaves people and "
                "lessons behind"
            )
    if here:
        new["business"] = here


def one_line_follows(d, compass, by):
    """A business with one line has one money measure, the Compass's (spec §4). When a person approves
    a Compass that names it, the line is made to say the same: as a change of its own, with the earlier
    version kept and an entry in the record. A draft changes nothing."""
    path = os.path.join(d, "lines.json")
    stated = (compass["how_we_know"].get("money_measure") or "").strip()
    lines = load(path) if os.path.exists(path) else {}
    if not stated or len(lines.get("lines", [])) != 1:
        return
    was = (lines["lines"][0].get("money_measure") or "").strip()
    if was.casefold() == stated.casefold():
        return
    lines["lines"][0]["money_measure"] = stated
    old_hash = superseded(d, path, "lines.json")
    save(path, lines)
    append(
        d,
        "document_changed",
        doc="lines",
        by=by,
        reason="the line's money measure follows the approved Compass",
        replaced=old_hash,
        file_hash=file_hash(path),
    )
    print(
        f"The business has one line, so its money measure now follows the Compass: '{stated}'"
        + (f" (it was '{was}')." if was else ".")
    )


def cmd_compass(a):
    """Write the Compass from six plain answers, without editing a file by hand."""
    d = a.dir
    person(d, a.by, "write the Compass")
    path = os.path.join(d, "COMPASS.json")
    c = load(path)
    if a.why:
        c["why_we_exist"]["text"] = a.why
    if a.who:
        c["who_we_serve_best"]["traits"] = a.who
    if a.offer:
        c["what_we_offer"]["offers"] = [{"name": x} for x in a.offer]
    if a.wont:
        c["what_we_will_not_do"]["items"] = a.wont
    if a.bet:
        bets = []
        for b in a.bet:
            text, _, rest = b.partition("|")
            kill, _, due = rest.partition("|")
            if not kill.strip():
                fail('each --bet is "the bet | what would tell you it has failed"')
            bet = {"bet": text.strip(), "kill_criterion": kill.strip()}
            if due.strip():  # before there is a baseline: a zero bar now, and the date its number is due
                try:
                    bet["number_due"] = dt.date.fromisoformat(due.strip()).isoformat()
                except ValueError:
                    fail("the third part of a --bet is the date its number is due, as YYYY-MM-DD")
            bets.append(bet)
        c["where_we_are_heading"]["bets"] = bets
    if a.money_measure:
        c["how_we_know"]["money_measure"] = a.money_measure
    if a.trust_measure:
        c["how_we_know"]["trust_measure"] = a.trust_measure
    import tempfile

    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(c, f)
    a.doc, a.file, a.reason = "compass", f.name, a.reason
    try:
        cmd_put(a)
    finally:
        os.unlink(f.name)


def cmd_place(a):
    """Declare a place inference may run, in the boundaries (spec §10.1). The boundaries change as any
    governed document does: checked, the earlier version kept, the approval cleared, the change recorded."""
    d = a.dir
    person(d, a.by, "declare where inference may run")
    if not re.fullmatch(r"[a-z0-9][a-z0-9_.-]{0,47}", a.name):
        fail("--name is a short label in lower case letters, digits, dots, dashes or underscores")
    what = a.what.strip()
    if not what or len(what) > 200 or not what.isprintable():
        fail("--what is one line of up to 200 characters saying what the place is")
    b = load(os.path.join(d, "BOUNDARIES.json"))
    rules = b.setdefault("inference", {"places": {}, "classes": {}})
    if not isinstance(rules, dict) or not isinstance(rules.get("places"), dict):
        fail("the boundaries do not state where inference may run in a form that can be read. Run `validate`")
    first = not rules["places"]
    rules["places"][a.name] = what
    import tempfile

    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(b, f)
    a.doc, a.file = "boundaries", f.name
    try:
        cmd_put(a)
    finally:
        os.unlink(f.name)
    if first:
        print(
            "The boundaries now name where inference may run, so every seat states its place: "
            "`set runs_in --seat SEAT --value " + a.name + "`. A seat that does not is refused at the gate."
        )


def compass_gaps(c):
    gaps = []
    if not c["why_we_exist"].get("text"):
        gaps.append("why we exist")
    if not c["who_we_serve_best"].get("traits"):
        gaps.append("who we serve best")
    if not c["what_we_offer"].get("offers"):
        gaps.append("what we offer")
    if not c["what_we_will_not_do"].get("items"):
        gaps.append("what we will not do")
    if not c["where_we_are_heading"].get("bets"):
        gaps.append("where we are heading")
    if not (c["how_we_know"].get("money_measure") and c["how_we_know"].get("trust_measure")):
        gaps.append("how we know it is working")
    return gaps


def may_approve(d, ref):
    """The people the role map names to approve this document: by its full reference
    (role:finance), or failing that by its kind (role). None when nobody is named."""
    named = load(os.path.join(d, "roles", "role-map.json")).get("approvers", {})
    return named.get(ref) or named.get(ref.partition(":")[0])


def reread_by_seats(d, schema, ref):
    """A seat's entry file carries what it reads from approved documents. Once one is approved, the
    entry files that carry it are written again, so what was waiting on the approval reaches the seat."""
    from .entry import refresh_entry  # the entry file is written from documents, never the reverse

    if schema not in ("role-pack", "compass", "boundaries"):
        return
    for s in seats(d):
        if schema != "role-pack" or "role:" + s.get("role", "") == ref:
            refresh_entry(d, s["id"])


def cmd_sign(a):
    """A named person approves a governed document as it stands. The approval is
    written into the file and into the record with the file's hash, so a later
    edit is distinguishable from what was approved."""
    d = a.dir
    person(d, a.by, "approve a document")
    named = may_approve(d, a.doc)
    if named and a.by not in named:
        fail(f"{a.doc} is approved by {' or '.join(named)}, as the role map states")
    if a.doc == "priorities":  # the weekly review (spec §5)
        path = os.path.join(d, "PRIORITIES.json")
        if not load(path).get("items"):
            fail("the list is empty. A weekly review signs the work it ranked: add at least one item first")
        drives = ("PRIORITIES", "PLAN", "POSITION", "SIGNALS", "policy")  # what the order is computed from
        wrong = [x for x in validate(d) if x.startswith(drives)]
        if wrong:
            more = f" (and {len(wrong) - 1} more: run `validate`)" if len(wrong) > 1 else ""
            fail(f"the list cannot be signed as it stands. {wrong[0]}{more}")
        pri = load(path)
        pri["reviewed_by"], pri["reviewed_on"] = a.by, today().isoformat()
        monday = today() - dt.timedelta(days=today().weekday())
        pri["week_of"] = monday.isoformat()  # the list is the list for the week it was signed in
        for k in ("money", "trust", "hours"):
            if getattr(a, k) is not None:
                pri["scoreboard"][k] = getattr(a, k)
        save(path, pri)
        e = append(d, "priorities_reviewed", by=a.by, scoreboard=pri["scoreboard"], file_hash=file_hash(path))
        print(f"{e['id']}: priority list reviewed by {a.by}")
        return
    path, rel, schema, approved = doc_ref(d, a.doc)
    if not approved:
        fail(
            f"{rel} carries no approval and needs none: a change to it is recorded when it is saved with "
            "`put`. `validate` reports anything it still lacks"
        )
    decider = load(os.path.join(d, "roles", "role-map.json")).get("decider")
    if a.doc == "rights" and not named and decider and a.by != decider:
        fail(f"decision rights are approved by {decider}, who decides for this business")
    if not os.path.exists(path):
        fail(f"there is no {rel} yet. Write it with `put`, then approve it")
    doc = load(path)
    if schema == "role-pack":
        # A role pack is what a seat takes instruction from. It is approved by the person who answers for
        # the role, or by someone the role map names for it. A business of one person is that person.
        answers = doc.get("accountable_person")
        ppl = people(d)
        if a.by != answers and a.by not in (named or []) and len(ppl) > 1:
            fail(
                f"{a.doc} is approved by its accountable person, {answers or 'who is not named'}, or by a "
                "person the role map names under approvers for it"
            )
    if schema == "compass" and compass_gaps(doc):
        fail(
            "the Compass cannot be signed yet. Still empty: "
            + ", ".join(compass_gaps(doc))
            + ". Fill them with `compass`"
        )
    if schema == "boundaries" and a.mechanism:
        doc["enforced_outside_agent"] = {"enforced": True, "mechanism": a.mechanism, "attested_by": a.by}
    doc["approval"] = {"approved_by": a.by, "approved_on": today().isoformat(), "reason": a.reason or ""}
    save(path, doc)
    e = append(d, "document_approved", doc=a.doc, by=a.by, file_hash=file_hash(path), reason=a.reason)
    print(f"{e['id']}: {rel} approved by {a.by}")
    reread_by_seats(d, schema, a.doc)
    if schema == "compass":
        one_line_follows(d, doc, a.by)
        print(f'This is now what every seat reads first: "{clean(doc["why_we_exist"]["text"], 200)}"')


ATTESTATIONS = {
    "staff-told": (
        "Everyone whose work a seat touches has been told which seats operate, what they may do, what is "
        "recorded and why (or the business has no staff)"
    ),
    "roles-statement": "The business has told its people how it intends to treat roles the change affects",
    "record-use-about-people": (
        "What the record shows about a person is used to run the process and to develop that person, "
        "never to rate, rank or pay; it informs discipline or dismissal only for a specific incident or "
        "where the law requires, with notice given beforehand, a named person deciding on more than the "
        "record, and the person concerned shown the record and heard"
    ),
    "privacy-and-consultation": (
        "The effect on people's privacy has been assessed, and any notice or consultation the "
        "business owes has been completed"
    ),
    "knowledge-with-consent": (
        "Knowledge captured from people is captured with their informed agreement and credited to them"
    ),
}


# Stage 0 (spec §14.2): what a business being formed attests before it leaves the stage.
FOUNDING = {
    "formed": "The business is formed and the agreement between its founders is signed",
    "first-revenue": "A customer has paid for work, and the money has been received",
    "first-commitment": (
        "A party outside the organization has committed to the work in writing: a grant awarded, a "
        "mandate given, or a signed request from those it serves"
    ),
}
# Someone outside wants the work. One of these shows it: the first for an organization that sells its
# work, the second for one that does not.
DEMAND = ("first-revenue", "first-commitment")


PRACTICES = {
    "core-changes-reviewed": (
        "A change to a core field of the Compass is reviewed by every owner the business names"
    ),
    "account-owners-named": (
        "Each client has one account owner of record, and someone is named to decide when lines collide"
    ),
    "errors-become-cases": (
        "Every reversal, complaint or error a person catches is added to that category's evaluation set"
    ),
    "metering-independent": (
        "Token and spend figures come from the provider's meter or a gateway, "
        "and never from a seat's own report"
    ),
    "zones-enforced": "Zones are enforced outside the agent, by the mechanism stated in the boundaries",
}


def cmd_attest(a):
    """Some requirements bind the business and cannot be tested by a tool. A named
    person attests to each, in the record, and answers for it."""
    d = a.dir
    if a.what == "list":
        got = {e["what"]: e for e in read_record(d) if e["type"] == "attestation"}
        for title, table in (
            ("Owed to people (needed for adoption level 2)", ATTESTATIONS),
            ("Practices", PRACTICES),
            ("Founding (needed to leave Stage 0)", FOUNDING),
        ):
            print(title)
            for k, text in table.items():
                e = got.get(k)
                print(
                    f"  [{'ok' if e else '--'}] {k}: {text}"
                    + (f"  (attested by {e['by']}, {local_date(e['ts'])})" if e else "")
                )
        return
    person(d, a.by, "attest")
    table = {**ATTESTATIONS, **PRACTICES, **FOUNDING}
    decider = load(os.path.join(d, "roles", "role-map.json")).get("decider")
    if a.what in FOUNDING and a.by != decider:
        fail(f"what Stage 0 asks for is attested by {decider or 'the decider, and none is named'}")
    if a.what not in table:
        fail("unknown attestation. Run `attest <folder> list`")
    e = append(d, "attestation", what=a.what, statement=table[a.what], by=a.by, note=a.note)
    print(f"{e['id']}: {a.by} attests: {table[a.what]}")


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
    """Who may propose a kind: a listed person, or a seat of this business. Anyone else is refused."""
    names = sorted(people(d))
    ids = sorted(s["id"] for s in seats(d))
    if not by or by not in names + ids:
        fail(
            "only a listed person or a seat of this business may propose a kind. Give --by with one of: "
            + ", ".join(names + ids)
        )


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
    proposer(d, by)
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
    p = cmd("compass", cmd_compass, "write the Compass from six plain answers")
    p.add_argument("--by", required=True)
    p.add_argument("--why", help="why we exist: what you do for clients that matters")
    p.add_argument("--who", action="append", help="who we serve best: one trait per use")
    p.add_argument("--offer", action="append", help="what we offer: one offer per use")
    p.add_argument("--wont", action="append", help="what we will not do: one per use")
    p.add_argument(
        "--bet", action="append", help='where we are heading: "the bet | what would tell you it has failed"'
    )
    p.add_argument("--money-measure")
    p.add_argument("--trust-measure")
    p.add_argument("--reason")
    p = cmd("place", cmd_place, "declare a place inference may run, in the boundaries")
    p.add_argument("--name", required=True, help="a short label, for example on-this-machine")
    p.add_argument("--what", required=True, help="one line saying what the place is")
    p.add_argument("--by", required=True)
    p.add_argument("--reason")
    p = cmd("get", cmd_get, "print a governed document")
    p.add_argument("doc")
    p = cmd(
        "put",
        cmd_put,
        "replace a governed document: checked, versioned, recorded, and waiting for approval again",
    )
    p.add_argument("doc")
    p.add_argument("--file", help="the new content as JSON; read from standard input if omitted")
    p.add_argument("--by", required=True)
    p.add_argument("--reason")
    p = cmd(
        "sign",
        cmd_sign,
        "a named person approves a document as it stands, or signs off the weekly priority review",
    )
    p.add_argument("doc")
    p.add_argument("--by", required=True)
    p.add_argument("--reason")
    p.add_argument("--mechanism", help="for boundaries: how zones are enforced outside the agent")
    for f in ("money", "trust", "hours"):
        p.add_argument("--" + f, type=float, help="for priorities: this week's scoreboard figure")
    p = cmd("attest", cmd_attest, "a named person attests to an obligation no tool can test")
    p.add_argument("what")
    p.add_argument("--by")
    p.add_argument("--note")
