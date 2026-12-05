"""Safeguards a seat, or a person with access to the folder, might try to get round: what may never be
written to the record, who a request may speak for, and what a seat can change about itself.

Run: python3 -m unittest discover kit/tests
"""

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_bdlc import CAT, KIT, OWNER, SEAT, Base  # noqa: E402

sys.path.insert(0, KIT)
from core import screen  # noqa: E402


class Screen(Base):
    def raw(self):
        with open(os.path.join(self.d, "record", "decisions.jsonl")) as f:
            return f.read()

    def test_what_counts_as_contact_details_and_what_does_not(self):
        for text in (
            "jane@acme.test", "jane＠acme.test", "+1 250 555 0142", "+442079460958", "2505550142", "250-5550142",
            "(250) 555-0142", "020 7946 0958", {"phone": 2505550142}, {"jane@acme.test": 1},
        ):  # fmt: skip
            self.assertTrue(screen.has_contact(text), text)
        for text in (
            "react@18.3.1", "git@github.com:org/repo", "INV 100-200-3000", "margin +15.2 (2026) - 10.1",
            "ref 250-555-0142", "1700000000", {"at": 1700000000}, "version 2.5.1 of 2026-12-04", "3 of 30 cases",
        ):  # fmt: skip
            self.assertFalse(screen.has_contact(text), text)

    def test_what_counts_as_a_secret_and_what_does_not(self):
        for value in (
            {"password": "hunter2"}, {"pwd": "x1"}, {"apiKey": "abc"}, {"mfa_code": "123456"}, {"cookie": "sid=1"},
            {"auth": "Bearer abcdefghijklmnopqrstuv"}, {"password": 123456}, {"a": [{"One-Time-Code": "9"}]},
            "sk-abcdefghijklmnopqrstuvwx", "AKIAABCDEFGHIJKLMNOP", "password: hunter2", "ghp_" + "a" * 24,
        ):  # fmt: skip
            self.assertTrue(screen.has_secret(value), value)
        for value in (
            {"tokens": 500}, {"token_budget": "low"}, "reset the client's password by Friday", {"pin": "board"},
            "the password policy: rotate every quarter", {"password": ""}, "task-12 passed",
        ):  # fmt: skip
            self.assertFalse(screen.has_secret(value), value)

    def test_no_command_writes_a_secret_or_contact_details_to_the_record(self):
        self.init()
        self.edit("BOUNDARIES.json", lambda b: b.update(by_reference=["client-contact"]))
        self.env = {"BDLC_ACTOR": "seat:" + SEAT}
        action = bdlc_actions(self.d)[0]["name"]
        ask = (
            "ask",
            self.d,
            "--seat",
            SEAT,
            "--purpose",
            "p",
            "--recommendation",
            "r",
            "--if-no-answer",
            "wait",
        )
        attempts = (
            ("act", self.d, "--seat", SEAT, "--action", action, "--args", '{"password":"hunter2-correct-horse"}'),
            ("act", self.d, "--seat", SEAT, "--action", action, "--args", '{"to":"jane@acme.test"}'),
            ("act", self.d, "--seat", SEAT, "--action", "mail jane@acme.test ghp_" + "a" * 24),
            (*ask, "--question", "password: hunter2 / +1 250 555 0142"),
            (*ask, "--question", "May I write to jane@acme.test?"),
            ("lessons", self.d, "propose", "--seat", SEAT, "--text", "Use code AKIAABCDEFGHIJKLMNOP for jane"),
            ("log", self.d, "run", "--seat", SEAT, "--category", CAT, "--tokens", "5", "--routine", "jane@acme.test"),
        )  # fmt: skip
        before = self.raw()
        for attempt in attempts:
            p = self.run_tool(*attempt)
            self.assertNotEqual(p.returncode, 0, attempt)
            self.assertEqual(self.raw(), before, attempt)
        self.run_tool(*ask, "--question", "May I write to client C-104?", ok=0)
        self.env = {}
        # A person's note is screened for secrets too. Contact details in it are the person's to judge.
        note = ("attest", self.d, "staff-told", "--by", OWNER, "--note")
        self.assertNotEqual(self.run_tool(*note, "the login is password: hunter2!").returncode, 0)
        self.run_tool(*note, "told jane@acme.test by email", ok=0)


