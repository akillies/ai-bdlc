"""Conformance: fixtures every implementation must accept or reject, behaviour the
specification requires, and a check that every requirement in the specification
is tied to a test or to an attestation.

Run: python3 -m unittest discover kit/tests
"""

import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_bdlc  # noqa: E402
from test_bdlc import CAT, KIT, OWNER, SEAT, Base  # noqa: E402

ROOT = os.path.dirname(KIT)
sys.path.insert(0, KIT)
import core as bdlc  # noqa: E402


class Fixtures(Base):
    def test_no_schema_uses_a_keyword_the_validator_does_not_enforce(self):
        known = bdlc.KEYWORDS | bdlc.ANNOTATIONS

        def walk(node, path):
            if isinstance(node, dict):
                for k, v in node.items():
                    self.assertIn(k, known, f"{path}: the validator ignores '{k}'")
                    if k == "properties":
                        for name, sub in v.items():
                            walk(sub, f"{path}.{name}")
                    elif k in ("items", "additionalProperties") and isinstance(v, dict):
                        walk(v, path + "." + k)

        for p in glob.glob(os.path.join(KIT, "schemas", "*.schema.json")):
            with open(p) as f:
                walk(json.load(f), os.path.basename(p))

    def test_valid_fixtures_are_accepted_and_invalid_ones_rejected(self):
        seen = 0
        for path in sorted(glob.glob(os.path.join(ROOT, "conformance", "fixtures", "*", "*.json"))):
            schema = os.path.basename(os.path.dirname(path))
            errs = []
            bdlc.validate_file(path, schema, errs)
            if os.path.basename(path).startswith("valid-"):
                self.assertEqual(errs, [], path)
            else:
                self.assertTrue(errs, path + " should have been rejected")
            seen += 1
        self.assertGreaterEqual(seen, 20)


