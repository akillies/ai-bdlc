# SPDX-License-Identifier: Apache-2.0
"""Comparing the record with the log of an outside system that carried actions out.

A named person exports the system's runs to a file in the neutral form below and reads it in. Each run is
matched to one allowed action, and one entry for each says what the log shows. Runs that match no allowed
action are reported apart: they are actions that reached the outside system without passing the gate.

The file has one JSON object on each line (schemas/outside-run.schema.json):

  run             the identifier the system gave the run, as text
  state           succeeded, failed, cancelled, reversed, or unknown where the log does not say
  time            when it reached that state, ISO 8601 with Z or an offset
  action          optional: the catalogue action's name, or the name of the tool it names
  arguments_hash  optional: the SHA-256 the gate keeps for the action's arguments

A file proves nothing about itself. The entry names the person who read it in and the hash of the file, and
nothing else of its content is kept but identifiers, states and times."""

import datetime as dt
import hashlib
import io
import os
import stat

from .base import KIT, TOO_DEEP, clean, fail, load, now, person, read_json, ts
from .binding import catalogue
from .outcomes import (
    COUNTS,
    FINDINGS,
    HEX,
    RECORDED_AS,
    corrected_reports,
    declared_system,
    from_logs,
    passed_no_gate,
    run_id_fault,
)
from .record import append, append_many, read_record
from .schemas import check
from .screen import has_secret
from .seal import ERASED
from .zones import tool_names

MAX_BYTES = 20_000_000
MAX_RUNS = 100_000
MAX_LISTED = 50  # unmatched runs kept in the entry; the count is always whole
SKEW = dt.timedelta(minutes=5)  # how far the outside system's clock and this one may differ
EARLIEST = dt.datetime(2000, 1, 1)


# ------------------------------------------------------------------ the file


def _constant(name):
    raise ValueError(f"{name} is not a JSON number")


def instant_of(text):
    """A time with Z or an offset, as UTC, or None for any other text."""
    try:
        when = dt.datetime.fromisoformat(text.replace("Z", "+00:00"))
        return when.astimezone(dt.timezone.utc).replace(tzinfo=None) if when.tzinfo else None
    except (ValueError, OverflowError):  # OverflowError: in UTC it falls outside the years a date can hold
        return None


def run_fault(x, schema, latest):
    """What is wrong with one line of the file, or None. `latest` is the last time a run can have ended."""
    errs = []
    check(x, schema, "it", errs)
    if errs:
        return clean(errs[0], 200)
    why = run_id_fault(x["run"])
    if why:
        return f"the run identifier {why}"
    if has_secret({"run": x["run"]}):
        return "the run identifier reads as a password, a key or a token, which the record never holds"
    when = instant_of(x["time"])
    if when is None:
        return f"'{clean(x['time'], 40)}' is not a time in ISO 8601 with Z or an offset"
    if not EARLIEST <= when <= latest:
        return f"the time '{clean(x['time'], 40)}' is before 2000 or in the future"
    if "arguments_hash" in x and not HEX.fullmatch(x["arguments_hash"]):
        return "arguments_hash is not a SHA-256 in lower-case hexadecimal"
    return None


def read_runs(path):
    """The runs in a file, by identifier, and the file's hash. One plain sentence names the line and what is
    wrong with it, and then nothing is recorded: a file read in part would hide what the rest holds."""
    end = ". Nothing was recorded"
    try:
        # Without waiting: a pipe left at the path would otherwise hold the command, and the folder, open.
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
        with os.fdopen(fd, "rb") as f:
            if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
                fail("the log is not an ordinary file" + end)
            raw = f.read(MAX_BYTES + 1)
    except (OSError, ValueError):
        fail("the log cannot be read. Check the path given with --log" + end)
    if len(raw) > MAX_BYTES:
        fail(f"the log is larger than {MAX_BYTES} bytes. Export a shorter period" + end)
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        fail("the log is not text in UTF-8" + end)
    schema = load(os.path.join(KIT, "schemas", "outside-run.schema.json"))
    runs, latest = {}, now() + SKEW
    # `splitlines` would also break at U+2028 inside a text, so the lines are those a text file has.
    for n, line in enumerate(io.StringIO(text, newline=None), 1):
        if not line.strip():
            continue
        try:
            x = read_json(line, _constant)
            why = run_fault(x, schema, latest)
        except ValueError as e:
            why = (
                "it is nested too deeply to read"
                if str(e) == TOO_DEEP
                else "it is not one JSON object with each key once"
            )
        if not why and x["run"] in runs:
            why = f"it repeats the run of line {runs[x['run']]['line']}. Write each run once, in its latest state"
        if not why and len(runs) == MAX_RUNS:
            why = f"the log holds more than {MAX_RUNS} runs. Export a shorter period"
        if why:
            fail(f"line {n} of the log cannot be used: {why}{end}")
        runs[x["run"]] = {
            "run": x["run"],
            "state": RECORDED_AS[x["state"]],
            "time": instant_of(x["time"]),
            "action": x.get("action"),
            "hash": x.get("arguments_hash"),
            "line": n,
        }
    if not runs:
        fail("the log holds no runs" + end)
    return runs, hashlib.sha256(raw).hexdigest()


