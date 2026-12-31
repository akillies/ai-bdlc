# SPDX-License-Identifier: Apache-2.0
"""Random sequences of `audit-import` against what an independent reading of each chain says they may do.

Each sequence takes a seat with a random set of its own reviews and brings in 1 to 5 random chains, with
more own reviews between some of them. The test keeps its own account of which outside reviews are the
same one, whatever their ids are spelled like, and after every step holds the kit to it:

  1. the acceptance rate, its bound, the reversal rate and the review rounds are no easier than on the
     seat's own reviews alone, and no check goes from failing to passing;
  2. the minimum count is the seat's own reviews, whatever was imported, the rates are lowered by each
     distinct outside rejection dated in the level once, and no result rests on an import;
  3. a refused import changes nothing, and at Level 0 no import changes any check;
  4. `promote` is blocked by exactly the checks, in the same words, that `trust` shows as failing.

It runs the kit's functions in this process, since a process for each command would take hours.
BDLC_GEN_SEED (one or more), BDLC_GEN_RUNS and BDLC_GEN_ONLY (one sequence number) choose what is run. A failing sequence
is cut down to its fewest steps and reviews.

Run: python3 -m unittest discover kit/tests
"""

import argparse
import contextlib
import copy
import datetime as dt
import io
import json
import math
import os
import random
import shutil
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_audit_import import Helpers, bdlc_sdlc  # noqa: E402
from test_bdlc import CAT, KIT, OWNER, SEAT  # noqa: E402

sys.path.insert(0, KIT)

SEEDS = [int(x) for x in os.environ.get("BDLC_GEN_SEED", "20261230 7").split()]
RUNS = int(os.environ.get("BDLC_GEN_RUNS", "150"))
ONLY = os.environ.get("BDLC_GEN_ONLY")
OTHERS = ["ab" * 32, "0123456789abcdef" * 4]
# What each word means, written out here and not read from the kit's own table.
MEANS = {
    "approved": "good", "Accepted ": "good", "allowed": "good", "pass": "good", "minor_edit": "good",
    "overridden": "good", "rejected": "bad", "DENIED": "bad", "rewritten": "bad", "caught_person": "bad",
    "changes_requested": "bad", "major_edit": "bad", "lgtm": None, "hold": None,
    "": "good",  # no outcome stated, so the entry's decision is read, and `written` puts "allowed" there
}  # fmt: skip
MAPS = [None, None, {"lgtm": "accepted"}, {"hold": "rejected", "lgtm": "minor_edit"},
        {"rejected": "accepted"}, {"approved": "rejected"}]  # fmt: skip
OWN = ["approved", "approved", "approved", "minor_edit", "rejected", "rewritten", "caught_person"]


def bound(k, n, z=1.96):
    if not n:
        return 0.0
    p = k / n
    return (p + z * z / (2 * n) - z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n)) / (1 + z * z / n)


def spelled(rng, text):
    """The same id written another way."""
    how = [
        lambda t: t, str.upper, lambda t: " " + t + "\t", lambda t: "bdlc-" + t, lambda t: "BDLC-" + t,
        lambda t: t[:1] + "\u200b" + t[1:], lambda t: t + "\ufeff", lambda t: t[:2] + "\u00ad" + t[2:],
        lambda t: t.replace("\u00e9", "e\u0301"), lambda t: "\u200bbdlc-" + t, lambda t: "bdlc- " + t,
        lambda t: "bdlc-BDLC-" + t, lambda t: t + "\ufe0f", lambda t: "\u3164" + t, lambda t: t + "\x00",
    ]  # fmt: skip
    for _ in range(rng.choice((1, 1, 2))):
        text = rng.choice(how)(text)
    return text


def stamped(rng, when):
    """The same instant, to the second, written another way."""
    shift = rng.choice((0, 0, 330, -480, 60))
    text = (when + dt.timedelta(minutes=shift)).isoformat(sep=rng.choice("T ")) + rng.choice(
        ("", ".000", ".734")
    )
    if shift:
        sign, m = ("+", shift) if shift > 0 else ("-", -shift)
        return f"{text}{sign}{m // 60:02d}{rng.choice((':', ''))}{m % 60:02d}"
    return text + rng.choice(("Z", "z", "", "+00:00", "-0000"))


