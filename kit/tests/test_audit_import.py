# SPDX-License-Identifier: Apache-2.0
"""A verified outside audit chain of reviewed verdicts comes in as one record entry of counts and hashes.
It is outside evidence: shown by `trust`, and able only to count against the seat, by its rejections, where
the decider's recorded choice lets stated evidence count. A chain proves its entries were not altered, not who wrote them.

Run: python3 -m unittest discover kit/tests
"""

import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_bdlc import CAT, KIT, OWNER, SEAT, SECOND, Base  # noqa: E402

SDLC = os.path.join(KIT, "adapters", "ai-sdlc", "bdlc_sdlc.py")
sys.path.insert(0, os.path.dirname(SDLC))
import bdlc_sdlc  # noqa: E402


def review(word, n, stamp="2026-05-04T10:00:00.000Z", **more):
    return {
        "id": f"ext-{n}",
        "timestamp": stamp,
        "actor": "user/Zed Reviewer",
        "action": "review",
        "resource": "agent/ledger-bot",
        "decision": "allowed",
        "details": {"bdlc": {"outcome": word}, "item": f"piece {n}", "comment": "password is hunter2"},
        **more,
    }


class Helpers(Base):
    def importing(self, chain, *more, ok=0, by=OWNER, folder=None):
        path = os.path.join(self.tmp, "in.jsonl")
        with open(path, "w") as f:
            f.write("".join(json.dumps(e) + "\n" for e in chain))
        env = dict(os.environ, BDLC_TEST="1", BDLC_NOW=self.clock.isoformat(), **self.env)
        p = subprocess.run(
            [sys.executable, SDLC, "audit-import", folder or self.d, "--chain", path, "--seat", SEAT,
             "--category", CAT, "--by", by, *more],
            capture_output=True, text=True, env=env,
        )  # fmt: skip
        self.assertEqual(p.returncode, ok, p.stdout + p.stderr)
        return p

    def record(self):
        with open(os.path.join(self.d, "record", "decisions.jsonl")) as f:
            return [json.loads(x) for x in f if x.strip()]

    def trust(self):
        return json.loads(
            self.inproc("trust", self.d, "--seat", SEAT, "--category", CAT, "--json", ok=0).stdout
        )

    def stated_on(self):
        with open(os.path.join(self.d, "policy.json")) as f:
            pol = json.load(f)
        with open(os.path.join(self.d, "policy.json"), "w") as f:
            json.dump(dict(pol, stated_evidence_counts=True), f)
        out = self.inproc(
            "set", self.d, "stated_evidence", "--value", "on", "--by", OWNER, "--reason", "x", ok=0
        )
        return out.stdout.split(":")[0]


