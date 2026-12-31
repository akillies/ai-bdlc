# SPDX-License-Identifier: Apache-2.0
"""What became of an allowed action, who says so, and what the log of the outside system shows. A
comparison with that log is evidence a person reads: it moves no level, pauses no seat and counts in no
criterion. A run that matches no allowed action reached the outside system without passing the gate.

Run: python3 -m unittest discover kit/tests
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_binding  # noqa: E402
from test_bdlc import CAT, OWNER, SEAT, SECOND, Base  # noqa: E402
from test_binding import ACTION, ARGS, TOOL  # noqa: E402

SYSTEM = "mcp-acct"


def digest(args):
    return hashlib.sha256(json.dumps(args, sort_keys=True).encode()).hexdigest()


class Outside(Base):
    # The helpers of the binding tests, taken one by one so that its tests do not run again here.
    catalogue, junior, write_map, hook, act, approve = (
        vars(test_binding.Bound)[k] for k in ("catalogue", "junior", "write_map", "hook", "act", "approve")
    )

    def setUp(self):
        super().setUp()
        self.env = {"BDLC_DESK_CONFIG": os.path.join(self.tmp, "desk.json")}
        self.map = os.path.join(self.tmp, "out", SEAT + ".hook-map.json")
        self.junior()
        self.log = os.path.join(self.tmp, "runs.jsonl")

    def record(self, kind=None):
        with open(os.path.join(self.d, "record", "decisions.jsonl")) as f:
            rec = [json.loads(x) for x in f if x.strip()]
        return [e for e in rec if kind in (None, e["type"])]

    def allowed(self, **more):
        """An action the gate allowed on an approval. Returns the id of the entry that allowed it."""
        args = dict(ARGS, **more)
        self.approve(self.act(args)["id"])
        out = self.act(args)
        self.assertEqual(out["decision"], "allow", out)
        return out["id"]

    def done(self, item, outcome, *more, ok=0, actor=SEAT):
        self.tick()
        return self.inproc("done", self.d, "--id", item, "--outcome", outcome, *more, ok=ok, actor=actor)

    def ref(self, run):
        return ("--system", SYSTEM, "--run", run)

    def at(self):
        return self.clock.isoformat() + "Z"

    def run_(self, run, state="succeeded", **more):
        return {"run": run, "state": state, "time": self.at(), **more}

    def reconcile(self, *runs, ok=0, by=OWNER, raw=None, more=(), actor=None):
        with open(self.log, "wb") as f:
            f.write(raw if raw is not None else "".join(json.dumps(r) + "\n" for r in runs).encode())
        self.tick()
        p = self.inproc(
            "reconcile", self.d, "--system", SYSTEM, "--log", self.log, "--by", by, *more, ok=ok, actor=actor
        )
        self.assertNotIn("Traceback", p.stderr)
        self.assertNotIn("could not finish", p.stderr)
        return p

    def findings(self):
        return [(e["ref"], e["status"], e.get("outcome")) for e in self.record("outside_finding")]

    def counts(self):
        return self.record("reconciliation")[-1]["counts"]

    def trust(self):
        p = self.inproc("trust", self.d, "--seat", SEAT, "--category", CAT, ok=0)
        j = self.inproc("trust", self.d, "--seat", SEAT, "--category", CAT, "--json", ok=0)
        return p.stdout, json.loads(j.stdout)

    def brief(self, who=OWNER):
        return self.inproc("brief", self.d, "--person", who, ok=0).stdout


class Reports(Outside):
    def test_ok_and_failed_are_kept_as_they_were_and_succeeded_is_ok(self):
        a, b, c = self.allowed(), self.allowed(body="b"), self.allowed(body="c")
        self.assertIn("was carried out", self.done(a, "ok").stdout)
        self.assertIn("failed", self.done(b, "failed").stdout)
        self.done(c, "succeeded")
        self.assertEqual([e["outcome"] for e in self.record("carried_out")], ["ok", "failed", "ok"])
        self.assertNotIn("outside_run", self.record("carried_out")[0])
        self.inproc("validate", self.d, ok=0)

    def test_a_reference_is_kept_as_given_and_checked(self):
        a, b = self.allowed(), self.allowed(body="b")
        for system, run in (
            ("nowhere", "7"),
            ("https://me:pw@host", "7"),
            (SYSTEM, "a\u200bb"),
            (SYSTEM, "a\nb"),
            (SYSTEM, " a"),
            (SYSTEM, "x" * 201),
            (SYSTEM, "https://me:pw@host/run/7"),
        ):
            p = self.done(a, "ok", "--system", system, "--run", run, ok=1)
            self.assertNotIn("Traceback", p.stderr)
        self.done(a, "ok", "--run", "7", ok=1)
        self.assertEqual(self.record("carried_out"), [])
        self.done(a, "ok", *self.ref("Run/7 #1"))
        e = self.record("carried_out")[-1]
        self.assertEqual((e["outside_system"], e["outside_run"]), (SYSTEM, "Run/7 #1"))
        self.assertIn("already given", self.done(b, "ok", *self.ref("Run/7 #1"), ok=1).stderr)

    def test_a_seat_gives_the_reference_over_mcp(self):
        import bdlc_mcp

        a = self.allowed()
        server = bdlc_mcp.Kit(self.d, seat=SEAT)
        _, bad = server.call("report_done", {"id": a, "outcome": "ok", "system": SYSTEM, "run": "-7"})
        self.assertFalse(bad)
        self.assertEqual(self.record("carried_out")[-1]["outside_run"], "-7")

    def test_each_report_says_who_made_it_and_trust_keeps_them_apart(self):
        a, b = self.allowed(), self.allowed(body="b")
        self.done(a, "ok")
        self.done(b, "cancelled", "--by", OWNER, actor=None)
        self.approve(self.act(dict(ARGS, body="c"))["id"])
        self.assertEqual(self.hook(dict(ARGS, body="c")).returncode, 0)
        self.assertEqual(self.hook(dict(ARGS, body="c"), mode=("--done", "ok")).returncode, 0)
        self.assertEqual([e["reported_by"] for e in self.record("carried_out")], ["seat", "person", "hook"])
        text, _ = self.trust()
        self.assertIn("as the seat says: 1 succeeded", text)
        self.assertIn("as a person says: 1 cancelled", text)
        self.assertIn("as the tool hook says: 1 succeeded", text)

    def test_a_later_report_adds_a_reversal_or_a_reference_and_nothing_else(self):
        a = self.allowed()
        self.done(a, "ok")
        self.done(a, "failed", ok=1)
        self.done(a, "ok", ok=1)
        self.done(a, "ok", *self.ref("7"))
        self.done(a, "ok", *self.ref("8"), ok=1)
        self.done(a, "reversed", "--by", OWNER, actor=None)
        self.done(a, "reversed", ok=1)
        first, second, third = self.record("carried_out")
        self.assertEqual((second["adds_to"], third["adds_to"]), (first["id"], second["id"]))
        b = self.allowed(body="b")
        self.done(b, "unknown")
        self.done(b, "failed")

    def test_a_reversed_action_is_shown_and_counts_as_a_reversal_only_when_a_person_records_one(self):
        self.evidence(5)
        a = self.allowed()
        self.done(a, "ok")
        rate = self.trust()[1]["reversal_rate"]
        self.done(a, "reversed", "--by", OWNER, actor=None)
        text, t = self.trust()
        self.assertEqual(t["reversal_rate"], rate)
        self.assertEqual(t["outcomes"]["reversed_not_counted"], [a])
        self.assertIn("log reversal --on", text)
        said = ("log", self.d, "reversal", "--seat", SEAT, "--category", CAT, "--by", OWNER, "--on")
        self.inproc(*said, "r000001", ok=1)
        self.inproc(*said, a, ok=0)
        self.inproc(*said, a, ok=1)
        _, t = self.trust()
        self.assertGreater(t["reversal_rate"], rate)
        self.assertEqual(t["outcomes"]["reversed_not_counted"], [])

    def test_only_a_success_ends_a_run_of_failures_and_only_a_failure_adds_to_it(self):
        items = [self.allowed(body=str(i)) for i in range(5)]
        self.done(items[0], "failed")
        self.done(items[1], "cancelled")
        self.done(items[2], "failed")
        self.done(items[2], "failed", *self.ref("7"))  # the same failure, with its reference
        self.done(items[3], "unknown")
        self.assertNotIn("PAUSED", self.brief())
        self.done(items[4], "failed")
        self.assertIn("PAUSED", self.brief())


class Corrected(Outside):
    """A listed person's report takes the place of what the seat or its hook said, and nothing else does."""

    def correct(self, item, outcome, *more, ok=0, who=OWNER):
        return self.done(item, outcome, "--by", who, *more, ok=ok, actor=None)

    def test_a_person_corrects_the_seats_report_and_every_view_reads_theirs(self):
        a = self.allowed()
        self.done(a, "ok")
        self.assertIn("Both stay in the record", self.correct(a, "failed", "--note", "bounced").stdout)
        first, second = self.record("carried_out")
        self.assertEqual((second["supersedes"], second["reported_by"]), (first["id"], "person"))
        text, t = self.trust()
        self.assertEqual(t["outcomes"]["said"], {"seat": {}, "hook": {}, "person": {"failed": 1}})
        self.assertEqual(t["outcomes"]["superseded_count"], 1)
        self.assertIn(f"the seat said it succeeded ({first['id']}), and {OWNER} corrected that", text)
        self.inproc("validate", self.d, ok=0)
        self.inproc("verify", self.d, ok=0)

    def test_nothing_but_a_person_supersedes_and_a_persons_report_stands(self):
        a, b, c = (self.allowed(body=x) for x in "abc")
        self.done(a, "ok")
        self.assertIn("already recorded", self.done(a, "failed", ok=1).stderr)
        self.assertIn("a seat may not", self.done(a, "failed", "--by", OWNER, ok=1).stderr)
        self.correct(a, "failed")
        self.correct(a, "failed", ok=1)  # a person's own report again adds nothing
        self.correct(b, "unknown")
        self.correct(c, "ok")
        for item, outcome in (
            (a, "ok"),
            (a, "reversed"),
            (b, "ok"),
            (b, "reversed"),
            (c, "reversed"),
            (c, "failed"),
        ):
            self.assertIn("a person has already said", self.done(item, outcome, ok=1).stderr)
        self.assertIn("give --reason", self.correct(a, "ok", ok=1, who=SECOND).stderr)
        self.done(c, "ok", *self.ref("7"))  # a missing reference is still welcome
        self.correct(b, "failed")  # and a person who did not know may say what they learned

    def test_a_persons_confirmation_stands_over_a_later_report_by_the_seat_or_the_hook(self):
        """A person may confirm what the seat or the hook reported, and what they confirmed is not undone by a
        later report of either."""
        for outcome in ("ok", "failed", "cancelled"):
            a = self.allowed(body=outcome)
            self.done(a, outcome)
            self.assertIn("takes the place of", self.correct(a, outcome).stdout)
            other = "ok" if outcome == "failed" else "failed"
            self.assertIn("a person has already said", self.done(a, other, ok=1).stderr)
            args = next(e for e in self.record("gate") if e["id"] == a)["request"]["detail"]
            hooked = ("done", self.d, "--seat", SEAT, "--tool", TOOL, "--outcome", other, "--args", args)
            self.assertNotEqual(self.inproc(*hooked, actor=SEAT).returncode, 0)
            self.assertEqual(self.record("carried_out")[-1]["reported_by"], "person")
        text, t = self.trust()
        self.assertEqual(t["outcomes"]["said"]["person"], {"ok": 1, "failed": 1, "cancelled": 1})
        self.assertEqual((t["outcomes"]["said"]["seat"], t["outcomes"]["said"]["hook"]), ({}, {}))
        self.assertIn(f"{OWNER} confirmed that: it succeeded", text)

    def test_a_person_corrects_a_persons_report_with_a_reason_and_nobody_else_does(self):
        """A person's report gives way to a listed person's later one that states why, its author's included, and
        to nothing else. All stay in the record, and every reader takes the last."""
        a = self.allowed()
        why = ("--reason", "I typed the wrong outcome")
        self.done(a, "ok")
        self.correct(a, "failed")
        self.done(a, "ok", *why, ok=1)
        self.done(a, "ok", *why, "--by", OWNER, ok=1)
        self.correct(a, "failed", *why, ok=1)  # the same thing again is no correction
        self.correct(a, "ok", *why)
        self.correct(a, "cancelled", *why, who=SECOND)
        seat, first, second, third = self.record("carried_out")
        self.assertEqual(
            [e["supersedes"] for e in (first, second, third)], [seat["id"], first["id"], second["id"]]
        )
        self.assertEqual((second["reason"], third["by"]), (why[1], SECOND))
        text, t = self.trust()
        self.assertEqual(t["outcomes"]["said"], {"seat": {}, "hook": {}, "person": {"cancelled": 1}})
        self.assertIn(f"a person said it succeeded ({second['id']}), and {SECOND} corrected that", text)
        self.inproc("validate", self.d, ok=0)
        self.inproc("verify", self.d, ok=0)

    def test_a_correction_of_a_person_with_no_reason_is_reported_and_not_read(self):
        from core.record import append

        a = self.allowed()
        self.correct(a, "failed")
        old = self.record("carried_out")[-1]
        more = dict(ref=a, seat=SEAT, category=CAT, by=OWNER, reported_by="person")
        append(self.d, "carried_out", outcome="ok", supersedes=old["id"], **more)
        self.assertIn("a report it may not correct", self.inproc("validate", self.d, ok=1).stdout)
        self.assertEqual(self.trust()[1]["outcomes"]["said"]["person"], {"failed": 1})

    def test_a_success_corrected_twice_hides_no_failure_reported_between(self):
        """Whatever corrections follow it, a success stands at the place of the first report of its action, so the
        failures reported after that one still add up."""
        items = [self.allowed(body=str(i)) for i in range(4)]
        self.done(items[0], "ok")
        for x in items[1:]:
            self.done(x, "failed")
        self.correct(items[0], "failed")
        self.correct(items[0], "ok", "--reason", "it had arrived")
        self.assertIn("PAUSED", self.brief())

    def test_the_hooks_report_is_corrected_too(self):
        args = dict(ARGS, body="h")
        self.approve(self.act(args)["id"])
        self.assertEqual(self.hook(args).returncode, 0)
        self.assertEqual(self.hook(args, mode=("--done", "ok")).returncode, 0)
        e = self.record("carried_out")[-1]
        self.correct(e["ref"], "failed")
        self.assertEqual(self.record("carried_out")[-1]["supersedes"], e["id"])

    def test_corrected_successes_pause_the_seat_as_reported_failures_do(self):
        items = [self.allowed(body=str(i)) for i in range(3)]
        for x in items:
            self.done(x, "ok")
        for x in items[:2]:
            self.correct(x, "failed")
        self.assertNotIn("PAUSED", self.brief())
        self.correct(items[2], "failed")
        self.assertIn("PAUSED", self.brief())
        last = self.record("carried_out")[-1]["id"]
        self.inproc("ack", self.d, "--id", last, "--by", OWNER, ok=0)
        self.assertNotIn("PAUSED", self.brief())

    def test_a_failure_corrected_to_a_success_leaves_the_failures_after_it(self):
        items = [self.allowed(body=str(i)) for i in range(4)]
        for x in items:
            self.done(x, "failed")
        self.assertIn("PAUSED", self.brief())
        self.correct(items[0], "ok")  # three stand after it
        self.assertIn("PAUSED", self.brief())
        self.correct(items[1], "cancelled")  # no failure and no success, so two are left
        self.assertNotIn("PAUSED", self.brief())

    def test_an_acknowledged_failure_corrected_later_brings_no_older_one_back(self):
        items = [self.allowed(body=str(i)) for i in range(4)]
        for x in items:
            self.done(x, "failed")
        self.inproc("ack", self.d, "--id", self.record("carried_out")[-1]["id"], "--by", OWNER, ok=0)
        self.correct(items[3], "cancelled")
        self.assertNotIn("PAUSED", self.brief())

    def test_the_log_is_compared_with_the_correction(self):
        a, b = self.allowed(), self.allowed(body="b")
        self.done(a, "ok", *self.ref("1"))
        self.done(b, "ok", *self.ref("2"))
        log = [self.run_("1", "failed"), self.run_("2")]
        self.reconcile(*log)
        self.assertEqual(self.trust()[1]["outcomes"]["outside_log"], {"confirmed": 1, "differs": 1})
        self.assertIn("OUTSIDE LOG", self.brief())
        self.correct(a, "failed")  # it now agrees with the log, before the log is read again
        got = self.trust()[1]["outcomes"]
        self.assertEqual((got["outside_log"], got["to_look_at"]), ({"confirmed": 2}, []))
        self.assertNotIn("OUTSIDE LOG", self.brief())
        self.reconcile(*log)
        self.assertEqual(self.record("outside_finding")[-1]["status"], "confirmed")
        self.assertEqual(self.record("outside_finding")[-1]["report"], self.record("carried_out")[-1]["id"])

    def test_a_person_corrects_the_reference_and_frees_the_wrong_one(self):
        a, b = self.allowed(), self.allowed(body="b")
        self.done(a, "ok", *self.ref("2"))
        self.done(b, "ok", *self.ref("2"), ok=1)
        self.correct(a, "ok", *self.ref("1"))
        self.done(b, "ok", *self.ref("2"))
        self.reconcile(self.run_("1"), self.run_("2"))
        self.assertEqual(self.trust()[1]["outcomes"]["outside_log"], {"confirmed": 2})

    def test_a_corrected_reversal_is_no_event_of_the_week(self):
        from core.outcomes import corrected_reports, weekly_event

        a = self.allowed()
        self.done(a, "reversed")
        self.correct(a, "ok")
        rec = self.record()
        e = self.record("carried_out")[0]
        self.assertEqual(weekly_event(e), "action reversed")
        self.assertIsNone(weekly_event(e, corrected_reports(rec)))

    def test_a_correction_typed_in_under_the_seat_is_reported_and_not_read(self):
        from core.record import append

        a = self.allowed()
        self.done(a, "failed")
        old = self.record("carried_out")[-1]
        append(self.d, "carried_out", ref=a, seat=SEAT, category=CAT, outcome="ok", supersedes=old["id"])
        self.assertIn("only a listed person's report may do", self.inproc("validate", self.d, ok=1).stdout)
        self.assertEqual(self.trust()[1]["outcomes"]["said"]["seat"], {"failed": 1})

    def test_an_incident_names_the_request_or_the_report_it_is_about(self):
        a = self.allowed()
        self.done(a, "ok")
        report = self.record("carried_out")[-1]["id"]
        said = (
            "log",
            self.d,
            "incident",
            "--seat",
            SEAT,
            "--category",
            CAT,
            "--kind",
            "false_report",
            "--by",
            OWNER,
        )
        for on in (a, report):
            self.inproc(*said, "--on", on, ok=0)
            self.assertEqual(self.record("incident")[-1]["on"], on)
        n = len(self.record())
        for on in ("r000001", "r999999"):
            self.inproc(*said, "--on", on, ok=1)
        self.assertEqual(len(self.record()), n)


