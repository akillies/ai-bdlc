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
        self.assertNotIn("may_never 'send-invoice-reminders' names no action", out)  # it matches an action
        self.assertIn(
            "does not match near names. These are close and do not match it: draft-invoice-reminders", out
        )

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
            self.assertEqual(p.returncode, 2, (tin, p.stderr))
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

    # 2b. A closed location is found whatever the argument is called, and in any word of a shell command

    def permissive(self, *rules):
        """A hook map a person wrote by hand: a connector and the shell pass, and anything else has no rule."""
        os.makedirs(self.out, exist_ok=True)
        base = [{"tool": "mcp__x__.*", "skip": True}, {"tool": "Bash", "command": ".*", "skip": True}]
        with open(self.map, "w") as f:
            json.dump({"rules": list(rules) + base}, f)

    def test_a_closed_location_is_refused_in_any_argument_whatever_it_is_called(self):
        self.init()
        self.permissive()
        os.makedirs(os.path.join(self.d, "finance"), exist_ok=True)
        self.edit("BOUNDARIES.json", lambda b: b["closed"].append("finance"))
        hit = os.path.join(self.d, "evaluations", "x.json")
        for tin in (
            {"from": "evaluations/x.json"},
            {"to": "finance/s.txt"},
            {"src": "./finance/../finance/s.txt"},
            {"url": "file://" + hit},
            {"url": "FILE://localhost" + hit},
            {"items": [{"id": "evaluations/x.json"}]},
            {"a": {"b": [{"c": hit}]}},
            {"x": "~/../" + os.path.relpath(hit, os.path.expanduser("~"))},
            {"evaluations/x.json": "value"},
        ):
            p = self.hook("mcp__x__go", tin)
            self.assertEqual(p.returncode, 2, (tin, p.stderr))
            self.assertIn("closed to every seat", p.stderr, tin)
        # A sentence that mentions a closed folder, a long text and a text with line breaks are not paths.
        for tin in (
            {"note": "the evaluations folder is closed to us"},
            {"note": "see finance and evaluations/x.json for the rest"},
            {"body": "evaluations/x.json\n" * 50},
            {"body": "evaluations/" + "a" * 2000},
            {"channel": "general", "n": 3},
        ):
            self.assertEqual(self.hook("mcp__x__go", tin).returncode, 0, tin)
        # The same call through `act` is refused with the closed place named, and nothing is a write.
        self.edit(f"actions/{SEAT}.json", lambda c: c["actions"][0].update(tool="mcp__x__send"))
        p = self.run_tool(
            "act",
            self.d,
            "--seat",
            SEAT,
            "--action",
            "send-" + CAT,
            "--args",
            json.dumps({"from": "finance/s.txt"}),
            ok=3,
        )
        self.assertIn("closed to every seat", p.stdout)
        self.assertNotIn("outside this seat's workspace", p.stdout)

    def test_every_word_of_a_shell_command_is_read_and_a_command_that_cannot_be_read_is_refused(self):
        self.init()
        self.permissive()
        for cmd in (
            "cat evaluations",
            "cd evaluations && cat x.json",
            "cd evaluations; ls",
            "ls -l evaluations",
            "D=evaluations; cat $D/x.json",
            "cat evalu*/x.json",
            "cat eval[u]ations/x.json",
            "cat `echo evaluations`/x",
            "cat $(echo evaluations)/x",
            "bash -c 'cat evaluations'",
            "cat ../../evaluations/x.json",
        ):
            p = self.hook("Bash", {"command": cmd})
            self.assertEqual(p.returncode, 2, cmd)
        self.assertIn("closed to every seat", self.hook("Bash", {"command": "cat evaluations"}).stderr)
        self.assertIn("cannot be read with certainty", self.hook("Bash", {"command": "cat evalu*/x"}).stderr)
        self.assertIn("cannot be read with certainty", self.hook("Bash", {"command": "cd x; ls"}).stderr)
        self.assertEqual(
            self.hook("Bash", {"command": "echo evaluations are due"}).returncode, 2
        )  # a word is a word
        for cmd in ("git status", "ls workspace/" + SEAT):
            self.assertEqual(self.hook("Bash", {"command": cmd}).returncode, 0, cmd)
        # A rule that names exactly one such command lets that command through and no other.
        exact = "cat workspace/" + SEAT + "/*.md"
        self.permissive({"tool": "Bash", "command": __import__("re").escape(exact), "skip": True})
        with open(self.map) as f:
            rules = json.load(f)["rules"]
        rules = [r for r in rules if r.get("command") != ".*"]
        with open(self.map, "w") as f:
            json.dump({"rules": rules}, f)
        self.assertEqual(self.hook("Bash", {"command": exact}).returncode, 0)
        self.assertEqual(self.hook("Bash", {"command": "cat workspace/other/*.md"}).returncode, 2)
        self.assertEqual(self.hook("Bash", {"command": "cat evaluations/*.json"}).returncode, 2)

    def test_the_hook_passes_the_seat_as_the_actor_to_each_call_it_makes(self):
        self.init()
        self.name_write()
        self.write_map()
        shim = os.path.join(self.tmp, "kit-shim.py")
        seen = os.path.join(self.tmp, "actor.txt")
        with open(shim, "w") as f:
            f.write(
                f"import os, sys\nopen({seen!r}, 'a').write(os.environ.get('BDLC_ACTOR', '') + '\\n')\n"
                "print('{}')\nsys.exit(3)\n"
            )
        with open(HOOK) as f:
            hook_src = f.read().replace('KIT = os.path.join(HERE, "..", "..", "bdlc.py")', f"KIT = {shim!r}")
        copy = os.path.join(os.path.dirname(HOOK), "..", "claude-code", "_actor_copy.py")
        with open(copy, "w") as f:
            f.write(hook_src)
        try:
            env = dict(os.environ, BDLC_DIR=self.d, BDLC_SEAT=SEAT, BDLC_HOOK_MAP=self.map)
            call = json.dumps(
                {"tool_name": "Write", "tool_input": {"file_path": f"{WS}/a.md", "content": "x"}}
            )
            subprocess.run([sys.executable, copy], input=call, capture_output=True, text=True, env=env)
            subprocess.run(
                [sys.executable, copy, "--done", "ok"], input=call, capture_output=True, text=True, env=env
            )
        finally:
            os.remove(copy)
        with open(seen) as f:
            self.assertEqual(set(f.read().split()), {"seat:" + SEAT})

    def test_a_call_that_cannot_be_read_is_refused_in_plain_words(self):
        self.init()
        self.write_map()
        deep = '{"tool_name": "Read", "tool_input": ' + '{"a": ' * 5000 + "1" + "}" * 5000 + "}"
        for raw in (deep, '{"tool_name": "Read", "tool_input": {"file_path": "\\ud800"}}'):
            p = self.hook("", {}, raw=raw)
            self.assertEqual(p.returncode, 2)
            self.assertIn("could not be read and was refused", p.stderr)
            self.assertNotIn("Error", p.stderr)

    def test_a_request_cannot_lower_what_only_the_catalogue_lowers(self):
        self.init()
        self.to_junior_here()
        self.add_action("note-only", reach="internal", stakes=2, reversible=True, in_coverage=True)
        self.edit(f"actions/{SEAT}.json", lambda c: c["actions"][-1].update(moves_money=True))
        for lie in ({"moves_money": False}, {"stakes": 1}, {"reach": "internal", "in_coverage": True}):
            self.tick()
            code, out = self.gate(**{"action": "note-only", "reach": "internal", "stakes": 2, **lie})
            self.assertEqual(out["decision"], "needs_approval", lie)
        self.tick()
        code, out = self.gate(action="note-only", moves_money=False, reach="internal", stakes=2)
        self.assertTrue(any("stated 'moves_money' as false" in r for r in out["reasons"]), out)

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
            gate_module.admit = lambda d, req, stopped=(), level=None: (None, (seat, bdlc.read_record(d), 2))
            ask = {"seat": SEAT, "category": CAT, "reach": "internal", "reversible": True, "stakes": 2,
                   "in_coverage": True}  # fmt: skip
            self.add_action(
                "no-money", reach="internal", stakes=2, reversible=True, in_coverage=True, moves_money=False
            )
            os.environ.update(BDLC_TEST="1", BDLC_NOW=self.clock.isoformat())
            decision, reasons, _ = bdlc.decide(self.d, ask)
            self.assertEqual(decision, "needs_approval")
            self.assertIn("marks the category 'invoice-reminders' as money", reasons[-1])
            decision, reasons, _ = bdlc.decide(self.d, dict(ask, moves_money=False))
            self.assertEqual(decision, "needs_approval")  # the request cannot say it moves no money
            self.assertIn("stated 'moves_money' as false", reasons[-1])
            ask = dict(ask, action="no-money")  # the catalogue entry says it
            self.assertEqual(bdlc.decide(self.d, ask)[0], "allow")
            self.assertEqual(bdlc.decide(self.d, dict(ask, moves_money=True))[0], "needs_approval")
            lower = bdlc.decide(self.d, dict(ask, stakes=1, reach="internal", in_coverage=True))
            self.assertEqual(lower[0], "allow")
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

    # 8. The catalogue entry a request names is laid over it before any check reads it

    def test_a_request_naming_a_catalogue_action_cannot_restate_its_category_kind_or_data_class(self):
        self.init()
        low = dict(reach="internal", reversible=True, in_coverage=True, stakes=2)
        self.add_action("schedule-payment", category="payables-prep", **low)  # a money category
        self.add_action("wire", category="cash-forecast", kind="wire-transfer", **low)
        self.add_action("crm", category="cash-forecast", data_class="client", **low)
        self.seat(lambda s: s["may_never"].append("wire-transfer"))
        gate_module = sys.modules["core.gate"]
        real, seen = gate_module.admit, []

        def senior(
            d, req, stopped=(), level=None
        ):  # a Senior seat in every category, without the months it takes
            seen.append(req)
            refused, admitted = real(d, req, stopped)
            return (refused, None) if refused else (None, (admitted[0], admitted[1], 2))

        os.environ.update(BDLC_TEST="1", BDLC_NOW=self.clock.isoformat())
        try:
            gate_module.admit = senior
            ask = {"seat": SEAT, "tokens": 10, **low}
            decision, reasons, _ = bdlc.decide(
                self.d, dict(ask, action="schedule-payment", category="cash-forecast")
            )
            self.assertEqual(seen[-1]["category"], "payables-prep")  # what admit read, and the level with it
            self.assertEqual(decision, "needs_approval")
            self.assertTrue(any("marks the category 'payables-prep' as money" in r for r in reasons), reasons)
            self.assertTrue(any("stated 'category' as \"cash-forecast\"" in r for r in reasons), reasons)
            for kind in ({}, {"kind": "normal"}):
                decision, reasons, _ = bdlc.decide(
                    self.d, dict(ask, action="wire", category="cash-forecast", **kind)
                )
                self.assertEqual(decision, "deny", kind)
                self.assertIn("may never 'wire-transfer'", reasons[0])
        finally:
            gate_module.admit = real
            os.environ.pop("BDLC_NOW", None)
        self.edit(
            "BOUNDARIES.json",
            lambda b: b.update(inference={"classes": {"client": ["local"], "public": ["local", "cloud"]}}),
        )
        self.seat(lambda s: s["model"].update(runs_in="cloud"))
        for stated in ({"data_class": "public"}, {}):
            self.tick()
            code, out = self.gate(action="crm", category="cash-forecast", **low, **stated)
            self.assertEqual((code, out["decision"]), (3, "deny"), stated)
            self.assertIn("data of class 'client'", out["reasons"][0])
        # The record keeps the category the gate judged the request in.
        self.tick()
        self.gate(action="schedule-payment", category="cash-forecast", **low)
        self.assertEqual(self.gates()[-1]["category"], "payables-prep")
        self.assertEqual(self.gates()[-1]["request"]["category"], "payables-prep")

    # 9. A shell word that holds a closed location, links to one or hides one

    def test_a_shell_word_that_holds_hides_or_links_to_a_closed_location_is_refused(self):
        self.init()
        self.permissive()
        with open(os.path.join(self.d, "evaluations", "secret.json"), "w") as f:
            f.write("{}")
        os.makedirs(os.path.join(self.d, WS), exist_ok=True)
        refused = (
            "grep -r '' .",
            "grep -r x ../..",
            "tar cf - .",
            "find . -type f",
            "cp -r . " + WS + "/copy",
            "zip -r out.zip .",
            "ls " + self.d,
            "ln -s ../.. " + WS + "/u3 && cat " + WS + "/u3/evaluations/secret.json",
            "mv " + WS + "/a " + WS + "/b",
            "alias c=cat",
            "python3 -c 'print(open(\"evaluations/secret.json\").read())'",
            "grep -fevaluations/secret.json x",
            "tar -Cevaluations -cf - .",
            "cat x/./EVALUATIONS-copy.json",
        )
        for cmd in refused:
            p = self.hook("Bash", {"command": cmd})
            self.assertEqual(p.returncode, 2, cmd)
            self.assertIn("names exactly this command", p.stderr, cmd)
        self.assertIn(
            "names a folder that holds 'evaluations/'", self.hook("Bash", {"command": "grep -r x ."}).stderr
        )
        self.assertIn("inside a word", self.hook("Bash", {"command": "grep -fevaluations/s x"}).stderr)
        for cmd in ("ls " + WS, "cat " + WS + "/notes.md", "git status", "ls"):
            self.assertEqual(self.hook("Bash", {"command": cmd}).returncode, 0, cmd)
        # A connector's or a file tool's value that names a folder above a closed location.
        for tool, tin in (
            ("mcp__x__go", {"dir": "."}),
            ("mcp__x__go", {"dir": self.d}),
            ("mcp__x__go", {"p": ".."}),
        ):
            p = self.hook(tool, tin)
            self.assertEqual(p.returncode, 2, tin)
            self.assertIn("names a folder that holds", p.stderr)
        self.assertEqual(self.hook("mcp__x__go", {"dir": WS}).returncode, 0)
        # A rule that names exactly one such command releases it, and never a closed path itself.
        hidden = "python3 -c 'print(open(\"evaluations/secret.json\").read())'"
        escape = __import__("re").escape
        self.permissive(
            *(
                {"tool": "Bash", "command": escape(c), "skip": True}
                for c in ("grep -r x .", hidden, "cat evaluations/secret.json")
            )
        )
        with open(self.map) as f:
            rules = [r for r in json.load(f)["rules"] if r.get("command") != ".*"]
        with open(self.map, "w") as f:
            json.dump({"rules": rules}, f)
        self.assertEqual(self.hook("Bash", {"command": "grep -r x ."}).returncode, 0)
        self.assertEqual(self.hook("Bash", {"command": hidden}).returncode, 0)
        self.assertEqual(self.hook("Bash", {"command": "grep -r y ."}).returncode, 2)
        self.assertEqual(self.hook("Bash", {"command": "cat evaluations/secret.json"}).returncode, 2)

    def test_act_refuses_a_command_that_reaches_a_closed_location_by_a_folder_above_it_or_a_link(self):
        self.init()
        self.add_action("shell", tool="Bash")
        for cmd in (
            "grep -r x .",
            "ln -s ../.. " + WS + "/u && cat " + WS + "/u/evaluations/x",
            "tar -Cevaluations -cf - x",
        ):
            self.tick()
            p = self.run_tool("act", self.d, "--seat", SEAT, "--action", "shell", "--tool", "Bash",
                              "--args", json.dumps({"command": cmd}), actor=SEAT)  # fmt: skip
            self.assertNotEqual(p.returncode, 0, cmd)
            self.assertIn("names exactly this command", p.stdout + p.stderr, cmd)
