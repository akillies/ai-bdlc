"""Decision rights: one listed person decides each kind of decision, a request goes to that person,
and it is released only when everyone the table names has agreed (spec §6.5).

Run: python3 -m unittest discover kit/tests
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_bdlc import CAT, KIT, OWNER, SEAT, SECOND, Base  # noqa: E402

sys.path.insert(0, KIT)
import core as bdlc  # noqa: E402


class DecisionRights(Base):
    def setUp(self):
        super().setUp()
        self.to_junior()

    def rights(self, by=OWNER, sign=True, **row):
        row = {"id": "reminders", "about": "Sending a payment reminder", "category": CAT, **row}
        self.run_tool("put", self.d, "rights", "--by", by, stdin=json.dumps({"decisions": [row]}), ok=0)
        if sign:
            self.run_tool("sign", self.d, "rights", "--by", OWNER, ok=0)

    def ask(self, **req):
        req = {
            "seat": SEAT,
            "category": CAT,
            "reach": "internal",
            "reversible": True,
            "in_coverage": True,
            "stakes": 2,
            "summary": "post ledger note",
            "action_hash": "abc",
            **req,
        }
        p = self.run_tool("gate", self.d, "--request", json.dumps(req))
        return p.returncode, json.loads(p.stdout)

    def last(self, type_):
        with open(os.path.join(self.d, "record", "decisions.jsonl")) as f:
            return [e for e in map(json.loads, filter(str.strip, f)) if e["type"] == type_][-1]

    def test_one_listed_person_decides_each_kind_of_decision_and_never_a_seat(self):
        path = os.path.join(self.d, "RIGHTS.json")
        row = {"id": "a", "category": CAT, "decides": OWNER}

        def problems(*rows):
            with open(path, "w") as f:
                json.dump({"decisions": list(rows)}, f)
            return self.run_tool("validate", self.d).stdout

        self.assertIn("which is a seat or a role", problems(dict(row, decides="seat:" + SEAT)))
        self.assertIn("which is a seat or a role", problems(dict(row, decides="role:finance")))
        self.assertIn("not a listed person", problems(dict(row, decides="Nobody Listed")))
        self.assertIn("both decides and must agree", problems(dict(row, must_agree=[OWNER])))
        self.assertIn("who is not a listed person", problems(dict(row, must_agree=["seat:" + SEAT])))
        self.assertIn("more than one row covers", problems(row, dict(row, id="b")))
        self.assertIn("under is_told", problems(dict(row, is_told=["seat:no-such-seat"])))
        self.assertIn("missing 'decides'", problems({"id": "a", "category": CAT}))
        os.remove(path)
        self.rights(decides=OWNER, must_agree=[SECOND], carries_out=["seat:" + SEAT], is_told=[SECOND])
        self.run_tool("validate", self.d, ok=0)

    def test_a_request_goes_to_the_person_the_table_names_to_decide(self):
        self.rights(decides=SECOND)
        code, out = self.ask()
        self.assertEqual((code, out["decision"]), (2, "needs_approval"))
        self.assertEqual(self.last("gate")["approver"], SECOND)
        self.assertNotIn(out["id"], self.run_tool("brief", self.d, "--person", OWNER).stdout)
        self.assertIn(out["id"], self.run_tool("brief", self.d, "--person", SECOND).stdout)
        refused = self.run_tool(
            "approve", self.d, "--id", out["id"], "--by", OWNER, "--outcome", "approved", ok=1
        )
        self.assertIn("this decision is " + SECOND, refused.stderr)
        self.run_tool("approve", self.d, "--id", out["id"], "--by", SECOND, "--outcome", "approved", ok=0)
        self.assertEqual(self.ask()[1]["decision"], "allow")

    def test_an_approval_waits_for_everyone_named_to_agree_and_an_objection_stops_it(self):
        self.rights(decides=OWNER, must_agree=[SECOND])
        _, out = self.ask()
        self.run_tool("approve", self.d, "--id", out["id"], "--by", OWNER, "--outcome", "approved", ok=0)
        code, again = self.ask()
        self.assertEqual((code, again["decision"], again["id"]), (2, "needs_approval", out["id"]))
        self.assertIn("waiting for the agreement of " + SECOND, " ".join(again["reasons"]))
        brief = self.run_tool("brief", self.d, "--person", SECOND).stdout
        self.assertIn("AGREE?", brief)
        self.assertIn(out["id"], brief)
        # Only a person the table names may agree, and a seat never.
        self.assertIn("do not name", self.run_tool("agree", self.d, out["id"], "--by", OWNER, ok=1).stderr)
        self.env = {"BDLC_ACTOR": "seat:" + SEAT}
        self.assertIn(
            "a seat may not", self.run_tool("agree", self.d, out["id"], "--by", SECOND, ok=1).stderr
        )
        self.env = {}
        self.run_tool("agree", self.d, out["id"], "--by", SECOND, ok=0)
        self.assertNotIn("AGREE?", self.run_tool("brief", self.d, "--person", SECOND).stdout)
        code, done = self.ask()
        self.assertEqual((code, done["decision"]), (0, "allow"))
        # Released once: the same request asked again waits on the decider afresh.
        self.assertEqual(self.ask()[1]["decision"], "needs_approval")

    def test_an_objection_stops_the_request_and_agreement_may_come_before_the_approval(self):
        self.rights(decides=OWNER, must_agree=[SECOND])
        _, out = self.ask()
        self.assertIn(
            "needs --reason",
            self.run_tool("agree", self.d, out["id"], "--by", SECOND, "--object", ok=1).stderr,
        )
        self.run_tool(
            "agree", self.d, out["id"], "--by", SECOND, "--object", "--reason", "client is in dispute", ok=0
        )
        self.run_tool("approve", self.d, "--id", out["id"], "--by", OWNER, "--outcome", "approved", ok=0)
        code, stopped = self.ask()
        self.assertEqual(stopped["decision"], "deny")
        self.assertIn("did not agree", " ".join(stopped["reasons"]))
        # Different content is a new request: agreed to first, then approved, then released once.
        _, other = self.ask(action_hash="xyz", summary="post a corrected note")
        self.run_tool("agree", self.d, other["id"], "--by", SECOND, ok=0)
        self.assertEqual(
            self.ask(action_hash="xyz", summary="post a corrected note")[1]["decision"], "needs_approval"
        )
        self.run_tool("approve", self.d, "--id", other["id"], "--by", OWNER, "--outcome", "approved", ok=0)
        self.assertEqual(self.ask(action_hash="xyz", summary="post a corrected note")[1]["decision"], "allow")

    def test_an_edit_by_the_decider_is_not_what_the_others_agreed_to(self):
        self.rights(decides=OWNER, must_agree=[SECOND])
        _, out = self.ask()
        self.run_tool("agree", self.d, out["id"], "--by", SECOND, ok=0)
        self.run_tool(
            "approve", self.d, "--id", out["id"], "--by", OWNER, "--outcome", "minor_edit",
            "--edited-args", json.dumps({"note": "edited"}), "--reason", "tone", ok=0,
        )  # fmt: skip
        import hashlib

        edited = hashlib.sha256(json.dumps({"note": "edited"}, sort_keys=True).encode()).hexdigest()
        code, asked = self.ask(action_hash=edited)
        self.assertEqual(asked["decision"], "needs_approval", "an edited approval released without agreement")

    def test_the_table_takes_effect_only_as_the_decider_last_approved_it(self):
        self.rights(sign=False, decides=SECOND)
        self.assertIn("never approved", self.run_tool("validate", self.d).stdout)
        self.ask()
        self.assertEqual(self.last("gate")["approver"], OWNER, "an unapproved table moved a decision")
        self.assertIn(
            "approved by " + OWNER, self.run_tool("sign", self.d, "rights", "--by", SECOND, ok=1).stderr
        )
        self.run_tool("sign", self.d, "rights", "--by", OWNER, ok=0)
        self.ask(action_hash="b2", summary="second note")
        self.assertEqual(self.last("gate")["approver"], SECOND)
        # A change that waits for approval takes nothing away: the approved table still governs.
        self.rights(sign=False, decides=SECOND, must_agree=[OWNER])
        self.rights(sign=True, decides=SECOND, must_agree=[OWNER])
        self.rights(sign=False, decides=SECOND)
        self.assertEqual(bdlc.row_for(self.d, CAT).get("must_agree"), [OWNER])
        self.assertIn("approved table, which is in force", self.run_tool("rights", self.d).stdout)

    def test_the_table_reads_in_the_schemes_an_organization_already_uses(self):
        self.rights(decides=OWNER, must_agree=[SECOND], carries_out=["seat:" + SEAT], is_told=[SECOND])
        plain = self.run_tool("rights", self.d, ok=0).stdout
        self.assertIn("decides", plain)
        self.assertIn("must agree", plain)
        raci = self.run_tool("rights", self.d, "--as", "raci", ok=0).stdout
        self.assertRegex(raci, r"Accountable\s+" + OWNER)
        self.assertRegex(raci, r"Responsible\s+seat:" + SEAT)
        self.assertIn(
            "registered trademark of Bain", self.run_tool("rights", self.d, "--as", "rapid", ok=0).stdout
        )
        self.assertIn("unknown scheme", self.run_tool("rights", self.d, "--as", "zodiac", ok=1).stderr)
        for name, scheme in bdlc.schemes().items():
            deciders = [r for r in scheme["roles"] if "decides" in r["from"]]
            self.assertEqual([r["from"] for r in deciders], [["decides"]], f"{name}: one role decides, alone")
            for r in scheme["roles"]:
                self.assertLessEqual(set(r["from"]), set(bdlc.PARTS), name)
                self.assertTrue(r["fit"], name)

    def test_a_business_that_states_no_rights_is_read_as_before(self):
        self.ask()
        self.assertEqual(self.last("gate")["approver"], OWNER)
        self.assertIn("has stated no decision rights", self.run_tool("rights", self.d, ok=0).stdout)

    def test_a_pack_offers_rows_that_name_roles_and_a_person_takes_them_up(self):
        # The non-profit pack lays down its roles and states no decision rights of its own accord.
        self.run_tool("pack", self.d, "add", "--domain", "nonprofit", "--by", OWNER, ok=0)
        self.assertFalse(os.path.exists(os.path.join(self.d, "RIGHTS.json")))
        self.run_tool("validate", self.d, ok=0)
        # A seat may not take the rows up, and nor may a name nobody listed.
        self.run_tool("rights", self.d, "--propose", "nonprofit", "--by", "Nobody Listed", ok=1)
        self.rights(decides=OWNER)  # the business already has a row of its own
        out = self.run_tool("rights", self.d, "--propose", "nonprofit", "--by", OWNER, ok=0).stdout
        self.assertIn("grant-applications", out)
        with open(os.path.join(self.d, "RIGHTS.json")) as f:
            rows = {r["id"]: r for r in json.load(f)["decisions"]}
        self.assertEqual(rows["reminders"]["about"], "Sending a payment reminder")  # its own row is kept
        for r in rows.values():
            self.assertEqual(r["decides"], OWNER)  # a pack never names a person
            self.assertNotIn("must_agree", r)
        self.assertEqual(rows["grant-applications"]["proposes"], ["role:grants"])
        # Taken up is not approved: the table in force is still the one that was signed.
        self.assertIn("never approved", self.run_tool("validate", self.d).stdout)
        self.assertEqual([r["id"] for r in bdlc.table(self.d)[0]], ["reminders"])
        self.assertEqual(self.last("document_changed")["doc"], "rights")
        self.run_tool("sign", self.d, "rights", "--by", OWNER, ok=0)
        self.run_tool("validate", self.d, ok=0)
        self.assertEqual(len(bdlc.table(self.d)[0]), len(rows))
        again = self.run_tool("rights", self.d, "--propose", "nonprofit", "--by", OWNER, ok=0).stdout
        self.assertIn("Nothing was changed", again)
        self.run_tool("verify", self.d, ok=0)