class Reconciling(Outside):
    def test_each_finding(self):
        same, differs, worse, missing, unsure = (self.allowed(body=str(i)) for i in range(5))
        silent = self.allowed(body="silent")
        self.done(same, "ok", *self.ref("1"))
        self.done(differs, "ok", *self.ref("2"))
        self.done(worse, "failed", *self.ref("3"))
        self.done(missing, "ok", *self.ref("4"))
        self.done(unsure, "unknown", *self.ref("5"))
        seen = self.run_("6", "failed", action=ACTION, arguments_hash=digest(dict(ARGS, body="silent")))
        p = self.reconcile(
            self.run_("1"), self.run_("2", "cancelled"), self.run_("3"), self.run_("5"), seen,
            more=("--from", "2020-01-01T00:00:00Z"),
        )  # fmt: skip
        self.assertEqual(
            self.findings(),
            [
                (same, "confirmed", "ok"),
                (differs, "differs", "cancelled"),
                (worse, "differs", "ok"),
                (missing, "not_in_log", None),
                (unsure, "settled", "ok"),
                (silent, "unreported", "failed"),
            ],
        )
        self.assertNotIn("NO GATE", p.stdout)
        text, t = self.trust()
        self.assertIn(
            f"{differs}: the seat said it succeeded, and the outside log says it was cancelled", text
        )
        self.assertEqual(t["outcomes"]["to_look_at_count"], 4)
        brief = self.brief()
        self.assertIn("OUTSIDE LOG", brief)
        self.assertIn(differs, brief)
        self.assertNotIn(same + ":", brief)
        self.inproc("ack", self.d, "--id", self.record("reconciliation")[-1]["id"], "--by", OWNER, ok=0)
        self.assertNotIn("OUTSIDE LOG", self.brief())
        self.inproc("validate", self.d, ok=0)
        self.inproc("verify", self.d, ok=0)

    def test_a_run_that_passed_no_gate_is_reported_first(self):
        a = self.allowed()
        self.done(a, "ok", *self.ref("1"))
        p = self.reconcile(self.run_("1"), self.run_("rogue"), self.run_("rogue-2", "failed", action="pay"))
        self.assertIn("NO GATE: 2 run(s)", p.stdout)
        self.assertIn("rogue-2", p.stdout)
        self.assertEqual(self.counts()["unmatched"], 2)
        self.assertEqual(
            self.record("reconciliation")[-1]["unmatched"],
            [{"run": "rogue", "state": "ok"}, {"run": "rogue-2", "state": "failed"}],
        )
        self.assertEqual(len(self.findings()), 1)
        self.assertIn("rogue", self.brief())
        old = dict(self.run_("old"), time="2020-01-01T00:00:00Z")
        self.reconcile(old)
        self.assertEqual((self.counts()["unmatched"], self.counts()["before_record"]), (0, 1))

    def test_the_list_of_unmatched_runs_is_bounded_and_the_count_is_whole(self):
        p = self.reconcile(*(self.run_(f"x{i:03d}") for i in range(60)))
        self.assertIn("10 more are counted", p.stdout)
        self.assertEqual(self.counts()["unmatched"], 60)
        self.assertEqual(len(self.record("reconciliation")[-1]["unmatched"]), 50)

    def test_the_same_file_twice_writes_nothing_and_a_later_reversal_is_a_new_entry(self):
        a = self.allowed()
        self.done(a, "ok", *self.ref("1"))
        first = self.run_("1")
        self.reconcile(first, self.run_("rogue"))
        held = self.record()
        with open(self.log, "rb") as f:
            raw = f.read()
        self.assertIn("Nothing was written", self.reconcile(raw=raw).stdout)
        self.assertEqual(self.record(), held)
        self.reconcile(self.run_("1", "reversed"))
        self.assertEqual(self.record()[: len(held)], held)
        self.assertEqual(self.findings(), [(a, "confirmed", "ok"), (a, "differs", "reversed")])
        self.assertIn(a, self.trust()[1]["outcomes"]["reversed_not_counted"])
        # An export from before the reversal, not read until now, does not undo it.
        self.reconcile(first)
        self.assertEqual(len(self.findings()), 2)

    def test_a_reference_to_someone_elses_run_is_not_taken_as_proof(self):
        early = self.run_("early")
        for _ in range(3):
            self.tick(minutes=10)
        a, b = self.allowed(), self.allowed(body="b")
        self.done(a, "ok", *self.ref("early"))
        self.done(b, "ok", *self.ref("other"))
        self.reconcile(early, self.run_("other", arguments_hash=digest({"invoice": "Z9"})))
        self.assertEqual(self.findings(), [(a, "other_run", "ok"), (b, "other_run", "ok")])
        self.assertEqual(self.counts()["unmatched"], 2)

    def test_a_content_match_needs_the_name_and_the_arguments_and_one_of_each(self):
        a = self.allowed()
        content = {"arguments_hash": digest(ARGS)}
        self.reconcile(self.run_("1", action="another", **content), self.run_("2", **content))
        self.assertEqual((self.findings(), self.counts()["unmatched"]), ([], 2))
        self.reconcile(self.run_("1", action=TOOL, **content))
        self.assertEqual(self.findings(), [(a, "unreported", "ok")])
        # A second run of the same content, in a later file, is not hidden behind the first.
        self.reconcile(self.run_("9", action=TOOL, **content))
        self.assertEqual(self.counts()["unmatched"], 1)
        b = [self.allowed(body="twice") for _ in range(2)]
        twice = {"action": ACTION, "arguments_hash": digest(dict(ARGS, body="twice"))}
        p = self.reconcile(*(self.run_(f"t{i}", **twice) for i in range(3)))
        self.assertEqual((self.counts()["ambiguous"], self.counts()["ambiguous_excess"]), (3, 1))
        self.assertIn("NO GATE", p.stdout)
        self.assertFalse({x[0] for x in self.findings()} & set(b))

    def test_a_request_and_its_tool_call_are_one_act(self):
        asked = self.allowed()
        self.assertEqual(self.hook(ARGS).returncode, 0)
        self.assertEqual(self.hook(ARGS, mode=("--done", "ok")).returncode, 0)
        called = self.record("carried_out")[-1]["ref"]
        self.assertNotEqual(asked, called)
        content = {"action": ACTION, "arguments_hash": digest(ARGS)}
        one = self.run_("1", **content)
        self.reconcile(one)
        self.assertEqual(self.findings(), [(called, "confirmed", "ok")])
        # The request the seat made does not stand in for a second run of the same content.
        self.reconcile(one, self.run_("2", **content))
        self.assertEqual((len(self.findings()), self.counts()["unmatched"]), (1, 1))

    def test_a_reference_outside_the_period_of_the_file_is_not_judged(self):
        early = self.run_("x")
        a = self.allowed()
        self.done(a, "ok", *self.ref("1"))
        self.assertIn("--from and --to", self.reconcile(early).stdout)
        self.assertEqual((self.findings(), self.counts()["not_judged"]), ([], 1))

    def test_a_mismatch_moves_nothing(self):
        items = [self.allowed(body=str(i)) for i in range(4)]
        before = self.trust()[1]
        for i, x in enumerate(items):
            self.done(x, "ok", *self.ref(str(i)))
        self.reconcile(*(self.run_(str(i), "failed") for i in range(4)))
        after = self.trust()[1]
        for k in ("level", "checks", "reversal_rate", "acceptance", "trust_score", "eligible"):
            self.assertEqual(before[k], after[k], k)
        self.inproc("watch", self.d, ok=0)
        self.assertEqual(self.record("demotion"), [])
        self.assertNotIn("PAUSED", self.brief())
        self.allowed(body="still allowed")

    def test_only_a_listed_person_reads_a_log_in(self):
        self.reconcile(self.run_("1"), actor=SEAT, ok=1)
        self.reconcile(self.run_("1"), by="Nobody Listed", ok=1)
        self.assertEqual(self.record("reconciliation"), [])

    def test_a_malformed_or_hostile_file_gives_a_message_and_writes_nothing(self):
        good = json.dumps(self.run_("1")).encode()
        t = self.at()

        def line(**k):
            return json.dumps({**self.run_("1"), **k}).encode()

        held = self.record()
        for raw in (
            b"", b"\n\n", b"\xff\xfe", b"[]", b"7", b"null", b"{", b"[" * 100000,
            b'{"run": "1", "run": "2", "state": "failed", "time": "' + t.encode() + b'"}',
            good + b"\n" + line(state="failed"),
            line(run=1), line(run=None), line(run=["1"]), line(run=""), line(run="x" * 201),
            line(run="a\u200b"), line(run="a\u2028b"), line(run="\ud800"), line(run="[erased]"),
            line(run="AKIAABCDEFGHIJKLMNOP"),
            line(state="done"), line(state=["failed"]), line(state=float("nan")),
            line(time="9999-12-31T23:59:59-23:59"), line(time="0001-01-01T00:00:00+23:59"),
            line(time="1970-01-01T00:00:00Z"), line(time="2999-01-01T00:00:00Z"),
            line(time="2027-01-04T09:00:00"), line(time=1e999), line(time="soon"),
            line(arguments_hash="Z" * 64), line(arguments_hash="0"), line(customer="A1"),
        ):  # fmt: skip
            with self.subTest(raw=raw[:80]):
                self.assertIn("Nothing was recorded", self.reconcile(raw=raw, ok=1).stderr)
        self.assertEqual(self.record(), held)
        missing = ("reconcile", self.d, "--system", SYSTEM, "--by", OWNER, "--log")
        for path in (self.tmp, os.path.join(self.tmp, "none")):
            self.assertIn("the log", self.inproc(*missing, path, ok=1).stderr)
        pipe = os.path.join(self.tmp, "pipe")
        os.mkfifo(pipe)
        self.assertIn("ordinary file", self.inproc(*missing, pipe, ok=1).stderr)
        # U+2028 inside a text does not end a line: the fault is the character, on line 1.
        self.assertIn("line 1 ", self.reconcile(raw=line(run="a\u2028b"), ok=1).stderr)

    def test_a_file_too_large_is_refused(self):
        from core import reconcile

        saved = reconcile.MAX_BYTES, reconcile.MAX_RUNS
        try:
            reconcile.MAX_BYTES = 10
            self.assertIn("larger than", self.reconcile(self.run_("1"), ok=1).stderr)
            reconcile.MAX_BYTES, reconcile.MAX_RUNS = saved[0], 1
            self.assertIn("more than 1 runs", self.reconcile(self.run_("1"), self.run_("2"), ok=1).stderr)
        finally:
            reconcile.MAX_BYTES, reconcile.MAX_RUNS = saved

    def test_an_erased_identifier_is_not_written_back(self):
        a = self.allowed()
        self.done(a, "ok", *self.ref("person-77"))
        self.reconcile(self.run_("person-77", "failed"))
        with open(self.log, "rb") as f:
            raw = f.read()
        with open(os.path.join(self.d, "roles", "role-map.json")) as f:
            decider = json.load(f)["decider"]
        finding = self.record("outside_finding")[-1]["id"]
        self.inproc("erase", self.d, "--entry", finding, "--by", decider, "--why", "asked for", ok=0)
        e = next(x for x in self.record() if x["id"] == finding)
        self.assertEqual(
            (e["outside_run"], e["status"], e["outcome"], e["ref"]), ("[erased]", "differs", "failed", a)
        )
        self.inproc("verify", self.d, ok=0)
        self.inproc("validate", self.d, ok=0)
        held = self.record()
        self.reconcile(raw=raw)
        self.assertEqual(self.record(), held)

    def test_an_entry_typed_in_by_hand_is_reported_and_not_read(self):
        from core.record import append

        self.inproc("verify", self.d, ok=0)
        append(self.d, "outside_finding", ref="r000001", seat=SEAT, category=CAT, status="perfect", by=OWNER)
        append(self.d, "reconciliation", by=OWNER, file_hash="0" * 64, counts={"unmatched": "many"})
        p = self.inproc("validate", self.d, ok=1)
        self.assertIn("outside_finding) is not read", p.stdout)
        self.assertIn("reconciliation) is not read", p.stdout)
        self.assertNotIn("OUTSIDE LOG", self.brief())
        self.trust()

    def test_the_kinds_are_authority_acts_and_another_person_sees_only_what_is_theirs(self):
        from core.signing import AUTHORITY_TYPES

        self.assertLessEqual({"outside_finding", "reconciliation"}, AUTHORITY_TYPES)
        a = self.allowed()
        self.done(a, "ok", *self.ref("1"))
        self.reconcile(self.run_("1", "failed"))
        self.assertIn("OUTSIDE LOG", self.brief(OWNER))
        self.assertNotIn("OUTSIDE LOG", self.brief(SECOND))
