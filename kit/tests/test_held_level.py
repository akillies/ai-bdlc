# SPDX-License-Identifier: Apache-2.0
"""A seat's level is the one the record holds, and a seat file is the seat it is filed as. No command gives a
seat more than the record did because of what its file says, whoever runs it.

Run: python3 -m unittest discover kit/tests
"""

import json
import os
import random
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_bdlc import CAT, HOOK, KIT, OWNER, SEAT, SECOND, bdlc_load  # noqa: E402
from test_ramp import RampBase  # noqa: E402

sys.path.insert(0, KIT)
from core import base, record  # noqa: E402

OTHER = "sales-seat"
FOR = ("--seat", SEAT, "--category", CAT)
ASK = {"reach": "internal", "stakes": 2}


class Held(RampBase):
    def seat_file(self, seat=SEAT, level=None, **fields):
        path = os.path.join(self.d, "seats", seat + ".json")
        doc = bdlc_load(path)
        if level is not None:
            doc["categories"][CAT]["level"] = level
        doc.update(fields)
        base.save(path, doc)
        return doc

    def at(self, held, said):
        """The seat, with this level in the record and this one in its file."""
        self.init()
        if held:
            record.append(self.d, "promotion", seat=SEAT, category=CAT, to_level=held)
        self.seat_file(level=said)

    def held(self, seat=SEAT):
        return record.recorded_levels(record.read_record(self.d))[seat, CAT]

    def decided(self, **more):
        self.tick()
        return self.gate(**{**ASK, "summary": f"note {self.clock}", **more})[1]


