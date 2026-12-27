"""`wiring`: what a folder declares that nothing reaches, or that reaches nothing. Read only.

Run: python3 -m unittest discover kit/tests
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_bdlc import CAT, OWNER, SEAT, Base  # noqa: E402


class Wiring(Base):
    def setUp(self):
        super().setUp()
        self.init()

    def report(self, *more, ok=None):
        p = self.run_tool("wiring", self.d, "--json", *more)
        self.assertNotIn("Traceback", p.stderr)
        if ok is not None:
            self.assertEqual(p.returncode, ok, p.stdout + p.stderr)
        return json.loads(p.stdout)

    def kinds(self, got, key):
        return {i["kind"] for i in got[key]}

    def test_a_fresh_lite_folder_has_no_fault_and_prints_plainly(self):
        lite = os.path.join(self.tmp, "lite")
        self.run_tool("init", lite, "--lite", "--owner", OWNER, ok=0)
        p = self.run_tool("wiring", lite, ok=0)
        self.assertNotIn("Traceback", p.stderr)
        self.assertIn("No faults", p.stdout)
        self.assertIn("does not act on them yet", p.stdout)
        self.assertIn("younger than 90 days", p.stdout)
        self.assertNotIn("Candidates to retire", p.stdout)

    def test_the_fuller_folder_runs_without_a_fault(self):
        self.report(ok=0)

    def test_a_missing_optional_file_is_not_a_traceback(self):
        for rel in ("REGISTER.json", "ONTOLOGY.json", "policy.json"):
            if os.path.exists(os.path.join(self.d, rel)):
                os.remove(os.path.join(self.d, rel))
        self.report(ok=0)

    def test_an_action_whose_tool_nothing_reaches_is_a_fault(self):
        self.add_action("send-reminder", tool="mcp__nowhere__send")
        got = self.report(ok=1)
        self.assertIn("tool-unreached", self.kinds(got, "faults"))
        self.assertIn(f"actions/{SEAT}.json", got["faults"][0]["message"])
        self.assertEqual(self.report("--seat", SEAT, ok=1)["faults"], got["faults"])

    def test_a_may_never_entry_that_matches_nothing_is_a_fault_and_a_path_is_not(self):
        def edit(s):
            s["may_never"] += ["zzz-unmatched", "secrets/"]

        self.edit(f"seats/{SEAT}.json", edit)
        got = self.report(ok=1)
        hits = [i["entry"] for i in got["faults"] if i["kind"] == "may-never-matches-nothing"]
        self.assertEqual(hits, ["zzz-unmatched"])

    def test_a_missing_closed_location_is_a_notice_only(self):
        self.edit("BOUNDARIES.json", lambda b: b["closed"].append("later/"))
        got = self.report(ok=0)
        self.assertIn("closed-path-missing", self.kinds(got, "notices"))

    def test_a_hook_map_rule_bound_to_no_action_is_a_fault(self):
        with open(os.path.join(self.d, "seat.hook-map.json"), "w") as f:
            json.dump({"rules": [{"tool": "Write", "action": "ghost-action"}]}, f)
        got = self.report(ok=1)
        self.assertIn("hook-rule-matches-nothing", self.kinds(got, "faults"))

    def test_a_category_nobody_can_approve_is_a_fault(self):
        self.edit(f"seats/{SEAT}.json", lambda s: s.update(accountable_person="Nobody"))
        got = self.report(ok=1)
        self.assertIn("no-approver", self.kinds(got, "faults"))
        self.assertIn("unknown-person", self.kinds(got, "faults"))

    def test_a_role_pack_accountable_person_not_listed_is_a_fault(self):
        role = os.path.join(self.d, "roles")
        name = next(f for f in os.listdir(role) if f != "role-map.json")
        self.edit("roles/" + name, lambda r: r.update(accountable_person="Nobody"))
        got = self.report(ok=1)
        self.assertTrue(any(i["file"] == "roles/" + name for i in got["faults"]))

    def test_a_registered_tool_no_action_names_is_a_notice(self):
        reg = {
            "entries": [
                {"id": "mcp-books", "kind": "system", "name": "Books", "owner": OWNER, "seats": [SEAT]}
            ]
        }
        with open(os.path.join(self.d, "REGISTER.json"), "w") as f:
            json.dump(reg, f)
        got = self.report(ok=0)
        self.assertIn("tool-unused", self.kinds(got, "notices"))

    def test_an_evaluation_entry_naming_an_action_no_catalogue_has_is_a_notice(self):
        def edit(s):
            s["cases"].append({"id": "x1", "kind": "wrong", "held_back": False, "action": "ghost-action"})

        self.edit(f"evaluations/{CAT}.json", edit)
        got = self.report(ok=0)
        self.assertIn("evaluation-names-no-action", self.kinds(got, "notices"))

    def test_ontology_kinds_and_personal_data_that_no_action_carries_are_notices(self):
        self.add_action("tag-thing", kind="zzz-not-a-kind", tool="Write")
        got = self.report(ok=0)
        self.assertIn("action-kind-not-in-ontology", self.kinds(got, "notices"))
        self.assertIn("personal-kind-uncarried", self.kinds(got, "notices"))

    def test_fields_the_kit_stores_without_acting_on_are_listed(self):
        self.edit("policy.json", lambda p: p.update(portfolio_pass_fraction=0.2))
        got = self.report(ok=0)
        self.assertIn("portfolio_pass_fraction", {i["entry"] for i in got["stored_not_acted_on"]})

    def test_a_seat_and_action_unnamed_for_a_long_time_are_candidates_to_retire(self):
        young = self.report()
        self.assertEqual(young["candidates_to_retire"], [])
        self.assertIn("younger than 90 days", young["idle_note"])
        self.tick(days=200)
        got = self.report(ok=0)
        self.assertEqual(got["idle_note"], "")
        self.assertIn(SEAT, {i["entry"] for i in got["candidates_to_retire"]})
        self.assertFalse(any("kind(s)" in i["message"] for i in got["candidates_to_retire"]))
        self.assertNotIn(
            SEAT, {i["entry"] for i in self.report("--idle-days", "400")["candidates_to_retire"]}
        )

    def test_it_writes_nothing(self):
        self.add_action("send-reminder", tool="mcp__nowhere__send")

        def digest():
            h = hashlib.sha256()
            for root, _, files in sorted(os.walk(self.d)):
                for n in sorted(files):
                    p = os.path.join(root, n)
                    with open(p, "rb") as f:
                        h.update(p.encode() + f.read())
                    h.update(str(os.stat(p).st_mtime_ns).encode())
            return h.hexdigest()

        before = digest()
        self.report()
        self.run_tool("wiring", self.d)
        self.assertEqual(before, digest())
