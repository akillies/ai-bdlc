# SPDX-License-Identifier: Apache-2.0
"""Switches. A true or false setting in a file a person edits is on only when it is the JSON boolean true. A
setting that restricts is read as on unless it is exactly false, so a value in the wrong form can only make
the gate's answer more cautious, and `validate` names the file and the field. A word on the command line is
read after trimming and lower-casing.

Run: python3 -m unittest discover kit/tests
"""

import importlib.util
import json
import os
import subprocess
import sys
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_bdlc import CAT, HOOK, KIT, OWNER, SEAT, Base  # noqa: E402

sys.path.insert(0, KIT)
import core as bdlc  # noqa: E402

WRONG = ["true ", "True", "yes", "1", 1, "false", "off", None, "ture", "", 0]
REQ = {
    "seat": SEAT,
    "category": CAT,
    "reach": "internal",
    "reversible": True,
    "in_coverage": True,
    "stakes": 2,
}


class Switches(Base):
    def init(self):
        """A folder whose category moves no money, so that an unrestricted request is allowed."""
        super().init()
        self.edit(f"seats/{SEAT}.json", lambda s: s["categories"][CAT].update(money=False))

    def decide(self, req=REQ, level=3):
        with mock.patch.dict(os.environ, {"BDLC_TEST": "1", "BDLC_NOW": self.clock.isoformat()}):
            return bdlc.decide(self.d, dict(req), as_if_level=level)

    def test_a_seat_file_is_stopped_unless_it_says_exactly_false(self):
        self.init()
        self.assertEqual(self.decide()[0], "allow")
        for v in WRONG + [True]:
            self.edit(f"seats/{SEAT}.json", lambda s, v=v: s.update(stopped=v))
            decision, reasons, _ = self.decide()
            self.assertEqual((decision, reasons), ("deny", ["seat is stopped"]), repr(v))
        self.edit(f"seats/{SEAT}.json", lambda s: s.update(stopped=False))
        self.assertEqual(self.decide()[0], "allow")

    def test_a_category_is_money_unless_it_says_exactly_false(self):
        self.init()
        for v in WRONG + [True]:
            self.edit(f"seats/{SEAT}.json", lambda s, v=v: s["categories"][CAT].update(money=v))
            self.assertEqual(self.decide()[0], "needs_approval", repr(v))
        self.edit(f"seats/{SEAT}.json", lambda s: s["categories"][CAT].update(money=False))
        self.assertEqual(self.decide()[0], "allow")

    def test_data_beyond_need_in_a_request_is_read_as_true_unless_false_or_left_out(self):
        self.init()
        for v in WRONG + [True]:
            decision, reasons, _ = self.decide(dict(REQ, data_beyond_need=v))
            self.assertEqual(decision, "person_leads", f"{v!r}: {reasons}")
        self.assertEqual(self.decide(dict(REQ, data_beyond_need=False))[0], "allow")
        self.assertEqual(self.decide(REQ)[0], "allow")

    def test_a_request_never_lowers_an_answer_with_a_switch_in_the_wrong_form(self):
        self.init()
        for field in ("in_coverage", "reversible"):
            for v in WRONG:
                decision, _, _ = self.decide(dict(REQ, **{field: v}))
                self.assertNotEqual(decision, "allow", f"{field}={v!r}")

    def test_signed_acts_are_required_unless_the_policy_says_exactly_false(self):
        self.init()
        for v in WRONG + [True]:
            self.edit("policy.json", lambda p, v=v: p.update(signed_acts=v))
            self.assertIs(bdlc.policy(self.d)["signed_acts"], True, repr(v))
        for stated in (False, "absent"):
            self.edit(
                "policy.json",
                lambda p, s=stated: p.pop("signed_acts", None) if s == "absent" else p.update(signed_acts=s),
            )
            self.assertIs(bdlc.policy(self.d)["signed_acts"], False, repr(stated))

    def test_stated_evidence_is_off_unless_the_policy_says_exactly_true(self):
        self.init()
        for v in WRONG:
            self.edit("policy.json", lambda p, v=v: p.update(stated_evidence_counts=v))
            self.assertIs(bdlc.policy(self.d)["stated_evidence_counts"], False, repr(v))

    def test_validate_names_the_file_and_the_field_of_a_switch_in_the_wrong_form(self):
        self.init()
        self.edit("policy.json", lambda p: p.update(signed_acts="yes", stated_evidence_counts="true "))
        self.edit(f"seats/{SEAT}.json", lambda s: s.update(stopped=None))
        self.edit(f"seats/{SEAT}.json", lambda s: s["categories"][CAT].update(money="no"))
        self.edit(f"actions/{SEAT}.json", lambda c: c["actions"][0].update(moves_money="false"))
        said = self.run_tool("validate", self.d, ok=1).stdout + self.run_tool("validate", self.d).stderr
        for field in (
            "policy.json.signed_acts: expected boolean, found 'yes'",
            "policy.json.stated_evidence_counts: expected boolean, found 'true '",
            f"{SEAT}.json.stopped: expected boolean, found None",
            f"{SEAT}.json.categories.{CAT}.money: expected boolean, found 'no'",
            "moves_money: expected boolean, found 'false'",
        ):
            self.assertIn(field, said)
        self.assertIn("more cautious", said)

    def test_the_stated_evidence_lever_takes_one_word_trimmed_and_lower_cased(self):
        self.init()
        self.edit("roles/role-map.json", lambda r: r.update(decider=None) if "decider" in r else None)
        for word in ("yes", "true", "1", "on off", "", "onn"):
            p = self.run_tool(
                "set", self.d, "stated_evidence", "--value", word, "--by", OWNER, "--reason", "r", ok=1
            )
            self.assertIn("--value must be on or off", p.stderr)
        self.assertFalse(bdlc.policy(self.d)["stated_evidence_counts"])
        self.run_tool(
            "set", self.d, "stated_evidence", "--value", " ON ", "--by", OWNER, "--reason", "r", ok=0
        )
        self.assertTrue(bdlc.policy(self.d)["stated_evidence_counts"])
        self.run_tool("set", self.d, "stated_evidence", "--value", "Off", "--by", OWNER, ok=0)
        self.assertFalse(bdlc.policy(self.d)["stated_evidence_counts"])
        entry = [e for e in bdlc.read_record(self.d) if e["type"] == "lever"][-1]
        self.assertEqual((entry["old"], entry["new"]), ("on", "off"))

    def test_the_helpers(self):
        self.assertEqual(bdlc.switch_word(" On\n", ("on", "off")), "on")
        self.assertIsNone(bdlc.switch_word("yes", ("on", "off")))
        self.assertIsNone(bdlc.switch_word(None, ("on", "off")))
        self.assertTrue(bdlc.restricts({"a": "no"}, "a"))
        self.assertTrue(bdlc.restricts({"a": None}, "a"))
        self.assertFalse(bdlc.restricts({"a": False}, "a"))
        self.assertFalse(bdlc.restricts({}, "a"))

    def test_a_kind_is_personal_data_unless_it_says_exactly_false(self):
        self.init()
        for v in WRONG + [True]:
            self.edit("ONTOLOGY.json", lambda o, v=v: o["kinds"][0].update(personal_data=v))
            self.assertIn(o_name(self.d), bdlc.personal_kinds(self.d).values(), repr(v))
        self.edit("ONTOLOGY.json", lambda o: o["kinds"][0].update(personal_data=False))
        self.assertNotIn(o_name(self.d), bdlc.personal_kinds(self.d).values())

    def test_zones_enforced_outside_the_agent_needs_exactly_true(self):
        self.init()
        names, pol = {OWNER}, bdlc.policy(self.d)
        for v in WRONG + [False]:
            bnd = {"enforced_outside_agent": {"enforced": v, "mechanism": "a proxy", "attested_by": OWNER}}
            self.assertIn(
                "no named person has attested", bdlc.enforced(self.d, [], bnd, names, pol)[0], repr(v)
            )

    def test_the_hook_reads_a_stopped_seat_the_same_way(self):
        self.init()
        with open(os.path.join(self.tmp, "map.json"), "w") as f:
            json.dump({"rules": [{"tool": "Read", "skip": True}]}, f)
        env = dict(
            os.environ, BDLC_DIR=self.d, BDLC_SEAT=SEAT, BDLC_HOOK_MAP=os.path.join(self.tmp, "map.json")
        )
        call = json.dumps({"tool_name": "Read", "tool_input": {"file_path": "workspace/x.txt"}})
        for v in WRONG + [True]:
            self.edit(f"seats/{SEAT}.json", lambda s, v=v: s.update(stopped=v))
            p = subprocess.run([sys.executable, HOOK], input=call, capture_output=True, text=True, env=env)
            self.assertEqual(p.returncode, 2, repr(v))
            self.assertIn("this seat is stopped", p.stderr, repr(v))
        self.edit(f"seats/{SEAT}.json", lambda s: s.update(stopped=False))
        p = subprocess.run([sys.executable, HOOK], input=call, capture_output=True, text=True, env=env)
        self.assertNotIn("this seat is stopped", p.stderr)

    def test_a_hook_rule_that_skips_the_gate_needs_exactly_true(self):
        spec = importlib.util.spec_from_file_location("gate_hook", HOOK)
        hook = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(hook)
        for v in WRONG:
            path = os.path.join(self.tmp, "m.json")
            with open(path, "w") as f:
                json.dump({"rules": [{"tool": "Read", "skip": v}]}, f)
            with self.assertRaises(ValueError):
                hook.read_map(path)


def o_name(d):
    return bdlc.load(os.path.join(d, "ONTOLOGY.json"))["kinds"][0]["kind"]