class Import(Helpers):
    def test_this_kits_record_exports_and_imports_into_a_second_folder(self):
        self.to_junior()
        self.evidence(3)
        chain = os.path.join(self.tmp, "audit.jsonl")
        subprocess.run([sys.executable, SDLC, "audit-export", self.d, "--out", chain], check=True,
                       capture_output=True, env=dict(os.environ, BDLC_TEST="1"))  # fmt: skip
        with open(chain) as f:
            exported = [json.loads(x) for x in f if x.strip()]
        self.d = os.path.join(self.tmp, "second")
        self.init()
        out = self.importing(exported).stdout
        self.assertIn("3 accepted", out)
        e = self.record()[-1]
        self.assertEqual(
            (e["type"], e["seat"], e["category"], e["by"]), ("evidence_imported", SEAT, CAT, OWNER)
        )
        self.assertEqual(e["verdicts"], {"accepted": 3, "minor_edit": 0, "rejected": 0, "unmapped": 0})
        self.assertEqual(e["head_hash"], exported[-1]["hash"])
        self.assertEqual(e["entries"], len(exported))
        self.run_tool("verify", self.d, ok=0)

    def test_a_chain_with_one_altered_entry_is_refused_and_names_it(self):
        self.init()
        chain = bdlc_sdlc.chain([review("approved", i) for i in range(4)])
        chain[2] = dict(chain[2], actor="user/someone-else")
        before = len(self.record())
        p = self.importing(chain, ok=1)
        self.assertIn("entry 3 has been altered", p.stderr)
        self.assertEqual(len(self.record()), before)

    def test_the_same_chain_twice_is_refused_and_so_is_one_that_contains_it(self):
        self.init()
        chain = bdlc_sdlc.chain([review("approved", i) for i in range(4)])
        self.importing(chain)
        self.assertIn("already imported", self.importing(chain, ok=1).stderr)
        longer = bdlc_sdlc.chain([review("approved", i) for i in range(6)])
        self.assertIn("count twice", self.importing(longer, ok=1).stderr)
        self.assertEqual(sum(1 for e in self.record() if e["type"] == "evidence_imported"), 1)

    def test_a_seat_or_an_unlisted_name_cannot_import(self):
        self.init()
        chain = bdlc_sdlc.chain([review("approved", 1)])
        self.assertIn("listed person", self.importing(chain, by=SEAT, ok=1).stderr)
        self.assertIn("listed person", self.importing(chain, by="nobody", ok=1).stderr)
        self.assertNotIn("evidence_imported", [e["type"] for e in self.record()])

    def test_the_entry_holds_counts_and_hashes_and_none_of_the_chains_words(self):
        self.init()
        chain = bdlc_sdlc.chain([review("approved", 1), review("minor_edit", 2), review("rejected", 3)])
        self.importing(chain)
        text = json.dumps(self.record()[-1])
        for said in ("Zed Reviewer", "hunter2", "ledger-bot", "ext-1", "password"):
            self.assertNotIn(said, text)
        e = self.record()[-1]
        self.assertEqual((e["first_date"], e["last_date"]), ("2026-05-04", "2026-05-04"))
        self.assertEqual(len(e["chain_file_hash"]), 64)

    def test_a_verdict_that_is_not_plain_text_is_never_read_past(self):
        """An outcome or a decision that is there and is not plain text makes the verdict unmapped, whatever the
        other says, and never an acceptance. A rejection stated beside it is still read."""
        odd = (["rejected"], {"a": "rejected"}, 0, False, None, [])
        chains = [{"details": {"bdlc": {"outcome": x}}} for x in odd]
        chains += [{"details": {"bdlc": x}} for x in (["rejected"], "rejected", 0, [])]
        chains += [{"details": x} for x in ("rejected", ["rejected"], 0, "")]
        chains += [{"details": {"bdlc": {"outcome": "approved"}}, "decision": x} for x in odd]
        for more in chains:
            for table in (bdlc_sdlc.BUILT_IN, {**bdlc_sdlc.BUILT_IN, "": "accepted"}):
                word = bdlc_sdlc.verdict_word(review("approved", 1, **more), table)
                self.assertNotIn(word, table, more)
                self.assertNotIn(word, (None, ""), more)
        hidden = review("x", 1, details={"bdlc": {"outcome": ["approved"]}}, decision="rejected")
        self.assertEqual(bdlc_sdlc.verdict_word(hidden), "rejected")
        for plain in ({"details": {}}, {"details": None}, {"details": {"bdlc": {}}}):
            self.assertEqual(bdlc_sdlc.verdict_word(review("x", 1, **plain)), "allowed")
        self.to_junior()
        self.importing(bdlc_sdlc.chain([review(["rejected"], 1), review("approved", 2)]))
        self.assertEqual(
            self.record()[-1]["verdicts"], {"accepted": 1, "minor_edit": 0, "rejected": 0, "unmapped": 1}
        )
        text = self.inproc("trust", self.d, "--seat", SEAT, "--category", CAT, ok=0).stdout
        self.assertIn("1 imported verdict(s) in a word no table maps", text)

    def test_a_rejection_dated_outside_the_level_is_counted_out_loud(self):
        """Every imported rejection either lowers the rates or is counted in a line of its own in `trust`, with
        the dates of the level."""
        self.to_junior()
        began = next(e["ts"][:10] for e in reversed(self.record()) if e["type"] == "promotion")
        self.tick(days=5)
        at = lambda days: (dt.date.fromisoformat(began) + dt.timedelta(days=days)).isoformat() + "T10:00:00Z"
        rows = [review("rejected", i, at(n)) for i, n in enumerate((-3, 0, 2, 40, 41))]
        self.importing(bdlc_sdlc.chain(rows))
        got = self.trust()["evidence"]["imported"]
        out = got["rejected_outside_this_level"]
        self.assertEqual(out, {"began": began, "by_its_first_day": 2, "after_its_import": 2})
        self.assertEqual(
            got["dated_in_this_level_by_outcome"]["rejected"] + 2 + 2, got["verdicts"]["rejected"]
        )
        text = self.inproc("trust", self.d, "--seat", SEAT, "--category", CAT, ok=0).stdout
        self.assertIn("4 imported rejection(s) are dated outside this level", text)
        self.assertIn(f"The level began on {began}", text)

    def test_an_unmapped_word_is_counted_as_unmapped_and_a_map_can_change_it(self):
        self.init()
        chain = bdlc_sdlc.chain([review("approved", 1), review("looks fine to me", 2), review("approved", 3)])
        self.importing(chain)
        self.assertEqual(
            self.record()[-1]["verdicts"], {"accepted": 2, "minor_edit": 0, "rejected": 0, "unmapped": 1}
        )
        other = bdlc_sdlc.chain([review("looks fine to me", 9, stamp="2026-06-01T00:00:00Z")])
        table = os.path.join(self.tmp, "map.json")
        with open(table, "w") as f:
            json.dump({"Looks fine to me": "rejected"}, f)
        self.importing(other, "--map", table)
        self.assertEqual(self.record()[-1]["verdicts"]["rejected"], 1)
        with open(table, "w") as f:
            json.dump({"x": "great"}, f)
        self.importing(bdlc_sdlc.chain([review("x", 5)]), "--map", table, ok=1)

    def test_with_stated_evidence_off_it_is_shown_and_changes_nothing(self):
        self.to_junior()
        before = self.trust()
        self.importing(bdlc_sdlc.chain([review("approved", i) for i in range(30)]))
        after = self.trust()
        self.assertEqual(
            (after["reviewed"], after["acceptance"], after["checks"]),
            (before["reviewed"], before["acceptance"], before["checks"]),
        )
        self.assertEqual(after["evidence"]["imported"]["verdicts"]["accepted"], 30)
        shown = self.inproc("trust", self.d, "--seat", SEAT, "--category", CAT, ok=0).stdout
        self.assertIn("Imported from a verified outside chain, not witnessed by this record", shown)
        self.assertIn("imported by " + OWNER, shown)
        self.assertIn("Shown and not counted", shown)

    def test_with_stated_evidence_on_by_the_decider_only_a_rejection_counts_and_nothing_rests_on_it(self):
        self.to_junior()
        self.evidence(4)
        self.tick(days=1)  # verdicts dated after the level began, as only those count
        before = self.trust()
        when = self.clock.isoformat() + "Z"
        words = ["approved"] * 30 + ["rejected"]
        self.importing(bdlc_sdlc.chain([review(w, i, stamp=when) for i, w in enumerate(words)]))
        self.assertEqual(self.trust()["checks"], before["checks"])
        with open(os.path.join(self.d, "policy.json")) as f:
            pol = json.load(f)
        with open(os.path.join(self.d, "policy.json"), "w") as f:
            json.dump(dict(pol, stated_evidence_counts=True), f)  # typed into the file: no decision yet
        self.assertEqual(self.trust()["checks"], before["checks"])
        decision = self.stated_on()
        t = self.trust()
        self.assertEqual((t["reviewed"], t["acceptance"]), (before["reviewed"], 0.8))
        self.assertFalse(t["evidence"]["rests_on_stated"])
        shown = self.inproc("trust", self.d, "--seat", SEAT, "--category", CAT).stdout
        self.assertIn("The 30 accepted and minor edit verdicts are shown and not counted", shown)
        self.assertIn("The 1 rejected are counted by the decision " + decision, shown)
        self.assertNotIn("This result rests on stated evidence", shown)
        self.inproc("set", self.d, "stated_evidence", "--value", "off", "--by", SECOND, ok=0)
        self.assertEqual(self.trust()["checks"], before["checks"])

    def ready(self):
        """A Level 0 seat with a shadow run, documents and an evaluation done, and a chain imported."""
        self.init()
        self.build_set()
        self.inproc(
            "set", self.d, "baseline", "--seat", SEAT, "--category", CAT, "--value", "1", "--by", OWNER, ok=0
        )
        self.approve_documents()
        self.assertEqual(self.evaluate().returncode, 0)
        self.tick(days=15)
        self.shadows(30)
        self.importing(bdlc_sdlc.chain([
            review("approved", i, stamp=self.clock.isoformat() + "Z") for i in range(40)
        ]))  # fmt: skip

    def test_a_promotion_with_the_choice_off_does_not_carry_the_mark(self):
        self.ready()
        self.assertNotIn("rests on stated evidence", self.promote().stdout)
        self.assertNotIn("on_stated_evidence", [e for e in self.record() if e["type"] == "promotion"][-1])

    def test_a_promotion_from_level_0_rests_on_the_shadow_run_and_not_on_an_import(self):
        self.ready()
        self.stated_on()
        self.tick(days=1)
        self.importing(bdlc_sdlc.chain([review("approved", "in", stamp=self.clock.isoformat() + "Z")]))
        t = self.trust()
        self.assertGreater(t["evidence"]["imported"]["dated_in_this_level"], 0)
        self.assertEqual((t["evidence"]["rests_on_stated"], t["reviewed"]), (False, 0))
        shown = self.inproc("trust", self.d, "--seat", SEAT, "--category", CAT, ok=0).stdout
        self.assertIn("Shown and not counted. At Level 0", shown)
        self.assertNotIn("rests on stated evidence", self.promote().stdout)
        promotion = [e for e in self.record() if e["type"] == "promotion"][-1]
        self.assertNotIn("on_stated_evidence", promotion)


