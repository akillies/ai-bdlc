# SPDX-License-Identifier: Apache-2.0
"""What a review of the ramp after promotion and of `audit-import` found, each held in place: imported
verdicts are dated by the chain and an acceptance adds to nothing, and a map of verdict words leaves a trace; the ramp key is closed to the seat, refused when other accounts can read it, and what the
gate itself saw is shown; malformed chains get one plain sentence.

Run: python3 -m unittest discover kit/tests
"""

import json
import os
import subprocess
import sys
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_audit_import import SDLC, Helpers, bdlc_sdlc, review  # noqa: E402
from test_bdlc import CAT, KIT, OWNER, SEAT  # noqa: E402
from test_ramp import RampBase  # noqa: E402

sys.path.insert(0, KIT)
from core import desktools  # noqa: E402
from core.ramp import RAMP_DRAWN, ramp_state  # noqa: E402

HOOK = os.path.join(KIT, "adapters", "claude-code", "gate-hook.py")
POLICY = os.path.join(KIT, "adapters", "policy", "bdlc_policy.py")


def minimum(t):
    return next(c for c in t["checks"] if c["check"] == "minimum count at this level")


class ImportedCountedOnce(Helpers):
    def exported(self):
        path = os.path.join(self.tmp, "audit.jsonl")
        subprocess.run([sys.executable, SDLC, "audit-export", self.d, "--out", path], check=True,
                       capture_output=True, env=dict(os.environ, BDLC_TEST="1"))  # fmt: skip
        with open(path) as f:
            return [json.loads(x) for x in f if x.strip()]

    def test_a_chain_exported_from_this_folder_is_refused(self):
        self.to_junior()
        self.evidence(3)
        self.stated_on()
        before = self.trust()
        chain = self.exported()
        self.assertIn("exported from this business folder", self.importing(chain, ok=1).stderr)
        # The folder mark taken out and the chain hashed again: its entries are still this record's.
        bare = []
        for e in chain:
            e = json.loads(json.dumps(e))
            e["details"]["bdlc"].pop("folder", None)
            bare.append(e)
        self.assertIn("of this record", self.importing(bdlc_sdlc.chain(bare), ok=1).stderr)
        after = self.trust()
        self.assertEqual((minimum(after), after["wilson_lower"]), (minimum(before), before["wilson_lower"]))
        self.assertNotIn("evidence_imported", [e["type"] for e in self.record()])

    def test_a_review_naming_another_seat_or_kind_of_task_is_refused(self):
        self.init()
        other = review("approved", 1, resource="seat/another-seat")
        self.assertIn("names the seat 'another-seat'", self.importing(bdlc_sdlc.chain([other]), ok=1).stderr)
        other = review("approved", 2, details={"bdlc": {"outcome": "approved", "category": "elsewhere"}})
        self.assertIn("kind of task 'elsewhere'", self.importing(bdlc_sdlc.chain([other]), ok=1).stderr)
        mine = review("approved", 3, resource="seat/" + SEAT, details={"bdlc": {"category": CAT}})
        self.importing(bdlc_sdlc.chain([mine]))

    def test_imported_acceptances_raise_neither_the_count_nor_any_rate(self):
        self.to_junior()
        self.evidence(3)
        self.inproc("log", self.d, "reversal", "--seat", SEAT, "--category", CAT, "--by", OWNER,
                    "--note", "undone", ok=0)  # fmt: skip
        self.stated_on()
        before = self.trust()
        self.tick(days=1)
        when = self.clock.isoformat() + "Z"
        self.importing(bdlc_sdlc.chain([review("approved", i, stamp=when) for i in range(30)]))
        after = self.trust()
        self.assertEqual(after["evidence"]["imported"]["dated_in_this_level"], 30)
        self.assertEqual((after["reviewed"], minimum(after)), (before["reviewed"], minimum(before)))
        for rate in ("acceptance", "wilson_lower", "reversal_rate"):
            self.assertEqual(after[rate], before[rate], rate)
        rounds = [c for c in after["checks"] if c["check"] == "review rounds"]
        self.assertEqual(rounds, [c for c in before["checks"] if c["check"] == "review rounds"])
        shown = self.inproc("trust", self.d, "--seat", SEAT, "--category", CAT, ok=0).stdout
        self.assertIn("The 30 accepted and minor edit verdicts are shown and not counted", shown)