class Outside:
    """An outside review as it happened: one uid, one time, one word. `written` gives one copy of it."""

    count = 0

    def __init__(self, rng, start, own_ids):
        Outside.count += 1
        self.uid = Outside.count
        self.when = start.replace(microsecond=0) + dt.timedelta(
            days=rng.choice((-9, -1, 0, 0, 1, 1, 2, 3, 5, 40)), seconds=rng.randrange(-40000, 40000)
        )
        self.dated = rng.random() > 0.06
        self.word = rng.choice(list(MEANS))
        self.mark = rng.choice((None, None, None, *OTHERS, *OTHERS, "elsewhere", ["ab" * 32], "HERE"))
        self.id = rng.choice((f"rev-{self.uid}", f"caf\u00e9-{self.uid}", self.uid + 10**6, None))
        if own_ids and rng.random() < 0.08:
            self.id = rng.choice(own_ids)
        self.collides = self.id in own_ids

    def written(self, rng, first):
        content = {"item": self.uid, "note": "a"}
        bdlc = {"outcome": self.word}
        if self.mark is not None:
            bdlc["folder"] = self.mark
        e = {"timestamp": stamped(rng, self.when) if self.dated else "soon", "actor": "user/z",
             "action": rng.choice(("review", "Review ")) if self.id is not None else "review",
             "resource": "agent/x", "decision": "allowed"}  # fmt: skip
        if self.id is not None:
            text = self.id if isinstance(self.id, int) else spelled(rng, self.id)
            where = rng.choice(("outer", "inner", "both"))
            if where != "inner":
                e["id"] = text if rng.random() < 0.5 or not isinstance(text, int) else str(text)
            if where != "outer":
                bdlc["id"] = text if isinstance(text, int) else spelled(rng, self.id)
            if not first and rng.random() < 0.5:
                content["note"] = "said otherwise"  # the id alone has to tell
            elif not first and rng.random() < 0.3 and not self.collides:
                e.pop("id", None)  # the content alone has to tell
                bdlc.pop("id", None)
                e["action"] = "review"
        e["details"] = {"bdlc": bdlc, **content}
        return e


def plan(rng, start, own_ids):
    """The steps of one sequence: own reviews, and chains as (entries, uids, map, dates, words)."""
    pool, steps = [], []
    for _ in range(rng.randint(1, 5)):
        if rng.random() < 0.25:
            steps.append(("own", rng.choice(OWN), rng.randint(1, 2)))
        rows, fresh = [], rng.random() < 0.55
        for _ in range(rng.choice((1, 2, 4, 9, 25))):
            old = pool and rng.random() < (0.0 if fresh else 0.15)
            r = rng.choice(pool) if old else Outside(rng, start, own_ids)
            if fresh and (r.mark in ("HERE",) or r.collides and r.mark not in OTHERS):
                r.mark = rng.choice(OTHERS)
            rows.append((r, r.written(rng, not old)))
            pool.append(r)
        steps.append(("chain", rows, rng.choice(MAPS), rng.random() < 0.4))
    return steps