@unittest.skipUnless(shutil.which("ssh-keygen"), "ssh-keygen is not on this machine")
class SignedImport(Helpers):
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

    def switch_on(self):
        self.init()
        with open(os.path.join(self.d, "policy.json"), "w") as f:
            json.dump({"signed_acts": True}, f)
        self.env["BDLC_SIGNING_KEY"] = os.path.join(self.keys, "ada")
        self.run_tool("keys", self.d, "--add", os.path.join(self.keys, "ada.pub"), "--by", OWNER, ok=0)
        self.run_tool(
            "keys",
            self.d,
            "--add",
            os.path.join(self.keys, "ben.pub"),
            "--person",
            SECOND,
            "--by",
            OWNER,
            ok=0,
        )

    def test_an_import_is_a_signed_act_and_a_typed_one_is_refused(self):
        self.switch_on()
        chain = bdlc_sdlc.chain([review("approved", i) for i in range(3)])
        self.env.pop("BDLC_SIGNING_KEY")
        self.assertIn("only with that person's signature", self.importing(chain, ok=1).stderr)
        self.assertEqual(self.record()[-1]["type"], "unsigned_act")
        self.env["BDLC_SIGNING_KEY"] = os.path.join(self.keys, "ada")
        self.importing(chain)
        signed = self.record()[-1]
        self.assertEqual(signed["type"], "evidence_imported")
        self.assertIn("BEGIN SSH SIGNATURE", signed["signature"])
        self.run_tool("verify", self.d, ok=0)
        # The same entry typed into the record with no signature is a fault.
        typed = {k: v for k, v in signed.items() if k not in ("signed", "signature")}
        rec = self.record()[:-1] + [typed]
        prev = ""
        sys.path.insert(0, KIT)
        import core

        for i, e in enumerate(rec):
            e["id"], e["prev"] = f"r{i + 1:06d}", prev
            e["hash"] = prev = core.entry_hash(e)
        with open(os.path.join(self.d, "record", "decisions.jsonl"), "w") as f:
            f.write("".join(json.dumps(e, sort_keys=True) + "\n" for e in rec))
        self.assertIn("signature", self.run_tool("verify", self.d, ok=1).stdout)