# ------------------------------------------------------------------ matching


class Actions:
    """The actions the gate allowed, as the record has them: each one's last report, the outside reference
    a report gave it, and what an earlier log showed of it."""

    def __init__(self, d, rec, system):
        self.d, self.system = d, system
        self.gates = {e["id"]: e for e in rec if e["type"] == "gate" and e.get("decision") == "allow"}
        self.report, self.reference, self.elsewhere, self.erased = {}, {}, set(), 0
        replaced = corrected_reports(rec)
        for e in rec:
            if e["type"] != "carried_out" or e.get("ref") not in self.gates:
                continue
            if e["id"] not in replaced:
                self.report[e["ref"]] = e
            elif (replaced[e["id"]] or e).get("outside_run"):
                continue  # a person has since given another reference for this action
            label, run = e.get("outside_system"), e.get("outside_run")
            if ERASED in (label, run):
                self.erased += 1
                self.elsewhere.add(e["ref"])
            elif label == system and isinstance(run, str):
                self.reference.setdefault(e["ref"], run)
            elif label is not None:
                self.elsewhere.add(e["ref"])
        self.history = {}
        for e in from_logs(rec):
            if e["type"] == "outside_finding" and e.get("outside_system") in (system, ERASED):
                self.history.setdefault(e["ref"], []).append(e)
        self._names = {}

    def named(self, g, name):
        """Whether a run's action name is this request's: the action's name, or its tool's name."""
        seat = g.get("seat")
        if seat not in self._names:
            self._names[seat] = {
                x["name"]: tool_names(x.get("tool")) for x in catalogue(self.d, seat)[0] or []
            }
        asked = (g.get("request") or {}).get("action")
        return isinstance(asked, str) and name in [
            asked,
            *tool_names(asked),
            *self._names[seat].get(asked, []),
        ]


def content_of(g):
    held = (g.get("request") or {}).get("action_hash")
    return held if isinstance(held, str) and HEX.fullmatch(held) else None


def act_of(g):
    """What tells one act from another: the approval that released it, or the entry that allowed it."""
    return g.get("approval") or g["id"]


def not_this_run(g, run):
    """Why a run cannot be the action the gate allowed, though a report gave its identifier."""
    out = []
    if run["hash"] and content_of(g) and run["hash"] != content_of(g):
        out.append("it ran with other arguments")
    if run["time"] + SKEW < ts(g["ts"]):
        out.append("it ended before the gate allowed this action")
    return out


def by_reference_given(acts, runs, first, last, counts):
    """The findings for actions whose report gave a reference, and the runs they account for."""
    found, claimed = [], set()
    for ref, given in acts.reference.items():
        g, report, run = acts.gates[ref], acts.report[ref], runs.get(given)
        if run is None:
            if first <= ts(g["ts"]) and ts(report["ts"]) <= last:
                found.append((ref, "not_in_log", None, given, []))
            else:
                counts["not_judged"] += 1
            continue
        reasons = not_this_run(g, run)
        if given in claimed:
            reasons.append("another action was reported under the same reference")
        if reasons:  # the run stays unaccounted for, so it is still looked for below
            found.append((ref, "other_run", run, given, reasons))
            continue
        claimed.add(given)
        found.append((ref, compared_with_log(report, run), run, given, []))
    return found, claimed


