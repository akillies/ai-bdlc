"""Work waiting on a person: the `watch` and `brief` flag, and the notify adapter that points a person
back to the kit.

Run: python3 -m unittest discover kit/tests
"""

import hashlib
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_bdlc import KIT, OWNER, SEAT, SECOND, Base  # noqa: E402

NOTIFY = os.path.join(KIT, "adapters", "notify", "bdlc_notify.py")
SUMMARY = "Remind the Hale account about invoice 4410"


def hash_folder(folder):
    h = hashlib.sha256()
    for root, _, files in sorted(os.walk(folder)):
        for name in sorted(files):
            path = os.path.join(root, name)
            h.update(path.encode())
            with open(path, "rb") as f:
                h.update(f.read())
    return h.hexdigest()


class Waiting(Base):
    def setUp(self):
        super().setUp()
        self.to_junior()
        self.out = os.path.join(self.tmp, "out")
        os.makedirs(self.out)
        self.sent = os.path.join(self.out, "sent.jsonl")
        self.state = os.path.join(self.out, "state.json")

    def ask(self, summary=SUMMARY):
        code, out = self.gate(reach="one_client", correctable=True, stakes=2, summary=summary)
        self.assertIn(out["decision"], ("needs_approval", "person_leads"), out)
        return out["id"]

    def notify(self, *more, env=None):
        e = dict(os.environ, BDLC_TEST="1", BDLC_NOW=self.clock.isoformat(), **(env or {}))
        return subprocess.run([sys.executable, NOTIFY, self.d, *more], capture_output=True, text=True, env=e)

    def messages(self):
        if not os.path.exists(self.sent):
            return []
        with open(self.sent) as f:
            return [json.loads(x) for x in f if x.strip()]


class Flag(Waiting):
    def test_watch_names_the_person_the_count_and_the_oldest_after_the_figure(self):
        first = self.ask()
        self.tick(days=1)
        self.assertNotIn("WAITING", self.run_tool("watch", self.d, ok=0).stdout)
        self.tick(days=2)
        self.ask("A second reminder")
        line = next(x for x in self.run_tool("watch", self.d, ok=0).stdout.splitlines() if "WAITING" in x)
        self.assertIn(OWNER, line)
        self.assertIn("1 item has waited more than 2 days", line)
        self.assertIn(first, line)
        self.assertIn("3 days", line)
        self.assertIn("holds up every seat", line)  # the plain reason

    def test_the_figure_is_set_in_policy_and_watch_records_nothing_new_for_it(self):
        self.ask()
        self.tick(days=1)
        self.edit("policy.json", lambda p: p.update(waiting_days_before_flag=0.5))
        self.assertIn("WAITING", self.run_tool("watch", self.d, ok=0).stdout)
        self.run_tool("validate", self.d, ok=0)
        log = os.path.join(self.d, "record", "decisions.jsonl")
        with open(log) as f:
            before = len(f.read().splitlines())
        self.run_tool("watch", self.d, ok=0)
        with open(log) as f:
            after = len(f.read().splitlines())
        self.assertEqual(after - before, 1)  # the one `watch` entry, as before

    def test_a_decided_item_stops_the_flag(self):
        i = self.ask()
        self.tick(days=3)
        self.assertIn("WAITING", self.run_tool("watch", self.d, ok=0).stdout)
        self.run_tool("approve", self.d, "--id", i, "--by", OWNER, "--outcome", "approved", ok=0)
        self.assertNotIn("WAITING", self.run_tool("watch", self.d, ok=0).stdout)

    def test_the_decider_sees_another_persons_stalled_queue_and_nobody_else_does(self):
        self.ask()
        self.tick(days=3)
        sys.path.insert(0, KIT)
        import core

        rec = core.read_record(self.d)
        for e in rec:
            if e["type"] == "gate" and e.get("pending"):
                e["approver"] = SECOND  # as if the decision rights had sent it to the second person
        pol = core.policy(self.d)
        self.addCleanup(os.environ.pop, "BDLC_TEST", None)
        self.addCleanup(os.environ.pop, "BDLC_NOW", None)
        os.environ.update(BDLC_TEST="1", BDLC_NOW=self.clock.isoformat())
        self.assertIn("WAITING " + SECOND, "\n".join(core.waitflag.others_stalled(self.d, rec, pol, OWNER)))
        self.assertEqual(core.waitflag.others_stalled(self.d, rec, pol, SECOND), [])
        self.assertEqual(core.waitflag.others_stalled(self.d, rec, pol, "Nobody"), [])
        own = self.run_tool("brief", self.d, "--person", OWNER, ok=0).stdout
        self.assertNotIn("WAITING " + OWNER, own)  # their own queue is the brief itself


