# SPDX-License-Identifier: Apache-2.0
"""What a second review of `audit-import` and of the ramp after promotion found, each held in place: an
imported verdict never makes a promotion easier, one review counts once, a fault in the ramp
key writes nothing, and what the hook refuses about the key is what the documents say it refuses.

Run: python3 -m unittest discover kit/tests
"""

import base64
import json
import os
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_audit_import import SDLC, Helpers, bdlc_sdlc, review  # noqa: E402
from test_bdlc import CAT, KIT, OWNER, SEAT, SECOND  # noqa: E402
from test_ramp import RampBase  # noqa: E402

sys.path.insert(0, KIT)
from core.evidence import wilson  # noqa: E402

HOOK = os.path.join(KIT, "adapters", "claude-code", "gate-hook.py")


def check(t, name):
    return next(c for c in t["checks"] if c["check"] == name)


class Level1(Helpers):
    """A seat at Level 1 with stated evidence turned on, and imports dated inside the level."""

    def begin(self, own, outcome="approved"):
        self.to_junior()
        self.evidence(own, outcome)
        self.stated_on()
        self.tick(days=1)

    def dated(self):
        """How many imported verdicts `trust` read and dated in this level, whether or not they count."""
        return self.trust()["evidence"]["imported"]["dated_in_this_level"]

    def reviews_of(self, word, n, tag):
        when = self.clock.isoformat() + "Z"
        return [review(word, f"{tag}-{i}", stamp=when) for i in range(n)]

    def bring(self, *groups, **more):
        chain = [e for word, n, tag in groups for e in self.reviews_of(word, n, tag)]
        return self.importing(bdlc_sdlc.chain(chain), **more)


class NeverEasier(Level1):
    def test_imported_rejections_add_nothing_to_the_count_and_lower_the_rates(self):
        self.begin(16)
        before = self.trust()
        self.bring(("rejected", 20, "no"))
        after = self.trust()
        count = check(after, "minimum count at this level")
        self.assertEqual((count["ok"], after["reviewed"]), (False, 16))
        self.assertIn("16 of 30", count["detail"])
        self.assertEqual(before["acceptance"], 1.0)
        self.assertEqual(after["acceptance"], round(16 / 36, 4))
        self.assertEqual(after["wilson_lower"], round(wilson(16, 36), 4))
        rate, bound = check(after, "acceptance rate"), check(after, "confidence bound")
        self.assertEqual((rate["ok"], bound["ok"]), (False, False))
        self.assertIn("44.4%", rate["detail"])
        self.assertIn(
            "Lowered by 20 imported rejection(s): this record's own reviews give 100.0%", rate["detail"]
        )
        self.assertIn(f"own reviews give {before['wilson_lower']:.2f}", bound["detail"])
        self.assertEqual(after["reversal_rate"], before["reversal_rate"])
        self.assertFalse(after["evidence"]["rests_on_stated"])  # nothing rests on what only lowers it

    def test_imported_acceptances_add_to_nothing(self):
        self.begin(3)
        self.evidence(1, "rejected")
        self.tick(days=1)
        before = self.trust()
        self.bring(("approved", 20, "yes"), ("minor_edit", 6, "edit"), ("looks odd", 4, "unmapped"))
        after = self.trust()
        self.assertEqual(self.dated(), 26)
        self.assertEqual(after["checks"], before["checks"])
        for rate in ("acceptance", "wilson_lower", "reversal_rate"):
            self.assertEqual(after[rate], before[rate], rate)
        self.assertNotIn("Lowered", check(after, "acceptance rate")["detail"])

    def test_acceptances_beside_rejections_do_not_dilute_them(self):
        self.begin(2)
        self.evidence(1, "rejected")
        self.tick(days=1)
        self.bring(("approved", 200, "yes"), ("rejected", 1, "no"))
        after = self.trust()  # two of three here, and the one imported rejection beside them
        self.assertEqual((after["acceptance"], after["wilson_lower"]), (0.5, round(wilson(2, 4), 4)))

    def test_imports_alone_meet_no_criterion(self):
        self.begin(0)
        self.bring(("approved", 40, "yes"))
        t = self.trust()
        self.assertIn("0 of 30", check(t, "minimum count at this level")["detail"])
        self.assertFalse(check(t, "minimum count at this level")["ok"])
        self.assertFalse(check(t, "acceptance rate")["ok"])
        self.assertFalse(check(t, "confidence bound")["ok"])

    def test_only_the_seats_own_stated_evidence_marks_a_result_as_resting_on_it(self):
        self.begin(1)
        self.importing(bdlc_sdlc.chain([review("approved", 1)]))  # dated before the level began
        self.assertEqual(self.dated(), 0)
        self.assertFalse(self.trust()["evidence"]["rests_on_stated"])
        self.bring(("approved", 3, "yes"), ("rejected", 1, "no"))
        self.assertEqual(self.dated(), 4)
        self.assertFalse(self.trust()["evidence"]["rests_on_stated"])
        self.inproc("log", self.d, "review", "--seat", SEAT, "--category", CAT, "--outcome", "approved",
                    "--by", OWNER, ok=0)  # fmt: skip
        self.assertTrue(self.trust()["evidence"]["rests_on_stated"])