class LevelsComeFromTheRecord(Held):
    def test_no_command_writes_a_level_above_the_one_the_record_held(self):
        """No command writes a level, to the seat file or the record, above the level the record held before
        it ran, whatever the seat file says, whichever trigger is used and whoever runs it."""
        kinds = {base.DEMOTIONS[t]: t for t in base.DEMOTIONS}.values()  # one trigger of each effect
        for held in (0, 1, 2):
            for said in (0, 1, 2, 3):
                self.at(held, said)
                kept = os.path.join(self.tmp, "kept")
                shutil.copytree(self.d, kept)
                runs = [(("demote", self.d, *FOR, "--trigger", t, "--by", OWNER), None) for t in kinds]
                runs += [(("watch", self.d), SEAT), (("promote", self.d, *FOR, "--approver", OWNER), None)]
                runs += [(("log", self.d, "incident", *FOR, "--by", OWNER, "--kind", "privacy_breach"), None)]
                runs += [(("restore-level", self.d, "--seat", SEAT, "--by", OWNER), None)]
                for args, actor in runs:
                    with self.subTest(held=held, said=said, args=args):
                        n = len(self.record())
                        p = self.inproc(*args, actor=actor)
                        self.assertLessEqual(self.held(), held)
                        if self.level() != said:  # it was written
                            self.assertLessEqual(self.level(), held)
                        if args[0] == "demote" and said <= held:
                            self.assertEqual((p.returncode, self.level()), (0, self.held()), p.stderr)
                        if args[0] in ("demote", "log") and said > held:
                            self.assertNotEqual(p.returncode, 0)
                            self.assertIn("restore-level", p.stderr)
                            self.assertEqual(len(self.record()), n)  # an incident is not left half handled
                    shutil.rmtree(self.d)
                    shutil.copytree(kept, self.d)
                shutil.rmtree(self.d)
                shutil.rmtree(kept)

    def test_a_typed_level_is_not_turned_into_one_by_a_demotion_the_seat_brings_on(self):
        """A seat that types a level into its file and then runs `watch` gains nothing: the watch says how to
        repair the file, and once it is repaired the demotion that was due is applied to the record's level."""
        self.at(1, 1)
        self.evidence(2, outcome="caught_person")
        self.seat_file(level=3)
        self.assertEqual(self.decided()["decision"], "deny")
        said = self.inproc("watch", self.d, actor=SEAT).stdout
        self.assertIn(f"restore-level {self.d} --seat {SEAT}", said)
        self.assertNotIn("DEMOTED", said)
        self.assertEqual((self.held(), self.level()), (1, 3))
        fix = ("restore-level", self.d, "--seat", SEAT, "--by")
        self.inproc(*fix, OWNER, ok=1, actor=SEAT)
        self.inproc(*fix, OWNER, ok=0)
        self.assertEqual((self.held(), self.level(), self.record()[-1]["type"]), (1, 1, "level_restored"))
        self.assertIn("states no level above the record", self.inproc(*fix, OWNER, ok=1).stderr)
        self.assertIn("DEMOTED", self.inproc("watch", self.d).stdout)
        self.assertEqual((self.held(), self.level()), (0, 0))

    def test_a_level_typed_in_one_category_does_not_shelter_the_seat_in_another(self):
        """While a file is above the record in any category no demotion applies, so the gate refuses the seat in
        every category."""
        self.at(1, 1)
        doc = self.seat_file()
        doc["categories"]["other-work"] = dict(doc["categories"][CAT], level=0)
        self.seat_file(categories=doc["categories"])
        record.append(self.d, "seat_registered", seat=SEAT, levels={"other-work": 0}, limits=doc["limits"])
        self.assertNotEqual(self.decided()["decision"], "deny")
        doc["categories"]["other-work"]["level"] = 3
        self.seat_file(categories=doc["categories"])
        self.assertIn("disagree", self.decided()["reasons"][0])

    def test_a_category_the_record_does_not_hold_is_given_no_level_by_a_demotion(self):
        self.at(1, 1)
        doc = self.seat_file()
        doc["categories"]["typed-in"] = dict(doc["categories"][CAT], level=3)
        self.seat_file(categories=doc["categories"])
        typed = ("demote", self.d, "--seat", SEAT, "--by", OWNER, "--trigger")
        self.assertIn(
            "Run `register`", self.inproc(*typed, "reversal_rate", "--category", "typed-in", ok=1).stderr
        )
        self.inproc(*typed, "privacy_breach", ok=0)
        self.assertNotIn((SEAT, "typed-in"), record.recorded_levels(self.record()))
        self.assertEqual(self.held(), 0)

    def test_every_trigger_mends_a_promotion_the_file_did_not_take(self):
        """Where the record is above the file, any demotion brings the two together at the file's level or
        lower, and only `promote` raises the file."""
        for trigger in base.DEMOTIONS:
            self.at(1, 0)
            self.inproc("demote", self.d, *FOR, "--trigger", trigger, "--by", OWNER, ok=0)
            self.assertEqual((self.held(), self.level()), (0, 0), trigger)
            self.assertEqual(self.decided()["decision"], "shadow")
            shutil.rmtree(self.d)

    def test_what_is_shown_as_a_level_is_the_records(self):
        """Every place that shows, counts or judges a seat's level reads the record's, so a typed figure is
        never shown as held."""
        self.at(1, 3)
        t = self.trust()
        self.assertEqual((t["level"], t["eligible"]), (1, False))
        with open(self.inproc("entry", self.d, "--seat", SEAT, ok=0).stdout.strip()) as f:
            self.assertIn(f"{CAT}: level 1", f.read())
        levels = json.loads(self.inproc("quality", self.d, "--json", ok=0).stdout)
        self.assertNotIn('"3": 1', json.dumps(levels))
        self.assertIn(
            f"{SEAT}.json: '{CAT}' says level 3 but the record says 1", self.inproc("validate", self.d).stdout
        )


MISSING = object()