class DatedByTheChain(Helpers):
    def test_only_verdicts_dated_inside_the_level_count(self):
        self.to_junior()
        self.stated_on()
        days_before = next(c for c in self.trust()["checks"] if c["check"] == "minimum time at level")
        self.tick(days=2)
        old = "2026-05-04T10:00:00Z"  # before the level began
        inside = self.clock.isoformat() + "Z"
        later = "2031-01-01T00:00:00Z"  # after the import, so not yet a review at all
        chain = [review("approved", 1, stamp=old), review("approved", 2, stamp=inside)]
        chain += [review("approved", 3, stamp=later), review("approved", 4, stamp="last week")]
        self.importing(bdlc_sdlc.chain(chain))
        e = self.record()[-1]
        self.assertEqual(e["by_day"][old[:10]], {"accepted": 1})
        self.assertEqual(e["undated"], 1)
        t = self.trust()
        self.assertEqual(t["evidence"]["imported"]["dated_in_this_level"], 1)
        self.assertEqual(t["reviewed"], 0)
        days_after = next(c for c in t["checks"] if c["check"] == "minimum time at level")
        self.assertEqual(days_after["ok"], days_before["ok"])  # time at level is the record's alone


class MapLeavesATrace(Helpers):
    def test_the_map_is_recorded_and_raising_a_rejection_needs_a_reason(self):
        self.init()
        table = os.path.join(self.tmp, "map.json")
        with open(table, "w") as f:
            json.dump({"rejected": "accepted"}, f)
        chain = bdlc_sdlc.chain([review("rejected", 1), review("rejected", 2)])
        p = self.importing(chain, "--map", table, ok=1)
        self.assertIn("--map-reason", p.stderr)
        self.importing(chain, "--map", table, "--map-reason", "their scale calls a pass rejected")
        e = self.record()[-1]
        with open(table, "rb") as f:
            import hashlib

            self.assertEqual(e["map_hash"], hashlib.sha256(f.read()).hexdigest())
        self.assertEqual(
            e["map_changes"], [{"word": "rejected", "built_in": "rejected", "mapped": "accepted", "count": 2}]
        )
        self.assertEqual(e["map_override_reason"], "their scale calls a pass rejected")
        shown = self.inproc("trust", self.d, "--seat", SEAT, "--category", CAT, ok=0).stdout
        self.assertIn("used a map of verdict words: 'rejected' read as accepted", shown)
        self.assertIn("their scale calls a pass rejected", shown)

    def test_a_map_of_a_word_outside_the_table_records_its_hash_the_word_and_the_reason(self):
        self.init()
        table = os.path.join(self.tmp, "map.json")
        with open(table, "w") as f:
            json.dump({"looks good": "accepted"}, f)
        chain = bdlc_sdlc.chain([review("looks good", 1), review("approved", 2)])
        self.importing(chain, "--map", table, "--map-reason", "their word for accepted")
        e = self.record()[-1]
        self.assertEqual(len(e["map_hash"]), 64)
        self.assertEqual([x["word"] for x in e["map_changes"]], ["looks good"])
        self.assertEqual(e["map_override_reason"], "their word for accepted")


class MalformedChains(Helpers):
    def run_import(self, chain_bytes=None, map_bytes=None, chain_path=None):
        path = chain_path or os.path.join(self.tmp, "bad.jsonl")
        if chain_bytes is not None:
            with open(path, "wb") as f:
                f.write(chain_bytes)
        more = []
        if map_bytes is not None:
            table = os.path.join(self.tmp, "bad-map.json")
            with open(table, "wb") as f:
                f.write(map_bytes)
            more = ["--map", table]
        env = dict(os.environ, BDLC_TEST="1", BDLC_NOW=self.clock.isoformat())
        p = subprocess.run([sys.executable, SDLC, "audit-import", self.d, "--chain", path, "--seat", SEAT,
                            "--category", CAT, "--by", OWNER, *more], capture_output=True, text=True, env=env)  # fmt: skip
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertNotIn("Traceback", p.stderr)
        self.assertNotIn("could not finish", p.stderr)
        self.assertEqual(len(p.stderr.strip().splitlines()), 1, p.stderr)
        return p.stderr

    def test_each_fault_is_one_plain_sentence_naming_the_file(self):
        self.init()
        good = (json.dumps(bdlc_sdlc.chain([review("approved", 1)])[0]) + "\n").encode()
        self.assertIn("nested too deeply", self.run_import(b"[" * 100000 + b"]" * 100000 + b"\n"))
        self.assertIn("not text in UTF-8", self.run_import(b'{"a": "\xff"}\n'))
        self.assertIn("NaN or Infinity", self.run_import(b'{"a": Infinity}\n'))
        self.assertIn("cannot be read", self.run_import(chain_path=os.path.join(self.tmp, "absent.jsonl")))
        self.assertIn("bad-map.json is not JSON", self.run_import(good, map_bytes=b"{not json"))
        self.assertIn("must be one JSON object", self.run_import(good, map_bytes=b'{"x": ["accepted"]}'))
        self.assertIn("bad.jsonl", self.run_import(b'{"a": Infinity}\n'))


