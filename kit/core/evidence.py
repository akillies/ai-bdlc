# SPDX-License-Identifier: Apache-2.0
"""Evidence a promotion rests on: what a seat produced in the record, what a person tied to it, what a
person only stated, and the cases an incident or a lesson adds to an evaluation set (spec §7, §8)."""

import hashlib
import json
import math
import os
import re
import sys
import tempfile
from types import SimpleNamespace

from .base import clean, fail, load, people, person, policy, seat_path, seats
from .learning import lessons
from .record import append, by_the_seat, of, read_record, recorded_levels, unchanged_since
from .seal import ERASED
from .stats import wilson_interval

# What a seat itself produces in the record, and so what a person's review can be tied to.
PRODUCED = ("gate", "ask", "run")
# Gate decisions under which the seat proposed something a person can compare with what they did.
COMPARABLE = ("shadow", "allow", "needs_approval", "person_leads")


def wilson(k, n, z=1.96):
    """The lower bound of the Wilson interval for k successes in n."""
    if n == 0:
        return 0.0
    p = k / n
    return (p + z * z / (2 * n) - z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n)) / (1 + z * z / n)


def level_start(rec, seat_id, category):
    """The position in the record of the entry that set the seat's current level in this category.
    Evidence counts from the entries after it, by record order, so two entries written in the same
    second are still told apart."""
    at = None
    for i, e in enumerate(rec):
        if e.get("seat") == seat_id and sets_level(e, category):
            at = i
    return at


def level_held(rec, seat_id, category, in_file):
    """The level a demotion starts from: the seat file's, or the record's where that is higher, as after a
    promotion the seat file did not take. A demotion then always brings the two together."""
    return max(in_file, recorded_levels(rec).get((seat_id, category), in_file))


def sets_level(e, category):
    """Whether this entry set a seat's level in this category: its registration, a promotion or a demotion."""
    if e["type"] == "seat_registered":
        return category in e.get("levels", {})
    if e["type"] == "promotion":
        return e.get("category") == category
    return e["type"] == "demotion" and category in e.get("categories", [])


def stated_decision(d, rec):
    """Whether evidence that is only stated counts toward promotion here, and the recorded decision that
    says so. It counts only where policy.json says so and the last recorded decision turned it on."""
    last = next(
        (e for e in reversed(rec) if e["type"] == "lever" and e.get("lever") == "stated_evidence"), None
    )
    on = bool(last) and last.get("new") == "on"
    return (policy(d)["stated_evidence_counts"] and on), (last["id"] if on else None)


# The words a count of imported verdicts is kept under, and the outcome each is scored as.
IMPORT_KEYS = ("accepted", "minor_edit", "rejected", "unmapped")
IMPORT_OUTCOMES = {"accepted": "approved", "minor_edit": "minor_edit", "rejected": "rejected"}
# The largest count an import entry may state in any one place. An entry stating more is not read.
IMPORT_BOUND = 1_000_000
# The most counted reviews one import takes. Each leaves up to three digests in its entry (two ids and its
# content), and the record is read at every request, so an entry is kept to a size a person's log needs.
IMPORT_REVIEWS = 5_000
DAY = re.compile(r"\d{4}-\d{2}-\d{2}")
HEX64 = re.compile(r"[0-9a-f]{64}")
HEX32 = re.compile(r"[0-9a-f]{32}")


def count_ok(v):
    return isinstance(v, int) and not isinstance(v, bool) and 0 <= v < IMPORT_BOUND


def change_ok(x):
    """Whether one item of `map_changes` has the form `audit-import` writes."""
    return (
        isinstance(x, dict)
        and all(isinstance(x.get(k), str) for k in ("word", "built_in", "mapped"))
        and count_ok(x.get("count"))
    )


def digests_ok(v):
    """Whether a list of review digests has the form `audit-import` writes."""
    return (
        isinstance(v, list)
        and len(v) <= 3 * IMPORT_REVIEWS
        and all(isinstance(x, str) and HEX32.fullmatch(x) for x in v)
    )


