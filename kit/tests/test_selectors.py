# SPDX-License-Identifier: Apache-2.0
"""One tool, several actions. A catalogue action states which argument values make a call to its tool this
action. Every route to the gate and every view reads that selector the same way, a call no selector matches
is unlisted, and an approval for one action releases no call that selects another.

Run: python3 -m unittest discover kit/tests
"""

import hashlib
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_bdlc import CAT, HOOK, KIT, OWNER, SEAT, bdlc_load  # noqa: E402
from test_binding import ACTION, Bound  # noqa: E402

sys.path.insert(0, KIT)
import core as bdlc  # noqa: E402

OPS = "mcp__acct__run_operation"
REFUND, ADDRESS = ACTION, "update-address"
PAY = {"operation_type": "issue_refund", "invoice": "A1", "amount": 40}
MOVE = {"operation_type": "update_address", "client": "C7"}
POLICY = os.path.join(KIT, "adapters", "policy", "bdlc_policy.py")


def digest(args):
    return hashlib.sha256(json.dumps(args, sort_keys=True).encode()).hexdigest()


class Selected(Bound):
    def two(self, refund=None, address=None):
        """A Junior seat with two actions on one tool: a refund at stakes 5 and an address change at 2."""
        self.junior()
        self.catalogue(lambda x: x.update(tool=OPS, select=refund or {"operation_type": "issue_refund"}))
        other = {
            "name": ADDRESS, "category": CAT, "reach": "internal", "reversible": True, "in_coverage": True,
            "stakes": 2, "tool": OPS, "select": address or {"operation_type": "update_address"},
        }  # fmt: skip
        self.edit(f"actions/{SEAT}.json", lambda c: c["actions"].append(other))
        self.write_map()

    def other(self, fn):
        self.edit(f"actions/{SEAT}.json", lambda c: [fn(x) for x in c["actions"] if x["name"] == ADDRESS])

    def ask(self, args, action=None, tool=None):
        self.tick()
        named = ["--action", action] if action else []
        named += ["--tool", tool] if tool else []
        text = args if isinstance(args, str) else json.dumps(args)
        return json.loads(self.run_tool("act", self.d, "--seat", SEAT, *named, "--args", text).stdout)

    def call(self, args):
        return self.hook(args, tool=OPS)

    def unlisted(self):
        return [e["action"] for e in self.record("unlisted_request")]

    def raw_hook(self, text):
        env = dict(os.environ, BDLC_DIR=self.d, BDLC_SEAT=SEAT, BDLC_HOOK_MAP=self.map)
        return subprocess.run([sys.executable, HOOK], input=text, capture_output=True, text=True, env=env)

    def test_each_call_is_judged_as_the_action_it_selects(self):
        self.two()
        rules = {r["action"]: r for r in bdlc_load(self.map)["rules"] if "action" in r}
        self.assertEqual(rules[REFUND]["select"], {"operation_type": "issue_refund"})
        self.assertEqual(rules[ADDRESS]["select"], {"operation_type": "update_address"})
        self.assertEqual(self.run_tool("validate", self.d).returncode, 0)
        for args, action, stakes in ((PAY, REFUND, 5), (MOVE, ADDRESS, 2)):
            self.assertEqual(self.call(args).returncode, 2)
            req = self.record()[-1]["request"]
            self.assertEqual((req["action"], req["stakes"]), (action, stakes))
            # A wrapper may leave the action out: the catalogue finds the same one, and the request waits.
            self.assertEqual(self.ask(args, tool=OPS)["id"], self.record()[-1]["id"])
        self.assertEqual(len(self.waiting()), 2)
        self.assertEqual(self.unlisted(), [])

    def test_an_approval_releases_one_call_that_selects_its_action_and_no_other(self):
        self.two()
        for mine, action, others in ((PAY, REFUND, MOVE), (MOVE, ADDRESS, PAY)):
            self.approve(self.ask(mine, action)["id"])
            crossed = dict(mine, operation_type=others["operation_type"])
            self.assertEqual(self.call(crossed).returncode, 2)  # the same content under the other action
            self.assertEqual(self.call(dict(mine, extra=1)).returncode, 2)  # other content, same action
            self.assertEqual(self.call(mine).returncode, 0)
            self.assertEqual(self.call(mine).returncode, 2)
        # Approved at the hook, the same act is released to the seat's own request.
        more = dict(PAY, invoice="B2")
        self.call(more)
        self.approve(self.record()[-1]["id"])
        self.assertEqual(self.ask(more, REFUND)["decision"], "allow")

    def test_a_request_cannot_name_one_action_with_the_arguments_of_another(self):
        self.two()
        got = self.ask(PAY, ADDRESS)
        self.assertEqual(got["decision"], "deny")
        self.assertIn(REFUND, got["reasons"][0])
        self.assertEqual(self.ask(PAY, ADDRESS, OPS)["decision"], "deny")
        self.assertEqual(self.record(), [])
        # Arguments that belong to a refund change nothing about an address change, and the figures a
        # request states for itself do not lower the catalogue's.
        self.ask(dict(MOVE, amount=9000, stakes=1, reach="internal"), ADDRESS)
        req = self.record()[-1]["request"]
        self.assertEqual((req["action"], req["stakes"], req["reach"]), (ADDRESS, 2, "internal"))
        self.gate(
            action=REFUND, summary="x", reach="internal", stakes=1, correctable=True, action_hash="0" * 64
        )
        req = self.record()[-1]["request"]
        self.assertEqual((req["stakes"], req["reach"]), (5, "one_party"))
        self.assertIsNot(req["reversible"], True)

    def test_a_call_no_selector_matches_is_unlisted(self):
        self.two()
        near = [
            "close_account", "Issue_Refund", " issue_refund", "issue_refund ", "issue_refund\u200b",
            "issue_refun\uff44", "", 1, True, None, ["issue_refund"], {"is": "issue_refund"},
        ]  # fmt: skip
        calls = [{"operation_type": v} for v in near]
        calls += [{}, {"Operation_Type": "issue_refund"}, {"request": {"operation_type": "issue_refund"}}]
        for twin in ("Operation_Type", "operationType", "operation-type", "operation_type\u200b"):
            calls.append({"operation_type": "update_address", twin: "issue_refund"})
        for args in calls:
            with self.subTest(args=args):
                before = len(self.unlisted())
                self.assertEqual(self.call(args).returncode, 2)
                self.assertEqual(len(self.unlisted()), before + 1)
                self.assertEqual(self.ask(args, REFUND)["decision"], "deny")
        self.assertEqual(self.record(), [])  # none was put to the gate as an action
        self.assertIn("close_account", self.unlisted()[0])
        self.assertIn("invisible or non-printing", self.call({"operation_type": "issue_refund\u200b"}).stderr)
        # A secret in the argument is not written down with the request.
        self.call({"operation_type": "sk_live_" + "a1B2" * 6})
        self.assertEqual(self.unlisted()[-1], OPS)

    def test_a_wider_rule_further_down_does_not_take_an_unmatched_call(self):
        self.two()
        self.edit(self.map, lambda m: m["rules"].append({"tool": "mcp__acct__.*", "skip": True}))
        self.assertEqual(self.hook({}, tool="mcp__acct__list").returncode, 0)
        self.assertEqual(self.call({"operation_type": "close_account"}).returncode, 2)
        self.assertEqual(len(self.unlisted()), 1)
        # A rule a person put first, with `arg_match`, still decides first.
        mine = {"tool": OPS, "arg_match": {"operation_type": "list_.*"}, "skip": True}
        self.edit(self.map, lambda m: m["rules"].insert(0, mine))
        self.assertEqual(self.call({"operation_type": "list_clients"}).returncode, 0)
        self.assertEqual(self.call(PAY).returncode, 2)
        self.assertEqual(self.record()[-1]["request"]["action"], REFUND)

    def test_a_key_stated_twice_is_refused(self):
        self.two()
        for inner in (
            '{"operation_type": "update_address", "operation_type": "issue_refund"}',
            '{"operation_type": "update_address", "request": {"a": 1, "a": 2}}',
        ):
            p = self.raw_hook(f'{{"tool_name": "{OPS}", "tool_input": {inner}}}')
            self.assertEqual(p.returncode, 2)
            self.assertIn("appears twice", p.stderr)
            self.assertIn("appears twice", self.ask(inner, tool=OPS)["reasons"][0])
            self.assertIn("appears twice", self.ask(inner, ADDRESS)["reasons"][0])
        self.assertEqual(self.record(), [])

    def test_types_lists_and_nested_arguments(self):
        self.two(
            {"request.kind": [1, "one"], "request.live": True}, {"request.kind": 2, "request.live": True}
        )
        for kind, live, action in ((1, True, REFUND), ("one", True, REFUND), (2, True, ADDRESS)):
            self.call({"request": {"kind": kind, "live": live}})
            self.assertEqual(self.record()[-1]["request"]["action"], action)
        n = len(self.record())
        odd = [{"kind": k, "live": True} for k in ("1", 1.0, True, "2")]
        odd += [{"kind": 1, "live": v} for v in ("true", 1, False)]
        for request in odd:
            self.assertEqual(self.call({"request": request}).returncode, 2, request)
        # A flat name that reads as the nested one leaves two answers, so neither is taken.
        self.call({"request": {"kind": 2, "live": True}, "request.kind": 1})
        self.assertEqual(len(self.record()), n)
        self.assertEqual(len(self.unlisted()), len(odd) + 1)

    def test_selectors_that_overlap_are_refused_by_every_reader(self):
        self.two()
        cases = (
            {"operation_type": ["update_address", "issue_refund"]},
            {"mode": "address"},  # another argument: one call could hold both
            {"Operation_Type": "update_address"},
            None,  # no selector at all, which would take every call
        )
        for select in cases:
            with self.subTest(select=select):
                self.other(lambda x, s=select: x.pop("select", 0) if s is None else x.update(select=s))
                for p in (self.write_map(ok=1), self.run_tool("validate", self.d)):
                    said = p.stdout + p.stderr
                    self.assertEqual(p.returncode, 1, said)
                    self.assertIn(REFUND, said)
                    self.assertIn(ADDRESS, said)
                self.assertEqual(self.call(PAY).returncode, 2)
                self.assertEqual(self.ask(PAY, REFUND)["decision"], "deny")
                self.assertEqual(self.gate(action=REFUND, summary="x")[1]["decision"], "deny")
                self.assertEqual(self.run_tool("rehearse", self.d, "--seat", SEAT).returncode, 1)
                self.assertEqual(self.run_tool("wiring", self.d).returncode, 1)
        self.assertEqual({e["decision"] for e in self.record()}, {"deny"})

    def test_a_selector_that_can_match_nothing_is_reported(self):
        self.two()
        for select, said in (
            ({}, "names no argument"),
            ({"a..b": "x"}, "empty step"),
            ({"a": "x", "A": "x"}, "twice"),
            ({"a": "x", "a.b": "x"}, "inside it"),
        ):
            faults = bdlc.selector_faults([{"name": "one", "tool": OPS, "select": select}])
            self.assertIn(said, " ".join(faults))
        self.assertIn("names no tool", bdlc.selector_faults([{"name": "one", "select": {"a": 1}}])[0])
        self.assertTrue(bdlc.apart({"a": 1}, {"a": True}))
        self.assertFalse(bdlc.apart({"a": 1}, {"a": 1.0}))
        # A character that does not print is reported as one in an action's name is, and matches no call.
        self.other(lambda x: x.update(select={"operation_type": "update_address\u200b"}))
        for command in ("validate", "wiring"):
            p = self.run_tool(command, self.d, ok=1)
            self.assertIn("invisible or non-printing character", p.stdout + p.stderr)
        self.write_map()
        self.call({"operation_type": "update_address\u200b"})
        self.assertEqual(self.record(), [])

    def test_a_map_behind_the_catalogue_is_refused(self):
        self.two()
        self.other(lambda x: x.update(select={"operation_type": "change_address"}))
        p = self.call(MOVE)
        self.assertEqual(p.returncode, 2)
        self.assertIn("disagree about select", p.stderr)
        p = self.call({"operation_type": "change_address"})
        self.assertIn("no rule of the hook map covers", p.stderr)
        self.assertEqual((self.record(), self.unlisted()), ([], []))
        self.edit(self.map, lambda m: [r.pop("action") for r in m["rules"] if "select" in r])
        self.assertIn("no `action`", self.call(PAY).stderr)
        # `wiring` says so of a map kept in the folder.
        self.write_map()
        with open(self.map) as f, open(os.path.join(self.d, "hook-map.json"), "w") as g:
            g.write(f.read())
        kinds = lambda: {i["kind"] for i in bdlc.wiring_report(self.d)["faults"]}  # noqa: E731
        self.assertNotIn("hook-rule-behind-catalogue", kinds())
        self.other(lambda x: x.update(select={"operation_type": "update_address"}))
        self.assertIn("hook-rule-behind-catalogue", kinds())

    def test_the_policy_export_states_the_selector(self):
        self.two(address={"operation_type": "update_address", "request.live": [True, 3]})
        made = lambda form: (
            subprocess.run(  # noqa: E731
                [sys.executable, POLICY, form, self.d], capture_output=True, text=True, check=True
            ).stdout
        )
        rows = {r["action"]: r for r in json.loads(made("table"))["rows"] if r["seat"] == SEAT}
        self.assertEqual(rows[REFUND]["select"], {"operation_type": "issue_refund"})
        self.assertNotIn("select", rows["draft-" + CAT])
        permits = [x for x in made("cedar").split("\n\n") if f'Action::"{OPS}"' in x]
        self.assertTrue(permits)
        for x in permits:
            self.assertIn('context has "arguments" && context["arguments"] has "operation_type"', x)
        self.assertIn('context["arguments"]["request"]["live"] == true', "".join(permits))
        # What Cedar cannot state gets no permit, and nor does a tool two actions name with no selector.
        self.other(lambda x: x.update(select={"operation_type": 1.5}))
        text = made("cedar")
        self.assertIn(f"{ADDRESS} (category {CAT}, level 1): allow_with_approval. Its selector cannot", text)
        for fn in (self.catalogue, self.other):
            fn(lambda x: x.pop("select"))
        self.assertNotIn(f'Action::"{OPS}"', made("cedar"))

    def test_the_outcome_of_a_selected_call_is_recorded(self):
        self.two()
        self.approve(self.ask(PAY, REFUND)["id"])
        self.assertEqual(self.call(PAY).returncode, 0)
        self.assertEqual(self.hook(PAY, OPS, ("--done", "ok")).returncode, 0)
        self.assertEqual(self.record("carried_out")[-1]["ref"], self.record()[-1]["id"])
        self.assertEqual(self.hook({"operation_type": "x"}, OPS, ("--done", "ok")).returncode, 1)

    def test_the_seats_server_reads_the_selector(self):
        self.two()
        lines = [
            {"name": "request_action", "arguments": {"action": ADDRESS, "arguments": PAY}},
            {"name": "request_action", "arguments": {"action": REFUND, "arguments": PAY}},
        ]
        sent = "".join(
            json.dumps({"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": x}) + "\n"
            for i, x in enumerate(lines)
        )
        self.tick()
        env = dict(os.environ, BDLC_TEST="1", BDLC_NOW=self.clock.isoformat())
        p = subprocess.run(
            [sys.executable, os.path.join(KIT, "bdlc_mcp.py"), "--dir", self.d, "--seat", SEAT],
            input=sent, capture_output=True, text=True, env=env,
        )  # fmt: skip
        first, second = p.stdout.strip().splitlines()
        self.assertIn("these arguments select the action", first)
        self.assertIn(self.record()[-1]["id"], second)
        self.assertEqual(self.record()[-1]["request"]["action"], REFUND)
        self.approve(self.record()[-1]["id"], "--reason", "right amount")
        self.assertEqual(self.call(PAY).returncode, 0)