class HandTypedImports(Helpers):
    def typed(self, **fields):
        """An import entry written into the record by hand, the chain made good again."""
        rec = self.record()
        rec.append(dict(rec[-1], type="evidence_imported", seat=SEAT, category=CAT, by=OWNER, **fields))
        import core

        prev = ""
        for i, e in enumerate(rec):
            e["id"], e["prev"] = f"r{i + 1:06d}", prev
            e["hash"] = prev = core.entry_hash(e)
        with open(os.path.join(self.d, "record", "decisions.jsonl"), "w") as f:
            f.write("".join(json.dumps(e, sort_keys=True) + "\n" for e in rec))

    def test_a_huge_or_unreadable_count_is_skipped_and_reported(self):
        self.to_junior()
        self.stated_on()
        self.tick(days=1)
        day = self.clock.date().isoformat()
        self.typed(verdicts={"accepted": 10**9}, by_day={day: {"accepted": 10**9}})
        started = time.monotonic()
        t = self.trust()
        self.assertLess(time.monotonic() - started, 20)
        self.assertEqual(t["evidence"]["imported"]["chains"], 0)
        self.assertEqual(len(t["evidence"]["imported"]["set_aside"]), 1)
        self.assertIn("is not read", self.run_tool("validate", self.d).stdout)
        self.typed(verdicts={"accepted": "many"})
        self.assertEqual(self.trust()["evidence"]["imported"]["chains"], 0)
        self.assertIn("not a whole number", self.run_tool("validate", self.d).stdout)


class RampKeyAndGate(RampBase):
    def test_a_key_other_accounts_can_read_is_not_used(self):
        self.promoted(ramp={"fraction": 1, "days": 10})
        os.chmod(self.keyfile, 0o644)
        why = self.trust()["ramp"]["why"]
        self.assertIn("other than its owner", why)
        self.assertIn("chmod 600", why)
        self.assertEqual({a["decision"] for a in self.ask(3)}, {"shadow"})

    def test_trust_shows_what_the_gate_itself_saw(self):
        self.promoted(ramp={"fraction": 1, "days": 10})
        key = self.env.pop("BDLC_RAMP_KEY")  # the gate runs without the key
        self.ask(2)
        self.env["BDLC_RAMP_KEY"] = key  # and trust in a shell that has it
        t = self.trust()["ramp"]
        self.assertIsNone(t["why"])
        self.assertIn("no ramp key is set", t["gate_last_saw"]["why"])
        text = self.run_tool("trust", self.d, "--seat", SEAT, "--category", CAT, ok=0).stdout
        self.assertIn("had no key to draw with", text)
        self.assertIn("This differs from what this shell finds", text)
        answers = self.ask(2, "with")
        self.assertIn(RAMP_DRAWN, answers[0]["reasons"])
        self.assertTrue(self.trust()["ramp"]["gate_last_saw"]["drew"])

    def hooked(self, call, rules):
        path = os.path.join(self.tmp, "map.json")
        with open(path, "w") as f:
            json.dump({"rules": rules}, f)
        env = dict(os.environ, BDLC_DIR=self.d, BDLC_SEAT=SEAT, BDLC_HOOK_MAP=path, BDLC_TEST="1", **self.env)
        return subprocess.run([sys.executable, HOOK], input=json.dumps(call), capture_output=True, text=True,
                              env=env)  # fmt: skip

    def test_the_hook_closes_the_key(self):
        self.init()
        self.env["BDLC_RAMP_KEY"] = self.keyfile
        self.run_tool("ramp", self.d, "key", "--by", OWNER, ok=0)
        other = os.path.join(self.tmp, "elsewhere.txt")
        with open(other, "w") as f:
            f.write("x")
        read = [{"tool": "Read", "skip": True}, {"tool": "Bash", "skip": True}]
        self.assertEqual(
            self.hooked({"tool_name": "Read", "tool_input": {"file_path": other}}, read).returncode, 0
        )
        p = self.hooked({"tool_name": "Read", "tool_input": {"file_path": self.keyfile}}, read)
        self.assertEqual(p.returncode, 2)
        self.assertIn("ramp key", p.stderr)
        p = self.hooked({"tool_name": "Bash", "tool_input": {"command": "cat " + self.keyfile}}, read)
        self.assertEqual(p.returncode, 2)
        p = self.hooked({"tool_name": "Bash", "tool_input": {"command": "cat " + self.tmp + "/*.key"}}, read)
        self.assertEqual(p.returncode, 2)
        p = self.hooked({"tool_name": "Read", "tool_input": {"file_path": self.tmp}}, read)
        self.assertEqual(p.returncode, 2)  # a folder that holds the key


