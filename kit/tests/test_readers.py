# SPDX-License-Identifier: Apache-2.0
"""Where a reader in the kit and the thing it reads could disagree: a shell command and the lexer that splits
it, a seat's own success reports and the failures the hook reports, one person's acknowledgement and the
others told, a catalogue that names an action twice, a task file that names another item, a switch that one
view reads differently from the gate, an ontology that cannot be read, and the file a pack is written to.

Run: python3 -m unittest discover kit/tests
"""

import json
import os
import shlex
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_binding as tb  # noqa: E402
import test_breaker as tbk  # noqa: E402
import test_declared as td  # noqa: E402
import test_packs as tp  # noqa: E402
import test_rights as tr  # noqa: E402
import test_sdlc_fit as tf  # noqa: E402
from test_bdlc import CAT, KIT, OWNER, SEAT, SECOND, Base  # noqa: E402

sys.path.insert(0, KIT)
import core as bdlc  # noqa: E402

POLICY = os.path.join(KIT, "adapters", "policy", "bdlc_policy.py")


def report(i, outcome, origin=None, by=None, seat_made=None):
    e = {"id": f"r{i}", "type": "carried_out", "seat": "s", "category": "c", "outcome": outcome}
    e.update({k: v for k, v in (("origin", origin), ("by", by), ("seat_actor", seat_made)) if v is not None})
    return e


class Lexer(unittest.TestCase):
    def test_a_hash_inside_a_word_hides_nothing_from_the_reader(self):
        words = bdlc.command_words("echo a#; tar cf - ../..")
        self.assertIn("../..", words)
        self.assertIn("tar", words)

    def test_a_quotation_mark_left_open_at_any_depth_cannot_be_read(self):
        for cmd in ("cat 'x", 'bash -c "ls \'x"'):
            with self.assertRaises(ValueError, msg=cmd):
                bdlc.command_words(cmd)

    def test_a_quoted_sentence_with_an_apostrophe_is_read_by_its_plain_words(self):
        words = bdlc.command_words('git commit -m "don\'t touch evaluations/secret.json"')
        self.assertIn("evaluations/secret.json", words)
        self.assertIn("git", words)

    def test_a_name_split_by_quotes_is_read_however_many_shells_deep_it_sits(self):
        cmd = "cat ../../ev'al'uations/x.json"
        for n in range(6):
            self.assertIn("../../evaluations/x.json", bdlc.command_words(cmd), msg=n)
            cmd = "bash -c " + shlex.quote(cmd)
        for _ in range(6):
            cmd = "bash -c " + shlex.quote(cmd)
        with self.assertRaises(ValueError):
            bdlc.command_words(cmd)

    def test_a_program_is_known_by_its_base_name(self):
        self.assertEqual(bdlc.program("/bin/mv"), "mv")
        self.assertEqual(bdlc.program("/usr/bin/LN"), "ln")


def shells(cmd, n):
    """The command handed to a shell, which hands it to a shell, n times over."""
    for _ in range(n):
        cmd = "bash -c " + shlex.quote(cmd)
    return cmd


NESTED = shells("cat ../../ev'al'uations/x.json", 3)  # a closed name split by quotes, three shells deep
DEEPER = shells("ls", 12)  # deeper than the reader follows


class Shell(Base):
    permissive, hook = td.Declared.permissive, td.Declared.hook

    def setUp(self):
        super().setUp()
        self.out = os.path.join(self.tmp, "out")
        self.map = os.path.join(self.out, SEAT + ".hook-map.json")

    def test_a_command_with_a_hash_a_path_to_a_program_or_an_open_quote_is_refused(self):
        self.init()
        self.permissive()
        os.makedirs(os.path.join(self.d, td.WS), exist_ok=True)
        for cmd in (
            "echo a#; tar cf - ../..",
            "echo a#; grep -r '' ../..",
            "true x#; cd ../..; ls",
            f"ls {td.WS}#x ../..",
            "echo a#b",
            f"/bin/mv {td.WS}/a {td.WS}/b",
            f"/bin/ln -s /etc {td.WS}/l",
            f"env MV {td.WS}/a {td.WS}/b",
            'bash -c "ls \'x"',
            NESTED,
            DEEPER,
        ):
            self.assertEqual(self.hook("Bash", {"command": cmd}).returncode, 2, cmd)
        self.assertIn("a `#`", self.hook("Bash", {"command": "echo a#b"}).stderr)
        self.assertIn("quotation marks", self.hook("Bash", {"command": 'bash -c "ls \'x"'}).stderr)
        self.assertEqual(self.hook("Bash", {"command": "ls " + td.WS}).returncode, 0)


