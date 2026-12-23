# SPDX-License-Identifier: Apache-2.0
"""The edges of the kit: what engineering returns reaches the brief, the priority list and compute; a seat
reports what became of an allowed action over MCP; the week's carry has one source; and the commands
`retire`, `demote`, `ack` and `hud` each have a test.

Run: python3 -m unittest discover kit/tests
"""

import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_bdlc import CAT, KIT, OWNER, SEAT, SECOND, Base  # noqa: E402

MCP = os.path.join(KIT, "bdlc_mcp.py")
META = {
    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
    "io.modelcontextprotocol/clientCapabilities": {},
}


class Edges(Base):
    def ready(self):
        if not os.path.exists(os.path.join(self.d, "PRIORITIES.json")):
            self.init()

    def seat_file(self):
        with open(os.path.join(self.d, "seats", SEAT + ".json")) as f:
            return json.load(f)

    def record(self, type_):
        with open(os.path.join(self.d, "record", "decisions.jsonl")) as f:
            return [e for e in map(json.loads, f) if e["type"] == type_]

    def send(self, key="m-1", by=OWNER):
        self.ready()
        self.one_item()
        return self.run_tool(
            "to-engineering",
            self.d,
            "--item",
            "month-end",
            "--by",
            by,
            "--intent",
            "Close faster",
            "--key",
            key,
        )

    def back(self, status, *more, key="m-1", by=OWNER, ok=0):
        self.tick()
        return self.run_tool(
            "from-engineering", self.d, "--key", key, "--by", by, "--status", status, *more, ok=ok
        )

    def mcp(self, who, tool, **arguments):
        env = dict(os.environ, BDLC_TEST="1", BDLC_NOW=self.clock.isoformat())
        call = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": tool, "arguments": arguments, "_meta": META},
        }
        p = subprocess.run(
            [sys.executable, MCP, "--dir", self.d, *who],
            capture_output=True,
            text=True,
            env=env,
            input=json.dumps(call) + "\n",
        )
        return json.loads(p.stdout.splitlines()[0])["result"]

    # ------------------------------------------------------------- engineering returns

    def test_a_seat_cannot_record_what_engineering_returned(self):
        self.send()
        seat = {"BDLC_ACTOR": "seat:" + SEAT}
        env = dict(os.environ, BDLC_TEST="1", BDLC_NOW=self.clock.isoformat(), **seat)
        base = [sys.executable, os.path.join(KIT, "bdlc.py"), "from-engineering", self.d]
        for who in (OWNER, "Nobody Listed"):
            p = subprocess.run(
                [*base, "--key", "m-1", "--status", "shipped", "--by", who],
                capture_output=True,
                text=True,
                env=env,
            )
            self.assertEqual(p.returncode, 1, p.stdout)
        self.assertIn("a seat may not", p.stderr)
        self.back("shipped", by="Nobody Listed", ok=1)
        self.assertEqual(self.record("from_engineering"), [])
        self.back("shipped")
        (e,) = self.record("from_engineering")
        self.assertEqual((e["by"], e["item"]), (OWNER, "month-end"))

    def test_the_mcp_tool_for_a_return_offers_every_status_the_command_accepts(self):
        self.ready()
        listed = json.loads(
            subprocess.run(
                [sys.executable, MCP, "--dir", self.d, "--person", OWNER],
                capture_output=True,
                text=True,
                input=json.dumps(
                    {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {"_meta": META}}
                )
                + "\n",
            ).stdout.splitlines()[0]
        )["result"]["tools"]
        tool = next(t for t in listed if t["name"] == "record_from_engineering")
        self.send()
        self.assertIn("needs_clarification", tool["inputSchema"]["properties"]["status"]["enum"])
        said = self.mcp(
            ["--person", OWNER], "record_from_engineering", key="m-1", status="needs_clarification"
        )
        self.assertFalse(said.get("isError"), said)
        self.assertEqual(self.record("from_engineering")[0]["by"], OWNER)

    def test_a_return_reaches_compute_the_brief_and_the_priority_list(self):
        self.send()
        self.back("in_progress", "--cost", "1200")
        self.back("shipped", "--cost", "5000", "--note", "Live on the new host")
        rows = json.loads(self.run_tool("compute", self.d, "--json", ok=0).stdout)
        (row,) = [r for r in rows if r.get("source") == "engineering"]
        self.assertEqual(
            (row["key"], row["cost"]), ("engineering: month-end", 5000)
        )  # the latest total, not a sum
        self.assertEqual(
            {r["cost"] for r in rows if r.get("source") != "engineering"}, {0.0}
        )  # seat spend is its own
        brief = self.run_tool("brief", self.d, "--person", OWNER, ok=0).stdout
        self.assertIn("FROM ENGINEERING", brief)
        self.assertIn("SHIPPED", brief)
        self.assertIn("Live on the new host", brief)
        self.assertNotIn("FROM ENGINEERING", self.run_tool("brief", self.d, "--person", SECOND, ok=0).stdout)
        (shipped,) = [e for e in self.record("from_engineering") if e["status"] == "shipped"]
        self.run_tool("ack", self.d, "--id", shipped["id"], "--by", OWNER, ok=0)
        self.assertNotIn("FROM ENGINEERING", self.run_tool("brief", self.d, "--person", OWNER, ok=0).stdout)
        self.assertNotIn("STOPPED BY ENGINEERING", self.run_tool("rank", self.d, ok=0).stdout)
        out = self.back("stopped", "--note", "Needs a vendor contract").stdout
        self.assertIn("stopped", out)
        ranked = self.run_tool("rank", self.d, ok=0).stdout
        self.assertIn("STOPPED BY ENGINEERING", ranked)
        self.assertIn("Needs a vendor contract", ranked)
        self.assertIn("STOPPED", self.run_tool("brief", self.d, "--person", OWNER, ok=0).stdout)
        self.back("in_progress")  # a later return replaces the mark
        self.assertNotIn("STOPPED BY ENGINEERING", self.run_tool("rank", self.d, ok=0).stdout)

    # ------------------------------------------------------------- seat done over MCP

    def test_a_seat_reports_over_mcp_what_became_of_an_allowed_action(self):
        self.to_junior()
        seat = ["--seat", SEAT]
        args = {"invoice": "A1", "body": "Your invoice is overdue."}
        action = "send-" + CAT
        self.edit(
            f"actions/{SEAT}.json",
            lambda c: [x.update(correctable=True) for x in c["actions"] if x["name"] == action],
        )
        first = json.loads(
            self.mcp(seat, "request_action", action=action, arguments=args)["content"][0]["text"]
        )
        self.run_tool("approve", self.d, "--id", first["id"], "--by", OWNER, "--outcome", "approved", ok=0)
        again = json.loads(
            self.mcp(seat, "request_action", action=action, arguments=args)["content"][0]["text"]
        )
        self.assertEqual(again["decision"], "allow", again)
        said = self.mcp(seat, "report_done", id=again["id"], outcome="ok", note="sent")
        self.assertFalse(said.get("isError"), said)
        (done,) = self.record("carried_out")
        self.assertEqual((done["ref"], done["outcome"], done["seat"]), (again["id"], "ok", SEAT))
        twice = self.mcp(seat, "report_done", id=again["id"], outcome="failed")
        self.assertTrue(twice["isError"])  # one report for one entry

    # ------------------------------------------------------------- the week

    def test_carry_shows_what_the_week_close_carried_and_open_shows_the_retro(self):
        self.ready()
        role = self.seat_file()["role"]
        week = lambda *a, ok=0: self.run_tool(  # noqa: E731
            "week", self.d, *a, "--briefcase", "seat:" + SEAT, "--by", OWNER, ok=ok
        )
        week("draft", "--week", "2027-W01")
        home = os.path.join(self.d, "rhythm", "seat-" + SEAT, "2027-W01")
        with open(os.path.join(home, "retro.json")) as f:
            retro = json.load(f)
        retro["change"] = [{"text": "Check the ledger before drafting"}]
        retro["correct"] = [{"text": "Stop rounding up the hours"}]
        with open(os.path.join(home, "retro.json"), "w") as f:
            json.dump(retro, f)
        with open(os.path.join(home, "carry.json")) as f:
            carry = json.load(f)
        carry["take"] = [{"text": "Chase the March invoices"}]
        with open(os.path.join(home, "carry.json"), "w") as f:
            json.dump(carry, f)
        week("close", "--week", "2027-W01")
        self.tick(days=7)
        opened = week("open", "--week", "2027-W02").stdout
        self.assertIn("to change: Check the ledger before drafting", opened)
        self.assertIn("to correct: Stop rounding up the hours", opened)
        path = self.run_tool("carry", self.d, "--role", role, "--week", "2027-W02", ok=0).stdout.strip()
        with open(path) as f:
            note = f.read()
        self.assertIn("Chase the March invoices", note)
        with open(os.path.join(home, "carry.json"), "w") as f:
            f.write(json.dumps(dict(carry, take=[{"text": "Edited after the close"}])))
        os.remove(path)
        path = self.run_tool("carry", self.d, "--role", role, "--week", "2027-W02", ok=0).stdout.strip()
        with open(path) as f:
            self.assertNotIn("Edited after the close", f.read())  # a changed carry is passed to nobody

    # ------------------------------------------------------------- commands that had no test

    def test_a_role_is_retired_by_a_person_and_a_seat_may_not(self):
        self.ready()
        role = self.seat_file()["role"]
        env = {"BDLC_ACTOR": "seat:" + SEAT}
        p = subprocess.run(
            [sys.executable, os.path.join(KIT, "bdlc.py"), "retire", self.d, "--role", role, "--by", OWNER],
            capture_output=True,
            text=True,
            env=dict(os.environ, BDLC_TEST="1", **env),
        )
        self.assertEqual(p.returncode, 1)
        self.run_tool("retire", self.d, "--role", "no-such-role", "--by", OWNER, ok=1)
        self.run_tool("retire", self.d, "--role", role, "--by", OWNER, "--reason", "no longer needed", ok=0)
        self.assertFalse(os.path.exists(os.path.join(self.d, "seats", SEAT + ".json")))
        self.assertTrue(os.listdir(os.path.join(self.d, "retired")))  # files are kept
        self.run_tool("verify", self.d, ok=0)

    def test_a_person_demotes_a_seat_and_a_stranger_cannot(self):
        self.to_junior()
        self.assertEqual(self.level(), 1)
        self.run_tool(
            "demote",
            self.d,
            "--seat",
            SEAT,
            "--category",
            CAT,
            "--trigger",
            "boundary_statement",
            "--by",
            "Nobody",
            ok=1,
        )
        self.assertEqual(self.level(), 1)
        out = self.run_tool(
            "demote",
            self.d,
            "--seat",
            SEAT,
            "--category",
            CAT,
            "--trigger",
            "boundary_statement",
            "--by",
            OWNER,
            ok=0,
        )
        self.assertIn("boundary_statement", out.stdout)
        self.assertEqual(self.level(), 0)

    def test_a_flag_is_acknowledged_by_a_person_once_it_exists(self):
        self.ready()
        self.run_tool("ack", self.d, "--id", "no-such-id", "--by", OWNER, ok=1)
        self.send()
        self.back("stopped")
        (e,) = self.record("from_engineering")
        self.run_tool("ack", self.d, "--id", e["id"], "--by", "Nobody", ok=1)
        self.run_tool("ack", self.d, "--id", e["id"], "--by", OWNER, "--note", "seen", ok=0)
        (ack,) = self.record("acknowledged")
        self.assertEqual((ack["ref"], ack["by"]), (e["id"], OWNER))

    def test_the_hud_serves_the_levers_view_on_this_machine_only(self):
        self.ready()
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        env = dict(os.environ, BDLC_TEST="1", BDLC_NOW=self.clock.isoformat())
        p = subprocess.Popen(
            [sys.executable, os.path.join(KIT, "bdlc.py"), "hud", self.d, "--port", str(port)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env,
        )
        try:
            url = f"http://127.0.0.1:{port}/"
            for _ in range(50):
                try:
                    page = urllib.request.urlopen(url, timeout=2)
                    break
                except OSError:
                    time.sleep(0.1)
            else:
                self.fail("the hud did not start")
            self.assertEqual(page.status, 200)
            self.assertIn("default-src 'none'", page.headers["Content-Security-Policy"])
            other = urllib.request.Request(url, headers={"Host": "attacker.example"})
            with self.assertRaises(urllib.error.HTTPError) as refused:
                urllib.request.urlopen(other, timeout=2)
            self.assertEqual(refused.exception.code, 403)
        finally:
            p.terminate()
            p.communicate(timeout=10)