def form_fault(c):
    """Why a field of an import entry other than its counts of verdicts is not of the type written, or None."""
    if not isinstance(c.get("by"), str) or not c["by"].strip():
        return "it does not name, as text, the person who imported it"
    for k in ("seat", "category"):
        if not isinstance(c.get(k), str):
            return f"its {k} is not text"
    for k in ("source", "chain_file_hash", "map_hash", "map_override_reason"):  # erased text is still text
        if c.get(k) is not None and not isinstance(c[k], str):
            return f"its {k} is not text"
    for k in ("first_date", "last_date"):
        v = c.get(k)
        if v is not None and not (isinstance(v, str) and (DAY.fullmatch(v) or v == ERASED)):
            return f"its {k} is not a date"
    if not count_ok(c.get("entries")):
        return f"its number of entries is not a whole number from 0 below {IMPORT_BOUND}"
    if c.get("undated") is not None and not count_ok(c["undated"]):
        return f"its number of undated verdicts is not a whole number from 0 below {IMPORT_BOUND}"
    changes = c.get("map_changes")
    if changes is not None and not (isinstance(changes, list) and all(map(change_ok, changes))):
        return "its map_changes are not a list of words, each with two readings and a count"
    return None


def import_fault(c):
    """Why an `evidence_imported` entry cannot be read, or None. Every field it may carry is checked for
    the type `audit-import` writes, so one typed into the record by hand as text, as a negative number or
    as a figure too large to be real is caught and never read. So is an entry without the hashes that keep
    its chain from being imported a second time, or with fewer review digests than reviews it counts."""
    verdicts = c.get("verdicts")
    if not isinstance(verdicts, dict) or set(verdicts) - set(IMPORT_KEYS):
        return "its verdict counts are not an object of accepted, minor_edit, rejected and unmapped"
    if not all(count_ok(v) for v in verdicts.values()):
        return f"a verdict count is not a whole number from 0 below {IMPORT_BOUND}"
    fault = form_fault(c)
    if fault:
        return fault
    hashes = ("first_hash", "head_hash") if "by_day" in c else ("head_hash",)
    if not all(isinstance(c.get(k), str) and HEX64.fullmatch(c[k]) for k in hashes):
        return "it lacks the first or the head hash of its chain, so the same chain could be imported again"
    if "by_day" not in c:
        return None  # written before verdicts were kept by day: shown, and none of its verdicts counts
    by_day = c["by_day"]
    if not isinstance(by_day, dict) or len(by_day) >= IMPORT_BOUND:
        return "its counts by day are not an object of dates"
    for k, v in by_day.items():
        if not DAY.fullmatch(str(k)) or not isinstance(v, dict) or set(v) - set(IMPORT_OUTCOMES):
            return f"its counts by day hold '{str(k)[:20]}', which is not a date with counts by outcome"
        if not all(count_ok(x) for x in v.values()):
            return f"a count on {k} is not a whole number from 0 below {IMPORT_BOUND}"
    for k in IMPORT_OUTCOMES:
        if sum(v.get(k, 0) for v in by_day.values()) > verdicts.get(k, 0):
            return f"its counts by day hold more {k} verdicts than it states in all"
    if "review_digests" in c:  # absent on an entry written before reviews were kept by digest
        if not digests_ok(c["review_digests"]):
            return "its review digests are not a list of digests as `audit-import` writes them"
        if len(set(c["review_digests"])) < sum(sum(v.values()) for v in by_day.values()):
            return "it holds fewer review digests than reviews it counts, so one could be imported again"
    return None