def compared_with_log(report, run):
    """What a run's state says of the last report, or `no_state` where the log does not say."""
    if run["state"] == "unknown":
        return "no_state"
    if report is None:
        return "unreported"
    if report["outcome"] == "unknown":
        return "settled"
    return "confirmed" if report["outcome"] == run["state"] else "differs"


def by_content(acts, runs, counts):
    """Findings for runs no report named, matched by the action's name and the hash of its arguments, and
    the runs that match nothing. A match needs one run and one action it can be. Where several runs or
    several actions are alike, which is which cannot be told, and only a surplus of runs is certain."""
    found, unmatched, alike = [], [], {}
    linked = {}
    for ref, past in acts.history.items():
        for e in past:
            if e["status"] not in ("not_in_log", "other_run"):
                linked[ref] = e.get("outside_run")
    known = {run: ref for ref, run in linked.items() if run != ERASED}
    held = {}
    for ref, g in acts.gates.items():
        if ref not in acts.reference and ref not in acts.elsewhere and content_of(g):
            held.setdefault(content_of(g), []).append(ref)
    for run in runs:
        ref = known.get(run["run"])
        if ref in acts.gates and ref not in acts.reference:
            found.append((ref, compared_with_log(acts.report.get(ref), run), run, run["run"], []))
        elif run["hash"] and run["action"] and run["hash"] in held:
            alike.setdefault((run["action"], run["hash"]), []).append(run)
        else:
            unmatched.append(run)
    # One approval releases one act, though the seat's request and the tool call may both show it. An act that
    # one of the two already ties to a run cannot account for another.
    spent = {
        act_of(acts.gates[r]) for r in [*acts.reference, *acts.elsewhere, *known.values()] if r in acts.gates
    }
    for (name, content), same in alike.items():
        latest = max(r["time"] for r in same) + SKEW
        can_be = {}
        for ref in held[content]:
            g = acts.gates[ref]
            key = act_of(g)
            possible = key not in spent and ts(g["ts"]) <= latest and acts.named(g, name)
            if possible and (key not in can_be or ref in acts.report):
                can_be[key] = ref
        reported = [r for r in can_be.values() if r in acts.report]
        pool = reported or list(can_be.values())
        if not pool:
            unmatched += same
        elif len(pool) == len(same) == 1:
            found.append(
                (pool[0], compared_with_log(acts.report.get(pool[0]), same[0]), same[0], same[0]["run"], [])
            )
        else:
            counts["ambiguous"] += len(same)
            counts["ambiguous_excess"] += max(0, len(same) - len(can_be))
    return found, unmatched


def alike_in(e, new):
    """Whether an earlier finding says what a new one would. Text erased since is not held against it, so
    reading the same file again never writes back what an erasure removed."""
    return all(
        e.get(k) in (new.get(k), ERASED) for k in ("status", "outcome", "outside_run", "run_time")
    ) and (e.get("report") in (new.get("report"), ERASED))


def already_said(past, new, file_hash):
    """Whether the record already holds a finding, or a later one: said last, said from this same file, or
    from a state the run had before the one already recorded."""
    if not past:
        return False
    if alike_in(past[-1], new) or any(e.get("file_hash") == file_hash and alike_in(e, new) for e in past):
        return True
    held = [ts(e["run_time"]) for e in past if e.get("run_time") not in (None, ERASED)]
    return bool(held and new.get("run_time")) and ts(new["run_time"]) < max(held)


# ------------------------------------------------------------------ the command


def bound(text, name, otherwise):
    if text is None:
        return otherwise
    when = instant_of(text)
    if when is None:
        fail(f"{name} is a time in ISO 8601 with Z or an offset, for example 2027-01-31T00:00:00Z")
    return when


