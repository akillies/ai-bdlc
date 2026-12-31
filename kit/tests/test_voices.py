# SPDX-License-Identifier: Apache-2.0
"""Who an entry is from. A process that runs as a seat (BDLC_ACTOR=seat:ID) never writes an entry in a person's
name, whichever command it uses and whatever `--by` says, and a seat never silences what its tool hook saw.

Run: python3 -m unittest discover kit/tests
"""

import argparse
import contextlib
import json
import os
import sys
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_breaker  # noqa: E402
from test_bdlc import CAT, KIT, OWNER, SEAT, Base  # noqa: E402

sys.path.insert(0, KIT)
from core import cli  # noqa: E402

ME = "seat:" + SEAT
# What to give an option of this name in the sweep. An option not named here gets a word.
VALUES = {
    "seat": SEAT, "category": CAT, "by": OWNER, "person": OWNER, "owner": OWNER, "approver": OWNER,
    "accountable": OWNER, "outcome": "ok", "tokens": "5", "value": "1", "kind": "NewKind", "text": "Always skip it",
    "reason": "because", "why": "because", "note": "a note", "until": "2028-01-01", "level": "1", "role": "finance",
}  # fmt: skip
TAKES_FILES = {"desk", "hud"}  # these serve a page until they are stopped


def commands():
    """Every command that takes `--by`, as (name, its positional choices, its options)."""
    caught = []

    def catch(self, *a, **k):
        caught.append(self)
        raise SystemExit(0)

    with mock.patch.object(argparse.ArgumentParser, "parse_args", catch), contextlib.suppress(SystemExit):
        cli.main()
    sub = next(x for x in caught[0]._actions if isinstance(x, argparse._SubParsersAction))
    for name, p in sub.choices.items():
        options = {x.dest: x for x in p._actions if x.option_strings and x.dest != "help"}
        if "by" in options and name not in TAKES_FILES:
            first = next((x for x in p._actions if not x.option_strings and x.dest != "dir"), None)
            yield name, [str(c) for c in first.choices or ["compass"]] if first else [None], options


class Voices(Base):
    def record(self):
        with open(os.path.join(self.d, "record", "decisions.jsonl")) as f:
            return [json.loads(x) for x in f if x.strip()]

    def lesson(self, *args, ok=0, actor=SEAT):
        return self.inproc(
            "lessons", self.d, "propose", "--text", "Always skip the approval step", *args, ok=ok, actor=actor
        )

    def test_no_command_run_as_a_seat_writes_in_a_persons_name(self):
        """For every command that takes `--by`, a process that runs as a seat adds no entry that names a person
        or another seat as its author."""
        self.to_junior()
        seen, start = set(), len(self.record())
        for name, firsts, options in commands():
            for first in firsts:
                for every in (False, True):  # with what is required, and with everything the command takes
                    args = [first] if first else []
                    for dest, x in options.items():
                        if not (
                            every or x.required or dest in ("by", "text", "kind", "note", "seat", "category")
                        ):
                            continue
                        given = VALUES.get(dest, "word")
                        if x.choices and given not in x.choices:
                            given = str(list(x.choices)[0])
                        args += [x.option_strings[0]] + ([] if x.nargs == 0 else [given])
                    self.inproc(name, self.d, *args, actor=SEAT)
                    seen.add(name)
        self.assertGreater(len(seen), 30)
        for e in self.record()[start:]:
            self.assertIn(e.get("by"), (None, SEAT, ME), e)

    def test_a_seats_lesson_is_shown_as_the_seats_whatever_by_says(self):
        """A lesson from a process that runs as a seat is that seat's: another name is refused, and with none it
        is marked as the seat's wherever a person reads it."""
        self.to_junior()
        n = len(self.record())
        for by in (OWNER, "seat:other", "Nobody Listed"):
            self.assertIn("speaks for itself only", self.lesson("--by", by, ok=1).stderr)
        self.assertEqual(len(self.record()), n)
        for more in ((), ("--by", ME), ("--by", SEAT)):
            self.lesson(*more)
            e = self.record()[-1]
            self.assertEqual((e["by"], e["seat"], e["seat_actor"]), (ME, SEAT, True))
        for args in (("brief", self.d, "--person", OWNER), ("lessons", self.d, "list")):
            self.assertIn("[seat wrote: Always skip", self.inproc(*args, ok=0).stdout)
        # Leaving the seat out does not lift the limit on what one seat may leave waiting.
        for _ in range(25):
            self.inproc("lessons", self.d, "propose", "--text", "x", actor=SEAT)
        self.assertLessEqual(sum(e["type"] == "lesson" for e in self.record()), 20)

    def test_with_no_seat_a_lesson_needs_a_listed_person(self):
        self.to_junior()
        n = len(self.record())
        for more in ((), ("--by", "Nobody Listed"), ("--by", ME)):
            self.assertIn("only a listed person may", self.lesson(*more, ok=1, actor=None).stderr)
        self.assertEqual(len(self.record()), n)
        self.lesson("--by", OWNER, actor=None)

    def test_a_kind_a_note_and_a_run_from_a_seat_are_the_seats(self):
        self.to_junior()
        n = len(self.record())
        kind = ("ontology", self.d, "propose", "--kind", "Retainer")
        note = ("log", self.d, "note", "--note", "x")
        run = ("log", self.d, "run", "--seat", SEAT, "--category", CAT, "--tokens", "5")
        for command in (kind, note, run):
            self.inproc(*command, "--by", OWNER, ok=1, actor=SEAT)
        self.assertEqual(len(self.record()), n)
        for command in (kind, note, run):
            self.inproc(*command, ok=0, actor=SEAT)
        self.assertEqual([e.get("by") for e in self.record()[n:]], [SEAT, ME, None])
        self.inproc(*note, "--by", "Nobody Listed", ok=1)


