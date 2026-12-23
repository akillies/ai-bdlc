"""The ontology's wider kind, proposals from a file, and the Auto Ontology adapter.

The export used here is fictional: a small bookkeeping practice with four tables.
"""

import copy
import json
import os
import subprocess
import sys
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_bdlc import KIT, OWNER, SEAT, Base  # noqa: E402

ADAPTER = os.path.join(KIT, "adapters", "auto-ontology", "bdlc_ontology.py")
EXAMPLE = os.path.join(KIT, "adapters", "auto-ontology", "example-export.json")

YAML_EXPORT = """\
data_layer:
  databases:
  - id: db-1
    schemas:
    - id: sch-1
      name: books
      database_name: practice
      tables:
      - id: tb-1
        name: payroll_runs
        columns: []
semantic_layer:
  terms:
  - id: term-payroll
    name: payroll run
    description: One month's pay calculated for a client's staff.
    represents:
    - tb-1
    columns_attributes: []
"""


class Ontology(Base):
    def onto(self):
        with open(os.path.join(self.d, "ONTOLOGY.json")) as f:
            return json.load(f)

    def kind(self, name):
        return next((k for k in self.onto()["kinds"] if k["kind"] == name), None)

    def record(self):
        with open(os.path.join(self.d, "record", "decisions.jsonl")) as f:
            return [json.loads(line) for line in f if line.strip()]

    def write(self, name, obj):
        path = os.path.join(self.tmp, name)
        with open(path, "w") as f:
            if isinstance(obj, str):
                f.write(obj)
            else:
                json.dump(obj, f)
        return path

    def adapter(self, *args, ok=None, env=None):
        p = subprocess.run(
            [sys.executable, ADAPTER, *args],
            capture_output=True,
            text=True,
            env=dict(os.environ, BDLC_TEST="1", BDLC_NOW=self.clock.isoformat(), **(env or {})),
        )
        if ok is not None:
            self.assertEqual(p.returncode, ok, p.stdout + p.stderr)
        return p

    def example(self):
        with open(EXAMPLE) as f:
            return json.load(f)


