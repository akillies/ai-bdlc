"""The parts of a decision-rights row beyond deciding and agreeing: who is told, whose input is called for,
and who carries a decision out (spec §6.5).

Run: python3 -m unittest discover kit/tests
"""

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_rights  # noqa: E402
from test_bdlc import OWNER, SEAT, SECOND  # noqa: E402


class RightsParts(test_rights.DecisionRights):
    def allowed(self):
        """One request approved and then released, so there is an allowed gate entry to report on."""
        _, out = self.ask()
        self.run_tool("approve", self.d, "--id", out["id"], "--by", OWNER, "--outcome", "approved", ok=0)
        return out, self.ask()[1]

    def test_a_person_told_sees_the_decision_in_their_brief_until_they_acknowledge_it(self):
        self.rights(decides=OWNER, is_told=[SECOND])
        _, out = self.ask()
        self.assertNotIn(
            "DECISION YOU ARE TOLD OF", self.run_tool("brief", self.d, "--person", SECOND).stdout
        )
        self.run_tool("approve", self.d, "--id", out["id"], "--by", OWNER, "--outcome", "approved", ok=0)
        review = self.last("review")
        self.assertEqual(review["told"], [SECOND])
        brief = self.run_tool("brief", self.d, "--person", SECOND).stdout
        self.assertIn("DECISION YOU ARE TOLD OF", brief)
        self.assertIn(review["id"], brief)
        self.assertNotIn("DECISION YOU ARE TOLD OF", self.run_tool("brief", self.d, "--person", OWNER).stdout)
        self.run_tool("ack", self.d, "--id", review["id"], "--by", SECOND, ok=0)
        self.assertNotIn(
            "DECISION YOU ARE TOLD OF", self.run_tool("brief", self.d, "--person", SECOND).stdout
        )

    def test_a_row_that_tells_nobody_adds_nothing_to_the_decision(self):
        self.rights(decides=OWNER)
        _, out = self.ask()
        self.run_tool("approve", self.d, "--id", out["id"], "--by", OWNER, "--outcome", "approved", ok=0)
        self.assertNotIn("told", self.last("review"))

    def test_the_decider_sees_whose_input_the_row_calls_for_and_is_not_held_up(self):
        self.rights(decides=OWNER, gives_input=[SECOND])
        _, out = self.ask()
        self.assertIn(
            "call for input from: " + SECOND, self.run_tool("brief", self.d, "--person", OWNER).stdout
        )
        self.run_tool("approve", self.d, "--id", out["id"], "--by", OWNER, "--outcome", "approved", ok=0)

    def test_a_report_by_someone_the_row_does_not_name_is_kept_and_listed_not_refused(self):
        self.rights(decides=OWNER, carries_out=["seat:" + SEAT])
        out, allowed = self.allowed()
        self.assertEqual(allowed["decision"], "allow")
        said = self.run_tool("done", self.d, "--id", allowed["id"], "--outcome", "ok", "--by", OWNER, ok=0)
        self.assertIn("Notice:", said.stdout)
        self.assertIs(self.last("carried_out")["outside_carries_out"], True)
        listed = self.run_tool("validate", self.d, ok=0).stdout
        self.assertIn("notice: ", listed)
        self.assertIn("not among those the decision rights name", listed)

    def test_a_report_by_someone_the_row_names_carries_no_notice(self):
        self.rights(decides=OWNER, carries_out=["seat:" + SEAT])
        _, allowed = self.allowed()
        self.env = {"BDLC_ACTOR": "seat:" + SEAT}
        said = self.run_tool("done", self.d, "--id", allowed["id"], "--outcome", "ok", ok=0)
        self.env = {}
        self.assertNotIn("Notice:", said.stdout)
        self.assertNotIn("outside_carries_out", self.last("carried_out"))
        self.assertNotIn("decision rights name", self.run_tool("validate", self.d, ok=0).stdout)

    def test_a_row_that_names_nobody_to_carry_out_gives_no_notice(self):
        self.rights(decides=OWNER)
        _, allowed = self.allowed()
        self.run_tool("done", self.d, "--id", allowed["id"], "--outcome", "ok", "--by", SECOND, ok=0)
        self.assertNotIn("outside_carries_out", self.last("carried_out"))
        json.dumps(self.last("carried_out"))


def load_tests(loader, tests, pattern):
    """Only this file's own tests: the inherited ones belong to test_rights."""
    suite = unittest.TestSuite()
    for name in loader.getTestCaseNames(RightsParts):
        if name in RightsParts.__dict__:
            suite.addTest(RightsParts(name))
    return suite