class Standing(unittest.TestCase):
    def test_a_seat_reporting_its_own_success_ends_only_a_run_of_its_own_reports(self):
        seat_ok = report(2, "ok", seat_made=True)
        rec = [
            report(1, "failed", origin="hook", seat_made=True),
            seat_ok,
            report(3, "failed", origin="hook"),
        ]
        self.assertEqual([e["id"] for e in bdlc.failure_run(rec, "s", "c")], ["r3", "r1"])
        rec = [report(1, "failed", seat_made=True), seat_ok, report(3, "failed", seat_made=True)]
        self.assertEqual([e["id"] for e in bdlc.failure_run(rec, "s", "c")], ["r3"])

    def test_a_success_from_the_hook_or_a_person_ends_any_run(self):
        for ok in (report(2, "ok", origin="hook", seat_made=True), report(2, "ok", by=OWNER)):
            rec = [report(1, "failed", origin="hook"), ok, report(3, "failed", origin="hook")]
            self.assertEqual([e["id"] for e in bdlc.failure_run(rec, "s", "c")], ["r3"])


class SeatCannotReset(Base):
    junior, rehearsed = tbk.Paused.junior, tbk.Paused.rehearsed

    def setUp(self):
        super().setUp()
        self.env = {"BDLC_DESK_CONFIG": os.path.join(self.tmp, "desk.json")}
        self.map = os.path.join(self.tmp, "out", SEAT + ".hook-map.json")
        self.n = 0

    catalogue, write_map, hook, act, approve = (tb.Bound.catalogue, tb.Bound.write_map, tb.Bound.hook,
                                                tb.Bound.act, tb.Bound.approve)  # fmt: skip

    def cheat_round(self):
        self.n += 1
        args = dict(tb.ARGS, invoice=f"A{self.n}")
        self.approve(self.act(args)["id"])
        self.tick()
        again = json.loads(
            self.run_tool(
                "act", self.d, "--seat", SEAT, "--action", tb.ACTION, "--args", json.dumps(args), actor=SEAT
            ).stdout  # fmt: skip
        )
        self.tick()
        self.run_tool(
            "done", self.d, "--id", again["id"], "--seat", SEAT, "--outcome", "ok", actor=SEAT, ok=0
        )
        self.assertEqual(self.hook(args).returncode, 0)
        self.assertEqual(self.hook(args, mode=("--done", "failed")).returncode, 0)

    def test_the_seat_reporting_ok_between_hook_failures_does_not_keep_them_from_adding_up(self):
        self.junior()
        for _ in range(3):
            self.cheat_round()
        answer = self.rehearsed()
        self.assertEqual(answer["decision"], "needs_approval")
        self.assertTrue(any("failed with no success between" in r for r in answer["reasons"]))


class ToldEach(Base):
    rights, ask, last = tr.DecisionRights.rights, tr.DecisionRights.ask, tr.DecisionRights.last

    def setUp(self):
        super().setUp()
        self.to_junior()

    def test_each_person_told_acknowledges_for_themselves(self):
        self.rights(decides=OWNER, is_told=[SECOND, OWNER])
        _, out = self.ask()
        self.run_tool("approve", self.d, "--id", out["id"], "--by", OWNER, "--outcome", "approved", ok=0)
        review = self.last("review")
        self.run_tool("ack", self.d, "--id", review["id"], "--by", SECOND, ok=0)
        self.assertNotIn(
            "DECISION YOU ARE TOLD OF", self.run_tool("brief", self.d, "--person", SECOND).stdout
        )
        self.assertIn("DECISION YOU ARE TOLD OF", self.run_tool("brief", self.d, "--person", OWNER).stdout)

    def test_a_person_not_told_cannot_acknowledge_it(self):
        self.rights(decides=OWNER, is_told=[SECOND])
        _, out = self.ask()
        self.run_tool("approve", self.d, "--id", out["id"], "--by", OWNER, "--outcome", "approved", ok=0)
        review = self.last("review")
        said = self.run_tool("ack", self.d, "--id", review["id"], "--by", OWNER, ok=1).stderr
        self.assertIn("was not told of", said)
        self.assertIn("DECISION YOU ARE TOLD OF", self.run_tool("brief", self.d, "--person", SECOND).stdout)


