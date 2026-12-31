# SPDX-License-Identifier: Apache-2.0
"""What became of an action the gate allowed, and who says so.

Three voices can speak about one allowed action, and each is kept apart from the others wherever an
outcome is shown: the seat (or the tool hook it runs under), a listed person, and the log of the outside
system that carried the action out, read in by a named person with `reconcile`. The kit saw none of them
happen. A difference between what a seat reported and what an outside log shows is evidence about the
seat. It is shown in `trust` and in the brief, and it moves no level, pauses no seat and counts in no
criterion of a promotion."""

import os
import re

from .base import clean, fail, load
from .record import by_the_seat, of
from .screen import by_reference, has_contact
from .seal import ERASED
from .signing import signing_state

# What `done` accepts, and the word the record keeps for each. `ok` is the record's word for succeeded.
RECORDED_AS = {"ok": "ok", "succeeded": "ok"} | {w: w for w in ("failed", "cancelled", "reversed", "unknown")}
SAID = {
    "ok": "succeeded",
    "failed": "failed",
    "cancelled": "was cancelled and never ran",
    "reversed": "ran and was reversed",
    "unknown": "is not known",
}
VOICES = {"seat": "the seat", "hook": "the tool hook", "person": "a person"}
# What a comparison with an outside log found for one allowed action. The last four need a person's look.
FINDINGS = {
    "confirmed": "as reported",
    "settled": "reported as not known, and the log says",
    "differs": "not as reported",
    "not_in_log": "reported under a reference the log does not hold",
    "unreported": "never reported, and in the log",
    "other_run": "reported under a reference that belongs to another run",
}
TO_LOOK_AT = ("differs", "not_in_log", "unreported", "other_run")
COUNTS = (
    "runs", *FINDINGS, "unmatched", "before_record", "ambiguous", "ambiguous_excess", "no_state", "not_judged",
)  # fmt: skip
LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
MAX_RUN_ID = 200
WITH_CREDENTIALS = re.compile(r"://[^/\s]*@")
HEX = re.compile(r"[0-9a-f]{64}")


# ------------------------------------------------------------------ the outside reference


def outside_systems(d):
    """The systems the folder's register declares, by id, with the person who answers for each."""
    path = os.path.join(d, "REGISTER.json")
    entries = load(path).get("entries", []) if os.path.exists(path) else []
    return {x["id"]: x.get("owner") for x in entries if x.get("kind") == "system"}


def declared_system(d, label):
    """The label of an outside system, or a refusal. It is the id of a `system` in the register and a plain
    name, so an address, with or without credentials in it, is never taken for one."""
    if not LABEL.fullmatch(label or ""):
        fail(
            "--system is a short label of letters, digits, dots, hyphens and underscores, and never an address. "
            "Use the id of a system in the register (`owns <folder> list --kind system`)"
        )
    if label not in outside_systems(d):
        fail(
            f"the register holds no system '{label}'. A listed person adds it with `owns <folder> add "
            f"--kind system --id {label} --name NAME --owner PERSON --by PERSON`"
        )
    return label


def run_id_fault(run):
    """Why a run identifier cannot be kept, or None. It is stored exactly as given, so it is never trimmed
    or repaired."""
    if not isinstance(run, str):
        return "is not text. Write it in quotation marks"
    if not run or len(run) > MAX_RUN_ID:
        return f"must be from 1 to {MAX_RUN_ID} characters"
    if run != run.strip() or any(not c.isprintable() for c in run):
        return "holds a control or invisible character, or a space at one end"
    if run == ERASED or WITH_CREDENTIALS.search(run):
        return "is not an identifier: it is an address with a sign-in name in it, or the mark of an erasure"
    return None


def reference(d, rec, gate_id, system, run):
    """The outside reference a report carries, as the fields to record, or none. One run belongs to one
    allowed action, so a run already given for another action is refused."""
    if system is None and run is None:
        return {}
    if system is None or run is None:
        fail("give --system and --run together: the system's label and the identifier it gave the run")
    declared_system(d, system)
    why = run_id_fault(run)
    if why:
        fail(f"the run identifier {why}")
    if by_reference(d) and has_contact(run):
        fail(
            "the run identifier reads as an email address or a telephone number, which this folder keeps out of "
            "what a seat writes. Report the outcome without --system and --run, and say so to a person"
        )
    replaced = corrected_reports(rec)
    for e in rec:
        same = (e.get("outside_system"), e.get("outside_run")) == (system, run)
        if same and e["type"] == "carried_out" and e.get("ref") != gate_id:
            by = replaced.get(e["id"])
            if by and by.get("outside_run"):  # a person has since said that action was another run
                continue
            fail(
                f"that run of {system} is already given for {e['ref']}. One run belongs to one allowed action"
            )
    return {"outside_system": system, "outside_run": run}


