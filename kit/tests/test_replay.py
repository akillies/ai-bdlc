# SPDX-License-Identifier: Apache-2.0
"""Replay: which past gate decisions a proposed change to the rules would have changed. It uses the gate's own
path at the moment each request was made, writes nothing, and counts what it cannot decide again.

Run: python3 -m unittest discover kit/tests
"""

import json
import os
import sys
import tempfile
import types

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_bdlc import KIT, OWNER, SEAT  # noqa: E402
from test_ramp import RampBase  # noqa: E402
from test_rehearse import folder_hash  # noqa: E402
from test_replay_invariants import NEW_FIELDS, as_before, digest, rechained  # noqa: E402

sys.path.insert(0, KIT)
from core import base, record  # noqa: E402

RULE_LINE = "seat is in its ramp"


class Replay(RampBase):
    def replay(self, *args, ok=0, actor=None):
        """One replay. Whatever it is asked, the folder's every byte is as it was and no view is left behind."""
        before, left = folder_hash(self.d), set(os.listdir(tempfile.gettempdir()))
        p = self.inproc("replay", self.d, *args, ok=ok, actor=actor)
        self.assertEqual(folder_hash(self.d), before)
        new = set(os.listdir(tempfile.gettempdir())) - left
        self.assertFalse([x for x in new if x.startswith("bdlc-replay-")])
        return p

    def answer(self, *args):
        return json.loads(self.replay(*args, "--json").stdout)

    def proposal(self, rel, change=lambda x: None):
        """`rel=FILE`, where FILE is a changed copy of the folder's file kept outside the folder."""
        path = os.path.join(self.d, rel)
        doc = {}
        if os.path.exists(path):
            with open(path) as f:
                doc = json.load(f)
        change(doc)
        out = os.path.join(self.tmp, "proposed-" + rel.replace("/", "-"))
        with open(out, "w") as f:
            json.dump(doc, f)
        return f"{rel}={out}"

    def act(self, action, args=None, **more):
        self.tick()
        extra = [x for k, v in more.items() for x in ("--" + k, v)]
        p = self.inproc(
            "act", self.d, "--seat", SEAT, "--action", action, "--args", json.dumps(args or {}), *extra,
            actor=SEAT,
        )  # fmt: skip
        return json.loads(p.stdout)

    def approve(self, out):
        self.tick()
        self.inproc("approve", self.d, "--id", out["id"], "--by", OWNER, "--outcome", "approved", ok=0)

    def junior(self):
        """A seat at Level 1 with an action that writes a draft in its workspace and one that sends."""
        self.promoted(key=False)
        self.add_action("write-note", tool="Write", reach="internal", in_coverage=False)
        self.add_action("send-note", tool="mail", reach="one_party", in_coverage=True, moves_money=False)

    def in_catalogue(self, name, **fields):
        def change(c):
            next(x for x in c["actions"] if x["name"] == name).update(fields)

        return self.proposal(f"actions/{SEAT}.json", change)

    NOTE = {"file_path": f"workspace/{SEAT}/note.md", "content": "x"}

    def test_a_loosening_change_is_found_and_listed_before_a_tightening_one(self):
        self.junior()
        sent = self.act("send-note", {"to": "a client"})
        note = self.act("write-note", self.NOTE)
        self.assertEqual((sent["decision"], note["decision"]), ("needs_approval", "needs_approval"))

        def change(c):
            for x in c["actions"]:
                if x["name"] == "write-note":
                    x["in_coverage"] = True
                if x["name"] == "send-note":
                    x["stakes"] = 9

        args = ("--replace", self.proposal(f"actions/{SEAT}.json", change), "--since", "2027-01-19")
        out = self.answer(*args)
        self.assertEqual([r["id"] for r in out["loosened"]], [note["id"]])
        self.assertEqual([r["id"] for r in out["tightened"]], [sent["id"]])
        row = out["loosened"][0]
        self.assertTrue(row["now_allowed"])
        self.assertEqual(row["recorded"]["decision"], "needs_approval")
        self.assertEqual(row["answers"][0]["now"]["decision"], "needs_approval")
        self.assertEqual(row["answers"][0]["proposed"]["decision"], "allow")
        self.assertTrue(row["answers"][0]["proposed"]["reasons"])
        text = self.replay(*args).stdout
        self.assertIn("REPLAY. Nothing was recorded", text.splitlines()[0])
        self.assertLess(text.index("NOW ALLOWED  " + note["id"]), text.index("TIGHTENS  " + sent["id"]))
        self.assertIn("1 would LOOSEN, 1 of them to a plain allow", text)
        self.assertIn("Limits:", text)
        # The proposal, once made, gives the answer the replay gave.
        self.edit(f"actions/{SEAT}.json", change)
        self.assertEqual(self.act("write-note", self.NOTE)["decision"], "allow")

    def test_the_same_rules_give_the_recorded_answers_whatever_happened_since(self):
        """Every entry is judged at its own moment: the level, the queue, a spent approval, a stop since."""
        self.junior()
        self.act("write-note", self.NOTE)
        first = self.act("send-note", {"to": "one"})
        self.approve(first)
        self.assertEqual(self.act("send-note", {"to": "one"})["decision"], "allow")
        self.gate(category="no-such-work")
        self.gate(tokens=30000)
        self.gate(tokens=10**7)  # over the run's budget
        self.tick()
        self.run_tool(
            "set", self.d, "tokens_per_run", "--seat", SEAT, "--value", "20000", "--by", OWNER, ok=0
        )
        self.gate(tokens=30000)  # over the budget as it is from here on
        self.run_tool("stop", self.d, "--seat", SEAT, "--by", OWNER, ok=0)
        self.gate(summary="while stopped")
        self.tick(days=40)
        gates = [e for e in self.record() if e["type"] == "gate"]
        self.assertTrue({"shadow", "allow", "needs_approval", "deny"} <= {e["decision"] for e in gates})
        out = self.answer("--replace", self.proposal(f"seats/{SEAT}.json"))
        self.assertEqual(out["counts"]["replayed"], len(gates))
        self.assertEqual(out["counts"]["same"], len(gates))
        self.assertEqual(out["differ_from_record_now"], [])
        self.assertEqual(out["not_replayable"], [])

    def test_a_tightening_change_is_found_and_a_seat_stopped_today_does_not_hide_it(self):
        self.junior()
        sent = self.act("send-note", {"to": "a client"})
        self.run_tool("stop", self.d, "--seat", SEAT, "--by", OWNER, ok=0)
        change = self.proposal(f"seats/{SEAT}.json", lambda s: s["may_never"].append("send-note"))
        out = self.answer("--replace", change)
        self.assertEqual(out["loosened"], [])
        self.assertEqual([r["id"] for r in out["tightened"]], [sent["id"]])
        self.assertIn("may never", out["tightened"][0]["answers"][0]["proposed"]["reasons"][0])

    def test_a_rule_changed_since_is_shown_apart_from_the_proposal(self):
        self.junior()
        sent = self.act("send-note", {"to": "a client"})
        self.edit(f"seats/{SEAT}.json", lambda s: s["may_never"].append("send-note"))
        same = self.answer("--action", "send-note", "--replace", self.proposal("policy.json"))
        self.assertEqual((same["loosened"], same["tightened"]), ([], []))
        self.assertEqual([r["id"] for r in same["differ_from_record_now"]], [sent["id"]])
        back = self.proposal(f"seats/{SEAT}.json", lambda s: s["may_never"].remove("send-note"))
        out = self.answer("--action", "send-note", "--replace", back)
        row = out["loosened"][0]
        self.assertEqual(row["recorded"]["decision"], "needs_approval")
        self.assertEqual(row["answers"][0]["now"]["decision"], "deny")
        self.assertEqual(row["answers"][0]["proposed"]["decision"], "needs_approval")
        self.assertFalse(row["now_allowed"])

    def test_an_approval_still_releases_a_request_whose_catalogue_entry_the_proposal_rewords(self):
        self.junior()
        self.approve(self.act("send-note", {"to": "one"}))
        self.assertEqual(self.act("send-note", {"to": "one"})["decision"], "allow")
        out = self.answer("--action", "send-note", "--replace", self.in_catalogue("send-note", stakes=3))
        self.assertEqual((out["counts"]["replayed"], out["counts"]["same"]), (2, 2))

    def test_a_location_closed_by_the_proposal_is_found_by_relative_and_absolute_path(self):
        self.junior()
        near = self.act("send-note", {"note": "to-engineering/plan.md"})
        far = self.act("send-note", {"note": os.path.join(self.d, "to-engineering", "new", "plan.md")})
        self.act("send-note", {"note": "about engineering"})
        close = self.proposal(
            "BOUNDARIES.json", lambda b: b.setdefault("closed", []).append("to-engineering")
        )
        out = self.answer("--action", "send-note", "--replace", close)
        self.assertEqual([r["id"] for r in out["tightened"]], [near["id"], far["id"]])
        self.edit("BOUNDARIES.json", lambda b: b.setdefault("closed", []).append("to-engineering"))
        out = self.answer("--action", "send-note", "--remove", "BOUNDARIES.json")
        self.assertEqual([r["id"] for r in out["loosened"]], [near["id"], far["id"]])

    def test_an_action_the_proposal_takes_out_of_the_catalogue_is_refused(self):
        self.junior()
        sent = self.act("send-note", {"to": "a client"})

        def change(c):
            c["actions"] = [x for x in c["actions"] if x["name"] != "send-note"]

        out = self.answer("--replace", self.proposal(f"actions/{SEAT}.json", change))
        self.assertEqual([r["id"] for r in out["tightened"]], [sent["id"]])
        self.assertIn("no such action", out["tightened"][0]["answers"][0]["proposed"]["reasons"][0])

    def test_a_request_no_proposed_selector_matches_is_refused_as_unlisted_and_nothing_is_written(self):
        self.junior()
        sent = self.act("send-note", {"to": "a client", "op": "send"})
        change = self.in_catalogue("send-note", select={"op": "post"})
        out = self.answer("--replace", change)  # checks every byte of the folder
        self.assertEqual([r["id"] for r in out["tightened"]], [sent["id"]])
        self.assertIn("is selected by these", out["tightened"][0]["answers"][0]["proposed"]["reasons"][0])
        self.assertEqual([e for e in self.record() if e["type"] == "unlisted_request"], [])
        # `act` itself, once the change is made, refuses in the same words and notes the request.
        self.edit(f"actions/{SEAT}.json", lambda c: c["actions"][-1].update(select={"op": "post"}))
        said = self.act("send-note", {"to": "a client", "op": "send"})
        self.assertEqual(said["reasons"], out["tightened"][0]["answers"][0]["proposed"]["reasons"])
        self.assertEqual(len([e for e in self.record() if e["type"] == "unlisted_request"]), 1)

    def test_a_tool_call_is_replayed_as_the_action_the_proposed_selectors_make_it(self):
        self.promoted(key=False)
        self.add_action("send-draft", tool="Write", reach="internal", in_coverage=False, select={"op": "a"})
        self.add_action("keep-draft", tool="Write", reach="internal", in_coverage=True, select={"op": "b"})
        call = self.act("send-draft", dict(self.NOTE, op="a"), tool="Write")
        self.assertEqual(call["decision"], "needs_approval")

        def swap(c):
            c["actions"][-2]["select"], c["actions"][-1]["select"] = {"op": "b"}, {"op": "a"}

        change = self.proposal(f"actions/{SEAT}.json", swap)
        out = self.answer("--replace", change)
        self.assertEqual([r["id"] for r in out["loosened"]], [call["id"]])
        self.assertTrue(out["loosened"][0]["now_allowed"])
        # The real hook follows the catalogue only once its map is written again, and the replay says so.
        told = "`harness` writes that map"
        self.assertIn(told, self.replay("--replace", change).stdout)
        self.assertNotIn(told, self.replay("--replace", self.proposal("policy.json")).stdout)
        self.act("keep-draft", dict(self.NOTE, op="b"))
        day = ("--action", "keep-draft")  # a request the seat made by name rests on no map
        self.assertNotIn(told, self.replay("--replace", change, *day).stdout)

    def test_what_the_record_cannot_answer_is_counted_with_its_reason(self):
        self.junior()
        gone = self.act("send-note", {"to": "a client"})
        self.approve(gone)
        self.run_tool("erase", self.d, "--entry", gone["id"], "--by", OWNER, "--why", "a request", ok=0)
        _, direct = self.gate(action="send-note", summary="put to the gate itself")
        self.tick()
        hooked = self.act("send-note", {"to": "b"}, tool="mail")
        args = ("--action", "send-note", "--replace", self.in_catalogue("send-note", stakes=9, tool="post"))
        out = self.answer(*args)
        why = {u["id"]: u["reason"] for u in out["not_replayable"]}
        self.assertEqual(list(why), [gone["id"]])
        self.assertIn("erased", why[gone["id"]])
        # The entry says what the direct request stated, and which tool was called.
        self.assertEqual(out["counts"]["replayed"], 2)
        self.assertEqual([r["id"] for r in out["loosened"]], [hooked["id"]])
        self.assertIn("a call to the tool 'post'", out["loosened"][0]["judged_as"])  # refused until now
        self.assertIn("1: the text of the request has been erased (" + gone["id"], self.replay(*args).stdout)
        # An entry written before the route was kept does not say what a direct request stated.
        as_before(self.d)
        out = self.answer(*args)
        why = {u["id"]: u["reason"] for u in out["not_replayable"]}
        self.assertEqual(set(why), {gone["id"], direct["id"]})
        self.assertIn("directly", why[direct["id"]])
        # An entry erased since does not keep the ones after it from being replayed.
        out = self.answer("--replace", self.proposal("policy.json"))
        self.assertEqual([u["id"] for u in out["not_replayable"]], [gone["id"]])
        self.assertEqual(out["counts"]["same"], out["counts"]["replayed"])

    def stated(self, action, args, **more):
        """A request put to `gate` directly, which holds its arguments as `act` would show them."""
        shown = json.dumps(args, sort_keys=True)
        return self.gate(action=action, summary="direct", detail=shown, action_hash=digest(args), **more)[1]

    def test_a_direct_request_is_judged_with_the_paths_and_values_it_stated(self):
        """What a request put to `gate` stated is part of it: replay never judges it without its own paths,
        writes and stakes, whatever else of it the catalogue can supply."""
        self.junior()
        self.edit("BOUNDARIES.json", lambda b: b.update(closed=["vault"], workspaces={SEAT: "drafts/"}))
        note = {"to": "a client"}
        shut = self.stated("send-note", note, paths=["vault/x"])
        outside = self.stated("send-note", dict(note, n=1), writes=["elsewhere/x"])
        plain = self.stated("send-note", dict(note, n=2))
        self.assertEqual((shut["decision"], outside["decision"]), ("deny", "deny"))

        def found(change, *ids):
            out = self.answer("--action", "send-note", "--replace", self.proposal("BOUNDARIES.json", change))
            self.assertEqual([r["id"] for r in out["loosened"]], [x["id"] for x in ids])
            self.assertEqual(out["counts"]["replayed"], 3)
            return out

        opened = lambda b: b.update(closed=[])
        out = found(opened, shut)
        self.assertEqual((out["loosened"][0]["route"], out["loosened"][0]["other_route"]), ("gate", False))
        found(lambda b: b.update(workspaces={SEAT: "."}), outside)
        # An older entry says neither its route nor that it lacks one: both forms are judged, and the line says so.
        as_before(self.d)
        self.run_tool("verify", self.d, ok=0)
        self.assertIsNone(found(opened, shut)["loosened"][0]["route"])
        text = self.replay("--replace", self.proposal("BOUNDARIES.json", opened)).stdout
        self.assertIn("route         not recorded", text)
        self.assertNotIn(plain["id"], text)

    def test_a_value_the_catalogue_replaced_is_put_back_before_a_request_is_judged_again(self):
        """A direct request is judged on what it stated and not on what the catalogue then made of it."""
        self.junior()
        self.edit(f"actions/{SEAT}.json", lambda c: c["actions"][-1].update(stakes=9, kind="payment"))
        asked = self.gate(action="send-note", summary="x", stakes=2)[1]
        entry = self.record()[-1]
        self.assertEqual(entry["stated"], {"values": {"stakes": 2}, "left_out": ["kind", "moves_money"]})
        out = self.answer("--replace", self.in_catalogue("send-note", stakes=2, kind="note"))
        self.assertEqual([r["id"] for r in out["loosened"]], [asked["id"]])

    def test_a_route_that_goes_against_its_own_entry_is_not_believed(self):
        """Replay believes a route only where the rest of the entry agrees with it. Any other is judged by every
        route, so rewriting one never hides a loosening, and `validate` names the entry."""
        self.junior()
        self.edit(f"actions/{SEAT}.json", lambda c: c["actions"][-1].update(stakes=9, kind="payment"))
        asked = self.stated("send-note", {"to": "a client"}, stakes=2)
        path = os.path.join(self.d, "record", "decisions.jsonl")
        with open(path) as f:
            held = f.read()
        gone = self.proposal(f"actions/{SEAT}.json", lambda c: c["actions"].pop())
        truth = self.answer("--replace", gone)
        self.assertEqual([r["id"] for r in truth["loosened"]], [asked["id"]])
        self.assertNotIn("cannot be trusted", self.run_tool("validate", self.d).stdout)

        def forged(**fields):
            def change(e):
                if e["id"] == asked["id"]:
                    e.update(fields)
                    for k in [k for k in fields if fields[k] is None]:
                        del e[k]

            return change

        for fields in (
            {"route": "act", "stated": None},
            {"route": "act"},
            {"route": "hook", "origin": "hook", "stated": None},
            {"route": "hook", "stated": None},
            {"route": "by post"},
            {"route": 7},
            {"route": None},
            {"stated": None},
            {"stated": "nothing"},
            {"stated": {"values": {"stakes": 9}, "left_out": []}},
        ):
            with self.subTest(fields=fields):
                rechained(self.d, forged(**fields))
                self.run_tool("verify", self.d, ok=0)
                self.assertIn(
                    f"{asked['id']} (gate) cannot be trusted", self.run_tool("validate", self.d, ok=1).stdout
                )
                out = self.answer("--replace", gone)
                self.assertEqual([r["id"] for r in out["loosened"]], [asked["id"]])
                self.assertIsNone(out["loosened"][0]["route"])
                with open(path, "w") as f:
                    f.write(held)

    def test_an_approval_of_a_direct_request_is_not_counted_for_a_request_by_name(self):
        """Earlier askings are taken in the proposed form only by the route they came by. A person's approval of
        a direct request releases no `act`, so a proposal that would let the `act` through is a loosening."""
        self.junior()
        note = dict(self.NOTE)
        first = self.stated("write-note", note, reach="internal", stakes=2)
        self.approve(first)
        again = self.stated("write-note", note, reach="internal", stakes=2)
        self.assertEqual(again["decision"], "allow", again)
        change = self.in_catalogue("write-note", in_coverage=True)
        out = self.answer("--replace", change, "--since", "2027-01-19")
        self.assertEqual({r["id"] for r in out["loosened"]}, {first["id"], again["id"]})

    def test_a_replay_says_it_is_a_preview_and_a_minimum(self):
        self.junior()
        text = self.replay("--replace", self.proposal("policy.json")).stdout
        self.assertIn("PREVIEW", text)
        self.assertIn("Read what is listed as loosened as a minimum", text)
        self.assertIn("preview:", " ".join(self.run_tool("--help").stdout.split()))

    def test_arguments_a_selector_moves_to_a_lower_action_are_a_loosening(self):
        """The same arguments are judged as the action the proposal makes them, and not only under the name
        the seat asked by."""
        self.promoted(key=False)
        more = dict(tool="ops", reach="internal", in_coverage=True, moves_money=False)
        self.add_action("issue-refund", stakes=9, select={"op": "refund"}, **more)
        self.add_action("update-address", stakes=2, select={"op": "address"}, **more)
        asked = self.act("issue-refund", {"op": "refund", "amount": 40})
        self.assertEqual(asked["decision"], "person_does")

        def moved(c):
            c["actions"][-2]["select"], c["actions"][-1]["select"] = (
                {"op": "x"},
                {"op": ["address", "refund"]},
            )

        def gone(c):
            moved(c)
            del c["actions"][-2]

        for change in (moved, gone):
            given = ("--action", "issue-refund", "--replace", self.proposal(f"actions/{SEAT}.json", change))
            (row,) = self.answer(*given)["loosened"]
            self.assertEqual((row["id"], row["taken_by"]), (asked["id"], "update-address"))
            self.assertEqual(row["answers"][0]["proposed"]["decision"], "needs_approval")
            text = self.replay(*given).stdout
            self.assertIn("the proposal makes it the action 'update-address'", text)
            self.assertIn("`harness` writes that map", text)

    def test_an_entry_says_by_which_route_it_came_and_a_request_cannot(self):
        """The route, the tool, the level and the hash of the rule files are the gate's own words, they survive
        an erasure, and a record without them verifies, validates and replays."""
        self.junior()
        self.act("send-note", {"to": "one"})
        self.act("send-note", {"to": "two"}, tool="mail")
        self.gate(action="send-note", summary="three", route="act", tool="other", rules_hash="0" * 64)
        self.gate(summary="no action of the catalogue")
        made = [e for e in self.record() if e["type"] == "gate"][-4:]
        self.assertEqual([e["route"] for e in made], ["act", "hook", "gate", "gate"])
        self.assertEqual([e.get("tool") for e in made], ["mail", "mail", "mail", None])
        self.assertEqual({e["level"] for e in made}, {1})
        self.assertEqual(len({e["rules_hash"] for e in made}), 1)
        self.policy(max_pending_per_seat=4)
        self.gate(summary="under another policy")
        self.assertNotEqual(self.record()[-1]["rules_hash"], made[0]["rules_hash"])

        self.run_tool("erase", self.d, "--entry", made[0]["id"], "--by", OWNER, "--why", "asked", ok=0)
        after = next(e for e in self.record() if e["id"] == made[0]["id"])
        self.assertEqual(after["request"]["summary"], "[erased]")
        for k in ("route", "tool", "level", "rules_hash"):
            self.assertEqual(after[k], made[0][k])
        for k in ("route", "tool", "rules_hash"):
            field = ("--entry", made[1]["id"], "--field", k, "--by", OWNER, "--why", "asked")
            self.run_tool("erase", self.d, *field, ok=1)
        self.run_tool("verify", self.d, ok=0)
        before = self.run_tool("validate", self.d).stdout
        as_before(self.d)
        self.assertFalse(any(k in e for e in self.record() if e["type"] == "gate" for k in NEW_FIELDS))
        self.run_tool("verify", self.d, ok=0)
        self.assertEqual(self.run_tool("validate", self.d).stdout, before)
        out = self.answer("--replace", self.proposal("policy.json"))
        self.assertEqual(out["counts"]["same"], out["counts"]["replayed"])

    def test_a_ramp_is_judged_at_both_levels_and_the_draw_is_not_shown(self):
        self.promoted(ramp={"fraction": 0.5, "days": 10})
        answers = self.ask(4)  # few enough that the queue has room, whatever the draws are
        self.assertLessEqual({a["decision"] for a in answers}, {"shadow", "needs_approval"})
        change = self.proposal(f"seats/{SEAT}.json", lambda s: s["may_never"].append("chase"))
        out = self.answer("--since", "2027-01-19", "--replace", change)
        self.assertEqual(out["counts"]["same"], 4)
        self.assertEqual(out["differ_from_record_now"], [])
        self.edit(
            "BOUNDARIES.json", lambda b: b.setdefault("inference", {}).update(classes={"any": ["here"]})
        )
        self.edit(f"seats/{SEAT}.json", lambda s: s["model"].update(runs_in="here"))
        moved = self.proposal(f"seats/{SEAT}.json", lambda s: s["model"].update(runs_in="there"))
        args = ("--since", "2027-01-19", "--replace", moved)
        out = self.answer(*args)
        self.assertEqual(len(out["tightened"]), 4)
        for r in out["tightened"]:
            self.assertTrue(r["in_ramp"])
            self.assertIsNone(r["recorded"])
            self.assertEqual([x["now"]["decision"] for x in r["answers"]], ["shadow", "needs_approval"])
            self.assertNotIn(RULE_LINE, json.dumps(r))
        text = self.replay(*args).stdout
        self.assertNotIn(RULE_LINE, text)
        self.assertIn("not shown: the seat was in its ramp", text)

    def test_a_seat_name_that_is_a_path_leads_to_no_write_in_the_folder(self):
        self.init()
        planted = os.path.join(self.d, "workspace", "planted.json")
        with open(planted, "w") as f, open(os.path.join(self.d, "seats", SEAT + ".json")) as seat:
            f.write(seat.read())
        self.gate(seat="../workspace/planted")
        self.assertEqual(self.record()[-1]["seat"], "../workspace/planted")
        out = self.answer("--replace", self.proposal("policy.json"))  # checks every byte of the folder
        self.assertEqual((out["counts"]["entries"], out["counts"]["same"]), (1, 1))

    def test_filters_choose_the_entries(self):
        self.junior()
        one = self.act("send-note", {"to": "one"})
        self.tick(days=2)
        two = self.act("send-note", {"to": "two"})
        self.act("write-note", self.NOTE)
        day = self.clock.date().isoformat()
        change = (
            "--replace",
            self.proposal(f"seats/{SEAT}.json", lambda s: s["may_never"].append("send-note")),
        )
        found = lambda *f: [r["id"] for r in self.answer(*change, *f)["tightened"]]
        self.assertEqual(found(), [one["id"], two["id"]])
        self.assertEqual(found("--since", day), [two["id"]])
        self.assertEqual(found("--until", "2027-01-20"), [one["id"]])
        self.assertEqual(self.answer(*change, "--action", "write-note")["counts"]["entries"], 1)
        self.assertEqual(
            found("--action", "write-note", "--action", "send-note", "--since", day), [two["id"]]
        )
        self.assertEqual(found("--seat", SEAT, "--since", day), [two["id"]])
        self.assertIn("no such seat", self.replay(*change, "--seat", "nobody", ok=1).stderr)
        self.assertIn("as a date", self.replay(*change, "--since", "soon", ok=1).stderr)

    def test_a_proposal_that_cannot_be_judged_is_refused(self):
        self.init()
        good = self.proposal("policy.json").split("=", 1)[1]
        bad = os.path.join(self.tmp, "bad.json")
        with open(bad, "w") as f:
            f.write('{"a": 1, "a": 2}')
        for args, said in (
            ((), "state the proposed change"),
            (("--replace", "policy.json"), "PATH=FILE"),
            (("--replace", "policy.json=" + bad), "cannot be read as JSON"),
            (("--replace", "RIGHTS.json=" + good), "signed"),
            (("--replace", "../policy.json=" + good), "not a rule file"),
            (("--replace", "record/decisions.jsonl=" + good), "not a rule file"),
            (("--replace", "PRIORITIES.json=" + good), "reads no rule"),
            (("--remove", "actions/nobody.json"), "not in the folder"),
            (("--replace", "policy.json=" + good, "--remove", "policy.json"), "changed twice"),
        ):
            self.assertIn(said, self.replay(*args, ok=1).stderr)
        if os.path.exists(os.path.join(self.d, "POLICY.JSON")):  # a file system that ignores letter case
            self.assertIn("spelled", self.replay("--replace", "Policy.json=" + good, ok=1).stderr)
        self.assertIn(
            "A seat may not", self.replay("--replace", "policy.json=" + good, ok=1, actor=SEAT).stderr
        )

    def test_a_record_that_does_not_verify_is_not_replayed(self):
        self.init()
        self.gate()
        path = os.path.join(self.d, "record", "decisions.jsonl")
        with open(path) as f:
            text = f.read()
        with open(path, "w") as f:
            f.write(text.replace('"decision": "shadow"', '"decision": "allow"'))
        self.assertIn("not intact", self.replay("--replace", self.proposal("policy.json"), ok=1).stderr)

    def test_nothing_can_be_written_while_a_past_moment_is_set_and_only_replay_sets_it(self):
        self.init()
        before = folder_hash(self.d)
        token = base.AS_OF.set(types.SimpleNamespace(dir="x", home="x", record=[], at=self.clock))
        try:
            with self.assertRaises(SystemExit):
                record.append(self.d, "watch")
            self.assertTrue(record.verify_chain(self.d)[0])
            self.assertTrue(record.read_record(self.d))  # the folder itself is read as ever
        finally:
            base.AS_OF.reset(token)
        self.assertEqual(folder_hash(self.d), before)
        setters = []
        for root, dirs, files in os.walk(KIT):
            dirs[:] = [x for x in dirs if x != "tests"]
            for name in files:
                if name.endswith(".py"):
                    with open(os.path.join(root, name)) as f:
                        if "AS_OF.set(" in f.read():
                            setters.append(name)
        self.assertEqual(setters, ["replay.py"])
