# SPDX-License-Identifier: Apache-2.0
"""One act, one approval. A seat asks for a catalogue action and then makes the tool call the action
names. The hook map is written from the catalogue, the hook asks the gate about the catalogue action,
and one approval covers the request and the call, in either order, once.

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

ACTION, TOOL = "send-" + CAT, "mcp__acct__send_reminder"
ARGS = {"invoice": "A1", "body": "Your invoice is overdue."}


class Bound(Base):
    def setUp(self):
        super().setUp()
        self.env = {"BDLC_DESK_CONFIG": os.path.join(self.tmp, "desk.json")}
        self.map = os.path.join(self.tmp, "out", SEAT + ".hook-map.json")

    def catalogue(self, fn):
        self.edit(f"actions/{SEAT}.json", lambda c: [fn(x) for x in c["actions"] if x["name"] == ACTION])

    def junior(self):
        """A Junior seat whose reminder action names a tool of a server the register lets it use."""
        self.to_junior()
        self.catalogue(lambda x: x.update(correctable=True, tool=TOOL))
        self.run_tool(
            "owns", self.d, "add", "--kind=system", "--id=mcp-acct", "--name=Accounts", f"--owner={OWNER}",
            "--touches=Sends invoice reminders.", "--outside=yes", f"--seat={SEAT}", f"--by={OWNER}", ok=0,
        )  # fmt: skip
        self.write_map()

    def write_map(self, ok=0):
        return self.run_tool("harness", self.d, "--seat", SEAT, "--out", os.path.dirname(self.map), ok=ok)

    def hook(self, tool_input, tool=TOOL, mode=()):
        env = dict(
            os.environ,
            BDLC_TEST="1",
            BDLC_NOW=self.clock.isoformat(),
            BDLC_DIR=self.d,
            BDLC_SEAT=SEAT,
            BDLC_HOOK_MAP=self.map,
        )
        self.tick()
        return subprocess.run(
            [sys.executable, HOOK, *mode],
            input=json.dumps({"tool_name": tool, "tool_input": tool_input}),
            capture_output=True,
            text=True,
            env=env,
        )

    def act(self, args=ARGS, summary=None):
        self.tick()
        said = ["--summary", summary] if summary else []
        p = self.run_tool(
            "act", self.d, "--seat", SEAT, "--action", ACTION, "--args", json.dumps(args), *said
        )
        return json.loads(p.stdout)

    def approve(self, item, *more):
        self.tick()
        self.run_tool("approve", self.d, "--id", item, "--by", OWNER, "--outcome", "approved", *more, ok=0)

    def record(self, type_="gate"):
        """Entries of one kind since the seat's last promotion, so the shadow run behind it is left out."""
        with open(os.path.join(self.d, "record", "decisions.jsonl")) as f:
            entries = list(map(json.loads, f))
        since = max([i for i, e in enumerate(entries) if e["type"] == "promotion"] or [-1])
        return [e for e in entries[since + 1 :] if e["type"] == type_]

    def waiting(self):
        return [e["id"] for e in bdlc.pending(bdlc.read_record(self.d))]

    def test_the_map_is_written_from_the_catalogue_and_fits_its_schema(self):
        self.junior()
        entry = next(x for x in bdlc_load(f"{self.d}/actions/{SEAT}.json")["actions"] if x["name"] == ACTION)
        errs = []
        made = bdlc.validate_file(self.map, "hook-map", errs)
        self.assertEqual(errs, [])
        self.assertEqual(made["rules"][0], {"tool": "mcp__bdlc__.*", "skip": True})
        rule = made["rules"][-1]
        # A tool no action names has no rule, so it is refused. The rest are for the built-in file tools.
        self.assertEqual([r for r in made["rules"] if "action" in r], [rule])
        self.assertTrue(all(r.get("skip") and r["tool"] == "Read" for r in made["rules"][1:-1]))
        self.assertEqual((rule["tool"], rule["action"]), (TOOL, ACTION))
        for k in ("category", "reach", "stakes", "reversible", "correctable", "in_coverage"):
            self.assertEqual(rule[k], entry[k], k)
        self.assertEqual(self.hook({}, tool="mcp__acct__delete_ledger").returncode, 2)
        self.assertTrue(os.path.exists(os.path.join(self.tmp, "out", SEAT + ".mcp.json")))
        printed = json.loads(self.run_tool("harness", self.d, "--seat", SEAT, ok=0).stdout)
        self.assertEqual(printed["hooks"], made)
        self.assertIn("--seat", printed["mcp"]["mcpServers"]["bdlc"]["args"])
        # The example a person adapts by hand fits the same schema.
        example = os.path.join(KIT, "adapters", "claude-code", "hook-map.example.json")
        bdlc.validate_file(example, "hook-map", errs)
        self.assertEqual(errs, [])

    def test_a_catalogue_that_cannot_be_bound_is_refused(self):
        self.junior()
        other = {"name": "second", "category": CAT, "reach": "internal", "stakes": 2, "tool": TOOL}
        self.edit(f"actions/{SEAT}.json", lambda c: c["actions"].append(other))
        p = self.write_map(ok=1)
        self.assertIn("Give each tool to one action", p.stderr)
        # A map written before the catalogue became ambiguous binds nothing either.
        self.assertEqual(self.hook(ARGS).returncode, 2)
        self.assertEqual(self.record(), [])
        self.edit(f"actions/{SEAT}.json", lambda c: c["actions"].pop())
        self.catalogue(lambda x: x.update(tool="mcp__acct__.*"))
        self.assertIn("not a plain tool name", self.write_map(ok=1).stderr)
        # A tool of a server the register does not let the seat use gets no rule, and a note says so.
        self.catalogue(lambda x: x.update(tool="mcp__payroll__pay"))
        self.assertIn("No rule was written for it", self.write_map().stdout)
        self.assertEqual([r for r in bdlc_load(self.map)["rules"] if "action" in r], [])
        self.catalogue(lambda x: x.update(tool="Bash"))
        self.write_map()
        self.assertEqual([r for r in bdlc_load(self.map)["rules"] if "action" in r], [])
        self.assertEqual(self.run_tool("harness", self.d, "--seat", "nobody").returncode, 1)

    def test_approved_through_the_request_the_call_is_released_once(self):
        self.junior()
        asked = self.act(summary="Remind the client about invoice A1")
        self.assertEqual(asked["decision"], "needs_approval")
        blocked = self.hook(ARGS)  # the call before a person has decided: the same item, still waiting
        self.assertEqual(blocked.returncode, 2)
        self.assertIn(asked["id"], blocked.stderr)
        self.assertEqual(self.waiting(), [asked["id"]])
        self.approve(asked["id"])
        self.assertEqual(self.hook(dict(ARGS, body="Pay now or else.")).returncode, 2)  # other content
        other = self.waiting()
        self.assertEqual(len(other), 1)
        self.assertEqual(self.hook(ARGS).returncode, 0)  # the approved content, released
        gates = self.record()
        self.assertEqual(
            [g["id"] for g in gates if g["request"]["action_hash"] == asked_hash(ARGS)][0], asked["id"]
        )
        self.assertEqual((gates[-1]["decision"], gates[-1]["origin"]), ("allow", "hook"))
        self.assertEqual(gates[-1]["request"], gates[0]["request"])  # one request, by either route
        self.assertEqual(self.hook(ARGS).returncode, 2)  # spent: a second call needs its own approval
        self.assertEqual(self.act()["decision"], "needs_approval")
        self.assertEqual(sum(1 for g in self.record() if g.get("approval")), 1)

    def test_the_seats_own_replay_does_not_take_the_call_away(self):
        self.junior()
        asked = self.act()
        self.approve(asked["id"])
        self.assertEqual(self.act()["decision"], "allow")  # as the seat is told: ask again, identically
        self.assertEqual(self.act()["decision"], "needs_approval")  # a second replay is a new request
        (again,) = self.waiting()
        self.assertEqual(self.hook(ARGS).returncode, 0)  # the call that replay was for, once
        gates = self.record()
        self.assertEqual([g.get("origin") for g in gates if g.get("approval")], [None, "hook"])
        second = self.hook(ARGS)  # a second call waits on the second request, and queues nothing more
        self.assertEqual(second.returncode, 2)
        self.assertIn(again, second.stderr)
        self.assertEqual(self.waiting(), [again])
        self.assertEqual(len(self.record()), len(gates))
        self.assertEqual(self.hook(ARGS, mode=("--done", "ok")).returncode, 0)

    def test_approved_at_the_hook_the_replayed_request_is_satisfied(self):
        self.junior()
        self.assertEqual(self.hook(ARGS).returncode, 2)
        (item,) = self.waiting()
        self.assertEqual(self.act(summary="in the seat's own words")["id"], item)  # no second item
        self.assertEqual(self.waiting(), [item])
        self.approve(item)
        self.assertEqual(self.act(dict(ARGS, invoice="B2"))["decision"], "needs_approval")  # other content
        self.assertEqual(self.act(summary="worded differently again")["decision"], "allow")
        self.assertEqual(self.hook(ARGS).returncode, 0)  # and the call it was for
        self.assertEqual(self.hook(ARGS).returncode, 2)
        self.assertEqual(self.act()["decision"], "needs_approval")

    def test_the_catalogue_supplies_the_figures_and_the_caller_none(self):
        self.junior()
        # A map edited to claim lower stakes than the catalogue is refused outright.
        self.edit(self.map, lambda m: m["rules"][-1].update(stakes=1, reach="internal", reversible=True))
        refused = self.hook(ARGS)
        self.assertEqual(refused.returncode, 2)
        self.assertIn("disagree", refused.stderr)
        self.assertEqual(self.record(), [])
        self.write_map()
        # Figures in the tool's input are arguments. They are hashed and shown, and they decide nothing.
        loud = dict(ARGS, stakes=1, reach="internal", reversible=True, in_coverage=True, category="other")
        self.assertEqual(self.hook(loud).returncode, 2)
        req = self.record()[-1]["request"]
        self.assertEqual((req["stakes"], req["reach"], req["category"]), (5, "one_party", CAT))
        self.assertIs(req["reversible"], False)
        # A rule cannot bind a tool to an action that does not name it, whatever its pattern says.
        self.edit(self.map, lambda m: m["rules"][-1].update(tool="mcp__acct__.*"))
        self.assertEqual(self.hook(ARGS, tool="mcp__acct__wire_money").returncode, 2)
        self.assertIn("catalogue does not", self.hook(ARGS, tool="mcp__acct__wire_money").stderr)
        self.edit(self.map, lambda m: m["rules"][-1].update(skip=True))
        self.assertEqual(self.hook(ARGS).returncode, 2)
        self.edit(self.map, lambda m: m["rules"][-1].update(skip="no"))
        self.assertIn("schema", self.hook(ARGS).stderr)
        # The seat cannot claim to be the hook through the request it writes.
        self.write_map()
        p = self.run_tool("act", self.d, "--seat", SEAT, "--action", ACTION, "--tool", "mcp__acct__other")
        self.assertEqual(p.returncode, 3)

    def test_an_observer_is_not_released_and_an_outcome_is_recorded_once(self):
        self.init()
        self.catalogue(lambda x: x.update(correctable=True, tool=TOOL))
        self.run_tool(
            "owns", self.d, "add", "--kind=system", "--id=mcp-acct", "--name=Accounts", f"--owner={OWNER}",
            "--touches=Sends invoice reminders.", "--outside=yes", f"--seat={SEAT}", f"--by={OWNER}", ok=0,
        )  # fmt: skip
        self.write_map()
        shadow = self.hook(ARGS)
        self.assertEqual(shadow.returncode, 2)
        self.assertIn('"shadow"', shadow.stderr)
        self.assertEqual(self.waiting(), [])
        self.assertEqual(self.hook(ARGS, mode=("--done", "ok")).returncode, 1)  # nothing was allowed
        self.assertEqual(self.hook(ARGS, mode=("--done", "maybe")).returncode, 2)  # never a way through
        self.assertEqual(self.record("carried_out"), [])

    def test_what_became_of_an_allowed_call_is_recorded(self):
        self.junior()
        asked = self.act()
        self.run_tool("done", self.d, "--id", asked["id"], "--outcome", "ok", ok=1)  # not allowed yet
        self.approve(asked["id"])
        self.assertEqual(self.hook(ARGS).returncode, 0)
        allowed = self.record()[-1]["id"]
        self.assertEqual(self.hook(dict(ARGS, body="x"), mode=("--done", "ok")).returncode, 1)
        self.assertEqual(self.hook(ARGS, mode=("--done", "failed")).returncode, 0)
        (out,) = self.record("carried_out")
        self.assertEqual(
            (out["ref"], out["outcome"], out["seat"], out["origin"]), (allowed, "failed", SEAT, "hook")
        )
        self.assertEqual(self.hook(ARGS, mode=("--done", "ok")).returncode, 1)  # one report for one entry
        said = self.record("carried_out")[-1]
        again = ("done", self.d, "--id", allowed, "--outcome", said["outcome"])
        self.run_tool(*again, ok=1, actor=SEAT)
        self.run_tool(*again, "--by", OWNER, ok=0)  # a person may confirm it, once
        self.run_tool(*again, "--by", OWNER, ok=1)
        self.assertEqual(self.hook(ARGS).returncode, 2)  # a failed attempt does not give the approval back
        self.run_tool("verify", self.d, ok=0)

    def test_a_map_written_by_hand_works_as_it_did(self):
        self.junior()
        rule = {"tool": TOOL, "category": CAT, "reach": "one_client", "correctable": True, "stakes": 5}
        with open(self.map, "w") as f:
            json.dump({"note": "by hand", "rules": [rule]}, f)
        self.assertEqual(self.hook(ARGS).returncode, 2)
        (g,) = self.record()
        self.assertEqual((g["request"]["action"], g["request"]["summary"]), (TOOL, f"{TOOL}: "))
        self.assertNotIn("origin", g)
        self.approve(g["id"])
        self.assertEqual(self.hook(ARGS).returncode, 0)
        self.assertEqual(self.hook(ARGS).returncode, 2)
        self.assertEqual(self.hook(ARGS, mode=("--done", "ok")).returncode, 0)
        self.assertEqual(self.record("carried_out")[0]["outcome"], "ok")


def asked_hash(args):
    import hashlib

    return hashlib.sha256(json.dumps(args, sort_keys=True).encode()).hexdigest()
