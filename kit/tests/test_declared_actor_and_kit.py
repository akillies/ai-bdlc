# SPDX-License-Identifier: Apache-2.0
"""A process that says it runs as a seat is that seat however the value is written, and a folder says which kit
it needs once it holds what an earlier kit would misread.

Run: python3 -m unittest discover kit/tests
"""

import glob
import json
import os
import re
import subprocess
import sys
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_bdlc import CAT, HOOK, KIT, OWNER, SEAT, bdlc_load  # noqa: E402
from test_ramp import RampBase  # noqa: E402
from test_rehearse import folder_hash  # noqa: E402

sys.path.insert(0, KIT)
from core import base, extend, record  # noqa: E402

REFUSED = r"this folder needs kit|which kit this folder needs"


class Actor(RampBase):
    def note(self, actor):
        self.env = {"BDLC_ACTOR": actor}
        try:
            return self.inproc("log", self.d, "note", "--note", "x", "--by", OWNER)
        finally:
            self.env = {}

    def test_a_declared_seat_is_one_however_the_value_is_written(self):
        """Any value that, once spaces and characters that do not show are taken out and case is folded, begins
        with `seat:` is a declared seat, and any other value that is not empty is refused outright."""
        self.init()
        n = len(self.record())
        for shown in (
            "seat:x",
            " seat:x",
            "SEAT:x",
            "\u200bSeat:x ",
            "s\u200deat:x",
            "\tseat: x\n",
            "\ufeffseat:x\u00a0",
            "seat:",
            "seat:a/b",
        ):
            with self.subTest(value=ascii(shown)):
                p = self.note(shown)
                self.assertEqual(p.returncode, 1)
                self.assertIn("speaks for itself only", p.stderr)
        for other in (
            "x",
            " ",
            "\u200b",
            OWNER,
            "person:" + OWNER,
            "seat",
            "seat;x",
            "\uff53eat:x",
        ):
            with self.subTest(value=ascii(other)):
                p = self.note(other)
                self.assertEqual(p.returncode, 1)
                self.assertIn("which is not a seat", p.stderr)
        self.assertEqual(len(self.record()), n)
        self.assertEqual(self.note("").returncode, 0)

    def test_a_seats_own_entry_carries_its_mark_however_the_value_is_written(self):
        self.init()
        self.env = {"BDLC_ACTOR": " SEAT:" + SEAT}
        self.inproc("log", self.d, "note", "--note", "x", ok=0)
        self.assertEqual(self.record()[-1]["by"], "seat:" + SEAT)

    def test_the_variable_is_read_in_one_place(self):
        found = []
        for path in glob.glob(os.path.join(KIT, "**", "*.py"), recursive=True):
            if os.sep + "tests" + os.sep in path:
                continue
            with open(path) as f:
                reads = re.findall(r"environ(?:\.get\(|\[)[\"\']BDLC_ACTOR", f.read())
            found += [os.path.relpath(path, KIT)] * len(reads)
        self.assertEqual(found, [os.path.join("core", "base.py")])


