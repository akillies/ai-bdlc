# SPDX-License-Identifier: Apache-2.0
"""The ramp after a promotion: for a set number of days a share of a seat's requests is judged at the new
level and the rest at the level it left, by a keyed draw the seat cannot compute.

Run: python3 -m unittest discover kit/tests
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_bdlc import CAT, KIT, OWNER, SEAT, SECOND, Base  # noqa: E402

sys.path.insert(0, KIT)
from core import ramp as ramp_module  # noqa: E402
from core.ramp import RAMP_LINE, ramp_draw, ramp_read  # noqa: E402

SURE = {"reversible": True, "in_coverage": True}


def contents(n, tag="x"):
    return [hashlib.sha256(f"{tag}{i}".encode()).hexdigest() for i in range(n)]


class Draw(unittest.TestCase):
    def test_the_share_inside_is_near_the_fraction(self):
        key = bytes(range(32))
        for fraction in (0.05, 0.3, 0.8):
            inside = sum(ramp_draw(key, "r000040", c) < fraction for c in contents(5000))
            self.assertLess(abs(inside / 5000 - fraction), 0.05, fraction)  # about eight deviations wide

    def test_the_draw_is_stable_and_changes_with_the_key(self):
        one, two = bytes(32), bytes([7]) * 32
        hashes = contents(200)
        first = [ramp_draw(one, "r000040", c) < 0.5 for c in hashes]
        self.assertEqual(first, [ramp_draw(one, "r000040", c) < 0.5 for c in hashes])
        other = [ramp_draw(two, "r000040", c) < 0.5 for c in hashes]
        self.assertGreater(sum(a != b for a, b in zip(first, other)), 50)  # about half differ
        # A new promotion draws afresh for the same request.
        later = [ramp_draw(one, "r000090", c) < 0.5 for c in hashes]
        self.assertGreater(sum(a != b for a, b in zip(first, later)), 50)

    def test_terms_in_any_other_form_are_read_the_cautious_way(self):
        self.assertEqual(ramp_read({"fraction": 0.5, "days": 10}), ({"fraction": 0.5, "days": 10}, False))
        self.assertEqual(ramp_read({"fraction": 1, "days": 90}), ({"fraction": 1, "days": 90}, False))
        for bad in (
            {"fraction": 2, "days": 10},
            {"fraction": 0.01, "days": 10},
            {"fraction": "0.5", "days": 10},
            {"fraction": True, "days": 10},
            {"fraction": float("nan"), "days": 10},
            {"fraction": 0.5, "days": 0},
            {"fraction": 0.5, "days": 10.5},
            {"fraction": 0.5, "days": 91},
            {"fraction": 0.5},
            {"fraction": 0.5, "days": 10, "extra": 1},
            None,
            True,
            False,
            "half",
            [0.5, 10],
        ):
            self.assertEqual(ramp_read(bad), ({"fraction": 0.05, "days": 90}, True), bad)


class RampBase(Base):
    def setUp(self):
        super().setUp()
        self.keyfile = os.path.join(self.tmp, "ramp.key")  # outside the business folder

    def policy(self, **figures):
        path = os.path.join(self.d, "policy.json")
        stated = {}
        if os.path.exists(path):
            with open(path) as f:
                stated = json.load(f)
        with open(path, "w") as f:
            json.dump({**stated, **figures}, f)

    def promoted(self, ramp=None, key=True):
        """The seat promoted from Level 0 to Level 1, with this ramp stated in policy.json first."""
        self.init()
        if ramp is not None:
            self.policy(ramp=ramp)
        if key:
            self.env["BDLC_RAMP_KEY"] = self.keyfile
            self.run_tool("ramp", self.d, "key", "--by", OWNER, ok=0)
        to_junior, self.init = self.init, lambda: None  # the folder is made already
        try:
            self.to_junior()
        finally:
            self.init = to_junior
        self.assertEqual(self.level(), 1)

    def record(self):
        with open(os.path.join(self.d, "record", "decisions.jsonl")) as f:
            return [json.loads(line) for line in f if line.strip()]

    def promotion(self):
        return [e for e in self.record() if e["type"] == "promotion"][-1]

    def ask(self, n, tag="note"):
        """`n` distinct requests through the gate. At Level 0 each is answered shadow, at Level 1 it
        goes to a person. Returns the answers."""
        out = []
        for i in range(n):
            self.tick()
            r = {"reach": "internal", "stakes": 2, "summary": f"{tag} {i}", "tokens": 100, **SURE}
            p = self.inproc(
                "gate", self.d, "--request", json.dumps({"seat": SEAT, "category": CAT, **r}), actor=SEAT
            )
            out.append(json.loads(p.stdout))
        return out

    def earlier(self, answers):
        return [a for a in answers if any(x.startswith(RAMP_LINE) for x in a["reasons"])]

    def trust(self):
        return json.loads(
            self.run_tool("trust", self.d, "--seat", SEAT, "--category", CAT, "--json", ok=0).stdout
        )


class Ramp(RampBase):
    def test_no_ramp_stated_changes_nothing(self):
        self.promoted(ramp=None, key=False)
        promotion = self.promotion()
        self.assertNotIn("ramp", promotion)
        self.assertNotIn("ramp", self.trust())
        answers = self.ask(8)
        for a in answers:
            self.assertNotEqual(a["decision"], "shadow")
            self.assertFalse(any("ramp" in x for x in a["reasons"]), a["reasons"])
        # A rehearsal and the gate give the same reasons at the seat's level.
        self.tick()
        req = {
            "seat": SEAT,
            "category": CAT,
            "reach": "internal",
            "stakes": 2,
            "summary": "same",
            "tokens": 1,
        }
        path = os.path.join(self.tmp, "req.json")
        with open(path, "w") as f:
            json.dump(req, f)
        rehearsed = json.loads(
            self.run_tool("rehearse", self.d, "--seat", SEAT, "--request", path, "--json").stdout
        )
        self.assertNotIn("ramp", rehearsed["rows"][0])
        self.assertNotIn("ramp", self.run_tool("watch", self.d).stdout.lower())

    def test_inside_the_ramp_about_the_fraction_is_judged_at_the_new_level(self):
        self.promoted(ramp={"fraction": 0.5, "days": 10})
        stamp = self.promotion()["ramp"]
        self.assertEqual((stamp["fraction"], stamp["days"]), (0.5, 10))
        self.assertRegex(stamp["key"], r"^[0-9a-f]{16}$")
        with open(self.keyfile) as f:
            self.assertNotIn(f.read().strip(), json.dumps(self.record()))  # the key itself is never written
        answers = self.ask(40)
        old = self.earlier(answers)
        self.assertTrue(4 <= len(old) <= 36, len(old))  # a chance of failing far below one in a million
        for a in answers:
            self.assertEqual(a["decision"] == "shadow", a in old, a)
        t = self.trust()["ramp"]
        self.assertEqual(
            (t["fraction"], t["from_level"], t["to_level"], t["ends_on"]), (0.5, 0, 1, "2027-01-29")
        )
        self.assertEqual((t["judged_earlier"], t["requests"]), (len(old), 40))
        text = self.run_tool("trust", self.d, "--seat", SEAT, "--category", CAT, ok=0).stdout
        self.assertIn("Ramp after promotion", text)
        self.assertIn("until 2027-01-29, about 50% of requests are judged at level 1", text)
        self.assertIn("Why: After a promotion only a share of requests", text)
        # The same requests asked again get the same answers.
        again = self.ask(40)
        self.assertEqual(
            [a["decision"] == "shadow" for a in answers], [a["decision"] == "shadow" for a in again]
        )
        # The rehearsal shows both levels and says it does not show the draw.
        shown = self.run_tool("rehearse", self.d, "--seat", SEAT, ok=0).stdout
        self.assertIn("Both answers are shown above, at levels 0 and 1", shown)
        self.assertIn("not shown here", shown)
        one = self.run_tool("rehearse", self.d, "--seat", SEAT, "--level", "1", ok=0).stdout
        self.assertIn("Shown here is level 1 only", one)

    def test_a_request_judged_at_the_new_level_keeps_its_approval(self):
        self.promoted(ramp={"fraction": 0.5, "days": 10})
        answers = self.ask(12)
        held = next(a for a in answers if a["decision"] == "needs_approval")
        i = answers.index(held)
        self.inproc("approve", self.d, "--id", held["id"], "--by", OWNER, "--outcome", "approved", ok=0)
        self.tick()
        r = {
            "seat": SEAT,
            "category": CAT,
            "reach": "internal",
            "stakes": 2,
            "summary": f"note {i}",
            "tokens": 100,
            **SURE,
        }
        out = json.loads(self.inproc("gate", self.d, "--request", json.dumps(r), actor=SEAT).stdout)
        self.assertEqual(out["decision"], "allow", out["reasons"])

    def test_the_draw_follows_the_key(self):
        self.promoted(ramp={"fraction": 0.5, "days": 10})
        first = [a["decision"] == "shadow" for a in self.ask(30)]
        os.remove(self.keyfile)
        with open(self.keyfile, "w") as f:
            f.write("ab" * 32 + "\n")  # another key under the same name
        os.chmod(self.keyfile, 0o600)  # a key others can read is refused for that reason first
        answers = self.ask(30)
        self.assertEqual(
            len(self.earlier(answers)), 30
        )  # not the key the promotion recorded: nothing is drawn
        self.assertIn("not the one in force when the seat was promoted", answers[0]["reasons"][-1])
        self.assertIn(True, first)
        self.assertIn(False, first)

    def test_with_no_key_everything_is_judged_at_the_earlier_level(self):
        self.promoted(ramp={"fraction": 1, "days": 10}, key=False)
        self.assertNotIn("key", self.promotion()["ramp"])
        answers = self.ask(10)
        self.assertEqual([a["decision"] for a in answers], ["shadow"] * 10)
        self.assertIn("no ramp key is set", answers[0]["reasons"][-1])
        self.assertIn("BDLC_RAMP_KEY", self.trust()["ramp"]["why"])
        # A key set after the promotion is not the one it recorded, so it draws nothing either.
        self.env["BDLC_RAMP_KEY"] = self.keyfile
        self.run_tool("ramp", self.d, "key", "--by", OWNER, ok=0)
        self.assertEqual({a["decision"] for a in self.ask(5, "later")}, {"shadow"})
        self.assertIn("no ramp key was set when the seat was promoted", self.trust()["ramp"]["why"])

    def test_a_key_inside_the_folder_is_refused(self):
        self.init()
        self.env["BDLC_RAMP_KEY"] = os.path.join(self.d, "ramp.key")
        p = self.run_tool("ramp", self.d, "key", "--by", OWNER, ok=1)
        self.assertIn("outside the business folder", p.stderr)
        p = self.run_tool("ramp", self.d, "key", "--by", OWNER, actor=SEAT, ok=1)
        self.assertIn("a seat may not", p.stderr)

    def test_the_ramp_ends_on_its_day_and_watch_says_so(self):
        self.promoted(ramp={"fraction": 0.05, "days": 3})
        self.assertGreater(len(self.earlier(self.ask(10))), 0)
        self.assertNotIn("RAMP ENDED", self.run_tool("watch", self.d, ok=0).stdout)
        self.tick(days=3)
        answers = self.ask(10, "after")
        self.assertEqual(self.earlier(answers), [])
        self.assertNotIn("shadow", [a["decision"] for a in answers])
        self.assertNotIn("ramp", self.trust())
        self.assertIn(f"RAMP ENDED {SEAT}/{CAT}", self.run_tool("watch", self.d, ok=0).stdout)
        self.tick()
        self.assertNotIn("RAMP ENDED", self.run_tool("watch", self.d, ok=0).stdout)  # said once

    def test_a_demotion_ends_the_ramp(self):
        self.promoted(ramp={"fraction": 0.05, "days": 30})
        self.assertIn("ramp", self.trust())
        self.run_tool(
            "demote",
            self.d,
            "--seat",
            SEAT,
            "--category",
            CAT,
            "--trigger",
            "must_never_fail",
            "--by",
            OWNER,
            ok=0,
        )
        self.assertNotIn("ramp", self.trust())
        answers = self.ask(5)
        self.assertEqual(self.earlier(answers), [])
        self.assertEqual({a["decision"] for a in answers}, {"shadow"})  # at Level 0 now, as a demotion says

    def test_editing_policy_after_promotion_changes_no_ramp_in_force(self):
        self.promoted(ramp={"fraction": 0.05, "days": 30})
        self.policy(ramp={"fraction": 1, "days": 1})
        t = self.trust()["ramp"]
        self.assertEqual((t["fraction"], t["days"]), (0.05, 30))
        with open(os.path.join(self.d, "policy.json"), "w") as f:
            json.dump({}, f)  # the ramp taken out of the file altogether
        self.assertEqual(self.trust()["ramp"]["fraction"], 0.05)
        self.assertGreater(len(self.earlier(self.ask(10))), 0)

    def test_the_decider_ends_a_ramp_early_on_the_record(self):
        self.promoted(ramp={"fraction": 0.05, "days": 30})
        p = self.run_tool("ramp", self.d, "end", "--seat", SEAT, "--category", CAT, "--by", OWNER, ok=1)
        self.assertIn("--reason", p.stderr)
        p = self.run_tool(
            "ramp", self.d, "end", "--seat", SEAT, "--category", CAT, "--by", SECOND, "--reason", "fine", ok=1
        )
        self.assertIn(f"is for {OWNER}", p.stderr)
        p = self.run_tool(
            "ramp",
            self.d,
            "end",
            "--seat",
            SEAT,
            "--category",
            CAT,
            "--by",
            OWNER,
            "--reason",
            "x",
            actor=SEAT,
            ok=1,
        )
        self.assertIn("a seat may not", p.stderr)
        self.run_tool(
            "ramp", self.d, "end", "--seat", SEAT, "--category", CAT, "--by", OWNER,
            "--reason", "the first week showed no fault", ok=0,
        )  # fmt: skip
        e = self.record()[-1]
        self.assertEqual(
            (e["type"], e["ref"], e["by"], e["reason"]),
            ("ramp_ended", self.promotion()["id"], OWNER, "the first week showed no fault"),
        )
        self.assertNotIn("ramp", self.trust())
        self.assertEqual(self.earlier(self.ask(10)), [])
        p = self.run_tool(
            "ramp", self.d, "end", "--seat", SEAT, "--category", CAT, "--by", OWNER, "--reason", "x", ok=1
        )
        self.assertIn("no ramp is in force", p.stderr)

    def test_a_malformed_ramp_is_a_validate_fault_read_the_cautious_way(self):
        self.promoted(ramp={"fraction": 2, "days": "a week"})
        stamp = self.promotion()["ramp"]
        self.assertEqual((stamp["fraction"], stamp["days"], stamp["read_cautiously"]), (0.05, 90, True))
        out = self.run_tool("validate", self.d).stdout
        self.assertIn("ramp.fraction: above maximum 1", out)
        self.assertIn("ramp.days: expected integer", out)
        t = self.trust()["ramp"]
        self.assertEqual((t["fraction"], t["days"], t["read_cautiously"]), (0.05, 90, True))
        self.assertIn(
            "most cautious", self.run_tool("trust", self.d, "--seat", SEAT, "--category", CAT).stdout
        )
        self.policy(ramp="on")
        self.assertIn("policy.json.ramp: expected object", self.run_tool("validate", self.d).stdout)
        self.policy(ramp={"fraction": 0.5, "days": 10})
        self.assertNotIn("policy.json", self.run_tool("validate", self.d).stdout)


@unittest.skipUnless(shutil.which("ssh-keygen"), "ssh-keygen is not on this machine")
class SignedRamp(RampBase):
    """Where the folder requires signed acts, ending a ramp early is an authority act."""

    @classmethod
    def setUpClass(cls):
        cls.keys = tempfile.mkdtemp()
        made = subprocess.run(
            ["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "", "-f", os.path.join(cls.keys, "ada")],
            capture_output=True,
        )
        if made.returncode != 0:
            raise unittest.SkipTest("ssh-keygen here cannot make an ed25519 key")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.keys, ignore_errors=True)

    def signed(self):
        self.promoted(ramp={"fraction": 0.05, "days": 30})
        self.policy(signed_acts=True)
        self.env["BDLC_SIGNING_KEY"] = os.path.join(self.keys, "ada")
        self.run_tool("keys", self.d, "--add", os.path.join(self.keys, "ada.pub"), "--by", OWNER, ok=0)

    def test_ramp_ended_is_an_authority_act(self):
        self.assertIn("ramp_ended", ramp_module.unsigned_grant.__globals__["AUTHORITY_TYPES"])

    def test_an_unsigned_or_hand_typed_early_end_is_refused(self):
        self.signed()
        self.env.pop("BDLC_SIGNING_KEY")
        p = self.run_tool(
            "ramp", self.d, "end", "--seat", SEAT, "--category", CAT, "--by", OWNER, "--reason", "done", ok=1
        )
        self.assertIn("only with that person's signature", p.stderr)
        self.assertIn("ramp", self.trust())
        # One typed into the record, with its chain recomputed, as someone with a shell and no anchor could.
        rec = self.record()
        forged = {
            "ts": rec[-1]["ts"], "type": "ramp_ended", "seat": SEAT, "category": CAT,
            "ref": self.promotion()["id"], "to_level": 1, "by": OWNER, "reason": "done", "v": 3,
        }  # fmt: skip
        forged["salts"] = {k: "00" * 16 for k in forged if k not in ("ts", "type", "v")}
        prev = ""
        for i, e in enumerate(rec + [forged]):
            e["id"], e["prev"] = f"r{i + 1:06d}", prev
            e["hash"] = prev = ramp_module_entry_hash(e)
        with open(os.path.join(self.d, "record", "decisions.jsonl"), "w") as f:
            f.write("".join(json.dumps(e, sort_keys=True) + "\n" for e in rec + [forged]))
        t = self.trust()["ramp"]
        self.assertEqual(t["unsigned_end"], forged["id"])
        self.assertGreater(len(self.earlier(self.ask(10))), 0)  # the ramp goes on
        self.assertIn("carries no signature", self.run_tool("verify", self.d, ok=1).stdout)

    def test_a_signed_early_end_is_accepted(self):
        self.signed()
        self.run_tool(
            "ramp", self.d, "end", "--seat", SEAT, "--category", CAT, "--by", OWNER, "--reason", "done", ok=0
        )
        e = self.record()[-1]
        self.assertEqual(e["type"], "ramp_ended")
        self.assertIn("BEGIN SSH SIGNATURE", e["signature"])
        self.assertNotIn("ramp", self.trust())
        self.run_tool("verify", self.d, ok=0)


def ramp_module_entry_hash(e):
    from core.seal import entry_hash

    return entry_hash(e)
