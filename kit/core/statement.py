# SPDX-License-Identifier: Apache-2.0
"""A conformance statement: one page a business can hand to a funder, a board, an insurer or an auditor.

Everything on it is read from the folder and its record, and a reader with the folder can reproduce it.
It is an account of where the business stands. It is not an audit, and nobody has certified it."""

import collections
import glob
import os

from .adoption import conformance, stage
from .base import SPEC_VERSION, load, now, people, seats
from .extend import declared, mark
from .record import approved_version, read_record, stopped_seats, verify_chain
from .switches import seat_is_stopped

LEVEL_NAMES = {0: "not yet conforming", 1: "Compass", 2: "Record", 3: "Governed", 4: "Compounding"}
SEAT_LEVELS = ("Observer", "Junior", "Senior", "Principal")
SIGNED = (("compass", "COMPASS.json", "Compass"), ("boundaries", "BOUNDARIES.json", "Boundaries"))
SIGNED += (("rights", "RIGHTS.json", "Decision rights"),)


def conformance_statement(d):
    """The statement as Markdown."""
    rec = read_record(d)
    level, missing = conformance(d)
    rm = load(os.path.join(d, "roles", "role-map.json"))
    name = next((e.get("name") for e in rec if e["type"] == "init"), None) or os.path.basename(d.rstrip("/"))
    mods = declared(d)
    intact, said = verify_chain(d)
    out = [
        f"# Conformance statement: {name}",
        "",
        f"Made {now().isoformat(timespec='minutes')} by the reference kit for AI-BDLC {SPEC_VERSION}, from "
        "the folder and its decision record alone. It states where the organization stands. It is not an "
        "audit and no one has certified it. A reader who holds the folder can reproduce every line.",
        "",
        "## Standing",
        "",
        f"- Conformance level {level} of 4: {LEVEL_NAMES[level]}.",
        f"- Folder written under specification {mark(d).get('specification', 'not stated')}"
        + (f", contract {mark(d)['apiVersion']}" if mark(d).get("apiVersion") else "")
        + ".",
        "- Modules declared: "
        + (
            ", ".join(n + (f" {v}" if v else "") for n, v in mods) or "none beyond the core"
            if mods
            else "none"
        )
        + ".",
    ]
    if stage(d, rec) == "foundation":
        out.append("- The organization is in Stage 0, foundation, and is still being formed.")
    for n in (0, 1, 2, 3, 4):
        for m in missing.get(n, []):
            out.append(f"- {'To leave Stage 0' if n == 0 else f'To reach level {n}'}: {m}.")
    out += ["", "## People", ""]
    out.append(f"- {len(people(d))} listed {'person' if len(people(d)) == 1 else 'people'}.")
    out.append(f"- {rm.get('decider') or 'No one'} decides for the organization.")
    if rm.get("outside_person"):
        out.append(f"- {rm['outside_person']} is named as the person outside it.")
    out += ["", "## What a person has approved", ""]
    for doc, rel, title in SIGNED:
        path = os.path.join(d, rel)
        if not os.path.exists(path):
            out.append(f"- {title}: not stated.")
            continue
        signed = [e for e in rec if e["type"] == "document_approved" and e.get("doc") == doc]
        if not signed:
            out.append(f"- {title}: not approved.")
            continue
        current = approved_version(d, path, rel, doc)[1]
        out.append(
            f"- {title}: approved by {signed[-1].get('by')} on {signed[-1]['ts'][:10]}"
            + ("." if current else ". Changed since; the approved version is the one in force.")
        )
    packs = [
        p for p in sorted(glob.glob(os.path.join(d, "roles", "*.json"))) if not p.endswith("role-map.json")
    ]
    approved = sum(1 for p in packs if load(p).get("approval", {}).get("approved_by"))
    out.append(f"- Role packs: {approved} of {len(packs)} approved.")
    sets = [load(p) for p in sorted(glob.glob(os.path.join(d, "evaluations", "*.json")))]
    with_cases = sum(1 for s in sets if s.get("cases"))
    out.append(f"- Kinds of task with evaluation cases: {with_cases} of {len(sets)}.")
    out += ["", "## Agent seats", ""]
    tally = collections.Counter()
    all_seats = seats(d)
    for s in all_seats:
        for c in s["categories"].values():
            tally[c["level"]] += 1
    halted = stopped_seats(rec)
    stopped = sum(1 for s in all_seats if seat_is_stopped(s) or s["id"] in halted)
    out.append(f"- {len(all_seats)} seat{'s' if len(all_seats) != 1 else ''}, {stopped} stopped.")
    for lv, title in enumerate(SEAT_LEVELS):
        if tally[lv]:
            what = "acts on nothing" if lv == 0 else "earned on evidence and approved by a person"
            out.append(f"- {tally[lv]} kind{'s' if tally[lv] != 1 else ''} of task at {title} ({what}).")
    out += ["", "## What a named person has attested", ""]
    said_by = [e for e in rec if e["type"] == "attestation"]
    for e in said_by:
        out.append(f"- {e.get('what')}: {e.get('by')}, {e['ts'][:10]}.")
    if not said_by:
        out.append("- Nothing yet.")
    out += ["", "## The record", ""]
    out.append(f"- {len(rec)} entr{'y' if len(rec) == 1 else 'ies'}. On checking: {said}.")
    if rec:
        out.append(f"- Last entry {rec[-1]['id']} at {rec[-1]['ts']}, hash `{rec[-1].get('hash', '')}`.")
        out.append(
            "- This statement holds as of that entry. Anyone holding the folder can confirm the hash with "
            "`verify` and compare."
        )
    if not intact:
        out.insert(2, "**The decision record does not verify. Nothing below should be relied on.**")
        out.insert(3, "")
    return "\n".join(out) + "\n"


def cmd_statement(a):
    text = conformance_statement(a.dir)
    if a.out:
        with open(a.out, "w") as f:
            f.write(text)
        print(a.out)
    else:
        print(text, end="")


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd("statement", cmd_statement, "a one-page conformance statement to hand to a funder or an auditor")
    p.add_argument("--out", help="write the statement to this file")
