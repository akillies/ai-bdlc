# SPDX-License-Identifier: Apache-2.0
"""What a person declares reaches the gate's answer. A seat's `may_never` list, the closed locations and
the seat's workspace in the boundaries, a money category, the kinds the ontology marks as personal data,
and an action about a person each change what the gate says, and each refusal names its declaration.
The hook is driven with tool calls on standard input, as a harness sends them.

Run: python3 -m unittest discover kit/tests
"""

import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_bdlc import CAT, HOOK, KIT, OWNER, SEAT, Base, bdlc_load  # noqa: E402

sys.path.insert(0, KIT)
import core as bdlc  # noqa: E402

WS = f"workspace/{SEAT}"


class Declared(Base):
    def setUp(self):
        super().setUp()
        self.env = {"BDLC_DESK_CONFIG": os.path.join(self.tmp, "desk.json")}
        self.out = os.path.join(self.tmp, "out")
        self.map = os.path.join(self.out, SEAT + ".hook-map.json")

    def seat(self, fn):
        self.edit(f"seats/{SEAT}.json", fn)

    def harness(self, *more, cwd=None, env=None, ok=0):
        args = [sys.executable, os.path.join(KIT, "bdlc.py"), "harness", *more]
        run_env = dict(os.environ, BDLC_TEST="1", BDLC_NOW=self.clock.isoformat(), **self.env, **(env or {}))
        if not (env or {}).get("BDLC_ANCHOR"):
            run_env.pop("BDLC_ANCHOR", None)
        p = subprocess.run(args, capture_output=True, text=True, env=run_env, cwd=cwd)
        self.assertEqual(p.returncode, ok, p.stdout + p.stderr)
        return p

    def write_map(self):
        return self.harness(self.d, "--seat", SEAT, "--out", self.out)

    def hook(self, tool, tool_input, env=None, raw=None):
        run_env = dict(
            os.environ,
            BDLC_TEST="1",
            BDLC_NOW=self.clock.isoformat(),
            BDLC_DIR=self.d,
            BDLC_SEAT=SEAT,
            BDLC_HOOK_MAP=self.map,
        )
        run_env.update(env or {})
        self.tick()
        text = raw if raw is not None else json.dumps({"tool_name": tool, "tool_input": tool_input})
        return subprocess.run([sys.executable, HOOK], input=text, capture_output=True, text=True, env=run_env)

    def gates(self):
        return [e for e in bdlc.read_record(self.d) if e["type"] == "gate"]

    def name_write(self, action="draft-" + CAT):
        """Give one draft action of the catalogue the built-in tool that writes files."""
        self.edit(
            f"actions/{SEAT}.json",
            lambda c: [x.update(tool="Write", in_coverage=True) for x in c["actions"] if x["name"] == action],
        )

    # 1. may_never

    def test_a_may_never_entry_refuses_the_action_kind_or_tool_it_names(self):
        self.init()
        self.seat(lambda s: s["may_never"].append("Send Invoice Reminders"))
        for asked in ("send-invoice-reminders", "send_invoice_reminders", "SEND invoice reminders"):
            self.tick()
            code, out = self.gate(action=asked.replace(" ", "_"), reach="internal", stakes=1)
            self.assertEqual((code, out["decision"]), (3, "deny"), asked)
            self.assertIn("may never 'Send Invoice Reminders'", out["reasons"][0])
            self.assertIn("may_never", out["reasons"][0])
        # Through the catalogue, by the action's name, and by the tool its action names.
        p = self.run_tool("act", self.d, "--seat", SEAT, "--action", "send-invoice-reminders", "--args", "{}")
        self.assertEqual(json.loads(p.stdout)["decision"], "deny")
        self.seat(lambda s: s["may_never"].append("post_ledger"))
        self.edit(
            f"actions/{SEAT}.json",
            lambda c: c["actions"][0].update(tool="mcp__books__post_ledger"),
        )
        name = bdlc_load(os.path.join(self.d, "actions", SEAT + ".json"))["actions"][0]["name"]
        p = self.run_tool("act", self.d, "--seat", SEAT, "--action", name, "--args", "{}")
        self.assertIn("may never 'post_ledger'", json.loads(p.stdout)["reasons"][0])
        # A kind no level permits is still for a person to do, and the declaration is named with it.
        self.tick()
        code, out = self.gate(kind="payment", reach="internal", stakes=1)
        self.assertEqual(out["decision"], "person_does")
        self.assertTrue(any("may_never" in r for r in out["reasons"]))
        # An unrelated action is answered as before.
        self.tick()
        self.assertEqual(self.gate(action="draft_note", reach="internal", stakes=1)[1]["decision"], "shadow")

    def test_validate_says_which_may_never_entries_the_gate_cannot_test(self):
        self.init()
        self.assertNotIn("notice:", self.run_tool("validate", self.d, ok=0).stdout)  # the kinds are tested
        self.seat(lambda s: s["may_never"].extend(["be rude to clients", "send-invoice-reminders"]))
        out = self.run_tool("validate", self.d, ok=0).stdout
        self.assertIn("may_never 'be rude to clients' names no action", out)
        self.assertIn("not tested by the gate", out)
        self.assertNotIn("may_never 'send-invoice-reminders'", out)

    # 2. Closed locations and the workspace

    def test_the_hook_finds_every_path_and_refuses_closed_ones(self):
        self.init()
        self.edit("BOUNDARIES.json", lambda b: b["closed"].append("roles/payroll"))
        self.write_map()
        nested = {"file_path": f"{WS}/a.md", "edits": [{"file_path": "evaluations/x.json", "old": "a"}]}
        for tool, tin in (
            ("Write", nested),
            ("Read", {"file_path": f"{WS}/../../evaluations/{CAT}.json"}),
            ("Read", {"file_path": "ROLES/Payroll/a.json"}),
            ("mcp__drive__copy", {"options": {"destination": {"path": "roles/payroll/x"}}}),
            ("Bash", {"command": "cat evaluations/invoice-reminders.json"}),
            ("Bash", {"command": "tool --out=roles/payroll/out.csv"}),
        ):
            p = self.hook(tool, tin)
            self.assertEqual(p.returncode, 2, tin)
            self.assertIn("closed to every seat", p.stderr, tin)
        # A link inside the workspace that points into a closed location is followed before comparing.
        os.makedirs(os.path.join(self.d, WS), exist_ok=True)
        os.symlink(os.path.join(self.d, "evaluations"), os.path.join(self.d, WS, "peek"))
        p = self.hook("Read", {"file_path": f"{WS}/peek/{CAT}.json"})
        self.assertIn("closed to every seat", p.stderr)
        self.assertEqual(self.hook("Bash", {"command": "echo 'unclosed"}).returncode, 2)
        self.assertEqual(self.gates(), [])  # refused at the hook, before any rule or gate

    def test_the_gate_refuses_a_closed_path_and_a_write_outside_the_workspace(self):
        self.init()
        code, out = self.gate(reach="internal", stakes=1, paths=["evaluations/x.json"])
        self.assertEqual((code, out["decision"]), (3, "deny"))
        self.assertIn("BOUNDARIES.json lists as closed", out["reasons"][0])
        self.tick()
        code, out = self.gate(reach="internal", stakes=1, paths=["seats/x.json"], writes=["seats/x.json"])
        self.assertIn("outside this seat's workspace 'workspace/finance-seat/'", out["reasons"][0])
        self.tick()
        out = self.gate(
            reach="internal", stakes=1, paths=["workspace/sales-seat/x"], writes=["workspace/sales-seat/x"]
        )
        self.assertEqual(out[1]["decision"], "deny")
        self.tick()
        self.assertEqual(self.gate(reach="internal", stakes=1, paths="x")[1]["decision"], "deny")
        self.tick()
        w = f"{WS}/draft.md"
        self.assertEqual(
            self.gate(reach="internal", stakes=1, paths=[w], writes=[w])[1]["decision"], "shadow"
        )

    def test_a_junior_drafts_in_its_workspace_as_freely_as_an_observer(self):
        """At the hook, a Level 0 seat's write in its own workspace was let through as shadow output and a
        Level 1 seat's was held for approval. A draft in the seat's own workspace acts on nothing, at
        either level, so both are let through, and the catalogue's figures still apply."""
        self.init()
        self.name_write()
        self.write_map()
        draft = {"file_path": f"{WS}/reminder.md", "content": "Dear client"}
        self.assertEqual(self.hook("Write", draft).returncode, 0)  # Level 0: shadow output
        self.assertEqual(self.gates()[-1]["decision"], "shadow")
        outside = self.hook("Write", {"file_path": "WORKING-KNOWLEDGE.md", "content": "x"})
        self.assertEqual(outside.returncode, 2)
        self.assertIn("outside this seat's workspace", outside.stderr)
        self.to_junior_here()
        self.name_write()
        self.write_map()
        self.assertEqual(self.hook("Write", dict(draft, content="Dear client, again")).returncode, 0)
        g = self.gates()[-1]
        self.assertEqual((g["decision"], g["request"]["writes"]), ("allow", [f"{WS}/reminder.md"]))
        self.assertTrue(any("draft written in the seat's own workspace" in r for r in g["reasons"]))
        # The catalogue still decides the stakes: a draft action a person rates higher waits for them.
        self.edit(
            f"actions/{SEAT}.json", lambda c: [x.update(stakes=5) for x in c["actions"] if x.get("tool")]
        )
        self.write_map()
        self.assertEqual(self.hook("Write", dict(draft, content="third")).returncode, 2)
        # A shell command that writes in the workspace is not a draft: it can do more than write.
        self.assertFalse(
            bdlc.drafting(self.d, SEAT, {"action": "Bash", "paths": [f"{WS}/a"], "writes": [f"{WS}/a"]})
        )

    def to_junior_here(self):
        import shutil

        shutil.rmtree(self.d)
        self.to_junior()

    # 3. The generated map and the built-in file tools

    def test_a_seat_on_a_harness_reads_its_own_files_and_nothing_closed(self):
        self.init()
        self.run_tool("entry", self.d, "--seat", SEAT, ok=0)
        p = self.write_map()
        self.assertIn('"tool": "Write"', p.stdout)  # the note says how to let it write
        for path in (f"entry/{SEAT}.md", "MAP.md", "BOUNDARIES.json", "COMPASS.json", "PRIORITIES.json",
                     "WORKING-KNOWLEDGE.md", "roles/finance.json", f"{WS}/notes.md"):  # fmt: skip
            self.assertEqual(self.hook("Read", {"file_path": path}).returncode, 0, path)
        for path in ("entry/sales-seat.md", "roles/sales.json", "seats/finance-seat.json", "/etc/hosts"):
            self.assertEqual(self.hook("Read", {"file_path": path}).returncode, 2, path)
        self.assertIn("no rule covers", self.hook("Write", {"file_path": f"{WS}/a.md"}).stderr)
        self.assertEqual(self.hook("WebFetch", {"url": "https://example.test"}).returncode, 2)
        self.assertEqual(self.gates(), [])

    def test_a_write_tool_named_by_an_action_goes_to_the_gate_as_that_action(self):
        self.init()
        self.name_write()
        self.write_map()
        rule = next(r for r in bdlc_load(self.map)["rules"] if r.get("action"))
        self.assertEqual((rule["tool"], rule["action"], rule["path_prefix"]), ("Write", "draft-" + CAT, WS))
        self.assertEqual(self.hook("Write", {"file_path": f"{WS}/a.md", "content": "x"}).returncode, 0)
        g = self.gates()[-1]
        self.assertEqual((g["request"]["action"], g["request"]["category"]), ("draft-" + CAT, CAT))
        self.assertEqual(g["origin"], "hook")
        self.assertEqual(self.hook("Edit", {"file_path": f"{WS}/a.md"}).returncode, 2)  # no action names it

    # 4. What `harness` writes

    def test_harness_writes_the_absolute_folder_the_anchor_and_the_server_it_skips(self):
        self.init()
        here = os.path.dirname(self.d)
        p = self.harness(os.path.basename(self.d), "--seat", SEAT, cwd=here)
        files = json.loads(p.stdout)
        server = files["mcp"]["mcpServers"]["bdlc"]
        self.assertEqual(server["args"][server["args"].index("--dir") + 1], os.path.realpath(self.d))
        self.assertNotIn("env", server)
        self.assertTrue(any("No anchor is set" in n for n in files["notes"]))
        anchor = os.path.join(self.tmp, "anchor")
        files = json.loads(self.harness(self.d, "--seat", SEAT, env={"BDLC_ANCHOR": anchor}).stdout)
        self.assertEqual(files["mcp"]["mcpServers"]["bdlc"]["env"], {"BDLC_ANCHOR": anchor})
        self.assertNotIn("/path/outside", json.dumps(files))
        # The map skips exactly the server the configuration names, and the examples say the same.
        (name,) = [n for n in files["mcp"]["mcpServers"]]
        self.assertEqual(files["hooks"]["rules"][0], {"tool": f"mcp__{name}__.*", "skip": True})
        example = bdlc_load(os.path.join(KIT, "adapters", "mcp", "seat.mcp.example.json"))
        hand = bdlc_load(os.path.join(KIT, "adapters", "claude-code", "hook-map.example.json"))
        self.assertEqual(list(example["mcpServers"]), [name])
        self.assertEqual(hand["rules"][0], {"tool": f"mcp__{name}__.*", "skip": True})

    def test_harness_names_a_register_entry_that_reaches_no_server(self):
        self.init()
        self.run_tool(
            "owns", self.d, "add", "--kind=system", "--id=acct", "--name=Accounts", f"--owner={OWNER}",
            "--touches=Sends reminders.", "--outside=yes", f"--seat={SEAT}", f"--by={OWNER}", ok=0,
        )  # fmt: skip
        self.edit(f"actions/{SEAT}.json", lambda c: c["actions"][0].update(tool="mcp__acct__send"))
        out = self.write_map().stdout
        self.assertIn("The register entry 'acct' names this seat", out)
        self.assertIn("--id=mcp-acct", out)
        self.assertIn(f"--seat={SEAT}", out)

    def test_the_hook_says_what_to_set_when_it_is_started_wrongly(self):
        self.init()
        self.write_map()
        p = self.hook("", {}, raw="[]")
        self.assertEqual(p.returncode, 2)
        self.assertIn("expects a JSON object with tool_name and tool_input", p.stderr)
        self.assertNotIn("Error", p.stderr)
        p = self.hook("Read", {"file_path": "MAP.md"}, env={"BDLC_SEAT": ""})
        self.assertIn("BDLC_SEAT is not set to a seat of this folder", p.stderr)
        p = self.hook("Read", {"file_path": "MAP.md"}, raw="not json")
        self.assertIn("not JSON", p.stderr)
        self.name_write()
        self.write_map()
        p = self.hook(
            "Write", {"file_path": f"{WS}/a.md"}, env={"BDLC_ANCHOR": os.path.join(self.tmp, "none")}
        )
        self.assertEqual(p.returncode, 2)
        self.assertIn("bdlc.py anchor <folder> --by NAME", p.stderr)

    # 5 to 7. Money, personal data and an action about a person

    def test_money_personal_data_and_a_decision_about_a_person_change_the_answer(self):
        self.init()
        gate_module = sys.modules["core.gate"]
        seat = bdlc_load(os.path.join(self.d, "seats", SEAT + ".json"))
        self.assertTrue(seat["categories"][CAT]["money"])
        real = gate_module.admit
        try:  # a Senior seat, without the months of evidence it takes to make one
            gate_module.admit = lambda d, req, stopped=(): (None, (seat, bdlc.read_record(d), 2))
            ask = {"seat": SEAT, "category": CAT, "reach": "internal", "reversible": True, "stakes": 2,
                   "in_coverage": True}  # fmt: skip
            os.environ.update(BDLC_TEST="1", BDLC_NOW=self.clock.isoformat())
            decision, reasons, _ = bdlc.decide(self.d, ask)
            self.assertEqual(decision, "needs_approval")
            self.assertIn("marks the category 'invoice-reminders' as money", reasons[-1])
            self.assertEqual(bdlc.decide(self.d, dict(ask, moves_money=False))[0], "allow")
            self.assertEqual(bdlc.decide(self.d, dict(ask, moves_money=True))[0], "needs_approval")
            about = dict(ask, moves_money=False, subject_effect="about_a_person")
            self.assertEqual(bdlc.decide(self.d, about)[0], "person_leads")
            self.assertEqual(bdlc.decide(self.d, dict(about, subject_effect="none"))[0], "allow")
            self.assertEqual(
                bdlc.decide(self.d, dict(ask, moves_money=False, standing="commitment"))[0], "person_does"
            )
            self.assertEqual(
                bdlc.decide(self.d, dict(ask, moves_money=False, standing="proposal"))[0], "allow"
            )
        finally:
            gate_module.admit = real
            os.environ.pop("BDLC_NOW", None)

    def test_a_kind_marked_as_personal_data_is_named_by_reference_only(self):
        self.init()
        before = len(bdlc.read_record(self.d))
        code, out = self.gate(
            reach="internal", stakes=1, data_class="Client", summary="write to ann@acme.test"
        )
        self.assertEqual((code, out["decision"]), (3, "deny"))
        self.assertIn("ONTOLOGY.json marks the kind 'Client'", out["reasons"][0])
        self.assertEqual(len(bdlc.read_record(self.d)), before)  # refused before it is written
        self.tick()
        self.assertEqual(
            self.gate(reach="internal", stakes=1, data_class="Client", summary="client c-17")[0], 2
        )
        # A kind a seat proposed has no effect until a person approves it.
        self.edit(
            "ONTOLOGY.json",
            lambda o: o["kinds"].append({"kind": "Patient", "status": "proposed", "personal_data": True}),
        )
        self.tick()
        code, out = self.gate(reach="internal", stakes=1, data_class="Patient", summary="ann@acme.test")
        self.assertEqual(out["decision"], "shadow")
        self.edit("ONTOLOGY.json", lambda o: o["kinds"][-1].update(status="approved"))
        self.tick()
        code, out = self.gate(reach="internal", stakes=1, kind="patient", summary="ann@acme.test")
        self.assertEqual(out["decision"], "deny")