class HarnessEnvironment(RampBase):
    def harness(self, **env):
        saved = {n: os.environ.pop(n, None) for n in ("BDLC_ANCHOR", "BDLC_RAMP_KEY")}
        os.environ.update(env)
        try:
            return desktools.desk_harness(self.d, SEAT)
        finally:
            for n in ("BDLC_ANCHOR", "BDLC_RAMP_KEY"):
                os.environ.pop(n, None)
                if saved[n] is not None:
                    os.environ[n] = saved[n]

    def test_an_anchor_without_a_key_draws_no_false_note(self):
        self.init()
        got = self.harness(BDLC_ANCHOR=os.path.join(self.tmp, "anchor"))
        self.assertFalse(any("No anchor is set" in n for n in got["notes"]), got["notes"])
        env = json.loads(got["mcp"])["mcpServers"]["bdlc"]["env"]
        self.assertEqual(set(env), {"BDLC_ANCHOR"})
        self.assertIn("BDLC_ANCHOR=", got["hook_command"])
        self.assertNotIn("BDLC_RAMP_KEY", got["hook_command"])

    def test_a_key_without_an_anchor_keeps_the_anchor_warning(self):
        self.init()
        got = self.harness(BDLC_RAMP_KEY=self.keyfile)
        self.assertTrue(any("No anchor is set" in n for n in got["notes"]), got["notes"])
        self.assertTrue(any("the seat can read the key" in n for n in got["notes"]), got["notes"])
        env = json.loads(got["mcp"])["mcpServers"]["bdlc"]["env"]
        self.assertEqual(env, {"BDLC_RAMP_KEY": os.path.abspath(self.keyfile)})
        self.assertIn("BDLC_RAMP_KEY=" + os.path.abspath(self.keyfile), got["hook_command"])


class PolicyExportInARamp(RampBase):
    def test_the_export_shows_the_earlier_level_and_never_the_draw(self):
        self.promoted(ramp={"fraction": 1, "days": 10})  # every request the gate draws lands at the new level
        os.makedirs(os.path.join(self.d, "actions"), exist_ok=True)
        with open(os.path.join(self.d, "actions", SEAT + ".json"), "w") as f:
            json.dump({"actions": [{"name": "note", "category": CAT, "reach": "internal", "stakes": 2,
                                    "reversible": True, "in_coverage": True}]}, f)  # fmt: skip
        env = dict(os.environ, BDLC_TEST="1", BDLC_NOW=self.clock.isoformat(), **self.env)
        p = subprocess.run([sys.executable, POLICY, "table", self.d], capture_output=True, text=True, env=env)
        self.assertEqual(p.returncode, 0, p.stderr)
        row = next(r for r in json.loads(p.stdout)["rows"] if r["seat"] == SEAT and r["action"] == "note")
        self.assertEqual((row["level"], row["effect"]), (0, "workspace_only"))
        self.assertEqual(
            (row["ramp"]["new_level"], row["ramp"]["effect_at_new_level"]), (1, "allow_with_approval")
        )
        self.assertNotIn(RAMP_DRAWN, json.dumps(row))


class RampSequences(RampBase):
    def entries(self, *more):
        if not os.path.exists(self.d):
            self.init()
        reg = {"id": "r000001", "type": "seat_registered", "ts": "2027-01-01T00:00:00Z", "seat": SEAT,
               "levels": {CAT: 0}}  # fmt: skip
        return [reg] + [dict(e, id=f"r{i + 2:06d}", seat=SEAT) for i, e in enumerate(more)]

    def promotion(self, to, fraction, days, ts="2027-01-02T00:00:00Z"):
        return {"type": "promotion", "ts": ts, "category": CAT, "to_level": to,
                "ramp": {"fraction": fraction, "days": days}}  # fmt: skip

    def test_a_second_promotion_replaces_the_first_ramp_with_its_own_terms(self):
        rec = self.entries(self.promotion(1, 0.5, 30), self.promotion(2, 0.25, 20, "2027-01-03T00:00:00Z"))
        state = ramp_state(self.d, rec, SEAT, CAT)
        self.assertEqual(
            (state["promotion"], state["from_level"], state["to_level"], state["fraction"], state["days"]),
            ("r000003", 1, 2, 0.25, 20),
        )

    def test_a_demotion_ends_a_ramp_and_a_new_promotion_starts_its_own(self):
        demotion = {"type": "demotion", "ts": "2027-01-03T00:00:00Z", "categories": [CAT]}
        rec = self.entries(self.promotion(1, 0.5, 30), demotion)
        self.assertIsNone(ramp_state(self.d, rec, SEAT, CAT))
        rec = self.entries(
            self.promotion(1, 0.5, 30), demotion, self.promotion(1, 0.1, 5, "2027-01-04T00:00:00Z")
        )
        state = ramp_state(self.d, rec, SEAT, CAT)
        self.assertEqual((state["promotion"], state["fraction"], state["days"]), ("r000004", 0.1, 5))
        self.assertEqual(state["ends"], "2027-01-09T00:00:00")


if __name__ == "__main__":
    unittest.main()