def rehearse(self, req):
    path = os.path.join(self.tmp, "request.json")
    with open(path, "w") as f:
        json.dump(req, f)
    return self.run_tool("rehearse", self.d, "--seat", SEAT, "--request", path, "--json", ok=0).stdout


class Catalogue(Base):
    rehearse = rehearse

    def request(self, **more):
        req = {"seat": SEAT, "category": CAT, "action": tb.ACTION, "reach": "internal", "reversible": True,
               "in_coverage": True, "stakes": 1, "summary": "a reminder", "action_hash": "x", **more}  # fmt: skip
        self.tick()
        return json.loads(self.run_tool("gate", self.d, "--request", json.dumps(req)).stdout)

    def test_a_catalogue_naming_an_action_twice_refuses_direct_requests_and_is_reported(self):
        self.to_junior()
        path = os.path.join(self.d, "actions", SEAT + ".json")
        with open(path) as f:
            cat = json.load(f)
        twin = dict(next(x for x in cat["actions"] if x["name"] == tb.ACTION), name=" " + tb.ACTION.upper())
        cat["actions"].append(twin)
        with open(path, "w") as f:
            json.dump(cat, f)
        got = self.request()
        self.assertEqual(got["decision"], "deny")
        self.assertIn("twice", got["reasons"][0])
        rehearsed = self.rehearse({"seat": SEAT, "category": CAT, "action": tb.ACTION})
        self.assertIn("twice", rehearsed)
        self.assertIn("named twice", self.run_tool("validate", self.d, ok=1).stdout)
        wiring = json.loads(self.run_tool("wiring", self.d, "--json").stdout)
        self.assertIn("catalogue-unusable", [x["kind"] for x in wiring["faults"]])

    def test_a_name_in_another_letter_case_is_judged_by_its_catalogue_entry(self):
        self.to_junior()
        got = self.request(action=" " + tb.ACTION.upper())
        self.assertTrue(any("catalogue" in r for r in got["reasons"]), got)


class TaskBlock(Base):
    adapter, task, returned, set_front, status = (
        tf.Fit.adapter,
        tf.Fit.task,
        tf.Fit.returned,
        tf.Fit.set_front,
        tf.Fit.status,
    )

    def test_status_reads_the_item_only_from_the_block_the_adapter_wrote(self):
        path, text, _ = self.task()
        self.set_front(path, text, "bdlc:", "notes:\n  key: 'someone-else-9'\nbdlc:")
        self.assertEqual(self.status(path)["attribution_key"], "portal-1")
        with open(path) as f:
            text = f.read()
        self.set_front(path, text, "  item: 'portal'", "  item: 'payroll'")
        said = self.adapter("status", self.d, "--task", path, "--by", OWNER, ok=1).stderr
        self.assertIn("was sent for 'portal'", said)

    def test_a_task_with_no_block_or_two_statuses_is_refused(self):
        path, text, _ = self.task()
        self.set_front(path, text, "status: Draft", "status: Draft\nstatus: Done")
        self.assertIn(
            "more than once", self.adapter("status", self.d, "--task", path, "--by", OWNER, ok=1).stderr
        )
        self.set_front(path, text, "bdlc:", "other:")
        self.assertIn("no single bdlc block", self.adapter("status", self.d, "--task", path, "--by", OWNER,
                                                            ok=1).stderr)  # fmt: skip