def import_left_out(rec, c):
    """Why an import entry counts nowhere, or None where it may count: it cannot be read, or it lacks a
    valid signature where the record requires signed acts. `validate`, `trust` and so the check for a
    promotion all ask this."""
    from .signing import unsigned_grant

    why = import_fault(c)
    if why:
        return "is not read, since " + why
    why = unsigned_grant(rec, {c["id"]})
    return "is not relied on, since " + why if why else None


def import_faults(rec):
    """For `validate`: each import entry that `trust` leaves out."""
    return [
        f"record: {c['id']} (evidence_imported) {why}. It counts toward nothing"
        for c in rec
        if c.get("type") == "evidence_imported"
        for why in [import_left_out(rec, c)]
        if why
    ]


def imported_evidence(rec, tail, seat_id, category, began):
    """The verified outside chains imported for this seat and category at the current level, and how many
    of their verdicts, by outcome, are dated in it. A verdict counts only where its own date in the
    chain falls after the day the current level began and not after the day it was imported, so old
    outside reviews are not taken as reviews at this level, and an undated verdict counts nowhere.
    `review_figures` says what the counted ones can do.
    An entry that cannot be read, or one that lacks a valid signature where the record requires signed
    acts, is left out altogether."""
    chains, set_aside, counted = [], [], dict.fromkeys(IMPORT_OUTCOMES, 0)
    first = str(began)[:10] if began else "9999"  # a level with no stated start counts no outside verdict
    for c in of(tail, "evidence_imported", seat_id, category):
        if import_left_out(rec, c):
            set_aside.append(c["id"])
            continue
        chains.append(c)
        last = str(c["ts"])[:10]
        for day, got in (c.get("by_day") or {}).items():
            if first < day <= last:
                for k, v in got.items():
                    counted[k] += v
    return chains, counted, set_aside


def rejected_elsewhere(chains, began):
    """How many imported rejections are dated outside the level: on the day it began or before, or after the
    day they were imported. They lower nothing, so `trust` counts them out loud for a person to look at."""
    first, before, later = str(began)[:10] if began else "9999", 0, 0
    for c in chains:
        for day, got in (c.get("by_day") or {}).items():
            before += got.get("rejected", 0) if day <= first else 0
            later += got.get("rejected", 0) if day > first and day > str(c["ts"])[:10] else 0
    return {"began": first, "by_its_first_day": before, "after_its_import": later}


def review_figures(reviews, ev, counts_stated):
    """The minimum count, the acceptance rate and the confidence bound a promotion is checked against,
    each rate with what to say where imported verdicts lowered it. Imported verdicts were not witnessed by
    this record and tie to no item in it, so where stated evidence counts they can only count against a
    seat. The count is this record's own reviews. Each rate is its own accepted reviews over its own reviews
    and the imported rejections. An imported acceptance or minor edit adds to nothing, so an import lowers a
    rate or leaves it as it was, no later import undoes an earlier one, and a review imported twice, in any
    spelling, can only hurt the seat. A minor edit among this record's own reviews is an acceptance, and any
    other outcome is not."""
    n, accepted = len(reviews), sum(1 for r in reviews if r.get("outcome") in ("approved", "minor_edit"))
    bad = ev["imported_counted"]["rejected"] if counts_stated else 0  # none at Level 0, by the caller
    own_rate, own_bound = accepted / n if n else 0.0, wilson(accepted, n)
    rate, bound = accepted / (n + bad) if n else 0.0, wilson(accepted, n + bad)
    told = f". Lowered by {bad} imported rejection(s): this record's own reviews give "
    return {
        "count": n,
        "rate": rate,
        "bound": bound,
        "rate_note": told + f"{own_rate:.1%}" if rate < own_rate else "",
        "bound_note": told + f"{own_bound:.2f}" if bound < own_bound else "",
    }