class Decisions(Ontology):
    """Who may propose, what a retirement may name, a decision made twice, and the limits."""

    def onto_cmd(self, *args, ok=None):
        return self.run_tool("ontology", self.d, *args, ok=ok)

    def test_a_proposal_comes_from_a_listed_person_or_a_seat_and_nobody_else(self):
        self.init()
        refused = self.onto_cmd("propose", "--kind", "Gizmo", "--by", "Nobody", ok=1)
        self.assertIn("only a listed person or a seat", refused.stderr)
        self.assertIn(OWNER, refused.stderr)
        self.assertIn(SEAT, refused.stderr)
        self.assertIsNone(self.kind("Gizmo"))
        self.onto_cmd("propose", "--kind", "Gizmo", "--by", OWNER, ok=0)
        self.onto_cmd("propose", "--kind", "Widget", "--by", SEAT, ok=0)
        path = self.write("kinds.json", [{"kind": "Doohickey"}])
        self.onto_cmd("propose", "--from", path, "--by", "Nobody", ok=1)
        self.assertIsNone(self.kind("Doohickey"))
        self.onto_cmd("propose", "--kind", "Gadget", ok=1)  # no --by at all
        self.assertIn("listed person", self.onto_cmd("propose", "--help", ok=0).stdout)

    def test_a_retirement_may_name_only_a_kind_that_exists_and_is_not_retired(self):
        self.init()
        for k in ("Gizmo", "Widget"):
            self.onto_cmd("propose", "--kind", k, "--by", OWNER, ok=0)
        retire = ("retire", "--kind", "Gizmo", "--by", OWNER)
        self.assertIn("not another kind", self.onto_cmd(*retire, "--replaced-by", "Ghost", ok=1).stderr)
        self.assertIn("not another kind", self.onto_cmd(*retire, "--replaced-by", "Gizmo", ok=1).stderr)
        self.assertIsNone(self.kind("Gizmo").get("replaced_by"))
        self.assertEqual(self.kind("Gizmo")["status"], "proposed")
        self.onto_cmd("retire", "--kind", "Widget", "--by", OWNER, ok=0)
        self.assertIn("itself retired", self.onto_cmd(*retire, "--replaced-by", "Widget", ok=1).stderr)
        self.onto_cmd("propose", "--kind", "Gadget", "--by", OWNER, ok=0)
        self.onto_cmd(*retire, "--replaced-by", "Gadget", ok=0)
        self.assertEqual(self.kind("Gizmo")["replaced_by"], "Gadget")
        self.assertIn(
            "for `retire`",
            self.onto_cmd(
                "approve",
                "--kind",
                "Gadget",
                "--replaced-by",
                "Gizmo",
                "--by",
                OWNER,
                ok=1,
            ).stderr,
        )

    def test_approving_or_retiring_twice_writes_nothing_the_second_time(self):
        self.init()
        self.onto_cmd("propose", "--kind", "Gizmo", "--by", OWNER, ok=0)
        for action, word in (("approve", "approved"), ("retire", "retired")):
            self.onto_cmd(action, "--kind", "Gizmo", "--by", OWNER, ok=0)
            before = (len(self.record()), self.onto())
            again = self.onto_cmd(action, "--kind", "Gizmo", "--by", OWNER, ok=1)
            self.assertIn(f"already {word}", again.stderr)
            self.assertEqual((len(self.record()), self.onto()), before)

    def test_a_kind_has_limits_on_its_name_its_description_and_its_other_names(self):
        self.init()
        before = self.onto()
        long_ = "x" * 121
        self.assertIn("120", self.onto_cmd("propose", "--kind", "x" * 100000, "--by", OWNER, ok=1).stderr)
        self.assertIn(
            "2000",
            self.onto_cmd("propose", "--kind", "A", "--description", "d" * 2001, "--by", OWNER, ok=1).stderr,
        )
        self.onto_cmd("propose", "--kind", "A", "--also-called", long_, "--by", OWNER, ok=1)
        path = self.write("kinds.json", [{"kind": "Fine"}, {"kind": "B", "also_called": [long_]}])
        self.assertIn(
            "Nothing was proposed", self.onto_cmd("propose", "--from", path, "--by", OWNER, ok=1).stderr
        )
        self.assertEqual(self.onto(), before)
        self.onto_cmd("propose", "--kind", "x" * 120, "--description", "d" * 2000, "--by", OWNER, ok=0)

    def test_a_term_with_too_long_a_name_is_reported_and_the_rest_are_imported(self):
        self.init()
        doc = self.example()
        doc["semantic_layer"]["terms"].append({"id": "term-long", "name": "w" * 200, "description": "d"})
        out = self.adapter("import", self.d, "--model", self.write("e.json", doc), "--by", SEAT, ok=0).stdout
        self.assertIn("term-long", out)
        self.assertIn("120 characters", out)

    def test_thousands_of_kinds_are_proposed_in_a_time_that_grows_with_their_number(self):
        self.init()
        path = self.write("many.json", [{"kind": f"Kind{i}"} for i in range(3000)])
        start = time.monotonic()
        self.onto_cmd("propose", "--from", path, "--by", OWNER, ok=0)
        self.assertLess(
            time.monotonic() - start, 15
        )  # 3000 entries took over 15 seconds when each re-read the record
        self.assertEqual(sum(1 for e in self.record() if e["type"] == "ontology"), 3000)
        self.run_tool("verify", self.d, ok=0)


