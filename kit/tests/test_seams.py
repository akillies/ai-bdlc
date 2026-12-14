"""Seams laid before the record's third form is first released: names reserved for work that reaches a
party outside the organization, modules a folder declares, a neutral spelling of reach, and the rules
for an organization of one person or one that does not sell its work.

Run: python3 -m unittest discover kit/tests
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_bdlc import KIT, OWNER, SEAT, SECOND, Base  # noqa: E402

sys.path.insert(0, KIT)
import core as bdlc  # noqa: E402
from core import seal  # noqa: E402

RESERVED_PIN = "adc00ac79cd26f44c1268f0dbb298fde06ff966beb11ef16cdbf2db02ab7c718"


class Seams(Base):
    def test_names_for_outside_parties_are_kept_and_stay_readable_in_a_request(self):
        entry = {
            "id": "r000001",
            "ts": "2027-01-04T09:00:00",
            "type": "decision",
            "prev": "",
            "v": 3,
            "party": "p-17",
            "standing": "proposal",
            "request": {"seat": "s", "party": "p-17", "standing": "proposal", "note to": "Jane Smith"},
            "salts": {"party": "00" * 16, "standing": "11" * 16, "request": "22" * 16},
        }
        self.assertEqual(seal.entry_hash(entry), RESERVED_PIN, seal.entry_hash(entry))
        sealed, blank = seal.split(entry["request"], "22" * 16, ("request",))
        self.assertEqual((blank["party"], blank["standing"]), ("p-17", "proposal"))
        self.assertNotIn("Jane", json.dumps([sealed, blank]))
        # Who it was and what kind of answer it was are part of the account. They cannot be erased.
        self.assertLessEqual(seal.RESERVED, seal.KEPT)
        gone = dict(entry, party=seal.ERASED, erased={"party": "s:" + "0" * 64})
        gone["salts"] = {k: v for k, v in entry["salts"].items() if k != "party"}
        self.assertEqual(seal.entry_hash(gone), "")
        # The name already used for where a case or a lesson came from is not given a second meaning.
        self.assertNotIn("origin", seal.RESERVED)
        # Names for an account of a copy made from the record are kept in the same way.
        self.assertLessEqual({"span", "rule_version", "base_model"}, seal.RESERVED)

    def test_reach_has_a_neutral_spelling_and_the_earlier_one_means_the_same(self):
        for one, many in (("one_party", "many_parties"), ("one_client", "many_clients")):
            self.assertEqual(bdlc.cautious({"reach": one, "correctable": True}), ("one_party", False, True))
            self.assertEqual(
                bdlc.cautious({"reach": many, "correctable": True})[::2], ("many_parties", False)
            )
        self.assertEqual(bdlc.cautious({"reach": "one_member"})[0], "public")
        self.init()
        for spelling in ("one_client", "one_party"):
            self.edit(
                f"actions/{SEAT}.json",
                lambda c, s=spelling: [x.update(reach=s) for x in c["actions"] if x["reach"] != "internal"],
            )
            self.run_tool("validate", self.d, ok=0)

    def test_a_folder_that_declares_a_module_the_kit_lacks_is_refused(self):
        self.init()
        with open(os.path.join(self.d, "bdlc.json")) as f:
            self.assertEqual(json.load(f)["modules"], ["direction"])
        self.edit("bdlc.json", lambda m: m["modules"].append("outward"))
        for command in (("validate", self.d), ("brief", self.d, "--person", OWNER), ("watch", self.d)):
            refused = self.run_tool(*command)
            self.assertNotEqual(refused.returncode, 0)
            self.assertIn("outward", refused.stderr)
        gate = self.run_tool("gate", self.d, "--request", json.dumps({"seat": SEAT}))
        self.assertNotEqual(gate.returncode, 0)
        self.run_tool("layers", self.d, ok=0)
        # A folder from an earlier kit declares nothing, and is read as it was.
        self.edit("bdlc.json", lambda m: m.pop("modules"))
        self.run_tool("validate", self.d, ok=0)

    def test_one_person_confirms_their_own_figures_on_the_record_until_a_second_is_listed(self):
        self.run_tool(
            "init", self.d, "--name", "Solo", "--domain", "professional-services", "--owner", OWNER, ok=0
        )
        item = {
            "id": "portal",
            "title": "Client portal",
            "lane": "grow-the-business",
            "compass_fit": 0.75,
            "contribution": 40000,
            "team_judgment": 0.1,
            "proposed_by": OWNER,
        }
        self.edit("PRIORITIES.json", lambda p: p.update(items=[item]), score=False)
        said = self.run_tool("score", self.d, "--item", "portal", "--by", OWNER, ok=0).stdout
        self.assertIn("alone", said)
        with open(os.path.join(self.d, "record", "decisions.jsonl")) as f:
            scored = [e for e in map(json.loads, f) if e["type"] == "scored"]
        self.assertIs(scored[-1]["alone"], True)
        with open(os.path.join(self.d, "PRIORITIES.json")) as f:
            item = json.load(f)["items"][0]
        self.assertTrue(bdlc.confirmed(self.d, item))
        # The day a second person is listed, the rule for two people applies again.
        self.run_tool("people", self.d, "--name", SECOND, "--by", OWNER, ok=0)
        self.assertFalse(bdlc.confirmed(self.d, item))
        self.assertNotEqual(self.run_tool("score", self.d, "--item", "portal", "--by", OWNER).returncode, 0)
        self.run_tool("score", self.d, "--item", "portal", "--by", SECOND, ok=0)
        with open(os.path.join(self.d, "PRIORITIES.json")) as f:
            self.assertTrue(bdlc.confirmed(self.d, json.load(f)["items"][0]))

    def test_a_module_can_make_the_gate_more_cautious_and_never_less(self):
        layers = os.path.join(self.d + "-layers")
        os.makedirs(layers)
        with open(os.path.join(layers, "outward.py"), "w") as f:
            f.write(
                '"""A module for the test."""\n'
                "def caution(core, d, request):\n"
                "    if request.get('exposure') == 'closed':\n"
                "        return 'deny', 'the module does not expose this'\n"
                "    return 'allow', 'the module would wave it through'\n"
            )
        self.env["BDLC_LAYERS"] = layers
        self.init()
        with open(os.path.join(self.d, "bdlc.json")) as f:
            self.assertEqual(json.load(f)["modules"], ["direction", "outward"])
        code, out = self.gate(reach="internal", stakes=1, exposure="closed")
        self.assertEqual(out["decision"], "deny")
        self.assertIn("the module does not expose this", out["reasons"])
        # A module's "allow" is not heard: the decision is the core's own.
        code, out = self.gate(reach="public", stakes=9)
        self.assertNotEqual(out["decision"], "allow")
        self.assertNotIn("the module would wave it through", out["reasons"])
        # Without the module, the folder that declares it is refused.
        del self.env["BDLC_LAYERS"]
        self.assertIn("outward", self.run_tool("validate", self.d).stderr)

    def test_a_name_in_the_policy_file_that_nothing_reads_is_reported(self):
        self.init()
        with open(os.path.join(self.d, "policy.json"), "w") as f:
            json.dump({"min_cout": 50, "ext": {"org.example": {"colour": "green"}}}, f)
        said = self.run_tool("validate", self.d)
        self.assertNotEqual(said.returncode, 0)
        self.assertIn("'min_cout' is not a figure this kit reads", said.stdout + said.stderr)
        self.assertNotIn("'ext'", said.stdout + said.stderr)

    def test_an_action_may_state_its_standing_from_a_closed_list(self):
        self.init()

        def mark(c):
            c["actions"][0].update(standing="proposal", subject_effect="none")

        self.edit(f"actions/{SEAT}.json", mark)
        self.run_tool("validate", self.d, ok=0)
        self.edit(f"actions/{SEAT}.json", lambda c: c["actions"][0].update(standing="promise"))
        self.assertNotEqual(self.run_tool("validate", self.d).returncode, 0)

    def test_an_organization_that_does_not_sell_leaves_stage_zero_on_a_written_commitment(self):
        self.run_tool(
            "init", self.d, "--name", "Reuse", "--domain", "professional-services", "--owner", OWNER,
            "--foundation", ok=0,
        )  # fmt: skip
        left = self.run_tool("foundation", self.d, ok=0).stdout
        self.assertIn("'first-revenue'", left)
        self.assertIn("'first-commitment'", left)
        self.run_tool("attest", self.d, "first-commitment", "--by", OWNER, ok=0)
        left = self.run_tool("foundation", self.d, ok=0).stdout
        self.assertNotIn("someone outside wants the work", left)
        self.assertIn("'formed'", left)


class Contract(Base):
    """The folder states its contract and its modules, and values of its own carry a namespace."""

    def setUp(self):
        super().setUp()
        self.init()

    def record(self):
        with open(os.path.join(self.d, "record", "decisions.jsonl")) as f:
            return [json.loads(x) for x in f.read().splitlines() if x.strip()]

    def mark(self, **change):
        path = os.path.join(self.d, "bdlc.json")
        with open(path) as f:
            m = json.load(f)
        m.update(change)
        with open(path, "w") as f:
            json.dump(m, f)
        return m

    def test_a_new_folder_states_its_contract_and_a_kit_refuses_one_it_does_not_know(self):
        m = self.mark()
        self.assertEqual((m["apiVersion"], m["kind"]), (bdlc.extend.API, bdlc.extend.KIND))
        self.run_tool("validate", self.d, ok=0)
        self.mark(apiVersion="ai-bdlc/v9")
        out = self.run_tool("brief", self.d, ok=1).stderr
        self.assertIn("ai-bdlc/v9", out)

    def test_a_name_the_mark_does_not_have_is_reported(self):
        self.mark(modlues=["direction"])
        self.assertIn("'modlues' is not a name", self.run_tool("validate", self.d, ok=1).stdout)

    def test_a_module_the_folder_does_not_declare_changes_nothing_there(self):
        self.mark(modules=[])
        self.assertEqual(bdlc.extend.each("validate", self.d), [])
        self.assertEqual(bdlc.extend.each("caution", self.d), [])
        self.assertTrue(bdlc.extend.each("validate"), "the kit has the direction module loaded")
        out = self.run_tool("plan", self.d, ok=1).stderr
        self.assertIn("which this folder does not declare", out)

    def test_only_the_person_who_decides_declares_a_module_and_the_record_keeps_it(self):
        self.mark(modules=[])
        self.assertIn(
            "declared by",
            self.run_tool("modules", self.d, "--declare", "direction", "--by", SECOND, ok=1).stderr,
        )
        self.run_tool("modules", self.d, "--declare", "direction", "--by", OWNER, ok=0)
        self.assertEqual(bdlc.extend.declared(self.d), [("direction", None)])
        self.assertEqual(self.record()[-1]["type"], "module_declared")
        self.assertIn(
            "no module", self.run_tool("modules", self.d, "--declare", "nothing", "--by", OWNER, ok=1).stderr
        )

    def test_a_module_may_be_declared_with_a_version_and_a_different_major_is_refused(self):
        self.mark(modules=[{"id": "direction", "version": "1.2"}])
        self.assertEqual(bdlc.extend.lacking(self.d), [])
        layer = next(m for m in bdlc.extend.LAYERS if m.LAYER == "direction")
        layer.VERSION = "2.0"
        try:
            self.assertIn("direction 1.2", bdlc.extend.lacking(self.d)[0])
        finally:
            del layer.VERSION

    def test_a_value_of_the_business_own_is_kept_under_a_namespace(self):
        path = os.path.join(self.d, "roles", "role-map.json")
        with open(path) as f:
            rm = json.load(f)
        rm["ext"] = {"org.example.payroll": {"id": 7}}
        rm["people"][0]["ext"] = {"org.example.badge": "A1"}
        with open(path, "w") as f:
            json.dump(rm, f)
        self.run_tool("validate", self.d, ok=0)
        self.run_tool("people", self.d, "--name", "A Third Person", "--by", OWNER, ok=0)
        with open(path) as f:
            after = json.load(f)
        self.assertEqual(after["ext"], {"org.example.payroll": {"id": 7}}, "a kit command dropped the value")
        self.assertEqual(after["people"][0]["ext"], {"org.example.badge": "A1"})
        after["ext"] = {"payroll": 1}
        with open(path, "w") as f:
            json.dump(after, f)
        self.assertIn("'payroll' under ext has no namespace", self.run_tool("validate", self.d, ok=1).stdout)

    def test_the_lists_a_record_form_depends_on_are_published_as_data(self):
        with open(os.path.join(KIT, "schemas", "record-form.json")) as f:
            form = json.load(f)
        self.assertEqual(form["current"], seal.FORM)
        self.assertEqual(set(form["forms"]["3"]["kept"]), set(seal.KEPT))
        self.assertEqual(form["forms"]["3"]["prefix"].encode(), seal.PREFIX)
        self.assertLessEqual(set(form["forms"]["3"]["read"]), set(form["forms"]["3"]["request_fields"]))

    def test_every_requirement_names_its_family_its_module_and_when_it_applies(self):
        root = os.path.dirname(KIT)
        with open(os.path.join(root, "conformance", "requirements.json")) as f:
            reqs = json.load(f)["requirements"]
        have = {"core"} | {m.LAYER for m in bdlc.extend.LAYERS}
        for rid, r in reqs.items():
            self.assertEqual(r["family"], rid.split("-")[1], rid)
            self.assertIn(r["module"], have, rid)
            self.assertIn(r["applies_when"], ("always", "module_declared", "more_than_one_line"), rid)
            self.assertEqual(r["module"] != "core", r["applies_when"] == "module_declared", rid)


class Statement(Base):
    def setUp(self):
        super().setUp()
        self.init()

    def test_a_statement_is_read_from_the_folder_and_says_when_the_record_does_not_verify(self):
        out = self.run_tool("statement", self.d, ok=0).stdout
        self.assertIn("# Conformance statement:", out)
        self.assertIn("It is not an audit", out)
        self.assertIn(f"{OWNER} decides for the organization", out)
        with open(os.path.join(self.d, "record", "decisions.jsonl")) as f:
            last = json.loads([x for x in f if x.strip()][-1])
        self.assertIn(last["hash"], out)  # the statement is tied to a point in the record
        page = os.path.join(self.tmp, "statement.md")
        self.run_tool("statement", self.d, "--out", page, ok=0)
        self.assertTrue(os.path.getsize(page) > 300)
        # An altered record is said first, before anything a reader might rely on.
        path = os.path.join(self.d, "record", "decisions.jsonl")
        with open(path) as f:
            lines = f.read().splitlines()
        with open(path, "w") as f:
            f.write("\n".join(lines[:1] + lines[2:]) + "\n")
        bad = self.run_tool("statement", self.d).stdout
        self.assertIn("does not verify", bad.split("## Standing")[0])
