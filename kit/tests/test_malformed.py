# SPDX-License-Identifier: Apache-2.0
"""Files in the wrong form, or not there at all. A link to nothing is read the cautious way, as an empty or
malformed file is. One file in a form the kit cannot use never hides the rest of what `validate` finds. A
repeated acknowledgement writes nothing. The AI-SDLC adapter reads only front matter that is closed. A
catalogue name with an invisible character is reported.

Run: python3 -m unittest discover kit/tests
"""

import io
import json
import os
import shutil
import subprocess
import sys
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_sdlc_fit as sdlc  # noqa: E402
from test_bdlc import KIT, OWNER, SEAT, Base  # noqa: E402

CAT_FILE = os.path.join("actions", SEAT + ".json")


class Malformed(Base):
    def setUp(self):
        super().setUp()
        self.init()

    def path(self, rel):
        return os.path.join(self.d, rel)

    def dangle(self, rel):
        os.remove(self.path(rel))
        os.symlink(os.path.join(self.tmp, "nothing-here"), self.path(rel))

    def wiring(self):
        p = self.run_tool("wiring", self.d, "--json")
        self.assertNotIn("Traceback", p.stderr)
        return json.loads(p.stdout)

    def validate(self):
        p = self.run_tool("validate", self.d)
        self.assertNotIn("could not finish", p.stdout + p.stderr)
        return p

    def test_no_nesting_of_brackets_is_more_than_a_refusal_with_a_message(self):
        """Whatever the depth of the JSON a command, the gate or the seat's server is given, the answer is an
        ordinary refusal in the form that command answers in, never a fault, and nothing is recorded."""
        import bdlc_mcp

        action = self.actions()[0]["name"]
        path = os.path.join(self.d, "record", "decisions.jsonl")
        proposed = os.path.join(self.tmp, "deep.json")
        with open(path) as f:
            before = f.read()
        for n in (101, 400, 990, 3000, 50000):
            for deep in ("[" * n + "]" * n, '{"a":' * n + "1" + "}" * n, "[" * n):
                asked = f'{{"seat": "{SEAT}", "category": "x", "detail": {deep}}}'
                act = ("act", self.d, "--seat", SEAT, "--args", deep)
                with open(proposed, "w") as f:
                    f.write(deep)
                for args, stdin in (
                    ((*act, "--action", action), None),
                    ((*act, "--tool", "mcp__x__y"), None),
                    (("gate", self.d, "--request", asked), None),
                    (("gate", self.d), asked),
                ):
                    if deep.endswith("[") and "--action" in args:
                        continue  # text that is not JSON is taken from a seat as it stands
                    p = self.told(args, stdin)
                    self.assertEqual(p.returncode, 3, p.stderr[-500:])
                    got = json.loads(p.stdout)
                    self.assertEqual(got["decision"], "deny")
                    self.assertTrue(got["reasons"][0])
                for args in (
                    ("done", self.d, "--seat", SEAT, "--tool", "t", "--outcome", "ok", "--args", deep),
                    ("rehearse", self.d, "--seat", SEAT, "--request", proposed),
                    ("put", self.d, "policy", "--by", OWNER, "--file", proposed),
                    ("replay", self.d, "--replace", "policy.json=" + proposed),
                ):
                    p = self.told(args)
                    self.assertEqual(p.returncode, 1)
                    self.assertTrue(p.stderr.startswith("error: "), p.stderr[-500:])
                    self.assertNotIn("could not finish", p.stderr)
                out = io.StringIO()
                line = f'{{"jsonrpc": "2.0", "id": 1, "method": "ping", "params": {deep}}}\n'
                bdlc_mcp.serve(bdlc_mcp.Kit(self.d, seat=SEAT), io.StringIO(line), out)
                self.assertEqual(json.loads(out.getvalue())["error"]["code"], -32700)
        with open(path) as f:
            self.assertEqual(f.read(), before)

    def entries(self):
        with open(os.path.join(self.d, "record", "decisions.jsonl")) as f:
            return sum(1 for _ in f)

    def test_the_hook_and_the_adapters_read_no_deeper_than_the_gate(self):
        """Every reader of JSON the kit did not write refuses what the gate refuses, with a message: the hook
        under a rule written by hand, each adapter that takes a file, and `reconcile`."""
        adapters = os.path.join(KIT, "adapters")
        rule = {"tool": "Mail", "category": "invoice-reminders", "reach": "internal", "stakes": 2}
        with open(self.path("hook-map.json"), "w") as f:
            json.dump({"rules": [rule]}, f)
        env = dict(os.environ, BDLC_DIR=self.d, BDLC_SEAT=SEAT)
        taken = os.path.join(self.tmp, "taken.json")
        n = self.entries()
        for depth, refused in ((90, False), (101, True), (5000, True), (100000, True)):
            deep = "[" * depth + "]" * depth
            call = f'{{"tool_name": "Mail", "tool_input": {{"x": {deep}}}}}'
            hook = [sys.executable, os.path.join(adapters, "claude-code", "gate-hook.py")]
            p = subprocess.run(hook, input=call, capture_output=True, text=True, env=env)
            self.assertEqual(p.returncode, 2)
            self.assertEqual("could not be read" in p.stderr, refused, p.stderr)
            if not refused:
                n = self.entries()  # it reached the gate
                continue
            with open(taken, "w") as f:
                f.write(deep)
            for args in (
                ("auto-ontology/bdlc_ontology.py", "import", self.d, "--model", taken, "--by", OWNER),
                ("auto-ontology/bdlc_ontology.py", "drift", self.d, "--model", taken),
                ("ai-sdlc/bdlc_sdlc.py", "audit-verify", taken),
            ):
                p = subprocess.run(
                    [sys.executable, os.path.join(adapters, args[0]), *args[1:]],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(p.returncode, 1, p.stderr)
                self.assertNotIn("Traceback", p.stderr)
                self.assertIn("nested too deeply", p.stderr)
            self.assertEqual(self.entries(), n)

    def actions(self):
        with open(self.path(CAT_FILE)) as f:
            return json.load(f)["actions"]

    def told(self, args, stdin=None):
        """The command in this process, with its standard input where it reads one. A fault it does not catch
        fails the test, as it would end a process."""
        with mock.patch.object(sys, "stdin", io.StringIO(stdin or "")):
            return self.inproc(*args)

    def test_a_link_to_nothing_where_the_ontology_belongs_is_reported_and_read_with_caution(self):
        self.dangle("ONTOLOGY.json")
        p = self.validate()
        self.assertEqual(p.returncode, 1, p.stdout)
        self.assertIn("ONTOLOGY.json", p.stdout)
        self.assertTrue(any(f["file"] == "ONTOLOGY.json" for f in self.wiring()["faults"]))
        code, got = self.gate(
            data_class="client-notes", summary="note for the file", contact="jane@acme.test"
        )
        self.assertEqual(got["decision"], "deny", got)

    def test_a_link_to_nothing_where_a_catalogue_belongs_is_a_fault_for_the_gate(self):
        self.dangle(CAT_FILE)
        p = self.validate()
        self.assertEqual(p.returncode, 1, p.stdout)
        self.assertIn(CAT_FILE.replace(os.sep, "/"), p.stdout.replace(os.sep, "/"))
        self.assertTrue(any(f["file"].endswith(SEAT + ".json") for f in self.wiring()["faults"]))
        from_gate = self.gate(action="draft-weekly-review-prep")[1]
        self.assertNotEqual(from_gate["decision"], "allow", from_gate)

    def test_a_link_to_nothing_for_a_seat_or_the_boundaries_or_the_policy_is_reported(self):
        for rel in (os.path.join("seats", SEAT + ".json"), "BOUNDARIES.json", "policy.json"):
            with self.subTest(rel=rel):
                keep = self.path(rel) + ".kept"
                os.rename(self.path(rel), keep)
                os.symlink(os.path.join(self.tmp, "nothing-here"), self.path(rel))
                try:
                    p = self.run_tool("validate", self.d)
                    self.assertNotIn("Traceback", p.stderr)
                    self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
                    w = self.run_tool("wiring", self.d, "--json")
                    self.assertNotIn("Traceback", w.stderr)
                    self.assertTrue(any(f["file"] == rel for f in json.loads(w.stdout)["faults"]), w.stdout)
                finally:
                    os.remove(self.path(rel))
                    os.rename(keep, self.path(rel))

    def test_a_hook_map_that_is_a_link_to_nothing_is_refused_by_the_hook(self):
        out = os.path.join(self.tmp, "map.json")
        os.symlink(os.path.join(self.tmp, "nothing-here"), out)
        env = dict(os.environ, BDLC_TEST="1", BDLC_DIR=self.d, BDLC_SEAT=SEAT, BDLC_HOOK_MAP=out)
        hook = os.path.join(KIT, "adapters", "claude-code", "gate-hook.py")
        p = subprocess.run([sys.executable, hook], input="{}", capture_output=True, text=True, env=env)
        self.assertNotIn("Traceback", p.stderr)
        self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
        self.assertIn("Refused", p.stderr)

    def catalogue(self, fn):
        self.edit(CAT_FILE, fn)

    def test_a_catalogue_in_the_wrong_shape_does_not_stop_the_report(self):
        shapes = {
            "actions as an object": lambda c: c.update(actions={}),
            "actions as a string": lambda c: c.update(actions="send"),
            "actions as a number": lambda c: c.update(actions=3),
            "actions as null": lambda c: c.update(actions=None),
            "an entry with no name": lambda c: c["actions"][0].pop("name"),
            "a numeric name": lambda c: c["actions"][0].update(name=5),
        }
        for what, fn in shapes.items():
            with self.subTest(what):
                self.restore()
                self.catalogue(fn)
                with open(self.path("PRIORITIES.json"), "w") as f:
                    f.write("{")
                for cmd in ("validate", "wiring"):
                    p = self.run_tool(cmd, self.d)
                    self.assertNotIn("could not finish", p.stdout + p.stderr, p.stderr)
                    self.assertNotIn("Traceback", p.stderr)
                p = self.run_tool("validate", self.d)
                self.assertIn("PRIORITIES.json", p.stdout)  # the rest of the report goes on
                self.assertIn(SEAT + ".json", p.stdout)

    def restore(self):
        """Put the priorities and the catalogue back, for the next case."""
        fresh = os.path.join(self.tmp, "fresh")
        if not os.path.exists(fresh):
            self.run_tool(
                "init",
                fresh,
                "--name",
                "Test Co",
                "--domain",
                "professional-services",
                "--owner",
                OWNER,
                ok=0,
            )
        for rel in ("PRIORITIES.json", CAT_FILE):
            shutil.copy(os.path.join(fresh, rel), self.path(rel))

    def test_an_ontology_whose_kinds_is_null_is_one_line_and_the_report_goes_on(self):
        self.edit("ONTOLOGY.json", lambda o: o.update(kinds=None))
        with open(self.path("PRIORITIES.json"), "w") as f:
            f.write("{")
        p = self.validate()
        self.assertIn("ONTOLOGY.json", p.stdout)
        self.assertIn("PRIORITIES.json", p.stdout)

    def test_a_catalogue_that_is_a_folder_is_one_line_and_the_report_goes_on(self):
        os.remove(self.path(CAT_FILE))
        os.mkdir(self.path(CAT_FILE))
        with open(self.path("PRIORITIES.json"), "w") as f:
            f.write("{")
        p = self.validate()
        self.assertIn(SEAT + ".json", p.stdout)
        self.assertIn("PRIORITIES.json", p.stdout)
        a = self.run_tool("act", self.d, "--help")  # the command exists; a folder there is not a crash
        self.assertEqual(a.returncode, 0)
        self.assertNotIn("Traceback", self.run_tool("wiring", self.d).stderr)

    def test_a_catalogue_name_with_an_invisible_character_is_reported(self):
        for what, name in (
            ("a zero-width mark", "draft\u200b-weekly"),
            ("a non-breaking space", "draft\u00a0x"),
        ):
            with self.subTest(what):
                self.catalogue(
                    lambda c, name=name: c.update(
                        actions=[c["actions"][0], {**c["actions"][0], "name": name}]
                    )
                )
                p = self.validate()
                self.assertEqual(p.returncode, 1, p.stdout)
                self.assertIn("non-printing", p.stdout)
                faults = self.wiring()["faults"]
                self.assertTrue(any("non-printing" in f["message"] for f in faults), faults)
                self.restore()


class Repeated(Base):
    def record(self):
        with open(os.path.join(self.d, "record", "decisions.jsonl")) as f:
            return [json.loads(x) for x in f.read().splitlines() if x.strip()]

    def test_a_second_acknowledgement_by_the_same_person_writes_nothing(self):
        self.init()
        self.gate(category="no-such-category")  # a request outside the seat's work is a violation
        flag = next(e["id"] for e in self.record() if e["type"] == "violation")
        self.run_tool("ack", self.d, "--id", flag, "--by", OWNER, ok=0)
        before = len(self.record())
        p = self.run_tool("ack", self.d, "--id", flag, "--by", OWNER, ok=1)
        self.assertIn("already acknowledged", p.stderr)
        self.assertEqual(len(self.record()), before)


class Front(sdlc.Fit):
    def refused(self, path):
        p = self.adapter("status", self.d, "--task", path, "--by", OWNER, ok=1)
        self.assertNotIn("Traceback", p.stderr)
        return p.stderr

    def count(self):
        with open(os.path.join(self.d, "record", "decisions.jsonl")) as f:
            return len([x for x in f.read().splitlines() if '"from_engineering"' in x])

    def test_front_matter_that_is_never_closed_is_refused_even_with_a_rule_in_the_body(self):
        path, text, _ = self.task(constraints=1)
        head, _, body = text.partition("\n---\n")
        for what, doc in (
            ("a dashed line with text", head + "\n--- not a closing line\n" + body),
            ("a longer dashed line", head + "\n-----\n" + body),
            ("no closing line", head + "\n" + body.replace("\n---", "\n- - -")),
        ):
            with self.subTest(what):
                with open(path, "w") as f:
                    f.write(doc)
                before = self.count()
                self.assertIn("closed front matter", self.refused(path))
                self.assertEqual(self.count(), before)

    def test_a_file_with_windows_line_endings_is_read_as_it_would_be_without_them(self):
        path, text, _ = self.task(constraints=1)
        with open(path, "w", newline="") as f:
            f.write(text.replace("\n", "\r\n"))
        self.assertEqual(self.status(path)["status"], "accepted")


if __name__ == "__main__":
    import unittest

    unittest.main()