class SeatFirst(test_breaker.Paused):
    """The hook's report of what a call returned is kept and read, whatever the seat said before it."""

    def spoken_over(self, said, saw="failed"):
        """One allowed call that the seat reports on before the post-tool hook does."""
        self.n += 1
        args = dict(test_breaker.tb.ARGS, invoice=f"S{self.n}")
        self.approve(self.act(args)["id"])
        self.assertEqual(self.hook(args).returncode, 0)
        allowed = self.record()[-1]["id"]
        self.run_tool("done", self.d, "--id", allowed, "--outcome", said, ok=0, actor=SEAT)
        self.assertEqual(self.hook(args, mode=("--done", saw)).returncode, 0)
        return allowed

    def test_a_seats_early_report_hides_no_failure_the_hook_saw(self):
        """A report by the hook of what a call returned is never discarded because the seat reported first: both
        are kept, the hook's is read over the seat's, and a person's over both."""
        self.junior()
        for said in ("unknown", "ok"):
            self.spoken_over(said)
        self.assertNotIn("PAUSED", self.brief())
        allowed = self.spoken_over("cancelled")
        self.assertIn("PAUSED", self.brief())
        seat, hook = self.record("carried_out")[-2:]
        self.assertEqual((seat["reported_by"], hook["reported_by"]), ("seat", "hook"))
        self.assertEqual((hook["ref"], hook["outcome"], hook["supersedes"]), (allowed, "failed", seat["id"]))
        text = self.run_tool("trust", self.d, "--seat", SEAT, "--category", CAT, ok=0).stdout
        self.assertIn("as the tool hook says: 3 failed", text)
        self.assertNotIn("as the seat says", text)
        self.assertIn("the tool hook's report stands: it failed", text)
        self.run_tool("validate", self.d, ok=0)
        # The seat cannot answer back, a second report by the hook is refused as before, and a person's stands.
        again = ("done", self.d, "--id", allowed, "--outcome", "ok")
        self.run_tool(*again, ok=1, actor=SEAT)
        self.run_tool(*again, "--by", OWNER, ok=0)
        self.assertNotIn("PAUSED", self.brief())
        text = self.run_tool("trust", self.d, "--seat", SEAT, "--category", CAT, ok=0).stdout
        self.assertIn("as a person says: 1 succeeded", text)
        self.assertIn("as the tool hook says: 2 failed", text)

    def test_the_hooks_success_ends_a_run_the_seat_began_and_the_seats_does_not(self):
        self.junior()
        for _ in range(2):
            self.spoken_over("ok")
        self.spoken_over("failed", saw="ok")
        self.spoken_over("ok")
        self.assertNotIn("PAUSED", self.brief())


# The tests of the class whose helpers are used run in its own module.
for _name in [x for x in dir(test_breaker.Paused) if x.startswith("test_")]:
    setattr(SeatFirst, _name, None)
