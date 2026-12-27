# SPDX-License-Identifier: Apache-2.0
"""The AI-SDLC adapter against the formats that project's readiness check and backlog use today:
the five task statuses, a task that waits on a precondition, the archive folder, the twenty-criteria
bound, and phrases the readiness check reads as unfinished.

Run: python3 -m unittest discover kit/tests
"""

import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_bdlc import KIT, OWNER, Base  # noqa: E402

SDLC = os.path.join(KIT, "adapters", "ai-sdlc", "bdlc_sdlc.py")


class Fit(Base):
    def adapter(self, *args, ok=0):
        env = dict(os.environ, BDLC_TEST="1", BDLC_NOW=self.clock.isoformat())
        p = subprocess.run([sys.executable, SDLC, *args], capture_output=True, text=True, env=env)
        self.assertEqual(p.returncode, ok, p.stdout + p.stderr)
        return p

    def task(self, intent="Clients upload year-end documents", constraints=0):
        self.init()
        self.edit(
            "PRIORITIES.json",
            lambda p: p["items"].append(
                {
                    "id": "portal",
                    "title": "Client portal",
                    "lane": "grow-the-business",
                    "tier": 2,
                    "size": "medium",
                }
            ),
        )
        more = []
        for i in range(constraints):
            more += ["--constraint", f"Constraint number {i + 1} holds"]
        self.run_tool("to-engineering", self.d, "--item", "portal", "--by", OWNER, "--intent", intent,
                      "--key", "portal-1", *more, ok=0)  # fmt: skip
        self.repo = os.path.join(self.tmp, "repo")
        p = self.adapter("task", self.d, "--key", "portal-1", "--id", "APP-12", "--repo", self.repo)
        path = next(x for x in p.stdout.splitlines() if x.endswith(".md"))
        with open(path) as f:
            return path, f.read(), p.stdout

    def returned(self):
        with open(os.path.join(self.d, "record", "decisions.jsonl")) as f:
            return [json.loads(x) for x in f.read().splitlines() if '"from_engineering"' in x][-1]

    def set_front(self, path, text, old, new):
        with open(path, "w") as f:
            f.write(text.replace(old, new, 1))

    def status(self, path):
        self.adapter("status", self.d, "--task", path, "--by", OWNER)
        return self.returned()

    def test_draft_and_needs_clarification_map_to_a_question(self):
        path, text, _ = self.task(constraints=1)
        for name in ("Draft", "Needs Clarification"):
            self.set_front(path, text, "status: To Do", f"status: {name}")
            self.assertEqual(self.status(path)["status"], "needs_clarification")

    def test_a_task_that_waits_is_waiting_and_not_stopped(self):
        path, text, _ = self.task(constraints=1)
        held = text.replace(
            "status: To Do",
            "status: To Do\ndispatchable: false\ndispatchableReason: 'Waiting on a signed vendor contract'",
            1,
        )
        with open(path, "w") as f:
            f.write(held)
        got = self.status(path)
        self.assertEqual(got["status"], "waiting")
        self.assertIn("signed vendor contract", got["note"])
        brief = self.run_tool("brief", self.d, "--person", OWNER, ok=0).stdout
        self.assertIn("WAITING", brief)
        self.assertIn("signed vendor contract", brief)
        self.assertNotIn("park the item", brief)
        self.assertNotIn("STOPPED BY ENGINEERING", self.run_tool("rank", self.d, ok=0).stdout)

    def test_a_blocked_reason_also_waits_and_no_reason_is_stopped(self):
        path, text, _ = self.task(constraints=1)
        self.set_front(
            path, text, "status: To Do", "status: To Do\nblocked:\n  reason: 'Needs staging access'"
        )
        self.assertEqual(self.status(path)["status"], "waiting")
        self.set_front(path, text, "status: To Do", "status: To Do\ndispatchable: false")
        self.assertEqual(self.status(path)["status"], "stopped")

    def test_a_done_task_is_shipped_even_if_it_kept_a_block(self):
        path, text, _ = self.task(constraints=1)
        self.set_front(path, text, "status: To Do", "status: Done\nblocked:\n  reason: 'old'")
        self.assertEqual(self.status(path)["status"], "shipped")

    def test_a_finished_task_is_found_in_the_completed_folder(self):
        path, text, _ = self.task(constraints=1)
        done = os.path.join(os.path.dirname(os.path.dirname(path)), "completed")
        os.makedirs(done)
        with open(os.path.join(done, os.path.basename(path)), "w") as f:
            f.write(text.replace("status: To Do", "status: Done", 1))
        os.remove(path)
        self.assertEqual(self.status(path)["status"], "shipped")
        self.adapter("status", self.d, "--task", path + ".missing", "--by", OWNER, ok=1)

    def test_more_than_twenty_criteria_keep_all_and_pass_the_count(self):
        path, text, out = self.task(constraints=23)
        boxes = re.findall(r"^- \[ \] #(\d+) ", text, re.M)
        self.assertEqual(len(boxes), 20)
        for i in range(21, 24):
            self.assertIn(f"Constraint number {i} holds", text)
        self.assertLess(text.index("## Further requirements"), text.index("## Acceptance Criteria"))
        self.assertIn("3 requirements beyond", out)

    def test_twenty_criteria_are_left_alone(self):
        _, text, _ = self.task(constraints=20)
        self.assertNotIn("Further requirements", text)

    def test_a_task_with_no_criteria_is_a_draft_with_no_checklist(self):
        _, text, out = self.task()
        self.assertIn("status: Draft", text)
        self.assertNotIn("- [ ]", text)
        self.assertNotIn("TO BE WRITTEN", text)
        self.assertIn("Draft", out)

    def test_business_text_that_reads_as_unfinished_is_named(self):
        _, _, out = self.task(intent="We are not sure which format, a placeholder will do", constraints=1)
        self.assertIn("'not sure'", out)
        self.assertIn("'placeholder'", out)
        _, _, quiet = self.task_again()
        self.assertNotIn("reads as unfinished", quiet)

    def task_again(self):
        self.tmp_reset()
        return self.task(constraints=1)

    def tmp_reset(self):
        import shutil

        shutil.rmtree(self.d, ignore_errors=True)
        shutil.rmtree(os.path.join(self.tmp, "repo"), ignore_errors=True)


if __name__ == "__main__":
    import unittest

    unittest.main()