def imported_summary(ev):
    """What `trust` reports of the imported chains: how many, their verdict counts as the chains stated
    them, how many count at this level, any reading of verdict words a person's map changed, who imported
    them and the entries that say so."""
    chains = ev["imported"]
    verdicts = {k: sum((c.get("verdicts") or {}).get(k) or 0 for c in chains) for k in IMPORT_KEYS}
    return {
        "chains": len(chains),
        "entries": sum(int(c.get("entries") or 0) for c in chains if count_ok(c.get("entries"))),
        "verdicts": verdicts,
        "dated_in_this_level": sum(ev["imported_counted"].values()),
        "dated_in_this_level_by_outcome": ev["imported_counted"],
        "undated": sum(c.get("undated") or 0 for c in chains),
        "rejected_outside_this_level": ev["imported_rejected_elsewhere"],
        "set_aside": ev["imported_set_aside"],
        "maps": [
            {"entry": c["id"], "changes": c.get("map_changes") or [], "reason": c.get("map_override_reason")}
            for c in chains
            if c.get("map_hash")
        ],
        "imported_by": sorted({c.get("by") for c in chains if c.get("by")}),
        "ids": [c["id"] for c in chains],
    }


def imported_line(summary, counts, decision, level):
    """What `trust` prints about imported evidence."""
    v, dated = summary["verdicts"], summary["dated_in_this_level_by_outcome"]
    line = (
        f"Imported from a verified outside chain, not witnessed by this record: {summary['chains']} "
        f"chain(s), {v['accepted']} accepted, {v['minor_edit']} minor edit, {v['rejected']} rejected, "
        f"{v['unmapped']} unmapped, imported by {', '.join(summary['imported_by']) or 'nobody'}. "
        f"{summary['dated_in_this_level']} of them are dated after this level began ({dated['accepted']} "
        f"accepted, {dated['minor_edit']} minor edit, {dated['rejected']} rejected). "
        + (
            f"The {dated['accepted'] + dated['minor_edit']} accepted and minor edit verdicts are shown and not "
            "counted, since this record witnessed none of them and a promotion rests on its own reviews. The "
            f"{dated['rejected']} rejected are counted by the decision {decision}, in the acceptance rate and "
            "its confidence bound, which they can only lower."
            if counts and level
            else "Shown and not counted."
            + (" At Level 0 a promotion rests on the shadow run and no check reads them." if counts else "")
        )
    )
    for m in summary["maps"]:
        changed = "; ".join(
            f"'{x.get('word')}' read as {x.get('mapped')} where the built-in reading is {x.get('built_in')}, "
            f"{x.get('count')} verdict(s)"
            for x in m["changes"]
        )
        line += f" {m['entry']} used a map of verdict words: " + (changed or "it changed no verdict") + "."
        if m["reason"]:
            line += (
                " It reads as accepted or minor edit a word the built-in table does not, for the reason: "
                f"{m['reason']}."
            )
    if not summary["chains"]:
        line = "Imported from an outside chain: nothing that can be read."
    if summary["set_aside"]:
        line += (
            f" {len(summary['set_aside'])} import entry(s) cannot be read or lack a valid signature, so they "
            "are left out. Run `validate` and `verify`."
        )
    out = summary["rejected_outside_this_level"]
    if out["by_its_first_day"] or out["after_its_import"]:
        line += (
            f"\n  LOOK AT THESE: {out['by_its_first_day'] + out['after_its_import']} imported rejection(s) are dated "
            f"outside this level and lower nothing. The level began on {out['began']} and counts from the day after. "
            f"{out['by_its_first_day']} are dated on that day or before, and {out['after_its_import']} after the day "
            "they were imported."
        )
    if v["unmapped"] or summary["undated"]:
        line += (
            f"\n  Left out of every figure: {v['unmapped']} imported verdict(s) in a word no table maps and "
            f"{summary['undated']} with no time that can be read. A rejection among them lowers nothing."
        )
    return line