class OneReviewOnce(Level1):
    def test_a_review_repeated_inside_a_chain_is_refused_and_named(self):
        self.begin(0)
        one = self.reviews_of("approved", 1, "a")[0]
        p = self.importing(bdlc_sdlc.chain([one] * 30), ok=1)
        self.assertIn("review entry 2 has the same id 'ext-a-0' as entry 1", p.stderr)
        inside = [
            dict(one, id=f"other-{i}", details={"item": i, "bdlc": {"id": x, "outcome": "approved"}})
            for i, x in enumerate(("r1", "r2", "r1"))
        ]
        p = self.importing(bdlc_sdlc.chain(inside), ok=1)
        self.assertIn("review entry 3 has the same id 'r1' as entry 1", p.stderr)
        bare = {k: v for k, v in one.items() if k != "id"}
        self.assertIn("says the same as entry 1", self.importing(bdlc_sdlc.chain([bare, bare]), ok=1).stderr)
        self.assertNotIn("evidence_imported", [e["type"] for e in self.record()])

    def test_an_entry_that_is_not_a_review_may_share_an_id(self):
        self.begin(0)
        one = self.reviews_of("approved", 1, "a")[0]
        self.importing(bdlc_sdlc.chain([dict(one, action="execute"), one]))
        self.assertEqual(self.record()[-1]["verdicts"]["accepted"], 1)

    def test_this_records_own_reviews_are_refused_by_id(self):
        self.begin(3)
        path = os.path.join(self.tmp, "audit.jsonl")
        subprocess.run([sys.executable, SDLC, "audit-export", self.d, "--out", path], check=True,
                       capture_output=True, env=dict(os.environ, BDLC_TEST="1"))  # fmt: skip
        with open(path) as f:
            chain = [json.loads(x) for x in f if x.strip()]
        for e in chain:
            for k in ("folder", "hash"):
                e["details"]["bdlc"].pop(k, None)
        self.assertIn("has the id of review", self.importing(bdlc_sdlc.chain(chain), ok=1).stderr)
        only_outer = [json.loads(json.dumps(e)) for e in chain]
        only_inner = [json.loads(json.dumps(e)) for e in chain]
        for a, b in zip(only_outer, only_inner):
            a["details"]["bdlc"].pop("id")
            b["id"] = "x-" + b["id"]
        for kept in (only_outer, only_inner):
            self.assertIn("has the id of review", self.importing(bdlc_sdlc.chain(kept), ok=1).stderr)
        for e in chain:  # another time does not make it another log's review
            e["timestamp"] = "2026-05-04T10:00:00.000Z"
        self.assertIn("has the id of review", self.importing(bdlc_sdlc.chain(chain), ok=1).stderr)

    def test_the_hashes_that_stop_a_second_import_are_not_erased(self):
        self.begin(0)
        chain = bdlc_sdlc.chain(self.reviews_of("approved", 12, "a"))
        self.importing(chain)
        e = self.record()[-1]
        erase = ("erase", self.d, "--entry", e["id"], "--by", OWNER, "--why", "x")
        p = self.run_tool(*erase, "--field", "head_hash", "--field", "first_hash", ok=1)
        self.assertIn("cannot be erased", p.stderr)
        self.run_tool(*erase, ok=0)  # everything that can go
        kept = next(x for x in self.record() if x["id"] == e["id"])
        self.assertEqual((kept["head_hash"], kept["first_hash"]), (e["head_hash"], e["first_hash"]))
        self.assertEqual(kept["chain_file_hash"], "[erased]")
        self.assertIn("already imported", self.importing(chain, ok=1).stderr)
        self.assertEqual(self.dated(), 12)  # an erased entry is still read
        self.run_tool("verify", self.d, ok=0)