for _name in [n for n in dir(Bound) if n.startswith("test_")]:
    setattr(Selected, _name, None)  # these run in test_binding
del Bound


class Direct(Selected):
    """A request put to `gate` directly is held to the selectors as `act` and the hook hold a call to them."""

    def direct(self, args, action, **more):
        text = args if isinstance(args, str) else json.dumps(args, sort_keys=True)
        self.tick()
        return self.gate(action=action, summary="direct", detail=text, action_hash=digest(args), **more)[1]

    def test_every_route_answers_alike_for_an_action_and_arguments_that_do_not_go_together(self):
        """No route takes the name of one action with the arguments of another: `gate` refuses exactly the
        pairs that `act` refuses."""
        self.two(address={"operation_type": ["update_address", "caf\u00e9", 1]})
        self.policy(max_pending_per_seat=50)
        same = {"operation_type": "issue_refund", "Operation-Type": "update_address"}
        others = [PAY, MOVE, {}, same] + [
            {"operation_type": v} for v in ("caf\u00e9", "cafe\u0301", 1, 1.0, None)
        ]
        for args in others:
            for action in (REFUND, ADDRESS):
                asked, put = self.ask(args, action), self.direct(args, action)
                self.assertEqual(
                    asked["decision"] == "deny", put["decision"] == "deny", (args, action, asked, put)
                )

    def test_a_crossed_request_is_refused_and_is_released_by_no_approval(self):
        self.two()
        got = self.direct(PAY, ADDRESS)
        self.assertEqual(got["decision"], "deny")
        self.assertIn(f"select the action '{REFUND}'", got["reasons"][0])
        self.assertEqual(self.waiting(), [])
        # Text that cannot be read as arguments is refused too, however it fails to be.
        for text in (
            "a refund of 40",
            '{"operation_type": "update_address", "operation_type": "issue_refund"}',
        ):
            self.assertIn("cannot be read as its arguments", self.direct(text, ADDRESS)["reasons"][0])
        # With no arguments there is nothing to check, and the entry shows that there were none.
        self.assertEqual(
            self.gate(action=ADDRESS, stakes=2, reach="internal", summary="no arguments")[1]["decision"],
            "needs_approval",
        )
        self.assertNotIn("detail", self.record()[-1]["request"])

    def test_an_edit_that_selects_another_action_is_refused_and_names_both(self):
        """An approval of an edit is recorded only where the seat could send the edited content as that action."""
        self.two()
        item, n = self.ask(MOVE, ADDRESS)["id"], len(bdlc.read_record(self.d))
        edit = ("approve", self.d, "--id", item, "--by", OWNER, "--outcome", "minor_edit", "--edited-args")
        for args in (PAY, {"client": "C7"}):
            p = self.run_tool(*edit, json.dumps(args), ok=1)
            self.assertIn("the edit is not approved and nothing is recorded", p.stderr)
        p = self.run_tool(*edit, json.dumps(PAY), ok=1)
        self.assertIn(REFUND, p.stderr)
        self.assertIn(ADDRESS, p.stderr)
        self.assertEqual(len(bdlc.read_record(self.d)), n)
        right = dict(MOVE, client="C8")
        self.run_tool(*edit, json.dumps(right), ok=0)
        self.assertEqual(self.ask(right, ADDRESS)["decision"], "allow")

    def test_a_tool_two_actions_share_with_no_selector_is_a_notice(self):
        """Where every call to a tool will be refused, `validate` says so and it is not a fault."""
        self.two()
        self.assertNotIn("will be refused until", self.run_tool("validate", self.d, ok=0).stdout)
        self.edit(f"actions/{SEAT}.json", lambda c: [x.pop("select", None) for x in c["actions"]])
        out = self.run_tool("validate", self.d, ok=0).stdout
        self.assertIn("a call to that tool will be refused until each action has one", out)
        self.assertIn(OPS, out)
        self.assertEqual(self.ask(PAY, tool=OPS)["decision"], "deny")
        self.assertNotEqual(self.ask(PAY, REFUND)["decision"], "deny")

    def policy(self, **figures):
        with open(os.path.join(self.d, "policy.json"), "w") as f:
            json.dump(figures, f)
        self.edit("roles/role-map.json", lambda r: r["people"][0].update(approval_cap=50))


for _name in [x for x in dir(Selected) if x.startswith("test_")]:
    setattr(Direct, _name, None)