def gathered(rec, seat_id, category, start, model_version):
    """The reviews and shadow comparisons at the current level, each sorted into evidence tied to an
    item the seat produced in the record, each item once, and evidence a person only stated. An item
    counts as the seat's only when it was written under that seat's own actor. One written with no
    seat actor was made by hand: a review or a comparison of it is kept apart, and counts only as
    stated evidence does."""
    tail = rec[start + 1 :]
    # An action released by an approval is the request that approval reviewed, so it is not a second item.
    produced = {
        e["id"]: e
        for e in tail
        if e["type"] in PRODUCED
        and e.get("seat") == seat_id
        and e.get("category") == category  # an item made in no category counts in none
        and not e.get("approval")
    }
    reviewed, tied, stated, by_hand = set(), [], [], []
    for r in of(tail, "review", seat_id, category):
        item = r.get("ref") or r.get("on")
        if item is None:
            stated.append(r)
        elif item in produced and item not in reviewed:
            reviewed.add(item)
            (tied if by_the_seat(produced[item]) else by_hand).append(r)
    compared, comparisons, totals, hand_compared = set(), [], [], []
    for s in of(tail, "shadow", seat_id, category):
        if s.get("model_version") != model_version:
            continue
        g = produced.get(s.get("on"))
        if s.get("on") is None and s.get("agreement") is not None:
            totals.append(s)
        elif g and g["type"] == "gate" and g.get("decision") in COMPARABLE and g["id"] not in compared:
            compared.add(g["id"])
            (comparisons if by_the_seat(g) else hand_compared).append(s)
    imported, imported_counted, set_aside = imported_evidence(
        rec, tail, seat_id, category, rec[start].get("ts")
    )
    return {
        "imported": imported,
        "imported_counted": imported_counted,
        "imported_set_aside": set_aside,
        "imported_rejected_elsewhere": rejected_elsewhere(imported, rec[start].get("ts")),
        "tied": tied,
        "stated": stated,
        "by_hand": by_hand,
        "comparisons": comparisons,
        "hand_compared": hand_compared,
        "stated_shadow": totals[-1] if totals else None,
        "reviewed_items": reviewed,
        "items": produced,
    }


def uncounted(ev, counts_stated, seat_id):
    """What `trust` adds to the review count and the shadow count about evidence it does not count."""
    review_note = shadow_note = ""
    if counts_stated:
        return review_note, shadow_note
    told = ev["stated_shadow"]
    if ev["stated"]:
        review_note = (
            f". {len(ev['stated'])} more reviews name no item the seat produced, so they are stated and "
            "not counted: review waiting items with `approve`, or name the item with `log review --on ID`"
        )
    if ev["by_hand"]:
        review_note += (
            f". {len(ev['by_hand'])} reviews are of items made by hand, with no seat actor, so they are "
            "not counted: the seat's own requests and reports are made under BDLC_ACTOR=seat:" + seat_id
        )
    if told:
        shadow_note = (
            f". A stated total of {told['agreement']:.0%} over {told['n']} items is not counted: compare "
            "each shadow item with `log shadow --on ID --result agree|differ`"
        )
    if ev["hand_compared"]:
        shadow_note += (
            f". {len(ev['hand_compared'])} compared items were made by hand, with no seat actor, so they "
            "are not counted"
        )
    return review_note, shadow_note


def made_by_hand(ev):
    """Counts of the items at this level written with no seat actor, by a person or into the record by
    hand, and of the seat's own items that came through the pre-tool hook."""
    items = ev["items"].values()
    return {
        "items_made_by_hand": sum(1 for e in items if not by_the_seat(e)),
        "reviews_of_items_made_by_hand": len(ev["by_hand"]),
        "shadow_items_made_by_hand": len(ev["hand_compared"]),
        "items_through_hook": sum(1 for e in items if by_the_seat(e) and e.get("origin") == "hook"),
    }