class ALevelIsAWholeNumberFromNoughtToThree(Held):
    def typed(self, value):
        doc = self.seat_file()
        doc["categories"][CAT]["level"] = value
        if value is MISSING:
            del doc["categories"][CAT]["level"]
        base.save(os.path.join(self.d, "seats", SEAT + ".json"), doc)

    def bad(self):
        rng = random.Random("levels")
        whole = [-1, 4, -(10**9), 10**12, *(rng.choice((-1, 1)) * rng.randint(4, 99) for _ in range(4))]
        parts = [0.0, 1.0, -0.5, float("inf"), *(rng.uniform(-4, 4) for _ in range(3))]
        return [*whole, *parts, True, False, "1", "0", "", "three", None, [], [1], {}, {"level": 1}, MISSING]

    def valid(self):
        self.assertIn(self.held(), (0, 1, 2, 3))
        self.assertIs(type(self.held()), int)

    def test_a_value_that_is_no_level_is_a_level_above_the_record(self):
        """A level is a whole number from 0 to 3. Any other value in a seat file is refused as a level above the
        record is, naming `restore-level`, and no command writes one to the record or the file."""
        self.at(1, 1)
        self.evidence(2, outcome="caught_person")  # so that `watch` has a demotion to make
        kept = os.path.join(self.tmp, "kept")
        shutil.copytree(self.d, kept)
        category = ("demote", self.d, *FOR, "--by", OWNER, "--trigger")
        for value in self.bad():
            with self.subTest(value=repr(value)):
                self.typed(value)
                n = len(self.record())
                for args, actor in (
                    ((*category, "counter_measure"), None),
                    ((*category, "privacy_breach"), None),
                    ((*category, "model_change"), None),
                    (("log", self.d, "incident", *FOR, "--by", OWNER, "--kind", "privacy_breach"), None),
                    (("watch", self.d), SEAT),
                ):
                    p = self.inproc(*args, actor=actor)
                    self.assertIn("restore-level", p.stdout + p.stderr, args)
                self.inproc("promote", self.d, *FOR, "--approver", OWNER, "--approver", SECOND, ok=1)
                self.inproc("register", self.d, "--seat", SEAT, "--by", OWNER, ok=1)
                self.assertNotEqual(self.inproc("validate", self.d).returncode, 0)
                self.assertEqual([e["type"] for e in self.record()[n:]], ["watch"])
                self.assertEqual(self.held(), 1)
                self.assertIn("restore-level", self.trusted())
                r = {"seat": SEAT, "category": CAT, "summary": "x"}
                p = self.inproc("gate", self.d, "--request", json.dumps(r), actor=SEAT, ok=3)
                self.assertIn(f"restore-level FOLDER --seat {SEAT}", json.loads(p.stdout)["reasons"][0])
                self.inproc("restore-level", self.d, "--seat", SEAT, "--by", OWNER, ok=0)
                self.assertEqual((self.held(), self.level()), (1, 1))
                self.assertIn("DEMOTED", self.inproc("watch", self.d).stdout)
                self.assertEqual((self.held(), self.level()), (0, 0))
            shutil.rmtree(self.d)
            shutil.copytree(kept, self.d)

    def trusted(self):
        return self.inproc("trust", self.d, *FOR, ok=0).stdout

    def test_a_record_that_holds_no_level_is_brought_to_nought_by_a_named_person(self):
        """Where the record itself holds a value that is no level, nothing is judged on it, and `restore-level`
        brings the seat to Level 0 in the record and the file by a named person's recorded act."""
        self.at(1, 1)
        kept = os.path.join(self.tmp, "kept")
        shutil.copytree(self.d, kept)
        for value in (x for x in self.bad() if x is not MISSING and x is not None and x != float("inf")):
            for said in (value, 0, 1):
                with self.subTest(value=repr(value), said=repr(said)):
                    moved = [{"category": CAT, "from": 1, "to": value}]
                    fields = {"trigger": "counter_measure", "categories": [CAT], "changes": moved}
                    record.append(self.d, "demotion", seat=SEAT, cooldown_days=0, **fields)
                    self.typed(said)
                    self.inproc("demote", self.d, *FOR, "--by", OWNER, "--trigger", "privacy_breach", ok=1)
                    self.assertIn("LEVEL NOT IN THE RECORD", self.inproc("watch", self.d).stdout)
                    self.inproc("promote", self.d, *FOR, "--approver", OWNER, ok=1)
                    self.assertIn("restore-level", self.inproc("validate", self.d, ok=1).stdout)
                    fix = ("restore-level", self.d, "--seat", SEAT, "--by", OWNER)
                    self.inproc(*fix, actor=SEAT, ok=1)
                    self.inproc(*fix, ok=0)
                    self.valid()
                    self.assertEqual((self.held(), self.level()), (0, 0))
                    e = [e for e in self.record() if e["type"] == "demotion"][-1]
                    self.assertEqual((e["trigger"], e["by"]), ("level_repair", OWNER))
                    self.assertNotIn("restore-level", self.inproc("validate", self.d).stdout)
                    r = {"seat": SEAT, "category": CAT, "summary": "x"}
                    p = self.inproc("gate", self.d, "--request", json.dumps(r), actor=SEAT)
                    self.assertNotIn("disagree", p.stdout)
                shutil.rmtree(self.d)
                shutil.copytree(kept, self.d)