class Behaviour(Base):
    def test_priority_inputs_are_bounded_and_not_self_scored(self):
        self.init()
        self.edit(
            "PRIORITIES.json",
            lambda p: p.update(
                items=[
                    {"id": "a", "title": "A", "lane": "grow-the-business", "team_judgment": 0.9},
                    {
                        "id": "b",
                        "title": "B",
                        "lane": "grow-the-business",
                        "proposed_by": "x",
                        "scored_by": "x",
                    },
                    {"id": "c", "title": "C", "lane": "grow-the-business", "tier": 3},
                ]
            ),
        )
        out = self.run_tool("validate", self.d, ok=1).stdout
        for want in ("team judgment is outside", "scored by its proposer", "parked without a reason"):
            self.assertIn(want, out)

    def test_a_business_without_records_ranks_by_tiers(self):
        self.init()
        self.edit(
            "PRIORITIES.json",
            lambda p: p.update(
                mode="tiered",
                items=[
                    {"id": "small", "title": "S", "lane": "grow-the-business", "tier": 2, "size": "small"},
                    {"id": "large", "title": "L", "lane": "grow-the-business", "tier": 2, "size": "large"},
                    {
                        "id": "must",
                        "title": "M",
                        "lane": "keep-the-lights-on",
                        "tier": 1,
                        "due": "2027-02-01",
                    },
                    {
                        "id": "later",
                        "title": "P",
                        "lane": "grow-the-business",
                        "tier": 3,
                        "parked_reason": "no capacity",
                    },
                ],
            ),
        )
        r = json.loads(self.run_tool("rank", self.d, "--json", ok=0).stdout)
        self.assertEqual([i["id"] for i in r["scheduled_first"]], ["must"])
        self.assertEqual([i["id"] for i in r["ranked"]], ["large", "small"])
        self.assertEqual([i["id"] for i in r["parked"]], ["later"])

    def test_a_seat_must_answer_to_a_listed_person(self):
        self.init()
        self.edit(f"seats/{SEAT}.json", lambda s: s.update(accountable_person="Nobody Listed"))
        self.assertIn("not a listed person", self.run_tool("validate", self.d, ok=1).stdout)

    def test_an_evaluation_set_needs_a_boundary_case_a_must_never_fail_and_held_back_cases(self):
        self.init()
        self.edit(
            f"evaluations/{CAT}.json",
            lambda s: s.update(
                must_never_fail=[], cases=[{"id": "c1", "kind": "accepted", "held_back": False}]
            ),
        )
        out = self.run_tool("validate", self.d, ok=1).stdout
        for want in ("no boundary case", "no must-never-fail entry", "no cases held back"):
            self.assertIn(want, out)

    def test_one_must_never_fail_error_fails_the_evaluation(self):
        self.init()
        self.build_set()
        path = os.path.join(self.tmp, "r.json")
        with open(path, "w") as f:
            json.dump({"scorer": OWNER, "cases": [{"id": f"c{i}", "pass": i != 10} for i in range(1, 36)]}, f)
        p = self.run_tool("eval", self.d, "--seat", SEAT, "--category", CAT, "--results", path)
        self.assertEqual(p.returncode, 1)
        self.assertEqual(json.loads(p.stdout)["must_never_fail_failed"], ["c10"])

    def test_placeholder_cases_block_promotion_and_evidence_is_tied_to_the_model(self):
        self.to_junior()
        self.edit(f"evaluations/{CAT}.json", lambda s: s["cases"][0].update(origin="placeholder"))
        checks = {
            c["check"]: c["ok"]
            for c in json.loads(
                self.run_tool("trust", self.d, "--seat", SEAT, "--category", CAT, "--json").stdout
            )["checks"]
        }
        self.assertFalse(checks["evaluation set built from real cases"])
        self.edit(f"evaluations/{CAT}.json", lambda s: s["cases"][0].pop("origin"))
        self.evaluate()
        ok_before = {
            c["check"]: c["ok"]
            for c in json.loads(
                self.run_tool("trust", self.d, "--seat", SEAT, "--category", CAT, "--json").stdout
            )["checks"]
        }["evaluation set passed"]
        self.run_tool(
            "set", self.d, "model_version", "--seat", SEAT, "--value", "model-b", "--by", OWNER, ok=0
        )
        ok_after = {
            c["check"]: c["ok"]
            for c in json.loads(
                self.run_tool("trust", self.d, "--seat", SEAT, "--category", CAT, "--json").stdout
            )["checks"]
        }["evaluation set passed"]
        self.assertEqual(
            (ok_before, ok_after), (True, False)
        )  # evidence gathered on another model no longer counts

    def test_a_worsening_counter_measure_and_a_high_reversal_rate_demote(self):
        self.to_junior()
        self.log("measure", "--value", "5")  # baseline 1, margin 1
        self.assertIn("counter_measure", self.run_tool("watch", self.d, ok=0).stdout)
        self.assertEqual(self.level(), 0)

    def test_a_high_reversal_rate_demotes(self):
        self.to_junior()
        self.reviews(12)
        for _ in range(2):
            self.log("reversal")
        self.assertIn("reversal_rate", self.run_tool("watch", self.d, ok=0).stdout)
        self.assertEqual(self.level(), 0)

    def test_obligations_to_people_are_attested_by_a_named_person(self):
        self.init()
        self.assertIn(
            "no named person has attested 'staff-told'", self.run_tool("conformance", self.d).stdout
        )
        self.assertNotEqual(self.run_tool("attest", self.d, "staff-told", "--by", SEAT).returncode, 0)
        for what in bdlc.ATTESTATIONS:
            self.run_tool("attest", self.d, what, "--by", OWNER, ok=0)
        self.assertNotIn("has attested '", self.run_tool("conformance", self.d).stdout)
        self.assertEqual(
            self.run_tool("attest", self.d, "list", ok=0).stdout.count("[ok]"), len(bdlc.ATTESTATIONS)
        )

    def test_the_quality_inventory_is_counted_from_the_folder_and_the_record(self):
        self.to_junior()
        q = json.loads(self.run_tool("quality", self.d, "--json", ok=0).stdout)
        self.assertEqual(q["tested"]["seat_categories_by_level"]["1"], 1)
        self.assertEqual(q["tested"]["seat_categories_with_a_passed_evaluation"]["count"], 1)
        self.assertTrue(q["record"]["intact"])
        self.assertIn("not a valuation", q["note"])