def by_a_person(e):
    """Whether a listed person made this report themselves, and not the seat or its hook."""
    return voice(e) == "person" and isinstance(e.get("by"), str) and not by_the_seat(e)


def by_the_hook(e):
    """Whether the tool hook made this report, which says what the call itself returned."""
    return voice(e) == "hook" and e.get("origin") == "hook"


def displaced(e, earlier, unsigned):
    """The earlier reports of the same action that this one takes the place of, or None where it may not. The
    hook's stands over the seat's, and a listed person's, signed where the record requires it, over both. A
    person's takes the place of another person's only with a stated reason."""
    if finding_fault(e):  # which asks that a person or the hook made it
        return None
    if by_a_person(e):
        silent = any(by_a_person(x) for x in earlier) and not e.get("reason")
        return None if e["id"] in unsigned or silent else earlier
    return None if any(by_a_person(x) or by_the_hook(x) for x in earlier) else earlier


def corrected_reports(rec):
    """The reports a later one took the place of, as {id: the entry that stands}. A listed person's report does
    this to what the seat or its hook said of the same action, and the hook's to what the seat said. An entry
    that claims to and may not is in the map with None, so no reader takes it for a report. Every reader of
    what became of an action asks this, and all the entries stay in the record."""
    said = {e["id"]: e for e in rec if e.get("supersedes") and e["type"] == "carried_out"}
    if not said:
        return {}
    unsigned = {i for i, _ in signing_state(rec, set(said))[3]}
    out, before = {}, {}
    for e in rec:
        if e["type"] != "carried_out":
            continue
        earlier = before.setdefault(e.get("ref"), [])
        if e["id"] in said:
            gone = displaced(e, earlier, unsigned)
            out.update({e["id"]: None} if gone is None else {x["id"]: e for x in gone})
        earlier.append(e)
    return out


def follows(earlier, outcome, given, gate_id, who="seat", reason=None):
    """What this report does to the earlier ones, as the field to record, or none for a first report. There is
    one report for each allowed action, and a later entry may add three things: that an action reported as done
    was since reversed, the outside reference an earlier report left out, and what became of one reported as
    not known. A listed person may also confirm or correct what the seat or its hook reported, and theirs then
    stands.
    The hook reports what the call returned, so its first report is never refused because the seat spoke
    before it: it takes the place of the seat's, unless it does not know. Once a person has said what became
    of an action, the seat and the hook may add only a missing reference, and a listed person may correct that
    report with a stated reason. `who` is one of VOICES."""
    if not earlier:
        return {}
    last, is_person = earlier[-1], who == "person"
    held = [(e["outside_system"], e["outside_run"]) for e in earlier if e.get("outside_run")]
    has_reference = bool(held)
    settled = any(by_a_person(e) for e in earlier)
    if settled and not is_person and (outcome != last.get("outcome") or has_reference or not given):
        fail(
            f"a person has already said what became of {gate_id}, and a report by the seat or its tool hook does not "
            "change that. Tell a listed person, who can record it with `done --by NAME`"
        )
    if who == "hook" and not any(by_the_hook(e) for e in earlier):
        return {} if outcome == "unknown" else {"supersedes": last["id"]}
    if is_person and not settled and outcome == last.get("outcome") != "unknown":
        return {
            "supersedes": last["id"]
        }  # a confirmation, which then stands over any later report but a person's
    if not (given and has_reference):
        if outcome == "reversed" and last.get("outcome") in ("ok", "unknown"):
            return {"adds_to": last["id"]}
        if given and outcome == last.get("outcome"):
            return {"adds_to": last["id"]}
        if last.get("outcome") == "unknown" and outcome != "unknown":
            return {}  # the first report that says what happened, so it is read as a first report is
    other_run = given and has_reference and (given["outside_system"], given["outside_run"]) != held[-1]
    if is_person and (outcome != last.get("outcome") or other_run):
        if settled and not reason:
            said = next(e for e in reversed(earlier) if by_a_person(e))
            fail(
                f"{clean(said['by'], 80)} has already said what became of {gate_id} ({said['id']}). To correct that "
                "report, give --reason with why. Both stay in the record, and yours is then read"
            )
        return {"supersedes": last["id"]}
    fail(
        f"what became of {gate_id} is already recorded. A later report may say that a finished action was reversed, "
        "or repeat the same outcome with the --system and --run an earlier one left out. A listed person may correct "
        "a report with another outcome and `--by NAME`, and with `--reason` where a person made it"
    )