class Adapter(Waiting):
    def test_one_message_a_person_points_back_to_the_kit_and_writes_nothing(self):
        first = self.ask()
        self.tick(days=1)
        self.ask("A second reminder")
        before = hash_folder(self.d)
        p = self.notify("--to", self.sent)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(hash_folder(self.d), before)  # nothing in the folder, and so nothing in the record
        [m] = self.messages()
        self.assertEqual((m["person"], m["count"]), (OWNER, 2))
        self.assertEqual(m["oldest"]["id"], first)
        self.assertIn("2 items wait for " + OWNER, m["text"])
        self.assertIn(first + "  [seat wrote: " + SUMMARY + "]", m["text"])
        self.assertIn("bdlc.py", m["text"])
        self.assertIn(f"brief {os.path.realpath(self.d)} --person '{OWNER}'", m["text"])
        self.assertIn("approves nothing", m["text"])
        self.assertNotIn("action_hash", m["text"])
        self.assertNotIn("detail", m["text"])

    def test_a_person_is_told_once_and_reminded_only_after_the_figure(self):
        self.ask()
        self.notify("--to", self.sent, "--since", self.state)
        self.assertEqual(len(self.messages()), 1)
        self.tick(minutes=60)
        self.notify("--to", self.sent, "--since", self.state)
        self.assertEqual(len(self.messages()), 1)  # told already
        new = self.ask("A newer item")
        self.notify("--to", self.sent, "--since", self.state)
        self.assertEqual(len(self.messages()), 2)
        self.assertEqual(self.messages()[1]["count"], 1)
        self.assertIn(new, self.messages()[1]["text"])
        self.tick(days=3)  # both now past the figure, and the last message is old enough
        self.notify("--to", self.sent, "--since", self.state)
        self.assertEqual(self.messages()[2]["count"], 2)
        self.tick(days=1)
        self.notify("--to", self.sent, "--since", self.state)
        self.assertEqual(len(self.messages()), 3)
        with open(self.state) as f:
            self.assertEqual(len(json.load(f)["announced"]), 2)

    def test_a_decided_item_leaves_the_state_and_a_stalled_item_is_not_told_twice_in_a_run(self):
        i = self.ask()
        self.notify("--to", self.sent, "--since", self.state)
        self.run_tool("approve", self.d, "--id", i, "--by", OWNER, "--outcome", "approved", ok=0)
        self.notify("--to", self.sent, "--since", self.state)
        with open(self.state) as f:
            self.assertEqual(json.load(f)["announced"], {})
        self.assertEqual(len(self.messages()), 1)

    def test_a_program_gets_the_message_on_standard_input_and_the_name_in_the_environment(self):
        self.ask()
        prog = os.path.join(self.out, "keep.py")
        with open(prog, "w") as f:
            f.write(
                "import os, sys\n"
                f"open({self.sent!r}, 'a').write(os.environ['BDLC_NOTIFY_PERSON'] + '|' + sys.stdin.read())\n"
            )
        p = self.notify("--command", f"{sys.executable} {prog}")
        self.assertEqual(p.returncode, 0, p.stderr)
        with open(self.sent) as f:
            text = f.read()
        self.assertTrue(text.startswith(OWNER + "|1 item waits for " + OWNER))

    def test_a_failing_program_is_reported_and_the_item_is_announced_again_next_time(self):
        self.ask()
        p = self.notify("--command", f"{sys.executable} -c 'import sys; sys.exit(3)'", "--since", self.state)
        self.assertEqual(p.returncode, 1)
        self.assertIn("NOT DELIVERED to " + OWNER, p.stderr)
        self.assertIn("exited 3", p.stderr)
        with open(self.state) as f:
            self.assertEqual(json.load(f)["announced"], {})
        p = self.notify("--command", "no-such-program-here")
        self.assertEqual(p.returncode, 1)
        self.assertIn("could not be run", p.stderr)

    def test_a_program_that_hangs_is_stopped_and_the_other_people_are_still_told(self):
        sys.path.insert(0, os.path.join(KIT, "adapters", "notify"))
        import bdlc_notify

        self.ask()
        item = {"id": "r1", "kind": "approval", "seat": SEAT, "summary": "x", "ts": "2027-01-04T08:00:00"}
        self.addCleanup(setattr, bdlc_notify, "queue_items", bdlc_notify.queue_items)
        bdlc_notify.queue_items = lambda rec: {"Ann": [item], "Bea": [item]}
        script = os.path.join(self.out, "hang.py")
        with open(script, "w") as f:
            f.write(
                "import os, sys, time\n"
                "if os.environ['BDLC_NOTIFY_PERSON'] == 'Ann': time.sleep(30)\n"
                f"open({self.sent!r}, 'a').write(os.environ['BDLC_NOTIFY_PERSON'])\n"
            )
        self.addCleanup(os.environ.pop, "BDLC_TEST", None)
        self.addCleanup(os.environ.pop, "BDLC_NOW", None)
        os.environ.update(BDLC_TEST="1", BDLC_NOW=self.clock.isoformat())
        with self.assertRaises(SystemExit) as stop:
            bdlc_notify.main([self.d, "--command", f"{sys.executable} {script}", "--timeout", "1"])
        self.assertEqual(stop.exception.code, 1)
        with open(self.sent) as f:
            self.assertEqual(f.read(), "Bea")

    def test_files_inside_the_business_folder_are_refused_and_a_stranger_is_named(self):
        self.ask()
        before = hash_folder(self.d)
        p = self.notify("--to", os.path.join(self.d, "sent.jsonl"))
        self.assertEqual(p.returncode, 1)
        self.assertIn("outside the business folder", p.stderr)
        p = self.notify("--since", os.path.join(self.d, "workspace", "state.json"))
        self.assertEqual(p.returncode, 1)
        p = self.notify("--person", "Nobody")
        self.assertIn("not a listed person", p.stderr)
        self.assertEqual(hash_folder(self.d), before)

    def test_nothing_waiting_sends_nothing_and_printing_is_the_default(self):
        self.assertEqual(self.notify().stdout, "")
        self.ask()
        out = self.notify().stdout
        self.assertIn("1 item waits for " + OWNER, out)
        self.assertEqual(self.notify("--person", SECOND).stdout, "")