class Widening(Ontology):
    def test_a_folder_written_before_the_new_fields_is_still_valid(self):
        self.init()
        old = self.onto()
        self.assertTrue(
            all(
                set(k) <= {"kind", "match", "relates", "personal_data", "status", "pack"}
                for k in old["kinds"]
            )
        )
        self.run_tool("validate", self.d, ok=0)
        # A kind proposed without the new options is written exactly as it was before them.
        self.run_tool("ontology", self.d, "propose", "--kind", "Retainer", "--by", SEAT, ok=0)
        self.assertEqual(
            sorted(self.kind("Retainer")),
            ["kind", "match", "proposed_by", "proposed_on", "relates", "status"],
        )
        self.run_tool("ontology", self.d, "approve", "--kind", "Retainer", "--by", OWNER, ok=0)
        self.run_tool("validate", self.d, ok=0)

    def test_a_kind_takes_a_description_and_other_names_and_list_shows_the_description(self):
        self.init()
        self.run_tool(
            "ontology", self.d, "propose", "--kind", "Retainer", "--by", SEAT,
            "--description", "A fee a client pays in advance", "--also-called", "advance fee",
            "--also-called", "deposit", ok=0,
        )  # fmt: skip
        k = self.kind("Retainer")
        self.assertEqual(k["description"], "A fee a client pays in advance")
        self.assertEqual(k["also_called"], ["advance fee", "deposit"])
        self.assertEqual(k["status"], "proposed")
        out = self.run_tool("ontology", self.d, "list", ok=0).stdout
        self.assertIn("A fee a client pays in advance", out)
        self.run_tool("validate", self.d, ok=0)
        data = json.loads(self.run_tool("data", self.d, "--json", ok=0).stdout)
        self.assertEqual(
            next(x for x in data["kinds"] if x["kind"] == "Retainer")["also_called"],
            ["advance fee", "deposit"],
        )

    def test_validate_checks_the_ontology_against_its_schema(self):
        self.init()
        self.edit("ONTOLOGY.json", lambda o: o["kinds"][0].update(source={"system": "elsewhere"}))
        out = self.run_tool("validate", self.d, ok=1).stdout
        self.assertIn("source: missing 'id'", out)
        self.edit("ONTOLOGY.json", lambda o: o["kinds"][0].pop("source"))
        self.edit("ONTOLOGY.json", lambda o: o["kinds"][0].update(status="agreed", also_called="one name"))
        out = self.run_tool("validate", self.d, ok=1).stdout
        self.assertIn("'agreed' is not one of", out)
        self.assertIn("also_called: expected array", out)


class FromFile(Ontology):
    def test_every_kind_in_a_file_is_proposed_and_none_is_approved(self):
        self.init()
        path = self.write(
            "kinds.json",
            [
                {"kind": "Retainer", "description": "A fee paid in advance", "also_called": ["advance fee"]},
                {
                    "kind": "Ledger",
                    "status": "approved",
                    "decided_by": OWNER,
                    "decided_on": "2026-01-01T00:00:00",
                    "proposed_by": OWNER,
                    "source": {"system": "books", "id": "7", "hash": "abc", "tables": ["practice.ledger"]},
                },
            ],
        )
        out = self.run_tool("ontology", self.d, "propose", "--from", path, "--by", SEAT, ok=0).stdout
        self.assertIn("proposed 2 kind(s). None is approved", out)
        for name in ("Retainer", "Ledger"):
            k = self.kind(name)
            self.assertEqual(k["status"], "proposed")
            self.assertEqual(k["proposed_by"], SEAT)
            self.assertNotIn("decided_by", k)
        self.assertEqual(self.kind("Ledger")["source"]["tables"], ["practice.ledger"])
        entries = [e for e in self.record() if e["type"] == "ontology"]
        self.assertEqual(
            [(e["action"], e["kind"]) for e in entries], [("propose", "Retainer"), ("propose", "Ledger")]
        )
        self.run_tool("validate", self.d, ok=0)
        self.run_tool("verify", self.d, ok=0)
        # A seat still cannot approve what it proposed.
        self.assertNotEqual(
            self.run_tool("ontology", self.d, "approve", "--kind", "Ledger", "--by", SEAT).returncode, 0
        )

    def test_a_kind_that_exists_is_skipped_and_reported_and_never_overwritten(self):
        self.init()
        self.run_tool("ontology", self.d, "propose", "--kind", "Retainer", "--by", SEAT, ok=0)
        self.run_tool("ontology", self.d, "approve", "--kind", "Retainer", "--by", OWNER, ok=0)
        before = self.kind("Retainer")
        client = self.kind("Client")
        path = self.write(
            "kinds.json",
            [
                {"kind": "Retainer", "description": "Something else"},
                {"kind": "Client", "description": "Something else"},
                {"kind": "Ledger"},
                {"kind": "Ledger", "description": "Listed twice in the file"},
            ],
        )
        out = self.run_tool("ontology", self.d, "propose", "--from", path, "--by", SEAT, ok=0).stdout
        self.assertIn("proposed 1 kind(s)", out)
        self.assertIn("skipped 3 that already exist and were left as they are: Retainer, Client, Ledger", out)
        self.assertEqual(self.kind("Retainer"), before)
        self.assertEqual(self.kind("Client"), client)
        self.assertNotIn("description", self.kind("Ledger"))
        self.assertEqual(sum(k["kind"] == "Ledger" for k in self.onto()["kinds"]), 1)

    def test_a_file_that_is_not_in_form_proposes_nothing(self):
        self.init()
        before = self.onto()
        for bad in (
            {"not": "a list"},
            [],
            [{"kind": "Ledger"}, {"description": "no name"}],
            [{"kind": "Ledger", "colour": "green"}],
            [{"kind": "Ledger"}, {"kind": "Journal", "source": {"system": "books"}}],
            [{"kind": "Ledger", "also_called": "one name"}],
        ):
            path = self.write("bad.json", bad)
            p = self.run_tool("ontology", self.d, "propose", "--from", path, "--by", SEAT, ok=1)
            self.assertIn("error:", p.stderr + p.stdout, bad)
            self.assertEqual(self.onto(), before, bad)
        path = self.write("kinds.json", [{"kind": "Ledger"}])
        self.run_tool("ontology", self.d, "propose", "--from", path, "--kind", "Other", "--by", SEAT, ok=1)
        self.run_tool("ontology", self.d, "approve", "--from", path, "--by", OWNER, ok=1)
        self.assertEqual(self.onto(), before)