class KitNeeded(RampBase):
    def needs(self):
        return bdlc_load(os.path.join(self.d, "bdlc.json")).get("requires_kit")

    def test_what_an_earlier_kit_would_misread_is_stated_when_it_is_first_used(self):
        """The folder's mark names the least kit version and what for as soon as the record holds a ramp, a
        superseded report, a request under selectors or a checked quote, and not before."""
        self.promoted(ramp=None, key=False)
        self.assertIsNone(self.needs())
        self.assertNotIn("needs kit", self.run_tool("verify", self.d, ok=0).stdout)
        about = {"seat": SEAT, "category": CAT}
        first = record.append(self.d, "carried_out", ref="r1", outcome="ok", **about)
        self.assertIsNone(self.needs())
        for write, feature in (
            (
                lambda: record.append(
                    self.d, "promotion", to_level=1, ramp={"fraction": 1, "days": 1}, **about
                ),
                "ramp",
            ),
            (
                lambda: record.append(
                    self.d, "carried_out", ref="r1", outcome="ok", by=OWNER, supersedes=first["id"], **about
                ),
                "superseded reports",
            ),
            (
                lambda: record.append(self.d, "lesson", text="x", by=OWNER, quoted={"checked": True}),
                "checked quotes",
            ),
        ):
            write()
            self.assertIn(feature, self.needs()["for"])
        self.add_action("note", tool="ops", select={"op": "note"})
        self.gate(summary="any request")
        self.assertEqual(self.needs(), {"version": "0.8.3", "for": sorted(extend.NEEDS)})
        for command in ("verify", "validate"):
            self.assertIn("needs kit 0.8.3 or later", self.run_tool(command, self.d).stdout)

    def test_a_kit_older_than_the_folder_needs_refuses_it_in_every_command(self):
        """Every command, the hook and the adapters that read the folder refuse one that needs a newer kit, name
        both versions and change nothing."""
        self.init()
        mark = os.path.join(self.d, "bdlc.json")
        plain = bdlc_load(mark)
        base.save(os.path.join(self.d, "hook-map.json"), {"rules": [{"tool": "Read", "skip": True}]})
        call = json.dumps({"tool_name": "Read", "tool_input": {}})
        env = dict(os.environ, BDLC_DIR=self.d, BDLC_SEAT=SEAT)
        hook = lambda: subprocess.run(
            [sys.executable, HOOK], input=call, env=env, capture_output=True, text=True
        )
        self.assertEqual(hook().returncode, 0)
        for needed in (
            {"version": "99.0", "for": ["ramp"]},
            {"version": "0.8.10", "for": []},
            "0.8.3",
            {"version": 1},
            [],
        ):
            with self.subTest(needed=needed):
                base.save(mark, dict(plain, requires_kit=needed))
                before = folder_hash(self.d)
                for args in (
                    ("verify",), ("trust", "--seat", SEAT, "--category", CAT), ("watch",), ("layers",),
                    ("desk", "--person", OWNER), ("gate", "--request", "{}"), ("stop", "--all", "--resume", "--by", OWNER),
                ):  # fmt: skip
                    p = self.inproc(args[0], self.d, *args[1:], ok=1)
                    self.assertRegex(p.stderr, REFUSED)
                    self.assertIn(base.KIT_VERSION, p.stderr)
                    if isinstance(needed, dict) and isinstance(needed["version"], str):
                        self.assertIn(needed["version"], p.stderr)
                self.assertEqual(hook().returncode, 2)
                policy = os.path.join(KIT, "adapters", "policy", "bdlc_policy.py")
                p = subprocess.run([sys.executable, policy, "table", self.d], capture_output=True, text=True)
                self.assertRegex(p.stderr, REFUSED)
                sdlc = [
                    os.path.join(KIT, "adapters", "ai-sdlc", "bdlc_sdlc.py"),
                    "audit-import",
                    self.d,
                    "--chain",
                    mark,
                ]
                about = ["--seat", SEAT, "--category", CAT, "--by", OWNER]
                p = subprocess.run([sys.executable, *sdlc, *about], capture_output=True, text=True)
                self.assertRegex(p.stderr, REFUSED)
                self.assertEqual(folder_hash(self.d), before)

    def test_a_kit_as_old_as_the_folder_needs_reads_it_and_a_later_need_is_kept(self):
        self.init()
        mark = os.path.join(self.d, "bdlc.json")
        base.save(
            mark, dict(bdlc_load(mark), requires_kit={"version": base.KIT_VERSION, "for": ["another thing"]})
        )
        self.run_tool("verify", self.d, ok=0)
        with mock.patch.dict(extend.NEEDS, ramp="0.8.0"):
            record.append(
                self.d, "promotion", seat=SEAT, category=CAT, to_level=1, ramp={"fraction": 1, "days": 1}
            )
        self.assertEqual(self.needs(), {"version": base.KIT_VERSION, "for": ["another thing", "ramp"]})

    def test_a_folder_whose_need_cannot_be_met_can_still_be_stopped_and_validated(self):
        """Whatever `requires_kit` says, a person can stop every seat and run `validate`, and nothing that lets a
        seat act runs. The message names the file, the field and a value this kit accepts."""
        self.init()
        mark = os.path.join(self.d, "bdlc.json")
        plain = bdlc_load(mark)
        later = {"version": "99.0", "for": ["ramp"]}
        for needed in (later, "99.0", "junk", {"version": "junk", "for": []}, {"version": "1.0"}, 7, {}):
            with self.subTest(needed=needed):
                base.save(mark, dict(plain, requires_kit=needed))
                trust = self.inproc("trust", self.d, "--seat", SEAT, "--category", CAT, ok=1)
                said = [self.inproc("validate", self.d, ok=1).stdout, trust.stderr]
                for text in said:
                    for part in ("`requires_kit` in bdlc.json", f'"version": "{base.KIT_VERSION}"'):
                        self.assertIn(part, text)
                    self.assertEqual("malformed" in text, needed is not later)
                    self.assertEqual("Update the kit" in text, needed is later)
                self.inproc("stop", self.d, "--all", "--by", OWNER, ok=0)
                self.assertIn(SEAT, record.stopped_seats(self.record()))
                self.inproc("stop", self.d, "--all", "--resume", "--by", OWNER, ok=1)
                self.assertIn(SEAT, record.stopped_seats(self.record()))
                base.save(mark, plain)
                self.inproc("stop", self.d, "--all", "--resume", "--by", OWNER, ok=0)