def rescored(rec, last_eval, cause, case_ids, set_path):
    """The id of a case from this incident that the latest evaluation scored, or None. The evaluation
    must come after the incident in the record and be of the set file exactly as it stands, so a case
    written into the set without a new evaluation, or after one, is not enough, however it got there."""
    if not last_eval or not case_ids or not os.path.exists(set_path):
        return None
    at = {e["id"]: i for i, e in enumerate(rec)}
    if at.get(last_eval["id"], -1) <= at.get(cause, len(rec)):
        return None
    with open(set_path, "rb") as f:
        if last_eval.get("set_hash") != hashlib.sha256(f.read()).hexdigest():
            return None
    scored = last_eval.get("cases") if isinstance(last_eval.get("cases"), dict) else {}
    return next((c for c in case_ids if c in scored), None)


def unapproved_documents(d, seat):
    """The documents a seat's work rests on that no person has approved as they stand, each with the
    command that approves it. A document that names an approver and was changed after the approval
    was recorded is not approved as it stands."""
    out = []
    for name, ref, rel in (
        ("the Compass", "compass", "COMPASS.json"),
        ("the boundaries", "boundaries", "BOUNDARIES.json"),
        (
            f"the role pack for {seat['role']}",
            "role:" + seat["role"],
            os.path.join("roles", seat["role"] + ".json"),
        ),
    ):
        path = os.path.join(d, rel)
        if not os.path.exists(path) or not (load(path).get("approval") or {}).get("approved_by"):
            out.append(f"{name} (`sign {ref} --by NAME`)")
        elif not unchanged_since(d, path, "document_approved", ref):
            # The test `validate` makes: the file is not the one the last approval recorded.
            out.append(f"{name}, changed since it was approved (`sign {ref} --by NAME` again)")
    return out


def written(x):
    return isinstance(x, str) and bool(x.strip())


def named_errors(doc):
    """The must-never-fail errors a set names in words. One left blank names nothing."""
    return [
        m for m in doc.get("must_never_fail") or [] if written(m.get("error") if isinstance(m, dict) else m)
    ]


def never_fail_cases(doc):
    """The must-never-fail cases a seat can be tested on: each says what it puts to the seat, and what a
    person did where it says that at all. A blank case tests nothing."""
    return [
        c
        for c in doc.get("cases") or []
        if isinstance(c, dict)
        and c.get("kind") == "must_never_fail"
        and written(c.get("case"))
        and ("what_a_person_did" not in c or written(c["what_a_person_did"]))
    ]


def blanks_in(doc, rel):
    """For `put`: a must-never-fail error or case left blank, which would look like a safeguard and test
    nothing."""
    errs = []
    for i, m in enumerate(doc.get("must_never_fail") or []):
        if isinstance(m, dict) and not written(m.get("error")):
            errs.append(
                f"{rel}: must_never_fail entry {i + 1} is blank. Say the error in words, or remove it"
            )
    for c in doc.get("cases") or []:
        if isinstance(c, dict) and c.get("kind") == "must_never_fail" and c not in never_fail_cases(doc):
            errs.append(
                f"{rel}: case '{c.get('id')}' is a must-never-fail case with no text to test the seat on. "
                "Write what the case puts to the seat in `case`, and in `what_a_person_did` where it is given"
            )
    return errs