class Adapter(Ontology):
    def test_import_proposes_one_kind_for_each_term_and_approves_none(self):
        self.init()
        out = self.adapter("import", self.d, "--model", EXAMPLE, "--by", SEAT, ok=0).stdout
        # Four terms. Two take names the folder already has from its packs, and are left alone.
        self.assertIn("proposed 2 kind(s)", out)
        self.assertIn("None is approved", out)
        self.assertIn("approve --kind KIND --by NAME", out)
        self.assertIn("Client (term term-client)", out)
        self.assertNotIn("source", self.kind("Client"))
        k = self.kind("EngagementLetter")
        self.assertEqual(k["status"], "proposed")
        self.assertEqual(k["proposed_by"], SEAT)
        self.assertEqual(k["also_called"], ["engagement letter"])
        self.assertTrue(k["description"].startswith("The signed agreement"))
        self.assertEqual(k["source"]["system"], "auto-ontology")
        self.assertEqual(k["source"]["id"], "term-letter")
        self.assertEqual(k["source"]["tables"], ["practice.books.engagement_letters"])
        self.assertRegex(k["source"]["hash"], r"^[0-9a-f]{64}$")
        self.assertEqual(self.kind("VATReturn")["source"]["tables"], ["practice.books.vat_returns"])
        self.assertFalse([k for k in self.onto()["kinds"] if k["status"] == "approved"])
        self.run_tool("validate", self.d, ok=0)
        self.run_tool("verify", self.d, ok=0)
        self.run_tool("ontology", self.d, "approve", "--kind", "VATReturn", "--by", OWNER, ok=0)
        self.assertEqual(self.kind("VATReturn")["status"], "approved")
        self.assertEqual(self.kind("VATReturn")["source"]["id"], "term-return")

    def test_a_second_import_skips_what_is_unchanged(self):
        self.init()
        self.adapter("import", self.d, "--model", EXAMPLE, "--by", SEAT, ok=0)
        before, entries = self.onto(), len(self.record())
        out = self.adapter("import", self.d, "--model", EXAMPLE, "--by", SEAT, ok=0).stdout
        self.assertIn("proposed 0 kind(s)", out)
        self.assertIn("skipped 2 imported before and unchanged", out)
        self.assertEqual(self.onto(), before)
        self.assertEqual(len(self.record()), entries)
        # The same terms under new table and column ids, as a rebuilt catalog gives them, still match.
        doc = self.example()
        text = json.dumps(doc).replace('"tb-', '"table-').replace('"c-', '"column-')
        out = self.adapter(
            "import", self.d, "--model", self.write("rekeyed.json", text), "--by", SEAT, ok=0
        ).stdout
        self.assertIn("skipped 2 imported before and unchanged", out)

    def test_a_term_changed_at_the_source_is_reported_and_not_overwritten(self):
        self.init()
        self.adapter("import", self.d, "--model", EXAMPLE, "--by", SEAT, ok=0)
        self.run_tool("ontology", self.d, "approve", "--kind", "EngagementLetter", "--by", OWNER, ok=0)
        before = self.onto()
        doc = self.example()
        term = next(t for t in doc["semantic_layer"]["terms"] if t["id"] == "term-letter")
        term["description"] = "Any letter sent to a client."
        out = self.adapter(
            "import", self.d, "--model", self.write("later.json", doc), "--by", SEAT, ok=0
        ).stdout
        self.assertIn("changed at the source since the import, and left as they are in the folder (1)", out)
        self.assertIn("EngagementLetter: description", out)
        self.assertIn("proposed 0 kind(s)", out)
        self.assertEqual(self.onto(), before)
        # A changed attribute moves the hash as well, and a renamed term is followed by its id.
        doc = self.example()
        term = next(t for t in doc["semantic_layer"]["terms"] if t["id"] == "term-return")
        term["columns_attributes"][0]["description"] = "The date the return was filed."
        term["name"] = "tax return"
        out = self.adapter("drift", self.d, "--model", self.write("later.json", doc), ok=0).stdout
        self.assertIn("VATReturn: name (now TaxReturn)", out)
        self.assertEqual(self.onto(), before)

    def test_drift_reports_added_changed_and_removed_and_changes_nothing(self):
        self.init()
        self.adapter("import", self.d, "--model", EXAMPLE, "--by", SEAT, ok=0)
        out = self.adapter("drift", self.d, "--model", EXAMPLE, ok=0).stdout
        self.assertIn("2 term(s) match what was imported", out)
        self.assertNotIn("added at the source", out)
        before, entries = self.onto(), len(self.record())
        doc = copy.deepcopy(self.example())
        terms = doc["semantic_layer"]["terms"]
        next(t for t in terms if t["id"] == "term-letter")["represents"] = ["tb-letters", "tb-clients"]
        terms[:] = [t for t in terms if t["id"] != "term-return"]
        terms.append({"id": "term-payroll", "name": "payroll_run", "description": "One month's pay."})
        out = self.adapter("drift", self.d, "--model", self.write("later.json", doc), ok=0).stdout
        self.assertIn("added at the source and not yet proposed (1)", out)
        self.assertIn("PayrollRun (term term-payroll)", out)
        self.assertIn("EngagementLetter: tables", out)
        self.assertIn("removed at the source, and left as they are in the folder (1)", out)
        self.assertIn("VATReturn (proposed)", out)
        self.assertIn("Nothing was changed", out)
        self.assertEqual(self.onto(), before)
        self.assertEqual(len(self.record()), entries)

    def test_a_file_that_is_not_an_export_is_refused_in_one_sentence(self):
        self.init()
        before = self.onto()
        for bad in ({"kinds": []}, {"semantic_layer": {"terms": [{"name": "no id"}]}}):
            p = self.adapter("import", self.d, "--model", self.write("bad.json", bad), "--by", SEAT, ok=1)
            self.assertTrue(p.stderr.startswith("error: "), p.stderr)
            self.assertEqual(len(p.stderr.strip().splitlines()), 1)
        self.assertEqual(self.onto(), before)

    def test_yaml_without_the_library_fails_with_one_plain_sentence(self):
        self.init()
        before = self.onto()
        blocked = os.path.join(self.tmp, "blocked")
        os.makedirs(blocked)
        with open(os.path.join(blocked, "yaml.py"), "w") as f:
            f.write('raise ImportError("PyYAML is not installed")\n')
        path = self.write("export.yaml", YAML_EXPORT)
        p = self.adapter("import", self.d, "--model", path, "--by", SEAT, ok=1, env={"PYTHONPATH": blocked})
        self.assertEqual(len(p.stderr.strip().splitlines()), 1, p.stderr)
        self.assertIn("PyYAML", p.stderr)
        self.assertIn("pip install pyyaml", p.stderr)
        self.assertIn("convert the export to JSON", p.stderr)
        self.assertNotIn("Traceback", p.stderr)
        self.assertEqual(self.onto(), before)
        # The same machine reads JSON, which needs nothing outside the standard library.
        self.adapter("drift", self.d, "--model", EXAMPLE, ok=0, env={"PYTHONPATH": blocked})

    def test_yaml_is_read_where_the_library_is_installed(self):
        try:
            import yaml  # noqa: F401
        except ImportError:
            self.skipTest("PyYAML is not installed")
        self.init()
        path = self.write("export.yaml", YAML_EXPORT)
        self.adapter("import", self.d, "--model", path, "--by", SEAT, ok=0)
        k = self.kind("PayrollRun")
        self.assertEqual(k["status"], "proposed")
        self.assertEqual(k["source"]["tables"], ["practice.books.payroll_runs"])


if __name__ == "__main__":
    unittest.main()