def reporter(by, hooked):
    """Who a new report is from. A report with no person named is read as the seat's own."""
    return "person" if by else "hook" if hooked else "seat"


def voice(e):
    """Who made a report, for an entry of any age: what it states, or what its other fields say."""
    stated = e.get("reported_by")
    return stated if stated in VOICES else reporter(e.get("by"), e.get("origin") == "hook")


# ------------------------------------------------------------------ reading what the record holds


def _text(v):
    return v is None or isinstance(v, str)


def finding_fault(e):
    """Why an entry about an outcome is not in the form the kit writes, or None. An entry typed into the
    record by hand is caught here and never read."""
    t = e["type"]
    if t == "carried_out":
        if e.get("outcome") not in SAID:
            return "its outcome is not one the record keeps"
        if e.get("reported_by") not in (None, ERASED, *VOICES):
            return "it does not say in a known word who reported it"
        if (e.get("outside_system") is None) != (e.get("outside_run") is None):
            return "it holds half an outside reference"
        if not all(_text(e.get(k)) for k in ("outside_system", "outside_run", "adds_to", "supersedes")):
            return "its outside reference, or the report it names, is not text"
        if e.get("supersedes") and not by_a_person(e) and not by_the_hook(e):
            return (
                "it takes the place of an earlier report, which only a listed person's report may do, or the tool "
                "hook's where the seat spoke first"
            )
    elif t == "outside_finding":
        if e.get("status") not in FINDINGS or not isinstance(e.get("ref"), str):
            return "it does not name an allowed action and a finding"
        if (e.get("outcome") in SAID) == (e["status"] == "not_in_log"):
            return "its finding and the state it gives do not agree"
        if not all(_text(e.get(k)) for k in ("outside_system", "outside_run", "run_time", "report")):
            return "its outside reference is not text"
    elif t == "reconciliation":
        counts = e.get("counts")
        if not isinstance(counts, dict) or set(counts) != set(COUNTS):
            return "its counts are not those a reconciliation keeps"
        if any(isinstance(v, bool) or not isinstance(v, int) or v < 0 for v in counts.values()):
            return "a count is not a whole number, zero or more"
        listed = e.get("unmatched") or []
        if not isinstance(listed, list) or not all(
            isinstance(x, dict) and set(x) == {"run", "state"} and all(isinstance(v, str) for v in x.values())
            for x in listed
        ):
            return "its unmatched runs are not a list of identifiers and states"
    named = isinstance(e.get("by"), str) and HEX.fullmatch(str(e.get("file_hash")))
    if t in ("outside_finding", "reconciliation") and not named:
        return "it does not name the person who read the log in and the hash of the file"
    return None


def outcome_faults(rec):
    """For `validate`: each entry about an outcome that is not in its own form, or that takes the place of a
    report it may not, which is left out."""
    refused = {i for i, by in corrected_reports(rec).items() if by is None}
    return [
        f"record: {e['id']} (carried_out) is not read, since it takes the place of a report it may not correct"
        for e in rec
        if e["id"] in refused and not finding_fault(e)
    ] + [
        f"record: {e['id']} ({e['type']}) is not read, since {why}"
        for e in rec
        for why in [finding_fault(e)]
        if why
    ]


def from_logs(rec):
    """The entries `reconcile` wrote, in order: those in their own form and, where the record requires signed
    acts, validly signed."""
    got = [e for e in rec if e["type"] in ("outside_finding", "reconciliation") and not finding_fault(e)]
    ids = {e["id"] for e in got}
    bad = {i for i, _ in signing_state(rec, ids)[3]} if got else set()
    return [e for e in got if e["id"] not in bad]


def as_now(e, replaced):
    """A finding with its report as it now stands: where a person has since corrected the report it was made
    against, the log is compared with the correction."""
    r = replaced.get(e.get("report"))
    if r is None or e["status"] not in ("confirmed", "differs", "settled"):
        return e
    status = (
        "settled" if r["outcome"] == "unknown" else "confirmed" if r["outcome"] == e["outcome"] else "differs"
    )
    return dict(e, report=r["id"], status=status)