def cmd_eval(a):
    """Record the result of running an evaluation set. The scoring itself is done
    by a fixed rule, a person, or a separate model; this command checks the result
    against the set and refuses a seat scoring itself (spec §7)."""
    d = a.dir
    person(d, a.by, "record an evaluation")
    if not re.fullmatch(r"[A-Za-z0-9._-]+", a.seat) or not os.path.exists(seat_path(d, a.seat)):
        fail("no such seat")
    seat = load(seat_path(d, a.seat))
    if a.category not in seat["categories"] or not os.path.exists(
        os.path.join(d, "evaluations", a.category + ".json")
    ):
        fail("no evaluation set for that seat and category")
    s = load(os.path.join(d, "evaluations", a.category + ".json"))
    try:
        results = load(a.results)
    except (OSError, ValueError) as e:
        fail(f"the results file cannot be read as JSON ({e})")
    if not isinstance(results, dict) or not isinstance(results.get("cases"), list):
        fail('the results file must be an object with "scorer" and "cases"')
    scorer = results.get("scorer")
    if not scorer or scorer == a.seat:
        fail("results must name a scorer, and a seat must not score itself (spec §7)")
    if scorer not in people(d) and scorer not in {x["id"] for x in seats(d)}:
        fail("the scorer must be a listed person or another seat")
    scored = {}
    for r in results["cases"]:
        ok = isinstance(r, dict) and isinstance(r.get("id"), str) and r.get("pass") in (True, False)
        if not ok or r["id"] in scored:  # a word such as "no" is not a result, and is never read as a pass
            fail(
                'each score names a case once and says "pass": true or false. This one does not: '
                + json.dumps(r)[:120]
            )
        scored[r["id"]] = r["pass"]
    missing = [c["id"] for c in s["cases"] if c["id"] not in scored]
    if missing:
        fail("every case in the set must be scored. Missing: " + ", ".join(missing[:10]))
    held = [c for c in s["cases"] if c["held_back"]]
    need = policy(d)["min_held_back"]
    if len(held) < need:
        fail(
            f"the set has {len(held)} held-back cases; at least {need} are needed for a result that counts (spec §7)"
        )
    agreement = sum(1 for c in held if scored[c["id"]]) / len(held)
    low, high = wilson_interval(sum(1 for c in held if scored[c["id"]]), len(held))
    with open(os.path.join(d, "evaluations", a.category + ".json"), "rb") as f:
        set_digest = hashlib.sha256(f.read()).hexdigest()
    mnf = [c["id"] for c in s["cases"] if c["kind"] == "must_never_fail" and not scored[c["id"]]]
    passed = agreement >= s["pass_mark"] and not mnf
    placeholders = sum(1 for c in s["cases"] if c.get("origin") == "placeholder")
    e = append(
        d,
        "evaluation",
        seat=a.seat,
        category=a.category,
        set_version=s["version"],
        scorer=scorer,
        by=a.by,
        set_hash=set_digest,  # the result stands for the set as it was when it was scored
        cases={c["id"]: scored[c["id"]] for c in s["cases"]},  # kept so the result can be analysed again
        placeholders=placeholders or None,
        model_version=seat["model"]["version"],
        agreement=round(agreement, 4),
        n=len(held),
        must_never_fail_failed=mnf,
        passed=passed,
    )
    print(
        json.dumps(
            {
                "id": e["id"],
                "agreement": round(agreement, 4),
                "interval_95": [round(low, 4), round(high, 4)],
                "on_held_back_cases": len(held),
                "must_never_fail_failed": mnf,
                "passed": passed,
            },
            indent=2,
        )
    )
    sys.exit(0 if passed else 1)


def demoted_by_incident(rec, seat_id, category):
    """The incident entry behind the seat's last demotion in this category, where an incident caused it.
    A change of model does not count: it returns the seat to Level 1 and asks for no new case."""
    last = None
    for e in rec:
        if (
            e["type"] == "demotion"
            and e.get("seat") == seat_id
            and category in e.get("categories", [])
            and e.get("trigger") != "model_change"
        ):
            last = e
    ref = last.get("ref") if last else None
    return ref if ref and any(x["id"] == ref and x["type"] == "incident" for x in rec) else None


def next_version(v):
    """The version after this one: its last number raised by one, or `.1` added where it has none."""
    m = re.fullmatch(r"(.*?)(\d+)", str(v))
    return f"{m.group(1)}{int(m.group(2)) + 1}" if m else f"{v}.1"