class AsWorded(Base):
    """Tests added after a claim-by-claim check found requirements whose named
    tests did not assert what the requirement says."""

    def test_no_level_permits_any_forbidden_kind(self):
        self.to_junior()
        for kind in ("price", "discount", "contract", "payment", "commitment", "hire", "dismiss", "compass"):
            self.tick()
            code, out = self.gate(reach="internal", stakes=1, kind=kind)
            self.assertEqual(out["decision"], "person_does", kind)

    def test_content_too_long_to_show_a_person_is_refused(self):
        self.to_junior()
        p = self.run_tool(
            "act",
            self.d,
            "--seat",
            SEAT,
            "--action",
            "send-" + CAT,
            "--args",
            json.dumps({"body": "x" * 5000}),
        )
        self.assertEqual(p.returncode, 3)
        self.assertIn("too long to show a person in full", p.stdout)

    def test_a_priority_list_not_reviewed_this_week_is_not_conformant(self):
        self.to_junior()
        self.run_tool("sign", self.d, "priorities", "--by", OWNER, "--money", "1200", "--trust", "0.9")
        self.assertNotIn(
            "has not been reviewed in the last week", self.run_tool("conformance", self.d).stdout
        )
        self.tick(days=9)
        self.assertIn("has not been reviewed in the last week", self.run_tool("conformance", self.d).stdout)

    def test_spend_with_no_measured_impact_is_flagged(self):
        self.to_junior()
        self.reviews(3)
        self.assertIn("with no measured impact in 28 days", self.run_tool("compute", self.d, ok=0).stdout)
        self.assertIn("with no measured impact", self.run_tool("watch", self.d, ok=0).stdout)
        self.log("outcome", "--contribution", "500")
        self.assertNotIn("with no measured impact", self.run_tool("compute", self.d, ok=0).stdout)


class EveryRequirementIsTestedOrAttested(Base):
    def test_the_specification_and_the_requirements_file_agree(self):
        spec = ""
        for name in ("spec.md", "direction.md"):
            with open(os.path.join(ROOT, "spec", name)) as f:
                spec += f.read()
        declared = dict(re.findall(r"\*\*(R-[A-Z]+-\d+) \((T|A)\)\.\*\*", spec))
        with open(os.path.join(ROOT, "conformance", "requirements.json")) as f:
            reqs = json.load(f)["requirements"]
        self.assertEqual(
            set(declared), set(reqs), "the specification and requirements.json list different requirements"
        )
        tests = set()
        import test_direction

        for mod in (test_bdlc, test_direction, sys.modules[__name__]):
            for name in dir(mod):
                cls = getattr(mod, name)
                if isinstance(cls, type):
                    tests |= {f"{name}.{m}" for m in dir(cls) if m.startswith("test_")}
        for rid, kind in declared.items():
            r = reqs[rid]
            if kind == "T":
                self.assertTrue(r.get("tests"), rid + " is marked tested and names no test")
                for t in r["tests"]:
                    self.assertIn(t, tests, f"{rid} names a test that does not exist: {t}")
            else:
                self.assertTrue(
                    r.get("attestation") or r.get("how"),
                    rid + " is marked attested and says nothing about how",
                )
                if r.get("attestation"):
                    self.assertIn(r["attestation"], {**bdlc.ATTESTATIONS, **bdlc.PRACTICES})