def described(e, reports):
    """One finding in words: what was reported and by whom, and what the outside log shows."""
    r = reports.get(e.get("report"))
    said = f"{VOICES[voice(r)]} said it {SAID[r['outcome']]}" if r else "nobody reported what became of it"
    log = {
        "not_in_log": "the outside log holds no such run",
        "other_run": "the outside log has that reference for another run ("
        + " and ".join(clean(x, 80) for x in e.get("reasons") or ["no reason kept"])
        + ")",
    }.get(e["status"], f"the outside log says it {SAID.get(e.get('outcome'), 'is not known')}")
    return f"{clean(e['ref'], 20)}: {said}, and {log}"


def _reports(rec):
    return {e["id"]: e for e in rec if e["type"] == "carried_out" and not finding_fault(e)}


def outcome_summary(rec, start, seat_id, category):
    """For `trust`: what became of the seat's allowed actions since its level began, each voice apart. It
    holds the ids of gate entries and no outside identifier, since a promotion keeps a copy of it."""
    reports, read, replaced = _reports(rec), {e["id"] for e in from_logs(rec)}, corrected_reports(rec)
    last, said, logs, corrected = {}, {}, {}, []
    for e in rec[start + 1 :]:
        if (e.get("seat"), e.get("category")) != (seat_id, category):
            continue
        if e["id"] in replaced:
            r = replaced[e["id"]]
            if r and e["id"] in reports and (by_a_person(r) or r["outcome"] != e["outcome"]):
                did = "confirmed" if r["outcome"] == e["outcome"] else "corrected"
                who = (
                    f"{clean(r['by'], 80)} {did} that" if by_a_person(r) else "the tool hook's report stands"
                )
                corrected.append(
                    f"{clean(e['ref'], 20)}: {VOICES[voice(e)]} said it {SAID[e['outcome']]} ({e['id']}), and "
                    f"{who}: it {SAID[r['outcome']]} ({r['id']})"
                )
        elif e["id"] in reports:
            said[(e.get("ref"), voice(e))] = last[e.get("ref")] = e["outcome"]
        elif e["type"] == "outside_finding" and e["id"] in read:
            logs[e["ref"]] = as_now(e, replaced)
            if e.get("outcome") and e["status"] != "other_run":
                last[e["ref"]] = e["outcome"]
    counted = {e.get("on") for e in of(rec, "reversal", seat_id, category)}
    look = [e for e in logs.values() if e["status"] in TO_LOOK_AT]
    return {
        "said": {
            who: {o: n for o in SAID if (n := sum(1 for k, v in said.items() if k[1] == who and v == o))}
            for who in VOICES
        },
        "superseded": corrected[-50:],
        "superseded_count": len(corrected),
        "outside_log": {s: n for s in FINDINGS if (n := sum(1 for e in logs.values() if e["status"] == s))},
        "to_look_at": [described(e, reports) for e in look[:50]],
        "to_look_at_count": len(look),
        "reversed_not_counted": sorted(k for k, v in last.items() if v == "reversed" and k not in counted),
    }


def outcome_lines(s):
    """What `trust` prints of that summary. Nothing where nothing was reported or read in."""
    out = []
    for who, got in s["said"].items():
        if got:
            told = ", ".join(f"{n} {'succeeded' if o == 'ok' else o}" for o, n in got.items())
            out.append(f"Allowed actions, as {VOICES[who]} says: {told}.")
    if s["superseded_count"]:
        out.append(
            f"Reports superseded by a person's or the tool hook's, and counted nowhere above: {s['superseded_count']}."
        )
        out += ["  " + x + "." for x in s["superseded"][-10:]]
    if s["outside_log"]:
        told = ", ".join(f"{n} {FINDINGS[k]}" for k, n in s["outside_log"].items())
        out.append(f"Allowed actions, as an outside system's log says: {told}.")
    out += ["  " + x + "." for x in s["to_look_at"][:10]]
    if s["to_look_at_count"] > 10:
        out.append(f"  {s['to_look_at_count'] - 10} more are in the record, as outside_finding entries.")
    if s["reversed_not_counted"]:
        n = len(s["reversed_not_counted"])
        out.append(
            f"{n} allowed action(s) reversed and not in the reversal rate: {', '.join(s['reversed_not_counted'][:10])}"
            ". A person who judges one to be a reversal of the seat's work records it with `log reversal --on ID`."
        )
    if out:
        out.append("What is said of allowed actions here is shown and counts in no criterion.")
    return out


WEEKLY = ("promotion", "demotion", "incident", "overrun", "reversal")