def cmd_reconcile(a):
    d = a.dir
    person(d, a.by, "read an outside system's log in")
    system = declared_system(d, a.system)
    runs, file_hash = read_runs(a.log)
    times = [r["time"] for r in runs.values()]
    first, last = bound(a.since, "--from", min(times)), bound(a.until, "--to", max(times))
    if first > last:
        fail("--from is later than --to")
    rec = read_record(d)
    acts, counts = Actions(d, rec, system), dict.fromkeys(COUNTS, 0)
    counts["runs"] = len(runs)
    found, claimed = by_reference_given(acts, runs, first, last, counts)
    more, unmatched = by_content(acts, [r for k, r in runs.items() if k not in claimed], counts)
    began = ts(rec[0]["ts"]) - SKEW if rec else EARLIEST
    counts["before_record"] = sum(1 for r in unmatched if r["time"] < began)
    unmatched = sorted((r for r in unmatched if r["time"] >= began), key=lambda r: (r["time"], r["run"]))
    counts["unmatched"] = len(unmatched)
    new = []
    for how, group in (("reference", found), ("action_and_arguments", more)):
        for ref, status, run, given, reasons in group:
            counts[status] += 1
            if status not in FINDINGS:
                continue
            g, report = acts.gates[ref], acts.report.get(ref)
            e = {
                "ref": ref,
                "seat": g.get("seat"),
                "category": g.get("category"),
                "by": a.by,
                "file_hash": file_hash,
                "outside_system": system,
                "outside_run": given,
                "status": status,
                "outcome": run["state"] if run else None,
                "run_time": run["time"].isoformat() if run else None,
                "report": report["id"] if report else None,
                "matched_by": how,
                "reasons": reasons or None,
            }
            if not already_said(acts.history.get(ref, []), e, file_hash):
                new.append(e)
    if new:
        append_many(d, "outside_finding", sorted(new, key=lambda e: e["ref"]))
    summary = {
        "by": a.by,
        "file_hash": file_hash,
        "outside_system": system,
        "period_from": first.isoformat(),
        "period_to": last.isoformat(),
        "counts": counts,
        "unmatched": [{"run": r["run"], "state": r["state"]} for r in unmatched[:MAX_LISTED]] or None,
    }
    known = any(
        e["type"] == "reconciliation"
        and (e["file_hash"], e["counts"]) == (file_hash, counts)
        and all(e.get(k) in (summary[k], ERASED) for k in ("outside_system", "period_from", "period_to"))
        for e in from_logs(rec)
    )
    e = None if known and not new else append(d, "reconciliation", **summary)
    say(e, system, counts, len(new), unmatched, acts, first, last)


def say(e, system, counts, written, unmatched, acts, first, last):
    """What the comparison found, in the order a person should look at it."""
    print(
        f"{e['id'] + ': ' if e else ''}{counts['runs']} run(s) of {system} read, for {first.isoformat()}Z to "
        f"{last.isoformat()}Z. "
        + (
            f"{written} finding(s) written."
            if e
            else "The record already says all of this. Nothing was written."
        )
    )
    gone = passed_no_gate(counts)
    if gone:
        print("NO GATE: " + gone)
        for r in unmatched[:MAX_LISTED]:
            print(
                f"  {clean(r['run'], 200)}  {'succeeded' if r['state'] == 'ok' else r['state']}  "
                f"{r['time'].isoformat()}Z" + (f"  {clean(r['action'], 80)}" if r["action"] else "")
            )
        if len(unmatched) > MAX_LISTED:
            print(f"  {len(unmatched) - MAX_LISTED} more are counted and not listed.")
        if acts.erased:
            print(f"  {acts.erased} report(s) had their reference erased, so a run here may belong to one.")
    for k, words in FINDINGS.items():
        if counts[k]:
            print(
                f"  {counts[k]} allowed action(s) {words}" + (" what became of it" if k == "settled" else "")
            )
    for k, words in (
        ("ambiguous", "run(s) cannot be told apart by action and arguments. A reference on each `done` would tell"),
        ("before_record", "run(s) match nothing and ended before this record began"),
        ("no_state", "allowed action(s) have a run whose state the log does not give"),
        ("not_judged", "reference(s) are not in the log and outside its period. State its period with --from and --to"),
    ):  # fmt: skip
        if counts[k]:
            print(f"  {counts[k]} {words}.")
    print("  This moves no level, pauses no seat and counts in no criterion. `trust` and `brief` show it.")


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd(
        "reconcile", cmd_reconcile, "compare the allowed actions with an outside system's log of its runs"
    )
    p.add_argument("--system", required=True, help="the id of the system in the register")
    p.add_argument("--log", required=True, help="the exported file, one JSON object for each run on its line")
    p.add_argument("--by", required=True, help="the listed person reading it in")
    p.add_argument(
        "--from", dest="since", help="the start of the period the log covers; its first run if left out"
    )
    p.add_argument("--to", dest="until", help="the end of that period; its last run if left out")
