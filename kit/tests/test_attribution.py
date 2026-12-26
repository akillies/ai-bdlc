"""Who made an entry. Every entry records whether it was written under the seat's own actor, and a
promotion counts only items the seat made that way. An item made by hand is shown and counts only by
the recorded decision that lets stated evidence count. With it: an incident's case counts once an
evaluation has scored it, a document changed after approval is unapproved, a blank must-never-fail
entry tests nothing, and a lever refuses a figure that would have no effect.

Run: python3 -m unittest discover kit/tests
"""

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_bdlc import CAT, KIT, OWNER, SEAT, Base, bdlc_load  # noqa: E402

sys.path.insert(0, KIT)
from core import record  # noqa: E402


class Attribution(Base):
    def trust(self):
        return json.loads(
            self.inproc("trust", self.d, "--seat", SEAT, "--category", CAT, "--json", ok=0).stdout
        )

    def check(self, name):
        return next(c for c in self.trust()["checks"] if c["check"] == name)

    def entries(self):
        with open(os.path.join(self.d, "record", "decisions.jsonl")) as f:
            return [json.loads(x) for x in f if x.strip()]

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

    def act(self, i, actor=None):
        self.tick(minutes=3)  # under the limit on one action repeated within an hour
        out = self.inproc(
            "act", self.d, "--seat", SEAT, "--action", "draft-invoice-reminders", "--args", json.dumps({"n": i}),
            actor=actor,
        )  # fmt: skip
        return json.loads(out.stdout)["id"]

    def compare(self, item):
        self.inproc(
            "log", self.d, "shadow", "--seat", SEAT, "--category", CAT, "--by", OWNER, "--on", item,
            "--result", "agree", ok=0,
        )  # fmt: skip

    def test_requests_made_by_hand_do_not_earn_a_level(self):
        self.observer()
        for i in range(30):  # a person makes the seat's requests and compares each one
            self.compare(self.act(i))
        t = self.trust()
        self.assertEqual(t["evidence"]["shadow_items_compared"], 0)
        self.assertEqual(t["evidence"]["shadow_items_made_by_hand"], 30)
        self.assertIn("made by hand", self.check("shadow run size")["detail"])
        self.assertIn("Made by hand, with no seat actor: 30 items", self.inproc(
            "trust", self.d, "--seat", SEAT, "--category", CAT).stdout)  # fmt: skip
        self.promote(ok=1)
        self.assertEqual(self.level(), 0)
        # The same work through the seat's own actor counts.
        for i in range(30, 60):
            self.compare(self.act(i, actor=SEAT))
        t = self.trust()
        self.assertEqual(t["evidence"]["shadow_items_compared"], 30)
        self.assertFalse(t["evidence"]["rests_on_stated"])
        self.promote()
        self.assertEqual(self.level(), 1)

    def test_the_decision_to_count_stated_evidence_counts_work_made_by_hand_and_says_so(self):
        self.observer()
        for i in range(30):
            self.compare(self.act(i))
        decision = self.inproc(
            "set", self.d, "stated_evidence", "--value", "on", "--by", OWNER,
            "--reason", "our seat runs outside the gate", ok=0,
        ).stdout.split(":")[0]  # fmt: skip
        t = self.trust()
        self.assertTrue(t["evidence"]["rests_on_stated"])
        self.assertTrue(self.check("shadow run size")["ok"])
        self.promote()
        promotion = [e for e in self.entries() if e["type"] == "promotion"][-1]
        self.assertEqual(promotion["on_stated_evidence"], decision)

    def test_a_run_is_the_seats_own_report_or_a_named_persons(self):
        self.init()
        run = ("log", self.d, "run", "--seat", SEAT, "--category", CAT, "--tokens", "100")
        self.assertIn("only a listed person may record a run", self.inproc(*run, "--by", "x", ok=1).stderr)
        self.assertIn("only a listed person may record a run", self.inproc(*run, ok=1).stderr)
        by_hand = self.inproc(*run, "--by", OWNER, ok=0).stdout.strip()
        own = self.inproc(*run, ok=0, actor=SEAT).stdout.strip()
        marks = {e["id"]: e.get("seat_actor") for e in self.entries()}
        self.assertEqual((marks[by_hand], marks[own]), (None, True))
        said = self.inproc(
            "log", self.d, "review", "--seat", SEAT, "--category", CAT, "--by", OWNER, "--outcome", "approved",
            "--on", by_hand, ok=0,
        )  # fmt: skip
        self.assertIn("made with no seat actor", said.stderr)
        self.assertEqual(self.trust()["evidence"]["reviews_of_items_made_by_hand"], 1)

    def test_an_item_counts_only_in_the_category_it_was_made_in(self):
        self.init()
        asked = self.inproc(
            "ask", self.d, "--seat", SEAT, "--purpose", "p", "--question", "q", "--recommendation", "r",
            "--if-no-answer", "wait", ok=0, actor=SEAT,
        ).stdout.split(":")[0]  # fmt: skip
        said = self.inproc(
            "log", self.d, "review", "--seat", SEAT, "--category", CAT, "--by", OWNER, "--outcome", "approved",
            "--on", asked, ok=1,
        )  # fmt: skip
        self.assertIn("one made in no category counts in none", said.stderr)
        # A review written into the record some other way does not give the ask a category either.
        from core.evidence import gathered

        ask = next(e for e in self.entries() if e["id"] == asked)
        review = {"id": "r999999", "type": "review", "seat": SEAT, "category": CAT, "ref": asked}
        found = gathered([{"id": "r0", "type": "note"}, ask, review], SEAT, CAT, 0, None)
        self.assertEqual((found["tied"], found["by_hand"]), ([], []))

    def test_the_mark_is_the_records_own_and_survives_an_erasure(self):
        self.init()
        with self.assertRaises(TypeError):
            record.append(self.d, "note", seat=SEAT, seat_actor=True)
        made = self.act(1, actor=SEAT)
        self.inproc("erase", self.d, "--entry", made, "--by", OWNER, "--why", "a request", ok=0)
        e = next(x for x in self.entries() if x["id"] == made)
        self.assertIs(e["seat_actor"], True)
        self.assertEqual(self.run_tool("verify", self.d).returncode, 0)
        # An entry from before the mark has none, and is read as made by hand.
        self.assertFalse(record.by_the_seat({k: v for k, v in e.items() if k != "seat_actor"}))

    def test_an_incident_case_counts_once_an_evaluation_has_scored_it(self):
        self.to_junior()
        self.log("incident", "--kind", "must_never_fail", "--note", "Reminded a client about a paid invoice")
        incident = [e for e in self.entries() if e["type"] == "incident"][-1]["id"]
        self.evaluate()  # an evaluation after the incident, before any case names it
        es = bdlc_load(os.path.join(self.d, "evaluations", CAT + ".json"))
        es["cases"].append(
            {
                "id": "paid",
                "kind": "must_never_fail",
                "held_back": True,
                "case": "Paid invoice",
                "from_entry": incident,
            }
        )
        path = os.path.join(self.tmp, "set.json")
        with open(path, "w") as f:
            json.dump(es, f)
        self.inproc("put", self.d, "evalset:" + CAT, "--by", OWNER, "--file", path, ok=0)  # same version
        crit = self.check("incident added to the evaluation set")
        self.assertFalse(crit["ok"])
        self.assertIn("no evaluation recorded since scored it", crit["detail"])
        results = os.path.join(self.tmp, "results.json")
        with open(results, "w") as f:
            json.dump({"scorer": OWNER, "cases": [{"id": c["id"], "pass": True} for c in es["cases"]]}, f)
        self.tick()
        self.inproc(
            "eval", self.d, "--seat", SEAT, "--category", CAT, "--results", results, "--by", OWNER, ok=0
        )
        self.assertTrue(self.check("incident added to the evaluation set")["ok"])
        self.edit(f"evaluations/{CAT}.json", lambda s: s.update(standard="Changed after the result"))
        self.assertFalse(self.check("incident added to the evaluation set")["ok"])

    def test_a_document_changed_after_approval_is_not_approved(self):
        self.observer()
        check = "the documents the seat works under are approved"
        self.assertTrue(self.check(check)["ok"])
        self.edit("roles/finance.json", lambda r: r.update(guidance=["Added by hand after signing"]))
        crit = self.check(check)
        self.assertFalse(crit["ok"])
        self.assertIn("changed since it was approved", crit["detail"])
        self.inproc("sign", self.d, "role:finance", "--by", OWNER, ok=0)
        self.assertTrue(self.check(check)["ok"])

    def test_a_blank_must_never_fail_entry_is_refused_and_not_counted(self):
        self.observer()
        es = bdlc_load(os.path.join(self.d, "evaluations", CAT + ".json"))
        path = os.path.join(self.tmp, "set.json")

        def put(doc):
            with open(path, "w") as f:
                json.dump(doc, f)
            return self.inproc("put", self.d, "evalset:" + CAT, "--by", OWNER, "--file", path)

        blank_case = dict(es, cases=es["cases"] + [{"id": "b", "kind": "must_never_fail", "held_back": True,
                                                    "case": " ", "what_a_person_did": ""}])  # fmt: skip
        self.assertIn("no text to test the seat on", put(blank_case).stderr)
        blank_error = dict(es, must_never_fail=[{"error": "", "why": ""}])
        self.assertIn("must_never_fail entry 1 is blank", put(blank_error).stderr)
        # Written into the file by hand, blanks are not counted.
        for c in es["cases"]:
            if c["kind"] == "must_never_fail":
                c["case"] = ""
        es["must_never_fail"] = [{"error": " ", "why": ""}]
        self.edit(f"evaluations/{CAT}.json", lambda s: s.update(es))
        self.assertFalse(self.check("must-never-fail case in the set")["ok"])
        self.assertFalse(self.check("must-never-fail errors named")["ok"])

    def test_a_lever_refuses_a_figure_it_could_not_apply(self):
        self.init()
        pol = os.path.join(self.d, "policy.json")
        before = bdlc_load(pol) if os.path.exists(pol) else {}
        figure = ("set", self.d, "--by", OWNER, "--reason", "a quiet quarter")
        said = self.inproc(figure[0], figure[1], "min_count", "--value", "12", *figure[2:], ok=1).stderr
        self.assertIn("min_count takes a whole number of 30 or more", said)
        self.assertIn("takes a number from 0.9 to 1", self.inproc(
            figure[0], figure[1], "acceptance", "--value", "0.5", *figure[2:], ok=1).stderr)  # fmt: skip
        self.assertIn("takes a number from 0.8 to 1", self.inproc(
            figure[0], figure[1], "wilson_floor", "--value", "1.5", *figure[2:], ok=1).stderr)  # fmt: skip
        self.assertEqual(bdlc_load(pol) if os.path.exists(pol) else {}, before)
        self.assertIn("from 0 to 3", self.inproc(
            "set", self.d, "max_level", "--seat", SEAT, "--category", CAT, "--value", "7", "--by", OWNER,
            ok=1).stderr)  # fmt: skip
        self.inproc(figure[0], figure[1], "min_count", "--value", "40", *figure[2:], ok=0)
        self.assertEqual(bdlc_load(pol)["min_count"], 40)


if __name__ == "__main__":
    unittest.main()