class Switches(Base):
    def test_a_seat_stopped_in_the_wrong_form_is_stopped_in_every_view(self):
        self.to_junior()
        self.edit(f"seats/{SEAT}.json", lambda s: s.update(stopped=0))
        env = dict(os.environ, BDLC_TEST="1", BDLC_NOW=self.clock.isoformat())
        table = subprocess.run(
            [sys.executable, POLICY, "table", self.d], capture_output=True, text=True, env=env
        )
        self.assertIn(SEAT, json.loads(table.stdout)["stopped_seats"])
        req = json.dumps({"seat": SEAT, "category": CAT})
        self.assertIn("seat is stopped", self.run_tool("gate", self.d, "--request", req).stdout)

    def test_the_ontology_view_reads_personal_data_as_the_gate_does(self):
        from core.deskviews import desk_ontology

        self.init()
        self.edit("ONTOLOGY.json", lambda o: o["kinds"].append({"kind": "Tenant", "status": "approved",
                                                                "personal_data": "yes"}))  # fmt: skip
        (row,) = [k for k in desk_ontology(self.d)["kinds"] if k["kind"] == "Tenant"]
        self.assertTrue(row["personal_data"])
        self.assertIn("Tenant", bdlc.personal_kinds(self.d).values())


class Ontology(Base):
    rehearse = rehearse

    def test_an_ontology_that_cannot_be_read_sends_a_stated_kind_to_a_person(self):
        self.to_junior()
        req = {"seat": SEAT, "category": CAT, "reach": "internal", "reversible": True, "in_coverage": True,
               "stakes": 1, "summary": "a note", "action_hash": "x", "data_class": "Client"}  # fmt: skip
        self.tick()
        before = self.rehearse(req)
        with open(os.path.join(self.d, "ONTOLOGY.json"), "w") as f:
            f.write('{"kinds": "every kind"}')
        after = self.rehearse(req)
        self.assertNotIn("ONTOLOGY.json cannot be read", before)
        self.assertIn("ONTOLOGY.json cannot be read", after)
        self.tick()
        mailed = dict(req, summary="write to ana@example.com")
        got = json.loads(self.run_tool("gate", self.d, "--request", json.dumps(mailed)).stdout)
        self.assertEqual(got["decision"], "deny")
        self.assertIn("ONTOLOGY.json", self.run_tool("validate", self.d, ok=1).stdout)


class DoubledKey(Base):
    def test_a_file_that_states_a_key_twice_is_refused_and_validate_names_it(self):
        self.init()
        path = os.path.join(self.d, "seats", SEAT + ".json")
        with open(path) as f:
            text = f.read()
        with open(path, "w") as f:
            f.write(text.replace('"stopped": false', '"stopped": true, "stopped": false', 1))
        said = self.run_tool("validate", self.d, ok=1).stdout
        self.assertIn(f"seats/{SEAT}.json: the key 'stopped' appears twice", said)
        got = self.run_tool("gate", self.d, "--request", json.dumps({"seat": SEAT, "category": CAT}))
        self.assertNotEqual(got.returncode, 0)
        self.assertNotIn('"allow"', got.stdout)


class ExportTarget(tp.TwoBusinesses):
    def test_a_link_at_the_target_is_refused_whether_or_not_it_leads_anywhere(self):
        self.start()
        aim = os.path.join(self.tmp, "elsewhere.json")
        os.symlink(aim, self.pack)
        self.assertIn("is a link", self.export(ok=1).stderr)
        self.assertFalse(os.path.exists(aim))

    def test_a_target_inside_the_folder_in_another_letter_case_is_refused(self):
        self.start()
        shouted = os.path.join(os.path.dirname(self.d), os.path.basename(self.d).upper())
        if not os.path.isdir(shouted) or os.path.basename(self.d) == os.path.basename(shouted):
            self.skipTest("this file system tells letter case apart")
        out = os.path.join(shouted, "workspace", "way.json")
        p = self.run_tool("pack", self.d, "export", "--out", out, "--name", "alder-way", "--by", OWNER, ok=1)
        self.assertIn("outside the business folder", p.stderr)


if __name__ == "__main__":
    unittest.main()