class ReadTheSameWay(Level1):
    def test_a_time_no_date_can_hold_is_no_date(self):
        self.begin(0)
        chain = [
            review("approved", 1, stamp="0001-01-01T00:00:00+14:00"),
            review("approved", 2, stamp="9999-12-31T23:00:00-10:00"),
        ]
        self.importing(bdlc_sdlc.chain(chain))
        self.assertEqual(self.record()[-1]["undated"], 2)

    def test_a_hash_that_is_not_text_matches_nothing(self):
        self.begin(0)
        odd = review("approved", 1, details={"bdlc": {"outcome": "approved", "hash": [1], "folder": {}}})
        self.importing(bdlc_sdlc.chain([odd]))

    def test_a_line_separator_inside_a_text_is_read_as_audit_verify_reads_it(self):
        self.begin(0)
        path = os.path.join(self.tmp, "raw.jsonl")
        chain = bdlc_sdlc.chain([review("approved", i, note="one\u2028two\u0085three") for i in range(2)])
        run = ["--chain", path, "--seat", SEAT, "--category", CAT, "--by", OWNER]
        env = dict(os.environ, BDLC_TEST="1", BDLC_NOW=self.clock.isoformat())
        for end in ("\n", "\r\n"):
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write("".join(json.dumps(e, ensure_ascii=False) + end for e in chain))
            p = subprocess.run([sys.executable, SDLC, "audit-verify", path], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            p = subprocess.run(
                [sys.executable, SDLC, "audit-import", self.d, *run], capture_output=True, text=True, env=env
            )
            if end == "\n":
                self.assertEqual(p.returncode, 0, p.stderr)
            else:
                self.assertIn("already imported", p.stderr)  # read whole, and known as the same chain


class TypedByHand(Level1):
    def test_validate_names_every_entry_trust_leaves_out(self):
        import core

        self.begin(1)
        self.bring(("approved", 2, "a"))
        good = self.record()
        change = {"word": "fine", "built_in": "unmapped", "mapped": "accepted", "count": 1}
        for wrong in (
            {"map_hash": "x", "map_changes": ["a"]},
            {"map_hash": "x", "map_changes": {"a": 1}},
            {"map_hash": "x", "map_changes": [dict(change, count="1")]},
            {"map_hash": "x", "map_changes": [dict(change, word=["fine"])]},
            {"map_hash": ["x"]},
            {"by": ["q"]},
            {"by": None},
            {"head_hash": "[erased]"},
        ):
            rec = [dict(e) for e in good]
            rec[-1].update(wrong)
            prev = ""
            for e in rec:
                e["prev"] = prev
                e["hash"] = prev = core.entry_hash(e)
            with open(os.path.join(self.d, "record", "decisions.jsonl"), "w") as f:
                f.write("".join(json.dumps(e, sort_keys=True) + "\n" for e in rec))
            with self.subTest(wrong=wrong):
                shown = self.inproc("trust", self.d, "--seat", SEAT, "--category", CAT, ok=0).stdout
                self.assertIn("1 import entry(s) cannot be read", shown)
                self.assertEqual((self.trust()["reviewed"], self.dated()), (1, 0))
                p = self.run_tool("validate", self.d)
                self.assertIn(f"{rec[-1]['id']} (evidence_imported) is not read", p.stdout)
                self.assertNotEqual(p.returncode, 0)


class MapNeedsAReason(Level1):
    def test_a_word_outside_the_table_read_as_accepted_needs_a_reason(self):
        self.begin(0)
        table = os.path.join(self.tmp, "map.json")
        chain = bdlc_sdlc.chain(self.reviews_of("waved on", 2, "a"))
        for reading in ("accepted", "minor_edit"):
            with open(table, "w") as f:
                json.dump({"waved on": reading}, f)
            p = self.importing(chain, "--map", table, ok=1)
            self.assertIn("'waved on', which is not in the built-in table", p.stderr)
            self.assertIn("--map-reason", p.stderr)
            self.importing(chain, "--map", table, "--map-reason", "  ", ok=1)
        self.importing(chain, "--map", table, "--map-reason", "waved on means no change was asked for")
        self.assertEqual(self.record()[-1]["map_override_reason"], "waved on means no change was asked for")
        self.assertIn(
            "for the reason: waved on means", self.inproc("trust", self.d, "--seat", SEAT, "--category", CAT).stdout
        )  # fmt: skip


class RampKeyFaults(RampBase):
    def bad_key(self):
        os.chmod(self.keyfile, 0o600)
        with open(self.keyfile, "wb") as f:
            f.write(b"\xff\xfe\x00\x80")

    def ready(self):
        self.init()
        self.policy(ramp={"fraction": 1, "days": 10})
        self.env["BDLC_RAMP_KEY"] = self.keyfile
        self.run_tool("ramp", self.d, "key", "--by", OWNER, ok=0)
        self.build_set()
        self.inproc(
            "set", self.d, "baseline", "--seat", SEAT, "--category", CAT, "--value", "1", "--by", OWNER, ok=0
        )
        self.approve_documents()
        self.assertEqual(self.evaluate().returncode, 0)
        self.tick(days=15)
        self.shadows(30)

    def test_a_key_that_is_not_text_gives_a_reason_and_the_promotion_is_whole(self):
        self.ready()
        self.bad_key()
        p = self.promote()
        self.assertIn("cannot be read", p.stdout)
        self.assertEqual(self.level(), 1)
        self.assertNotIn("key", self.promotion()["ramp"])
        self.assertIn("cannot be read", self.trust()["ramp"]["why"])
        answers = self.ask(2)
        self.assertEqual({a["decision"] for a in answers}, {"shadow"})
        self.assertIn("cannot be read", answers[0]["reasons"][-1])

    def test_a_fault_in_the_ramp_terms_writes_no_level_and_no_promotion(self):
        self.ready()
        from unittest import mock

        from core import levels

        broken = mock.patch.object(levels, "ramp_terms", side_effect=RuntimeError("fault"))
        with broken, self.assertRaises(RuntimeError):
            self.inproc("promote", self.d, "--seat", SEAT, "--category", CAT, "--approver", OWNER,
                        "--approver", SECOND)  # fmt: skip
        self.assertEqual(self.level(), 0)
        self.assertNotIn("promotion", [e["type"] for e in self.record()])
        self.promote()
        self.assertEqual(self.level(), 1)

    def test_a_key_in_the_folder_under_another_letter_case_is_refused(self):
        self.init()
        other = os.path.join(os.path.dirname(self.d), os.path.basename(self.d).upper())
        if not os.path.exists(other):
            self.skipTest("this file system tells letter case apart")
        self.env["BDLC_RAMP_KEY"] = os.path.join(other, "ramp.key")
        p = self.run_tool("ramp", self.d, "key", "--by", OWNER, ok=1)
        self.assertIn("outside the business folder", p.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.d, "ramp.key")))
        fd = os.open(os.path.join(self.d, "ramp.key"), os.O_WRONLY | os.O_CREAT, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write("ab" * 32)
        from unittest import mock

        from core.ramp import ramp_key

        with mock.patch.dict(os.environ, self.env):
            self.assertIn("inside the business folder", ramp_key(self.d)[2] or "")


class HookAndTheKeysName(RampBase):
    def bash(self, command):
        path = os.path.join(self.tmp, "map.json")
        with open(path, "w") as f:
            json.dump({"rules": [{"tool": "Bash", "skip": True}]}, f)
        env = dict(os.environ, BDLC_DIR=self.d, BDLC_SEAT=SEAT, BDLC_HOOK_MAP=path, BDLC_TEST="1", **self.env)
        call = {"tool_name": "Bash", "tool_input": {"command": command}}
        return subprocess.run([sys.executable, HOOK], input=json.dumps(call), capture_output=True, text=True,
                              env=env)  # fmt: skip

    def test_a_command_naming_the_variable_is_refused(self):
        self.init()
        self.env["BDLC_RAMP_KEY"] = self.keyfile
        self.run_tool("ramp", self.d, "key", "--by", OWNER, ok=0)
        for command in (
            "printenv BDLC_RAMP_KEY | xargs cat",
            "printenv BDLC_RAMP''_KEY | xargs cat",
            "python3 -c \"import os;print(open(os.environ.get('BDLC_RAMP_KEY')).read())\"",
            "sh -c 'printenv BDLC_RAMP_KEY'",
        ):
            p = self.bash(command)
            self.assertEqual(p.returncode, 2, command)
            self.assertIn("names BDLC_RAMP_KEY", p.stderr)
        self.assertEqual(self.bash("echo hello").returncode, 0)

    def test_a_path_a_program_builds_passes_and_the_documents_say_so(self):
        self.init()
        self.env["BDLC_RAMP_KEY"] = self.keyfile
        self.run_tool("ramp", self.d, "key", "--by", OWNER, ok=0)
        hidden = base64.b64encode(self.keyfile.encode()).decode()
        self.assertEqual(self.bash(f"echo {hidden} | base64 -d | xargs cat").returncode, 0)
        for doc in ("README.md", os.path.join("adapters", "README.md")):
            with open(os.path.join(KIT, doc)) as f:
                self.assertIn("read the whole environment or hide the path can still reveal it", f.read())


if __name__ == "__main__":
    unittest.main()