def bdlc_actions(d):
    with open(os.path.join(d, "actions", SEAT + ".json")) as f:
        return json.load(f)["actions"]


class SeatLimits(Base):
    def seat(self):
        with open(os.path.join(self.d, "seats", SEAT + ".json")) as f:
            return json.load(f)

    def record(self):
        with open(os.path.join(self.d, "record", "decisions.jsonl")) as f:
            return [json.loads(x) for x in f if x.strip()]

    def test_a_seat_asks_for_itself_only(self):
        self.init()
        other = next(n[:-5] for n in sorted(os.listdir(os.path.join(self.d, "seats"))) if n != SEAT + ".json")
        n = len(self.record())
        self.env = {"BDLC_ACTOR": "seat:" + other}
        for _ in range(12):  # enough identical requests to stop the seat they name, were they counted
            self.tick()
            code, out = self.gate(summary="the same again", tokens=10**9)
            self.assertEqual((code, out["decision"]), (3, "deny"))
            self.assertIn("asks for itself only", out["reasons"][0])
        self.assertEqual(len(self.record()), n)
        self.env = {"BDLC_ACTOR": "seat:" + SEAT}
        self.assertEqual(self.gate(summary="its own work")[1]["decision"], "shadow")

    def test_a_seat_cannot_start_itself_or_raise_its_own_budget(self):
        self.init()
        self.run_tool("stop", self.d, "--seat", SEAT, "--by", OWNER, ok=0)
        self.edit(f"seats/{SEAT}.json", lambda s: s.update(stopped=False))
        self.assertEqual(self.gate()[1]["reasons"], ["seat is stopped"])
        self.run_tool("stop", self.d, "--seat", SEAT, "--resume", "--by", OWNER, ok=0)
        self.assertEqual(self.gate()[1]["decision"], "shadow")
        self.edit(f"seats/{SEAT}.json", lambda s: s["limits"].update(tokens_per_week=10**12))
        self.tick()
        self.assertIn("disagree about this seat's budgets", self.gate()[1]["reasons"][0])
        self.edit(f"seats/{SEAT}.json", lambda s: s["limits"].update(tokens_per_week=400000))
        self.run_tool(
            "set", self.d, "tokens_per_week", "--seat", SEAT, "--value", "300000", "--by", OWNER, ok=0
        )
        self.assertEqual(self.gate(summary="after the lever")[1]["decision"], "shadow")
        for tokens in (5e9, "500", True, -1):
            code, out = self.gate(tokens=tokens)
            self.assertEqual(
                (code, out["reasons"]), (3, ["tokens must be a whole number, zero or more"]), tokens
            )

    def test_a_loop_is_stopped_even_when_each_request_differs(self):
        self.init()
        self.edit("policy.json", lambda p: p.update(max_same_action_per_hour=6))
        for i in range(6):
            self.tick(minutes=0)
            self.assertEqual(
                self.gate(action="send_reminder", summary=f"attempt {i}")[1]["decision"], "shadow"
            )
        code, out = self.gate(action="send_reminder", summary="attempt 6")
        self.assertIn("has been asked for 6 times", out["reasons"][0])
        self.assertEqual(self.record()[-1]["type"], "stop")
        self.assertEqual(self.gate(action="other")[1]["reasons"], ["seat is stopped"])

    def test_requests_past_the_hourly_limit_leave_one_entry(self):
        self.init()
        self.edit("policy.json", lambda p: p.update(max_requests_per_hour=3))
        for i in range(3):
            self.gate(summary=f"piece {i}")
        n = len(self.record())
        for i in range(4):
            self.assertEqual(self.gate(summary=f"more {i}")[0], 3)
        rec = self.record()
        self.assertEqual([e["type"] for e in rec[n:]], ["rate_limited"])
        self.assertEqual((rec[-1]["seat"], rec[-1]["limit"]), (SEAT, 3))


if __name__ == "__main__":
    unittest.main()