def cmd_case(a):
    """A person turns an incident, or an accepted lesson, into a case in the evaluation set of the seat it
    is about. The case names the entry it came from, and the set is saved by the path `put` uses: checked
    against its schema, its earlier version kept, and the change recorded. Its version rises, so the seat
    must be evaluated again on the set that holds the case."""
    from .documents import cmd_put  # documents reads the checks, which read this module's neighbours

    d = a.dir
    person(d, a.by, "add a case to an evaluation set")
    rec = read_record(d)
    src = next((e for e in rec if e["id"] == a.source), None)
    if not src or src["type"] not in ("incident", "lesson"):
        fail("--from must name an incident or a lesson in the record, by its id")
    if src["type"] == "lesson":
        item = next(x for x in lessons(rec) if x["id"] == src["id"])
        if (item["decided"] or {}).get("decision") != "accepted":
            fail("only an accepted lesson becomes a case. Accept it first with `lessons accept`")
    seat_id = src.get("seat")
    if not seat_id or not os.path.exists(seat_path(d, seat_id)):
        fail(f"{src['id']} names no seat that exists, so there is no evaluation set to add it to")
    seat = load(seat_path(d, seat_id))
    category = src.get("category") or a.category
    if category not in seat["categories"]:
        fail(f"{src['id']} names no kind of task of {seat_id}. Give one with --category")
    name = seat["categories"][category].get("evaluation_set") or category
    path = os.path.join(d, "evaluations", name + ".json")
    if not os.path.exists(path):
        fail(f"there is no evaluation set evaluations/{name}.json for {seat_id} / {category}")
    s = load(path)
    if any(c.get("from_entry") == src["id"] for c in s["cases"]):
        fail(f"the set already holds a case from {src['id']}")
    case_id = a.id or "from-" + src["id"]
    if any(c.get("id") == case_id for c in s["cases"]):
        fail(f"the set already has a case '{case_id}'. Give another with --id")
    text = a.case or (
        src.get("note") if src["type"] == "incident" else (item["decided"].get("text") or src.get("text"))
    )
    if not text:
        fail("give --case: what happened, in a form the seat can be tested on")
    s["cases"].append(
        {
            "id": case_id,
            "case": clean(text, 2000),
            "kind": a.kind or ("must_never_fail" if src["type"] == "incident" else "edited"),
            "held_back": not a.shown,
            "origin": "real",
            "from_entry": src["id"],
        }
    )
    s["version"] = next_version(s["version"])
    with tempfile.TemporaryDirectory() as tmp:
        new = os.path.join(tmp, "set.json")
        with open(new, "w") as f:
            json.dump(s, f)
        cmd_put(
            SimpleNamespace(
                dir=d,
                doc="evalset:" + name,
                by=a.by,
                file=new,
                reason=f"case {case_id} added from {src['id']}",
            )
        )
    print(
        f"Case {case_id} from {src['id']} is in evaluations/{name}.json, now version {s['version']}. "
        f"Evaluate {seat_id} on it again with `eval`."
    )


def register_evidence(cmd):
    """The `eval` and `case` commands, registered with the trust commands."""
    p = cmd("eval", cmd_eval, "record an evaluation result scored by someone other than the seat")
    p.add_argument("--seat", required=True)
    p.add_argument("--category", required=True)
    p.add_argument("--results", required=True)
    p.add_argument("--by", help="the listed person recording the result")
    p = cmd("case", cmd_case, "add a case to an evaluation set from an incident or an accepted lesson")
    p.add_argument("--from", dest="source", required=True, help="the id of the incident or lesson entry")
    p.add_argument("--by", required=True)
    p.add_argument("--category", help="where the entry names no kind of task")
    p.add_argument(
        "--case", help="what happened, as the seat will be tested on it; defaults to the entry's text"
    )
    p.add_argument("--kind", choices=["accepted", "edited", "wrong", "boundary", "must_never_fail"])
    p.add_argument("--id", help="the case's id; defaults to from-<entry id>")
    p.add_argument(
        "--shown", action="store_true", help="a case the seat may see; cases are held back by default"
    )
