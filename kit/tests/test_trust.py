"""Trust is earned on evidence in the record: a review counts only for an item the seat produced, shadow
agreement is computed from items a person compared one by one, and what a person only stated is shown
beside it and counts only by a recorded decision. A promotion also needs the documents the seat works
under approved and a set that tests the errors it must never make, and an incident returns as a case.

Run: python3 -m unittest discover kit/tests
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_bdlc import CAT, OWNER, SEAT, SECOND, Base, bdlc_load  # noqa: E402


class Evidence(Base):
    def trust(self):
        return json.loads(
            self.inproc("trust", self.d, "--seat", SEAT, "--category", CAT, "--json", ok=0).stdout
        )

    def check(self, name):
        return next(c for c in self.trust()["checks"] if c["check"] == name)

    def observer(self):
        """A Level 0 seat with everything for Junior in place except its shadow run."""
        self.init()
        self.build_set()
        self.inproc(
            "set", self.d, "baseline", "--seat", SEAT, "--category", CAT, "--value", "1", "--by", OWNER, ok=0
        )
        self.approve_documents()
        self.assertEqual(self.evaluate().returncode, 0)
        self.tick(days=15)

    def review(self, *more, ok=0):
        self.tick()
        return self.inproc(
            "log", self.d, "review", "--seat", SEAT, "--category", CAT, "--by", OWNER, "--outcome", "approved",
            *more, ok=ok,
        )  # fmt: skip

    def test_a_seat_that_never_made_a_request_is_not_promoted_on_typed_figures(self):
        self.observer()
        self.log("shadow", "--agreement", "0.99", "--n", "30")
        blocked = self.promote(ok=1).stdout
        self.assertIn("shadow run size (0 of 30 items", blocked)
        self.assertEqual(self.level(), 0)
        self.shadows(30)
        self.promote()
        for _ in range(30):  # thirty approvals typed in one go
            self.review()
        t = self.trust()
        self.assertEqual((t["reviewed"], t["evidence"]["reviews_stated"]), (0, 30))
        self.assertIn("stated evidence is shown and not counted", self.inproc(
            "trust", self.d, "--seat", SEAT, "--category", CAT).stdout.lower())  # fmt: skip

    def test_a_review_counts_once_for_an_item_the_seat_produced(self):
        self.to_junior()
        approved = self.evidence(2)  # `approve` resolves a waiting request and ties the review to it
        self.assertEqual(self.trust()["evidence"]["reviews_tied_to_items"], 2)
        self.assertIn("already been reviewed", self.review("--on", approved[0], ok=1).stderr)
        self.assertIn("none of these", self.review("--on", "r000001", ok=1).stderr)
        self.assertIn("none of these", self.review("--on", "r999999", ok=1).stderr)
        code, waiting = self.gate(reach="one_party", correctable=True, stakes=2, summary="still waiting")
        self.assertIn(f"approve --id {waiting['id']}", self.review("--on", waiting["id"], ok=1).stderr)
        other = json.loads(
            self.inproc(
                "gate", self.d, "--request",
                json.dumps({"seat": "leadership-seat", "category": "weekly-review-prep", "reach": "internal",
                            "reversible": True, "stakes": 2, "tokens": 5, "summary": "x"}),
            ).stdout
        )  # fmt: skip
        self.assertIn("was not produced by", self.review("--on", other["id"], ok=1).stderr)
        self.assertEqual(self.trust()["evidence"]["reviews_tied_to_items"], 2)
        # The action an approval releases is the request it reviewed, and is not a second item.
        self.inproc("approve", self.d, "--id", waiting["id"], "--by", OWNER, "--outcome", "approved", ok=0)
        self.tick()
        code, sent = self.gate(reach="one_party", correctable=True, stakes=2, summary="still waiting")
        self.assertEqual((code, sent["decision"]), (0, "allow"))
        self.assertIn("released by the approval", self.review("--on", sent["id"], ok=1).stderr)
        self.assertEqual(self.trust()["evidence"]["reviews_tied_to_items"], 3)

    def test_shadow_agreement_is_computed_from_items_compared_one_by_one(self):
        self.observer()
        ids = self.shadows(30, differ=4)
        t = self.trust()
        self.assertEqual(t["evidence"]["shadow_items_compared"], 30)
        self.assertAlmostEqual(t["evidence"]["shadow_agreement_compared"], 26 / 30, places=4)
        self.assertFalse(self.check("shadow run passed")["ok"])
        again = ("log", self.d, "shadow", "--seat", SEAT, "--category", CAT, "--by", OWNER, "--on", ids[0])
        self.assertIn("already been compared", self.inproc(*again, "--result", "agree", ok=1).stderr)
        self.assertIn("--result agree", self.inproc(*again[:-2], "--on", ids[0], ok=1).stderr)
        self.shadows(10)
        self.assertTrue(self.check("shadow run passed")["ok"])  # 36 of 40
        self.promote()
        self.assertEqual(self.level(), 1)

    def test_stated_evidence_counts_only_by_a_recorded_decision_and_says_so(self):
        self.observer()
        self.log("shadow", "--agreement", "0.97", "--n", "40")
        with open(os.path.join(self.d, "policy.json")) as f:
            pol = json.load(f)
        with open(os.path.join(self.d, "policy.json"), "w") as f:
            json.dump(dict(pol, stated_evidence_counts=True), f)  # typed into the file: no decision
        self.assertFalse(self.trust()["evidence"]["stated_counts"])
        on = ("set", self.d, "stated_evidence", "--value", "on")
        self.assertIn("--reason", self.inproc(*on, "--by", OWNER, ok=1).stderr)
        self.assertIn("decided by " + OWNER, self.inproc(*on, "--by", SECOND, "--reason", "x", ok=1).stderr)
        decision = self.inproc(*on, "--by", OWNER, "--reason", "our drafts are compared on paper", ok=0)
        decision = decision.stdout.split(":")[0]
        t = self.trust()
        self.assertTrue(t["evidence"]["stated_counts"] and t["evidence"]["rests_on_stated"])
        self.assertIn("by the decision " + decision, self.inproc(
            "trust", self.d, "--seat", SEAT, "--category", CAT).stdout)  # fmt: skip
        self.assertIn("rests on stated evidence", self.promote().stdout)
        promotion = [e for e in self.record() if e["type"] == "promotion"][-1]
        self.assertEqual(promotion["on_stated_evidence"], decision)
        self.inproc("set", self.d, "stated_evidence", "--value", "off", "--by", SECOND, ok=0)
        self.assertFalse(self.trust()["evidence"]["stated_counts"])

    def record(self):
        with open(os.path.join(self.d, "record", "decisions.jsonl")) as f:
            return [json.loads(x) for x in f if x.strip()]

    def test_promotion_needs_must_never_fail_cases_and_approved_documents(self):
        self.observer()
        self.shadows(30)
        self.edit(f"evaluations/{CAT}.json", lambda s: s.update(must_never_fail=[]))
        self.evaluate()
        out = self.promote(ok=1).stdout
        self.assertIn("names no error this work must never make", out)
        self.assertEqual(self.level(), 0)
        self.edit(
            f"evaluations/{CAT}.json",
            lambda s: s.update(
                must_never_fail=[{"error": "A reminder for a paid invoice"}],
                cases=[c for c in s["cases"] if c["kind"] != "must_never_fail"],
            ),
        )
        self.evaluate(ids=[i for i in range(1, 36) if i != 10])
        self.assertIn("no case of kind must_never_fail", self.promote(ok=1).stdout)
        self.build_set()
        self.evaluate()
        role = bdlc_load(os.path.join(self.d, "roles", "finance.json"))
        role["guidance"] = ["Check the ledger first"]
        path = os.path.join(self.tmp, "role.json")
        with open(path, "w") as f:
            json.dump(role, f)
        self.inproc("put", self.d, "role:finance", "--by", OWNER, "--file", path, ok=0)  # waits for approval
        self.assertIn("`sign role:finance --by NAME`", self.promote(ok=1).stdout)
        self.inproc("sign", self.d, "role:finance", "--by", OWNER, ok=0)
        self.promote()
        self.assertEqual(self.level(), 1)

    def test_an_incident_returns_as_a_case_that_names_it(self):
        self.to_junior()
        self.log("incident", "--kind", "must_never_fail", "--note", "Reminded a client about a paid invoice")
        self.assertEqual(self.level(), 0)
        # The incident and the demotion it caused share a second. The incident is before the new level.
        self.assertEqual(self.check("no trust incidents")["detail"], "0 recorded")
        incident = [e for e in self.record() if e["type"] == "incident"][-1]["id"]
        self.edit(f"evaluations/{CAT}.json", lambda s: s.update(version="0.9"))  # a new version alone
        self.evaluate()
        crit = self.check("incident added to the evaluation set")
        self.assertFalse(crit["ok"])
        self.assertIn(f"case --from {incident}", crit["detail"])
        self.inproc("case", self.d, "--from", incident, "--by", OWNER, ok=0)
        es = bdlc_load(os.path.join(self.d, "evaluations", CAT + ".json"))
        case = es["cases"][-1]
        self.assertEqual(
            (case["from_entry"], case["kind"], es["version"]), (incident, "must_never_fail", "0.10")
        )
        self.assertTrue(
            os.listdir(os.path.join(self.d, "history"))
        )  # the earlier set is kept, as `put` keeps it
        self.assertFalse(self.check("incident added to the evaluation set")["ok"])  # not yet evaluated on it
        path = os.path.join(self.tmp, "results.json")
        with open(path, "w") as f:
            json.dump({"scorer": OWNER, "cases": [{"id": c["id"], "pass": True} for c in es["cases"]]}, f)
        self.inproc("eval", self.d, "--seat", SEAT, "--category", CAT, "--results", path, "--by", OWNER, ok=0)
        self.assertTrue(self.check("incident added to the evaluation set")["ok"])
        self.assertIn(
            "already holds a case",
            self.inproc("case", self.d, "--from", incident, "--by", OWNER, ok=1).stderr,
        )

    def test_an_accepted_lesson_reaches_the_seat_at_once_or_says_what_it_waits_for(self):
        self.init()
        entry = os.path.join(self.d, "entry", SEAT + ".md")
        self.inproc("entry", self.d, "--seat", SEAT, ok=0)
        lesson = ("lessons", self.d, "propose", "--seat", SEAT, "--category", CAT, "--by", OWNER)
        first = self.inproc(*lesson, "--text", "Never chase a client in the week their year end falls", ok=0)
        said = self.inproc("lessons", self.d, "accept", "--id", first.stdout.split()[0], "--by", OWNER, ok=0)
        self.assertIn("once it is signed: `sign role:finance --by NAME`", said.stdout)
        with open(entry) as f:
            self.assertNotIn("year end", f.read())
        self.inproc("sign", self.d, "role:finance", "--by", OWNER, ok=0)
        with open(entry) as f:
            self.assertIn("year end", f.read())
        second = self.inproc(*lesson, "--text", "Copy the account manager on every second reminder", ok=0)
        said = self.inproc("lessons", self.d, "accept", "--id", second.stdout.split()[0], "--by", OWNER, ok=0)
        self.assertIn("read it from now on", said.stdout)
        with open(entry) as f:
            self.assertIn("account manager", f.read())

    def test_the_approved_compass_refusals_reach_the_entry_file(self):
        self.init()
        entry = os.path.join(self.d, "entry", SEAT + ".md")
        self.inproc(
            "compass", self.d, "--by", OWNER, "--why", "Keep books true.", "--who", "Owner-run firms",
            "--offer", "Bookkeeping", "--wont", "Tax avoidance schemes", "--bet", "Retainers | By June",
            "--money-measure", "Cash collected", "--trust-measure", "Clients who renew", ok=0,
        )  # fmt: skip
        self.inproc("entry", self.d, "--seat", SEAT, ok=0)
        with open(entry) as f:
            text = f.read()
        self.assertNotIn("Tax avoidance schemes", text)  # nobody has approved it yet
        self.assertIn("COMPASS.json", text)
        self.inproc("sign", self.d, "compass", "--by", OWNER, ok=0)
        with open(entry) as f:
            text = f.read()
        self.assertIn("will not do, from the approved Compass", text)
        self.assertIn("  - Tax avoidance schemes", text)
        self.assertIn("COMPASS.json", text)

    def test_an_evaluation_set_is_not_signed_and_the_refusal_says_why(self):
        self.init()
        said = self.inproc("sign", self.d, "evalset:" + CAT, "--by", OWNER, ok=1).stderr
        self.assertIn("carries no approval and needs none", said)
        self.assertIn("`validate` reports", said)

    def test_a_role_pack_is_signed_by_the_person_who_answers_for_it(self):
        self.init()
        refused = self.inproc("sign", self.d, "role:finance", "--by", SECOND, ok=1).stderr
        self.assertIn("accountable person, " + OWNER, refused)
        self.edit("roles/role-map.json", lambda r: r.update(approvers={"role:finance": [SECOND]}))
        self.inproc("sign", self.d, "role:finance", "--by", SECOND, ok=0)

    def test_a_business_of_one_signs_its_own_role_packs(self):
        self.inproc(
            "init", self.d, "--name", "Solo", "--domain", "professional-services", "--owner", OWNER, ok=0
        )
        self.edit("roles/finance.json", lambda r: r.update(accountable_person="Somebody Else"))
        self.inproc("sign", self.d, "role:finance", "--by", OWNER, ok=0)

    def test_a_promotion_figure_is_lowered_only_by_the_decider(self):
        self.init()
        up = ("set", self.d, "min_count", "--by", OWNER, "--value", "40", "--reason", "a busy quarter")
        self.inproc(*up, ok=0)
        down = ("set", self.d, "min_count", "--value", "30", "--reason", "quieter now")
        self.assertIn("for " + OWNER, self.inproc(*down, "--by", SECOND, ok=1).stderr)
        self.inproc(*down, "--by", OWNER, ok=0)


if __name__ == "__main__":
    import unittest

    unittest.main()