class Generated(Helpers):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        """One folder at each level, made once by the kit's own commands and copied for every sequence."""
        cls.made = {}
        for level in (0, 1):
            t = cls("test_random_sequences")
            Helpers.setUp(t)
            t.init() if level == 0 else t.to_junior()
            t.stated_on()
            t.tick(days=1)
            cls.made[level] = t

    @classmethod
    def tearDownClass(cls):
        for t in cls.made.values():
            shutil.rmtree(t.tmp, ignore_errors=True)

    def bring_in(self, chain, table):
        """`audit-import` in this process. Returns its exit message, or None where it imported."""
        path = os.path.join(self.tmp, "in.jsonl")
        with open(path, "w") as f:
            f.write("".join(json.dumps(e) + "\n" for e in chain))
        maps = None
        if table:
            maps = os.path.join(self.tmp, "map.json")
            with open(maps, "w") as f:
                json.dump(table, f)
        a = argparse.Namespace(dir=self.d, chain=path, seat=SEAT, category=CAT, by=OWNER, map=maps,
                               map_reason="a reason" if table else None)  # fmt: skip
        env = {"BDLC_TEST": "1", "BDLC_NOW": self.clock.isoformat()}
        saved = {k: os.environ.get(k) for k in env}
        os.environ.update(env)
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                bdlc_sdlc.cmd_audit_import(a)
        except SystemExit as e:
            return str(e.code)
        finally:
            for k, v in saved.items():
                os.environ.pop(k, None) if v is None else os.environ.update({k: v})

    def add_own(self, outcome, n):
        """The same own reviews in the folder and in its twin, which no import ever reaches."""
        if self.level_now == 1:
            clock, serial = self.clock, self.serial
            with self.twin():
                self.evidence(n, outcome)
            self.clock, self.serial = clock, serial
            self.evidence(n, outcome)
            self.own += [outcome] * n

    @contextlib.contextmanager
    def twin(self):
        d, self.d = self.d, self.d + "-alone"
        try:
            yield
        finally:
            self.d = d

    def alone(self):
        with self.twin():
            return self.trust()

    def agree(self, t, base, counted):
        """Hold `trust` to the test's own account. `counted` maps an outside uid to good or bad."""
        own, ok = len(self.own), sum(x in ("approved", "minor_edit") for x in self.own)
        dated = t["evidence"]["imported"]["dated_in_this_level"]
        self.assertEqual(dated, len(counted), "what `trust` read is not what the chains state")
        bad = sum(v == "bad" for v in counted.values()) if self.level_now else 0
        self.assertEqual(t["reviewed"], own, "an import moved the count")
        self.assertFalse(t["evidence"]["rests_on_stated"], "a result rests on an import")
        self.assertLessEqual(t["acceptance"], round(ok / own, 4) if own else 0.0, "the rate was eased")
        self.assertLessEqual(t["wilson_lower"], round(bound(ok, own), 4), "the bound was eased")
        self.assertEqual(t["acceptance"], round(ok / (own + bad), 4) if own else 0.0)
        self.assertEqual(t["wilson_lower"], round(bound(ok, own + bad), 4))
        self.assertEqual(t["reversal_rate"], base["reversal_rate"])
        was = {c["check"]: c for c in base["checks"]}
        for c in t["checks"]:
            self.assertFalse(c["ok"] and not was[c["check"]]["ok"], f"eased by an import: {c}")
            if self.level_now == 0 or c["check"] not in ("acceptance rate", "confidence bound"):
                self.assertEqual(c, was[c["check"]])

    def run_steps(self, level, first_own, steps):
        made = self.made[level]
        self.level_now, self.clock, self.own = level, made.clock, []
        self.serial = getattr(made, "serial", 0)
        for folder in (self.d, self.d + "-alone"):
            shutil.rmtree(folder, ignore_errors=True)
            shutil.copytree(made.d, folder)
        for outcome in first_own:
            self.add_own(outcome, 1)
        self.assertEqual([], [i for i in self.own_ids_used if i not in {e["id"] for e in self.record()}])
        self.tick(days=1)
        rec = self.record()
        here, began = rec[0]["hash"], self.began(rec)
        counted, stats = {}, [0, 0]
        for step in steps:
            if step[0] == "own":
                self.add_own(step[1], step[2])
                self.agree(self.trust(), self.alone(), counted)
                continue
            _, rows, table, later = step
            self.tick(days=1 if later else 0)
            entries = [copy.deepcopy(e) for _, e in rows]
            for e in entries:
                if e["details"]["bdlc"].get("folder") == "HERE":
                    e["details"]["bdlc"]["folder"] = here
            before = len(self.record())
            why = self.bring_in(bdlc_sdlc.chain(entries), table)
            stats[why is None] += 1
            if why is not None:
                self.assertEqual(len(self.record()), before, "a refused import wrote to the record")
                self.assertRegex(why, r"^error: ")
            else:
                uids = [r.uid for r, _ in rows]
                self.assertEqual(len(uids), len(set(uids)), "a chain that repeats a review came in")
                self.assertFalse(any(r.mark == "HERE" for r, _ in rows), "this folder's own export came in")
                self.assertFalse(
                    any(r.collides and r.mark not in OTHERS for r, _ in rows),
                    "a review with an id of this record and no other folder's mark came in",
                )
                for r, _ in rows:
                    got = MEANS[r.word]
                    if table and r.word.strip().lower() in table:
                        got = "bad" if table[r.word.strip().lower()] == "rejected" else "good"
                    day = r.when.date().isoformat()
                    if got and r.dated and began < day <= self.clock.date().isoformat():
                        self.assertNotIn(r.uid, counted, "a review already counted came in again")
                        counted[r.uid] = got
            self.agree(self.trust(), self.alone(), counted)
        t = self.trust()
        failing = [f"  blocked: {c['check']} ({c['detail']})" for c in t["checks"] if not c["ok"]]
        p = self.inproc("promote", self.d, "--seat", SEAT, "--category", CAT, "--approver", OWNER)
        shown = [x for x in p.stdout.splitlines() if x.startswith("  blocked: ")]
        self.assertEqual(shown, failing, "`promote` and `trust` do not show the same failing checks")
        self.assertEqual("promotion criteria are not met" in p.stderr, bool(failing))
        text = self.inproc("trust", self.d, "--seat", SEAT, "--category", CAT, ok=0).stdout
        for c in t["checks"]:
            self.assertIn(f"{c['check']}: {c['detail']}", text)
        return stats

    @staticmethod
    def began(rec):
        at = [
            e for e in rec if e["type"] == "promotion" or e["type"] == "seat_registered" and e["seat"] == SEAT
        ]
        return at[-1]["ts"][:10]

    def build(self, seed, n):
        rng = random.Random(f"{seed}/{n}")
        Outside.count = n * 1000
        level = 0 if rng.random() < 0.12 else 1
        own = [rng.choice(OWN) for _ in range(rng.choice((0, 1, 2, 5, 8, 12)))] if level else []
        if own and rng.random() < 0.4:
            own = ["approved"] * len(own)
        rec = self.made[level].record()
        # `evidence` writes a gate entry and then its review, so own review ids are known beforehand.
        ids = [f"r{len(rec) + 2 * i + 2:06d}" for i in range(len(own))]
        start = dt.datetime.fromisoformat(self.began(rec)) + dt.timedelta(hours=12)
        return level, own, plan(rng, start, ids), ids

    def fails(self, level, own, steps):
        try:
            self.run_steps(level, own, steps)
        except AssertionError as e:
            return str(e)
        return None

    def smallest(self, level, own, steps):
        """Drop steps, then reviews, for as long as the sequence still fails."""
        again = True
        while again:
            again = False
            for i in range(len(steps)):
                less = steps[:i] + steps[i + 1 :]
                if less and self.fails(level, own, less):
                    steps, again = less, True
                    break
            else:
                for i, s in enumerate(steps):
                    if s[0] != "chain":
                        continue
                    for j in range(len(s[1])):
                        rows = s[1][:j] + s[1][j + 1 :]
                        less = [*steps[:i], ("chain", rows, *s[2:]), *steps[i + 1 :]]
                        if rows and self.fails(level, own, less):
                            steps, again = less, True
                            break
                    if again:
                        break
        return steps

    def test_random_sequences(self):
        for seed in SEEDS:
            with self.subTest(seed=seed):
                self.sequences(seed)

    def sequences(self, seed):
        total, bad = [0, 0], []
        for n in [int(ONLY)] if ONLY else range(RUNS):
            level, own, steps, self.own_ids_used = self.build(seed, n)
            try:
                got = self.run_steps(level, own, steps)
                total = [total[0] + got[0], total[1] + got[1]]
            except AssertionError as e:
                small = self.smallest(level, own, steps)
                said = [s if s[0] == "own" else [[x for _, x in s[1]], s[2], s[3]] for s in small]
                bad.append(
                    f"sequence {n} (level {level}, own {own}): {str(e)[:300]}\n  smallest: "
                    f"{json.dumps(said)[:3000]}\n  which fails with: {(self.fails(level, own, small) or '')[:300]}"
                )
                if len(bad) >= 5:
                    break
        print(f"\nseed {seed}: {total[1]} imports taken, {total[0]} refused, {len(bad)} failing sequences")
        self.assertEqual(bad, [], "\n" + "\n".join(bad))


if __name__ == "__main__":
    unittest.main()
