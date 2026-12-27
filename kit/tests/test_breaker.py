# SPDX-License-Identifier: Apache-2.0
"""A pause after repeated failure. A seat whose allowed actions are reported failed, a set number of times in
a row in one category with no success between, has its next requests in that category sent to a person until
a listed person records that they have looked. It is worked out from the record, `rehearse` shows what the gate
gives, and signed acts still apply.

Run: python3 -m unittest discover kit/tests
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_binding as tb  # noqa: E402
import test_signing as sg  # noqa: E402
from test_bdlc import CAT, KIT, OWNER, SEAT, SECOND, Base  # noqa: E402

sys.path.insert(0, KIT)
import core as bdlc  # noqa: E402


def entry(i, outcome, seat="s", category="c"):
    return {"id": f"r{i}", "type": "carried_out", "seat": seat, "category": category, "outcome": outcome}


def ack(i, ref):
    return {"id": f"r{i}", "type": "acknowledged", "ref": ref}


class Run(unittest.TestCase):
    def test_a_run_counts_failures_back_to_the_last_success_in_the_same_category(self):
        rec = [entry(1, "failed"), entry(2, "ok"), entry(3, "failed"), entry(4, "failed", category="other")]
        self.assertEqual([e["id"] for e in bdlc.failure_run(rec, "s", "c")], ["r3"])
        rec.append(entry(5, "failed"))
        self.assertEqual([e["id"] for e in bdlc.failure_run(rec, "s", "c")], ["r5", "r3"])
        self.assertEqual(bdlc.failure_run(rec, "other-seat", "c"), [])

    def test_an_acknowledged_failure_ends_the_run_and_a_later_failure_starts_a_new_one(self):
        rec = [entry(1, "failed"), entry(2, "failed"), entry(3, "failed"), ack(4, "r3")]
        self.assertEqual(bdlc.failure_run(rec, "s", "c"), [])
        rec.append(entry(5, "failed"))
        self.assertEqual([e["id"] for e in bdlc.failure_run(rec, "s", "c")], ["r5"])
        self.assertEqual(bdlc.lifting(rec[:4], "s", "c"), {"r4"})

    def test_the_limit_is_three_by_default_and_stays_within_two_to_twenty(self):
        limit = bdlc.failure_limit
        self.assertEqual([limit({}), limit({"failures_before_pause": 0})], [3, 3])
        self.assertEqual([limit({"failures_before_pause": v}) for v in (2, 7, 20)], [2, 7, 20])
        self.assertEqual([limit({"failures_before_pause": v}) for v in (1, 21, 500)], [2, 20, 20])
        self.assertEqual(
            [limit({"failures_before_pause": v}) for v in ("5", 2.5, None, True, -4)], [3, 3, 3, 3, 2]
        )

    def test_the_reason_names_the_run_and_the_command_that_clears_it(self):
        rec = [entry(1, "failed"), entry(2, "failed"), entry(3, "failed")]
        seat = {"id": "s", "accountable_person": "Ada"}
        self.assertIsNone(bdlc.paused_reason(rec[:2], {}, seat, "c"))
        why = bdlc.paused_reason(rec, {}, seat, "c")
        self.assertIn("last 3 reported actions", why)
        self.assertIn("ack --id r3", why)


class Paused(Base):
    def setUp(self):
        super().setUp()
        self.env = {"BDLC_DESK_CONFIG": os.path.join(self.tmp, "desk.json")}
        self.map = os.path.join(self.tmp, "out", SEAT + ".hook-map.json")
        self.n = 0

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    catalogue, write_map, hook, act, approve, record = (
        tb.Bound.catalogue,
        tb.Bound.write_map,
        tb.Bound.hook,
        tb.Bound.act,
        tb.Bound.approve,
        tb.Bound.record,
    )

    def junior(self):
        """A Level 1 seat whose reminder action would be allowed at Level 2: internal, reversible, in coverage."""
        tb.Bound.junior(self)
        self.catalogue(
            lambda x: x.update(
                reach="internal",
                reversible=True,
                in_coverage=True,
                stakes=2,
                moves_money=False,
                correctable=False,
            )
        )
        self.write_map()

    def fail_once(self, outcome="failed"):
        """One allowed call by the seat, reported as `outcome`."""
        self.n += 1
        args = dict(tb.ARGS, invoice=f"A{self.n}")
        asked = self.act(args)
        self.approve(asked["id"])
        self.assertEqual(self.hook(args).returncode, 0)
        self.assertEqual(self.hook(args, mode=("--done", outcome)).returncode, 0)

    def rehearsed(self, level=2):
        p = self.run_tool("rehearse", self.d, "--seat", SEAT, "--level", str(level), "--json", ok=0)
        (row,) = [r for r in json.loads(p.stdout)["rows"] if r["action"] == tb.ACTION]
        return row["answers"][0]

    def brief(self):
        return self.run_tool("brief", self.d, "--person", OWNER, ok=0).stdout

    def test_three_failures_in_a_row_send_the_next_request_to_a_person_until_someone_looks(self):
        self.junior()
        self.assertEqual(self.rehearsed()["decision"], "allow")
        self.fail_once()
        self.fail_once()
        self.assertEqual(self.rehearsed()["decision"], "allow")  # two are not three
        self.fail_once()
        shown = self.rehearsed()
        self.assertEqual(shown["decision"], "needs_approval")
        self.assertTrue(any("last 3 reported actions" in r for r in shown["reasons"]), shown["reasons"])
        last = self.record("carried_out")[-1]["id"]
        # The real gate gives the same reason, `brief` shows the pause with its command, and `watch` reports it.
        real = self.act(dict(tb.ARGS, invoice="Z9"))
        self.assertTrue(any(f"ack --id {last}" in r for r in real["reasons"]), real["reasons"])
        said = self.brief()
        self.assertIn("PAUSED", said)
        self.assertIn(f"ack --id {last} --by {OWNER}", said)
        self.assertIn(f"PAUSED {SEAT}/{CAT}", self.run_tool("watch", self.d).stdout)
        self.run_tool("validate", self.d, ok=0)
        # A seat cannot lift its own pause. A listed person can, and the seat is back where it was.
        self.run_tool("ack", self.d, "--id", last, "--by", OWNER, actor=SEAT, ok=1)
        self.assertEqual(self.rehearsed()["decision"], "needs_approval")
        self.run_tool("ack", self.d, "--id", last, "--by", OWNER, ok=0)
        self.assertEqual(self.rehearsed()["decision"], "allow")
        self.assertNotIn("PAUSED", self.brief())
        self.assertNotIn("PAUSED", self.run_tool("watch", self.d).stdout)
        self.fail_once()  # one new failure is not a new run of three
        self.assertEqual(self.rehearsed()["decision"], "allow")
        self.run_tool("verify", self.d, ok=0)

    def test_a_success_between_failures_starts_the_count_again(self):
        self.junior()
        self.fail_once()
        self.fail_once()
        self.fail_once("ok")
        self.fail_once()
        self.fail_once()
        self.assertEqual(self.rehearsed()["decision"], "allow")

    def test_the_policy_figure_sets_the_run_and_zero_means_the_default(self):
        self.junior()
        self.edit("policy.json", lambda p: p.update(failures_before_pause=2))
        self.fail_once()
        self.fail_once()
        self.assertEqual(self.rehearsed()["decision"], "needs_approval")
        self.edit("policy.json", lambda p: p.update(failures_before_pause=0))
        self.assertEqual(self.rehearsed()["decision"], "allow")  # back to three
        self.edit("policy.json", lambda p: p.update(failures_before_pause=1))
        self.assertEqual(self.rehearsed()["decision"], "needs_approval")  # one is read as two
        said = self.run_tool("validate", self.d, ok=1).stdout
        self.assertIn("policy.json: failures_before_pause is 1, below the least of 2", said)
        self.edit("policy.json", lambda p: p.update(failures_before_pause=50))
        self.assertIn("above maximum 20", self.run_tool("validate", self.d, ok=1).stdout)

    def test_it_is_a_pause_and_not_a_stop_or_a_demotion(self):
        self.junior()
        for _ in range(3):
            self.fail_once()
        self.assertEqual(self.level(), 1)
        self.assertEqual(self.record("demotion"), [])
        self.assertEqual(self.record("stop"), [])
        # Other work in a seat's other categories is not touched.
        self.assertEqual(bdlc.failure_run(bdlc.read_record(self.d), SEAT, "another-category"), [])

    def test_it_reads_the_end_of_the_record_and_adds_no_file(self):
        self.junior()
        before = sorted(os.listdir(self.d))
        for _ in range(3):
            self.fail_once()
        self.assertEqual(sorted(os.listdir(self.d)), before)
        rec = bdlc.read_record(self.d)
        long = [entry(i, "ok", seat="other") for i in range(20000)] + rec
        run, _ = bdlc.scan(long, SEAT, CAT)
        self.assertEqual(len(run), 3)

    def test_the_second_person_may_clear_it(self):
        self.junior()
        for _ in range(3):
            self.fail_once()
        last = self.record("carried_out")[-1]["id"]
        self.run_tool("ack", self.d, "--id", last, "--by", SECOND, ok=0)
        self.assertEqual(self.rehearsed()["decision"], "allow")

    def test_ack_takes_a_failed_report_and_no_other_report(self):
        self.junior()
        self.fail_once("ok")
        self.fail_once()
        ok, bad = self.record("carried_out")
        self.assertIn(
            "no such flag", self.run_tool("ack", self.d, "--id", ok["id"], "--by", OWNER, ok=1).stderr
        )
        self.run_tool("ack", self.d, "--id", bad["id"], "--by", OWNER, ok=0)


@unittest.skipUnless(shutil.which("ssh-keygen"), "ssh-keygen is not on this machine")
class Signed(Base):
    """Where signed acts are required, the acknowledgement that lifts the pause is signed like any act, and one
    typed into the record file lifts nothing."""

    key, sign_with, policy, switch_on, record = (
        sg.Signed.key,
        sg.Signed.sign_with,
        sg.Signed.policy,
        sg.Signed.switch_on,
        sg.Signed.record,
    )

    def to_junior(self):
        Base.to_junior(self)
        self.add_action(
            "post-ledger-note",
            reach="internal",
            stakes=2,
            reversible=True,
            in_coverage=True,
            moves_money=False,
        )

    @classmethod
    def setUpClass(cls):
        cls.keys = tempfile.mkdtemp()
        for name in ("ada", "ben"):
            made = subprocess.run(
                ["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "", "-f", os.path.join(cls.keys, name)],
                capture_output=True,
            )
            if made.returncode != 0:
                raise unittest.SkipTest("ssh-keygen here cannot make an ed25519 key")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.keys, ignore_errors=True)

    def fail_once(self, n):
        req = dict(sg.REQ, action_hash=f"h{n}")
        _, held = self.gate(**req)
        self.run_tool("approve", self.d, "--id", held["id"], "--by", OWNER, "--outcome", "approved", ok=0)
        self.tick()
        _, out = self.gate(**req)
        self.assertEqual(out["decision"], "allow", out["reasons"])
        self.run_tool("done", self.d, "--id", out["id"], "--outcome", "failed", "--by", OWNER, ok=0)

    def rehearsed(self):
        path = os.path.join(self.tmp, "req.json")
        with open(path, "w") as f:
            json.dump(dict(sg.REQ, category=CAT, reversible=True, in_coverage=True), f)
        p = self.run_tool("rehearse", self.d, "--seat", SEAT, "--request", path, "--level", "2", "--json")
        return json.loads(p.stdout)["rows"][0]["answers"][0]

    def test_the_pause_is_lifted_only_by_a_signed_acknowledgement(self):
        self.switch_on()
        for n in range(3):
            self.fail_once(n)
        self.assertEqual(self.rehearsed()["decision"], "needs_approval")
        last = [e for e in self.record() if e["type"] == "carried_out"][-1]["id"]
        self.sign_with(None)
        self.run_tool("ack", self.d, "--id", last, "--by", OWNER, ok=1)  # no signature, no acknowledgement
        self.assertEqual(self.rehearsed()["decision"], "needs_approval")
        self.sign_with("ada")
        self.run_tool("ack", self.d, "--id", last, "--by", OWNER, ok=0)
        self.assertIn("BEGIN SSH SIGNATURE", self.record()[-1]["signature"])
        self.assertEqual(self.rehearsed()["decision"], "allow")
        self.run_tool("verify", self.d, ok=0)

    def test_an_acknowledgement_typed_into_the_record_lifts_nothing(self):
        self.switch_on()
        for n in range(3):
            self.fail_once(n)
        rec = self.record()
        last = [e for e in rec if e["type"] == "carried_out"][-1]
        rec.append({"type": "acknowledged", "ref": last["id"], "by": OWNER, "ts": rec[-1]["ts"]})
        prev = ""
        for i, e in enumerate(rec):
            e["id"], e["prev"] = f"r{i + 1:06d}", prev
            e["hash"] = prev = bdlc.entry_hash(e)
        with open(os.path.join(self.d, "record", "decisions.jsonl"), "w") as f:
            f.write("".join(json.dumps(e, sort_keys=True) + "\n" for e in rec))
        _, out = self.gate(**sg.REQ)
        self.assertEqual(out["decision"], "deny", out["reasons"])


if __name__ == "__main__":
    unittest.main()
