"""Rehearsal: what the gate would decide at another level. It writes nothing, uses the gate's own path,
and no request can reach the level it substitutes.

Run: python3 -m unittest discover kit/tests
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_bdlc import CAT, SEAT, Base  # noqa: E402

ACTION = "send-" + CAT


def folder_hash(d):
    """Every file's path and bytes, so any added, removed or changed file shows."""
    h = hashlib.sha256()
    for root, dirs, files in os.walk(d):
        dirs.sort()
        for name in sorted(files):
            p = os.path.join(root, name)
            h.update(os.path.relpath(p, d).encode())
            with open(p, "rb") as f:
                h.update(f.read())
    return h.hexdigest()


class Rehearsal(Base):
    def rehearse(self, *args, ok=0):
        return self.run_tool("rehearse", self.d, "--seat", SEAT, *args, ok=ok)

    def test_table_states_it_is_a_rehearsal_and_writes_nothing(self):
        self.init()
        before = folder_hash(self.d)
        p = self.rehearse()
        self.assertEqual(folder_hash(self.d), before)
        first = p.stdout.splitlines()[0]
        self.assertIn("REHEARSAL", first)
        self.assertIn("Nothing was recorded", first)
        self.assertIn("No approval or allow shown here permits anything", first)
        self.assertIn(ACTION, p.stdout)
        for n in range(4):
            self.assertIn(f"level {n}:", p.stdout)

    def test_json_covers_every_level_and_writes_nothing(self):
        self.init()
        before = folder_hash(self.d)
        out = json.loads(self.rehearse("--json").stdout)
        self.assertEqual(folder_hash(self.d), before)
        self.assertTrue(out["rehearsal"])
        self.assertFalse(out["recorded"])
        row = next(r for r in out["rows"] if r["action"] == ACTION)
        self.assertEqual([x["level"] for x in row["answers"]], [0, 1, 2, 3])
        self.assertEqual(row["answers"][0]["decision"], "shadow")
        self.assertTrue(all(x["reasons"] for x in row["answers"]))

    def test_answer_at_the_current_level_is_the_real_one(self):
        self.to_junior()
        self.assertEqual(self.level(), 1)
        req = {
            "seat": SEAT, "category": CAT, "reversible": True, "correctable": True,
            "in_coverage": True, "reach": "internal", "stakes": 2, "tokens": 100,
        }  # fmt: skip
        path = os.path.join(self.tmp, "request.json")
        with open(path, "w") as f:
            json.dump(req, f)
        before = folder_hash(self.d)
        rehearsed = json.loads(self.rehearse("--request", path, "--level", "1", "--json").stdout)
        self.assertEqual(folder_hash(self.d), before)
        code, real = self.gate(
            **{k: v for k, v in req.items() if k not in ("seat", "category")}, category=CAT
        )
        self.assertEqual(rehearsed["rows"][0]["answers"][0]["decision"], real["decision"])
        self.assertEqual(rehearsed["rows"][0]["answers"][0]["reasons"], real["reasons"])
        # A higher level can change the answer where the real one waits for a person.
        up = json.loads(self.rehearse("--request", path, "--json").stdout)["rows"][0]["answers"]
        self.assertEqual(up[0]["decision"], "shadow")
        self.assertEqual(len(up), 4)

    def test_a_level_above_the_cap_is_refused(self):
        self.init()
        self.edit(f"seats/{SEAT}.json", lambda s: s["categories"][CAT].update(max_level=1))
        p = self.rehearse("--level", "2", ok=1)
        self.assertIn("outside 0 to 1", p.stderr)

    def test_unknown_action_is_refused(self):
        self.init()
        self.assertIn("no such action", self.rehearse("--action", "nope", ok=1).stderr)

    def test_a_request_cannot_set_the_level_of_a_real_gate_call(self):
        self.init()
        for extra in ({"level": 3}, {"as_if_level": 3}, {"as_if_level": 3, "level": 3, "reach": "internal"}):
            self.tick()
            code, out = self.gate(**extra)
            self.assertEqual(out["decision"], "shadow", out)
            self.assertTrue(any("level 0" in r for r in out["reasons"]), out)
        self.assertEqual(self.level(), 0)

    def test_the_level_parameter_is_not_reachable_from_commands(self):
        kit = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        users = []
        for root, dirs, files in os.walk(kit):
            dirs[:] = [x for x in dirs if x != "tests"]
            for name in files:
                if name.endswith(".py"):
                    with open(os.path.join(root, name)) as f:
                        if "as_if_level" in f.read():
                            users.append(name)
        users.sort()
        self.assertEqual(
            users, ["gate.py", "rehearse.py"]
        )  # the MCP server, `act` and the hook never pass it