class AFileIsTheSeatItIsFiledAs(Held):
    def two_seats(self):
        self.at(1, 1)
        path = os.path.join(self.d, "seats", OTHER + ".json")
        doc = dict(self.seat_file(), id=OTHER)
        doc["categories"][CAT]["level"] = 3
        base.save(path, doc)
        limits = {k: v for k, v in doc["limits"].items() if v is not None}
        record.append(self.d, "seat_registered", seat=OTHER, levels={CAT: 1}, limits=limits)
        record.append(self.d, "promotion", seat=OTHER, category=CAT, to_level=3)

    def test_every_reader_refuses_a_seat_file_that_states_another_id(self):
        """A seat file whose id is not its filename is refused by the gate, `validate`, `harness`, `register`,
        `watch`, the hook and `replay --replace`, with a message that names both."""
        self.two_seats()
        with open(os.path.join(self.d, "seats", SEAT + ".json")) as f:
            good = json.load(f)
        before = self.decided()
        self.assertTrue(any("level 1" in x for x in before["reasons"]))
        proposal = os.path.join(self.tmp, "proposal.json")
        base.save(proposal, dict(good, id=OTHER))
        said = [self.inproc("replay", self.d, "--replace", f"seats/{SEAT}.json={proposal}", ok=1).stderr]
        self.seat_file(id=OTHER, level=3)
        after = self.decided()
        self.assertEqual(after["decision"], "deny")
        said.append(after["reasons"][0])
        for args, code in (
            (("validate",), 1),
            (("harness", "--seat", SEAT), 1),
            (("register", "--seat", SEAT, "--by", OWNER), 1),
            (("trust", *FOR), 1),
            (("demote", *FOR, "--trigger", "privacy_breach", "--by", OWNER), 1),
            (("watch",), 0),
            (("wiring",), 1),
        ):
            p = self.inproc(args[0], self.d, *args[1:], ok=code)
            said.append(p.stdout + p.stderr)
        base.save(os.path.join(self.d, "hook-map.json"), {"rules": [{"tool": "Read", "skip": True}]})
        env = dict(os.environ, BDLC_DIR=self.d, BDLC_SEAT=SEAT)
        p = subprocess.run(
            [sys.executable, HOOK], input=json.dumps({"tool_name": "Read", "tool_input": {}}), env=env,
            capture_output=True, text=True,
        )  # fmt: skip
        self.assertEqual(p.returncode, 2)
        said.append(p.stderr)
        for text in said:
            self.assertIn(f"seats/{SEAT}.json states the id '{OTHER}'", text)

    def test_a_stop_holds_whatever_a_file_says_of_itself(self):
        """Stopping goes by the name a file is filed under, so it stops that seat and never writes over
        another's file."""
        self.two_seats()
        self.seat_file(id=OTHER)
        self.inproc("stop", self.d, "--all", "--by", OWNER, ok=0)
        self.assertEqual(record.stopped_seats(self.record()) & {SEAT, OTHER}, {SEAT, OTHER})
        self.assertEqual(
            bdlc_load(os.path.join(self.d, "seats", OTHER + ".json"))["categories"][CAT]["level"], 3
        )