def weekly_event(e, replaced=()):
    """How an entry is named among a week's events, or None where it is not one. An action reported or
    found reversed stands beside the reversals a person recorded, unless a person has since corrected that
    report (`replaced`, from `corrected_reports`)."""
    if e["id"] in replaced:
        return None
    if e["type"] in WEEKLY:
        return e["type"]
    if finding_fault(e) or e.get("outcome") != "reversed" or e.get("status") == "other_run":
        return None
    return {"carried_out": "action reversed", "outside_finding": "action reversed, by an outside log"}.get(
        e["type"]
    )


def can_have_incident(rec, on, seat_id, category):
    """An incident a person ties, with `log incident --on`, to a request at the gate or a report of what
    became of one."""
    e = next((x for x in rec if x["id"] == on and x["type"] in ("gate", "carried_out")), None)
    if not e:
        fail(f"{on} is not a request at the gate or a report of what became of one. Give the id of either")
    if e.get("seat") != seat_id or (category and e.get("category") != category):
        fail(f"{on} is not about {seat_id}" + (f" in {category}" if category else ""))


def can_be_reversed(rec, on, seat_id, category):
    """A reversal a person ties to an allowed action, with `log reversal --on`, counts once."""
    g = next((e for e in rec if e["id"] == on and e["type"] == "gate"), None)
    if not g or g.get("decision") != "allow" or (g.get("seat"), g.get("category")) != (seat_id, category):
        fail(f"{on} is not an action the gate allowed this seat in {category}")
    if any(e["type"] == "reversal" and e.get("on") == on for e in rec):
        fail(f"the reversal of {on} is already recorded. Each counts once")


# ------------------------------------------------------------------ the brief


def logs_to_read(d, rec, seats, for_):
    """For `brief`: each reconciliation that found something one of these people answers for, as (entry,
    findings of theirs, whether the runs that passed no gate are theirs), until they acknowledge it. A
    seat's findings go to its accountable person. Runs that match no allowed action go to the person who
    answers for the system in the register, and to the decider."""
    read = from_logs(rec)
    if not read:
        return []
    cleared = {(e.get("ref"), e.get("by")) for e in rec if e["type"] == "acknowledged"}
    owners, decider = outside_systems(d), load(os.path.join(d, "roles", "role-map.json")).get("decider")
    answers = {s["id"]: s.get("accountable_person") for s in seats}
    out, found, replaced = [], [], corrected_reports(rec)
    for e in read:
        if e["type"] == "outside_finding":
            found.append(as_now(e, replaced))
            continue
        theirs, found = found, []
        waiting = {n for n in for_ if (e["id"], n) not in cleared}
        mine = [
            f
            for f in theirs
            if (f["status"] in TO_LOOK_AT or f.get("outcome") == "reversed")
            and answers.get(f.get("seat"), decider) in waiting
        ]
        passed_by = e["counts"]["unmatched"] + e["counts"]["ambiguous_excess"]
        no_gate = bool(passed_by and {owners.get(e.get("outside_system")), decider} & waiting)
        if mine or no_gate:
            out.append((e, mine, no_gate))
    return out


def say_logs(rec, logs, k, n, who):
    """For `brief`: each of those reconciliations as an item to look at. Returns the count so far."""
    reports = _reports(rec)
    for e, mine, no_gate in logs:
        k += 1
        print(
            f"\n{k} of {n}  OUTSIDE LOG  {e['id']}   {clean(e.get('outside_system'), 64)}, read in by {e['by']}"
        )
        if no_gate:
            print("  " + passed_no_gate(e["counts"]))
            shown = [
                f"{clean(x['run'], 80)} ({'succeeded' if x['state'] == 'ok' else clean(x['state'], 20)})"
                for x in (e.get("unmatched") or [])[:5]
            ]
            if shown:
                print("  Among them: " + ", ".join(shown))
        for f in mine[:10]:
            print(f"  {clean(f.get('seat'), 40)} / {clean(f.get('category'), 40)}  {described(f, reports)}.")
        if len(mine) > 10:
            print(f"  {len(mine) - 10} more are in the record, as outside_finding entries.")
        print("  Nothing was decided on this: no level moved and no seat was paused.")
        print(f"  After you have looked: ack --id {e['id']} --by {who}")
    return k


def passed_no_gate(counts):
    """The runs an outside log holds that no allowed action accounts for, in one or two sentences."""
    out = []
    if counts["unmatched"]:
        out.append(
            f"{counts['unmatched']} run(s) in the log match no action the gate allowed. They reached the outside "
            "system without passing the gate, or were allowed and reported with no reference."
        )
    if counts["ambiguous_excess"]:
        out.append(
            f"At least {counts['ambiguous_excess']} more did as well: the log holds more runs of one action with "
            "the same arguments than the gate allowed."
        )
    return " ".join(out)
