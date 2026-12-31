# SPDX-License-Identifier: Apache-2.0
"""What a third review of `audit-import` and of the ramp after promotion found, each held in place: no
later import undoes an earlier one, one outside review counts once however its id is spelled and whichever
chain it comes in, an import entry with any fault counts nowhere and is reported, a ramp key that is a
named pipe holds nothing up, and a promotion that cannot be recorded changes no seat file.

Run: python3 -m unittest discover kit/tests
"""

import errno
import json
import os
import subprocess
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_audit_import import SDLC, bdlc_sdlc  # noqa: E402
from test_bdlc import CAT, KIT, OWNER, SEAT, SECOND  # noqa: E402
from test_import_ramp_review import HarnessEnvironment as _Harness  # noqa: E402
from test_import_ramp_second_review import Level1, check  # noqa: E402
from test_ramp import RampBase  # noqa: E402

sys.path.insert(0, KIT)
import core  # noqa: E402
from core import evidence, ramp, record  # noqa: E402
from core.evidence import review_figures, wilson  # noqa: E402

harness = _Harness.harness
del _Harness  # its own tests run in their own module


class Rechained(Level1):
    def rewrite(self, rec):
        """The record written again with these entries and its chain made good."""
        prev = ""
        for e in rec:
            e["prev"] = prev
            e["hash"] = prev = core.entry_hash(e)
        with open(os.path.join(self.d, "record", "decisions.jsonl"), "w") as f:
            f.write("".join(json.dumps(e, sort_keys=True) + "\n" for e in rec))

    def one(self, **more):
        return dict(self.reviews_of("approved", 1, "one")[0], **more)


class NoImportUndoesAnother(Level1):
    def test_acceptances_imported_later_do_not_clear_a_block(self):
        self.begin(30)
        self.assertTrue(check(self.trust(), "confidence bound")["ok"])
        self.bring(("rejected", 20, "no"))
        blocked = self.trust()
        self.bring(("approved", 400, "yes"))
        after = self.trust()
        self.assertEqual(after["reviewed"], 30)
        for t in (blocked, after):
            self.assertEqual((t["acceptance"], t["wilson_lower"]), (0.6, round(wilson(30, 50), 4)))
            self.assertFalse(check(t, "acceptance rate")["ok"])
            self.assertFalse(check(t, "confidence bound")["ok"])

    def test_no_import_raises_the_count_or_either_rate(self):
        for own, good in ((0, 0), (1, 1), (5, 3), (30, 30), (40, 0)):
            reviews = [{"outcome": "approved" if i < good else "rewritten"} for i in range(own)]
            last = (2.0, 2.0)
            for bad in (0, 1, 7, 50):
                for accepted in (0, 1000):
                    got = {"accepted": accepted, "minor_edit": accepted, "rejected": bad}
                    q = review_figures(reviews, {"imported_counted": got}, True)
                    now = (round(q["rate"], 12), round(q["bound"], 12))
                    self.assertLessEqual(now[0], last[0])
                    self.assertLessEqual(now[1], last[1])
                    self.assertEqual(q["count"], own)
                last = now

    def test_the_kits_own_outcomes_are_classed_as_own_reviews_are(self):
        self.begin(4)
        words = ("rewritten", "caught_auto", "caught_person", "major_edit", "minor_edit")
        self.bring(*((w, 1, w) for w in words))
        self.assertEqual(
            self.record()[-1]["verdicts"], {"accepted": 0, "minor_edit": 1, "rejected": 4, "unmapped": 0}
        )
        self.assertEqual((self.trust()["reviewed"], self.trust()["acceptance"]), (4, 0.5))


class LeftOutVerdicts(Rechained):
    def test_common_words_for_a_rejection_lower_the_rate(self):
        self.begin(4)
        words = ("changes_requested", "request_changes", "declined", "denied")
        self.bring(*((w, 1, w) for w in words))
        self.assertEqual(self.record()[-1]["verdicts"]["rejected"], 4)
        self.assertEqual(self.trust()["acceptance"], 0.5)

    def test_an_offset_without_a_colon_and_a_small_z_are_read(self):
        for text in ("2027-01-20T10:00:00z", "2027-01-20T15:00:00+0500", "2027-01-20T15:00:00.25+05:00",
                     "2027-01-20 05:00-0500"):  # fmt: skip
            self.assertEqual(bdlc_sdlc.second({"timestamp": text}), "2027-01-20T10:00:00", text)
        for text in ("last week", "2027-01-20T10:00:00+9900", "2027-01-20T10:00:00zz"):
            self.assertIsNone(bdlc_sdlc.second({"timestamp": text}), text)

    def test_trust_says_how_many_were_left_out(self):
        self.begin(2)
        show = ("trust", self.d, "--seat", SEAT, "--category", CAT)
        self.bring(("approved", 1, "a"))
        self.assertNotIn("Left out of every figure", self.inproc(*show, ok=0).stdout)
        odd = [self.one(id=f"t{i}", item=i, timestamp="soon") for i in range(2)]
        self.importing(bdlc_sdlc.chain(self.reviews_of("hmm", 3, "h") + odd))
        out = self.inproc(*show, ok=0).stdout
        self.assertIn(
            "Left out of every figure: 3 imported verdict(s) in a word no table maps and 2 with", out
        )
        self.assertEqual(self.dated(), 1)


class OneReviewInManyChains(Rechained):
    def behind(self, i, reviews):
        lead = {"id": f"lead-{i}", "timestamp": self.clock.isoformat() + "Z", "actor": "a", "action": "note",
                "resource": "x", "decision": "allowed"}  # fmt: skip
        return bdlc_sdlc.chain([lead, *reviews])

    def test_the_same_reviews_behind_another_first_entry_are_refused(self):
        self.begin(16)
        same = self.reviews_of("approved", 5, "s")
        self.importing(self.behind(0, same))
        first = self.record()[-1]
        self.assertNotIn("ext-s-0", json.dumps(first))
        self.assertEqual((self.trust()["reviewed"], self.dated()), (16, 5))
        new = self.reviews_of("approved", 1, "new")
        p = self.importing(self.behind(1, new + same), ok=1)
        self.assertIn(f"review entry 3 was already imported as part of {first['id']}", p.stderr)
        # Another verdict, another spelling of the id, or the id left out: still the same review.
        for changed in (
            dict(same[0], decision="denied", details={"bdlc": {"outcome": "rejected"}}),
            dict(same[0], id=" EXT-S-0\u200b", note="other words"),
            {k: v for k, v in same[0].items() if k != "id"},
        ):
            self.assertIn(
                "already imported as part of", self.importing(self.behind(2, [changed]), ok=1).stderr
            )
        self.assertEqual((self.trust()["reviewed"], self.dated()), (16, 5))

    def test_the_digests_are_not_erased_and_still_refuse(self):
        self.begin(0)
        same = self.reviews_of("approved", 3, "s")
        self.importing(self.behind(0, same))
        e = self.record()[-1]
        erase = ("erase", self.d, "--entry", e["id"], "--by", OWNER, "--why", "x")
        self.assertIn("cannot be erased", self.run_tool(*erase, "--field", "review_digests", ok=1).stderr)
        self.run_tool(*erase, ok=0)
        self.assertEqual(self.dated(), 3)
        self.assertNotIn("evidence_imported", self.run_tool("validate", self.d).stdout)
        self.assertIn("already imported", self.importing(self.behind(1, same), ok=1).stderr)
        self.run_tool("verify", self.d, ok=0)

    def test_an_entry_without_digests_is_still_read_and_the_import_says_it_was_not_checked(self):
        self.begin(0)
        self.bring(("approved", 2, "old"))
        rec = self.record()
        rec[-1].pop("review_digests")
        rec[-1]["salts"].pop("review_digests")
        self.rewrite(rec)
        self.assertEqual(self.dated(), 2)
        p = self.bring(("approved", 2, "new"))
        self.assertIn(f"{rec[-1]['id']} came in before imports kept a digest", p.stdout)
        self.assertIn("could not be checked", p.stdout)

    def test_a_chain_with_too_many_reviews_is_refused_whole(self):
        self.begin(0)
        n = evidence.IMPORT_REVIEWS + 1
        p = self.importing(bdlc_sdlc.chain(self.reviews_of("approved", n, "a")), ok=1)
        self.assertIn(f"one import takes at most {n - 1}", p.stderr)
        self.assertNotIn("evidence_imported", [e["type"] for e in self.record()])


class OneIdHoweverSpelled(Rechained):
    def test_a_review_under_two_spellings_is_refused(self):
        self.begin(0)
        bare = {k: v for k, v in self.one().items() if k != "id"}
        inside = dict(bare, id="x1", details={"bdlc": {"outcome": "approved", "id": "r9"}, "item": 2})
        accent = self.one(id="caf\u00e9", note="a")
        pairs = {
            "spaces": (self.one(id="r1", note="a"), self.one(id="r1  ", note="b")),
            "letter case": (self.one(id="A", note="a"), self.one(id="a", note="b")),
            "Unicode form": (accent, self.one(id="cafe\u0301", note="b")),
            "an invisible character": (self.one(id="r1", note="a"), self.one(id="r\u200b1\u3164", note="b")),
            "the export's prefix": (self.one(id="r1", note="a"), self.one(id="BDLC-r1", note="b")),
            "a number and its text": (self.one(id=7, note="a"), self.one(id="7", note="b")),
            "outer and inner": (self.one(id="r9", note="a"), inside),
            "an id on one only": (self.one(id="r1"), bare),
            "two ids for one content": (self.one(id="r1"), self.one(id="r2")),
            "two forms of one action": (dict(bare, action="Review "), self.one(id="r1")),
            "two forms of one time": (
                dict(bare, timestamp="2027-01-20T10:00:00Z"),
                dict(bare, timestamp="2027-01-20T12:00:00.400+02:00"),
            ),
        }
        for name, pair in pairs.items():
            with self.subTest(name):
                p = self.importing(bdlc_sdlc.chain(pair), ok=1)
                self.assertRegex(p.stderr, "review entry 2 (has the same id|says the same)")
        self.assertNotIn("evidence_imported", [e["type"] for e in self.record()])
        spaced = [self.one(id="r" + " " * i, note=i) for i in range(14)]
        self.assertIn("same id 'r'", self.importing(bdlc_sdlc.chain(spaced), ok=1).stderr)

    def test_a_review_of_this_record_is_known_by_its_id_alone(self):
        self.begin(1)
        own = next(e["id"] for e in self.record() if e["type"] == "review")
        for i in (own, own.upper(), "BDLC-" + own, own + " "):
            for stamp in ("2027-01-20T10:00:01Z", "not a time"):
                p = self.importing(bdlc_sdlc.chain([self.one(id=i, timestamp=stamp)]), ok=1)
                self.assertIn(f"has the id of review {own} of this record", p.stderr)


class ReviewsOfAnotherFolder(Rechained):
    def marked(self, own, folder, **more):
        bdlc = {"id": own, "outcome": "approved", "folder": folder}
        return self.one(id="bdlc-" + own, details={"bdlc": bdlc}, **more)

    def test_an_id_that_collides_is_judged_by_the_folder_mark(self):
        self.begin(1)
        rec = self.record()
        own, here = next(e["id"] for e in rec if e["type"] == "review"), rec[0]["hash"]
        for mark in (None, "", "elsewhere", ["ab" * 32]):
            p = self.importing(bdlc_sdlc.chain([self.marked(own, mark)]), ok=1)
            self.assertIn(f"has the id of review {own} of this record", p.stderr)
            self.assertIn("export the chain again there", p.stderr)
        for mark in (here, here.upper() + " "):
            p = self.importing(bdlc_sdlc.chain([self.marked(own, mark)]), ok=1)
            self.assertIn("exported from this business folder", p.stderr)
        self.assertEqual(self.dated(), 0)
        other = self.marked(own, "ab" * 32)
        self.importing(bdlc_sdlc.chain([other]))
        self.assertEqual(self.dated(), 1)
        first = self.record()[-1]["id"]
        self.assertIn("already imported as", self.importing(bdlc_sdlc.chain([other]), ok=1).stderr)
        lead = self.one(id="lead", action="note")
        p = self.importing(bdlc_sdlc.chain([lead, other]), ok=1)  # known by its digest, not by its chain
        self.assertIn(f"review entry 2 was already imported as part of {first}", p.stderr)
        self.assertEqual(self.dated(), 1)


class AnyFaultCountsNowhere(Rechained):
    def test_validate_and_trust_agree_on_every_field(self):
        self.begin(1)
        self.bring(("approved", 2, "a"))
        good = self.record()
        whole = good[-1]["review_digests"]
        for wrong in (
            {"first_date": [1]},
            {"last_date": "yesterday"},
            {"entries": "x"},
            {"entries": True},
            {"undated": -1},
            {"source": 4},
            {"chain_file_hash": {}},
            {"by_day": None, "head_hash": None},
            {"by_day": None},
            {"first_hash": None},
            {"review_digests": None},
            {"review_digests": "abc"},
            {"review_digests": [1, 2]},
            {"review_digests": [whole[0]] * 4},
        ):
            rec = json.loads(json.dumps(good))
            rec[-1].update(wrong)
            self.rewrite(rec)
            with self.subTest(wrong=wrong):
                p = self.run_tool("validate", self.d)
                self.assertIn(f"{rec[-1]['id']} (evidence_imported) is not read", p.stdout)
                self.assertNotEqual(p.returncode, 0)
                t = self.trust()
                self.assertEqual((t["reviewed"], t["evidence"]["imported"]["dated_in_this_level"]), (1, 0))
                self.assertEqual(t["evidence"]["imported"]["set_aside"], [rec[-1]["id"]])
        self.rewrite(good)
        self.assertNotIn("evidence_imported", self.run_tool("validate", self.d).stdout)
        self.assertEqual(self.dated(), 2)


class CautiousImport(Rechained):
    def test_a_verdict_whose_two_words_disagree_is_a_rejection(self):
        self.begin(4)
        said = lambda i, word, decision: self.one(  # noqa: E731
            id=f"d{i}", item=i, decision=decision, details={"bdlc": {"outcome": word}}
        )
        pairs = (("approved", "denied"), ("rejected", "allowed"), ("hmm", "Denied "), ("approved", "hmm"))
        self.importing(bdlc_sdlc.chain([said(i, *p) for i, p in enumerate(pairs)]))
        self.assertEqual(
            self.record()[-1]["verdicts"], {"accepted": 1, "minor_edit": 0, "rejected": 3, "unmapped": 0}
        )
        self.assertEqual(self.trust()["acceptance"], round(4 / 7, 4))
        # A map that turns the rejecting word is held to its reason, and the change is recorded.
        table = os.path.join(self.tmp, "map.json")
        with open(table, "w") as f:
            json.dump({"denied": "accepted"}, f)
        chain = bdlc_sdlc.chain([said(9, "approved", "denied")])
        self.assertIn("--map-reason", self.importing(chain, "--map", table, ok=1).stderr)
        self.importing(chain, "--map", table, "--map-reason", "their word for it")
        self.assertEqual(
            self.record()[-1]["map_changes"],
            [{"word": "denied", "built_in": "rejected", "mapped": "accepted", "count": 1}],
        )

    def test_nothing_is_imported_into_a_record_that_does_not_verify(self):
        self.begin(2)
        rec = self.record()
        rec[-1]["type"] = "watch"  # changed, with its hash left as it was
        path = os.path.join(self.d, "record", "decisions.jsonl")
        with open(path, "w") as f:
            f.write("".join(json.dumps(e, sort_keys=True) + "\n" for e in rec))
        with open(path, "rb") as f:
            before = f.read()
        self.assertIn("record is not intact", self.bring(("rejected", 1, "a"), ok=1).stderr)
        with open(path, "rb") as f:
            self.assertEqual(f.read(), before)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "this system has no named pipes")
    def test_a_named_pipe_a_folder_or_too_large_a_file_is_refused_at_once(self):
        self.begin(0)
        pipe, good = os.path.join(self.tmp, "pipe"), os.path.join(self.tmp, "good.jsonl")
        os.mkfifo(pipe)
        with open(good, "w") as f:
            f.write(json.dumps(bdlc_sdlc.chain([self.one()])[0]) + "\n")
        env = dict(os.environ, BDLC_TEST="1", BDLC_NOW=self.clock.isoformat())
        run = [sys.executable, SDLC, "audit-import", self.d, "--seat", SEAT, "--category", CAT, "--by", OWNER]
        for more, what in ((["--chain", pipe], "chain"), (["--chain", good, "--map", pipe], "map")):
            p = subprocess.run(run + more, capture_output=True, text=True, env=env, timeout=30)
            self.assertEqual(p.returncode, 1)
            self.assertIn(f"the {what} {pipe} is not an ordinary file", p.stderr)
        with self.assertRaises(SystemExit) as e:
            bdlc_sdlc.file_bytes(self.tmp, "chain", 10)
        self.assertIn("Nothing was imported", str(e.exception))
        with self.assertRaises(SystemExit) as e:
            bdlc_sdlc.file_bytes(good, "chain", 10)
        self.assertIn("larger than 10 bytes", str(e.exception))

    def test_an_entry_whose_days_hold_more_than_it_states_is_not_read(self):
        self.begin(4)
        self.bring(("rejected", 2, "a"))
        rec = self.record()
        rec[-1]["verdicts"]["rejected"] = 1
        self.rewrite(rec)
        self.assertIn("more rejected verdicts than it states", self.run_tool("validate", self.d, ok=1).stdout)
        self.assertEqual((self.trust()["acceptance"], self.dated()), (1.0, 0))


class KeyFile(RampBase):
    @unittest.skipUnless(hasattr(os, "mkfifo"), "this system has no named pipes")
    def test_a_named_pipe_as_the_key_holds_nothing_up(self):
        self.promoted(ramp={"fraction": 1, "days": 10})
        os.remove(self.keyfile)
        os.mkfifo(self.keyfile, 0o600)
        env = dict(os.environ, BDLC_TEST="1", BDLC_NOW=self.clock.isoformat(), **self.env)
        req = {"seat": SEAT, "category": CAT, "reach": "internal", "stakes": 2, "summary": "a note",
               "tokens": 100, "reversible": True, "in_coverage": True}  # fmt: skip
        p = subprocess.run(
            [sys.executable, os.path.join(KIT, "bdlc.py"), "gate", self.d, "--request", json.dumps(req)],
            capture_output=True, text=True, timeout=30, env=dict(env, BDLC_ACTOR="seat:" + SEAT),
        )  # fmt: skip
        answer = json.loads(p.stdout)
        self.assertEqual(answer["decision"], "shadow")
        self.assertIn("is not an ordinary file", answer["reasons"][-1])

    def test_a_folder_is_no_key_a_link_to_one_is_and_missing_constants_are_no_fault(self):
        self.init()
        self.env["BDLC_RAMP_KEY"] = self.keyfile
        self.run_tool("ramp", self.d, "key", "--by", OWNER, ok=0)
        link = os.path.join(self.tmp, "link.key")
        os.symlink(self.keyfile, link)
        with mock.patch.dict(os.environ, {"BDLC_RAMP_KEY": link}):
            self.assertIsNone(ramp.ramp_key(self.d)[2])
            with (
                mock.patch.object(ramp.os, "O_NONBLOCK", create=True),
                mock.patch.object(ramp.os, "O_NOCTTY"),
            ):
                del ramp.os.O_NONBLOCK, ramp.os.O_NOCTTY
                self.assertIsNone(ramp.ramp_key(self.d)[2])
        with mock.patch.dict(os.environ, {"BDLC_RAMP_KEY": self.tmp + "/"}):
            self.assertIsNotNone(ramp.ramp_key(self.d)[2])

    def test_a_file_larger_than_a_key_is_no_key(self):
        self.init()
        self.env["BDLC_RAMP_KEY"] = self.keyfile
        self.run_tool("ramp", self.d, "key", "--by", OWNER, ok=0)
        with open(self.keyfile) as f:
            key = f.read()
        with mock.patch.dict(os.environ, {"BDLC_RAMP_KEY": self.keyfile}):
            for size, why in ((1024, None), (1025, "larger than 1024 bytes"), (2_000_000, "larger than")):
                with open(self.keyfile, "w") as f:
                    f.write(key.ljust(size))
                got = ramp.ramp_key(self.d)
                self.assertEqual(got[0] is None, why is not None, size)
                self.assertIn(why or "", got[2] or "")

    def test_a_missing_parent_folder_is_named(self):
        self.init()
        parent = os.path.join(self.tmp, "absent")
        self.env["BDLC_RAMP_KEY"] = os.path.join(parent, "ramp.key")
        p = self.run_tool("ramp", self.d, "key", "--by", OWNER, ok=1)
        self.assertIn(f"the folder {parent} does not exist", p.stderr)
        self.assertNotIn("defect", p.stderr)


class TheKeysPathInTheEnvironment(RampBase):
    def test_the_hook_command_sets_it_for_the_hook_alone_and_harness_warns_of_an_export(self):
        self.init()
        got = harness(self, BDLC_RAMP_KEY=self.keyfile)
        self.assertIn("unset BDLC_RAMP_KEY", " ".join(got["notes"]))
        # What a harness does: a shell runs the hook's command, and another runs the seat's own.
        env = {k: v for k, v in os.environ.items() if k != "BDLC_RAMP_KEY"}
        subprocess.run(["sh", "-c", got["hook_command"]], input="{}", env=env, capture_output=True, text=True)
        seen = subprocess.run(["sh", "-c", "env"], env=env, capture_output=True, text=True).stdout
        self.assertNotIn(self.keyfile, seen)
        self.assertNotIn("unset", " ".join(harness(self)["notes"]))

    def test_the_documents_say_what_remains_in_one_sentence(self):
        said = (
            "commands that read the whole environment or hide the path can still reveal it, and the real "
            "protection is a key file the seat's account cannot read"
        )
        docs = [os.path.join(KIT, "README.md"), os.path.join(KIT, "adapters", "README.md")]
        changes = os.path.join(KIT, "..", "CHANGELOG.md")
        for path in docs + ([changes] if os.path.exists(changes) else []):
            with open(path) as f:
                self.assertIn(said, f.read(), path)


class PromotionWholeOrNotAtAll(RampBase):
    def ready(self):
        self.init()
        self.build_set()
        self.inproc(
            "set", self.d, "baseline", "--seat", SEAT, "--category", CAT, "--value", "1", "--by", OWNER, ok=0
        )
        self.approve_documents()
        self.assertEqual(self.evaluate().returncode, 0)
        self.tick(days=15)
        self.shadows(30)
        self.seatfile = os.path.join(self.d, "seats", SEAT + ".json")
        with open(self.seatfile, "rb") as f:
            self.before = f.read()

    def approve(self):
        return self.inproc("promote", self.d, "--seat", SEAT, "--category", CAT, "--approver", OWNER,
                           "--approver", SECOND)  # fmt: skip

    def test_a_promotion_the_record_cannot_take_leaves_the_seat_file(self):
        self.ready()
        real = record.append

        def full(d, type_, **fields):
            if type_ == "promotion":
                raise OSError(errno.ENOSPC, "No space left on device")
            return real(d, type_, **fields)

        with mock.patch.object(ramp, "append", side_effect=full):
            p = self.approve()
        self.assertNotEqual(p.returncode, 0)
        self.assertIn(f"seats/{SEAT}.json keeps its earlier content", p.stderr)
        with open(self.seatfile, "rb") as f:
            self.assertEqual(f.read(), self.before)
        self.assertEqual([x for x in os.listdir(os.path.dirname(self.seatfile)) if x.startswith(".tmp")], [])
        self.assertNotIn("promotion", [e["type"] for e in self.record()])
        mode = os.stat(self.seatfile).st_mode
        self.assertEqual(self.approve().returncode, 0)
        self.assertEqual((self.level(), os.stat(self.seatfile).st_mode), (1, mode))

    def test_a_promotion_the_seat_file_did_not_take_is_finished_by_running_it_again(self):
        self.ready()
        full = mock.patch.object(ramp.os, "replace", side_effect=OSError(errno.ENOSPC, "No space left"))
        with full:
            p = self.approve()
        self.assertNotEqual(p.returncode, 0)
        again = f"promote {self.d} --seat {SEAT} --category {CAT} --approver NAME"
        self.assertIn(again, p.stderr)
        with open(self.seatfile, "rb") as f:
            self.assertEqual(f.read(), self.before)
        self.assertEqual([x for x in os.listdir(os.path.dirname(self.seatfile)) if x.startswith(".tmp")], [])
        held = self.record()
        self.assertEqual(held[-1]["type"], "promotion")
        self.assertIn(held[-1]["id"], p.stderr)
        self.assertEqual(self.gate(reach="internal", stakes=2, summary="a note")[1]["decision"], "deny")
        n = len(self.record())
        finish = ("promote", self.d, "--seat", SEAT, "--category", CAT, "--approver")
        with full:
            self.assertIn("still cannot be written", self.inproc(*finish, OWNER, ok=1).stderr)
        self.inproc(*finish, "Nobody Listed", ok=1)
        self.inproc(*finish, OWNER, ok=1, actor=SEAT)
        self.assertEqual(self.level(), 0)
        self.assertIn("already held this promotion", self.inproc(*finish, OWNER, ok=0).stdout)
        self.assertEqual((self.level(), len(self.record())), (1, n))
        self.assertNotEqual(self.gate(reach="internal", stakes=2, summary="another")[1]["decision"], "deny")
        # Once finished, the command is an ordinary promotion again, and its criteria are not met.
        self.assertIn("criteria are not met", self.inproc(*finish, OWNER, ok=1).stderr)

    def half(self):
        """A promotion the record holds and the seat file does not show. Returns the command that finishes it."""
        self.ready()
        with mock.patch.object(ramp.os, "replace", side_effect=OSError(errno.ENOSPC, "No space left")):
            self.approve()
        self.assertEqual((self.record()[-1]["type"], self.level()), ("promotion", 0))
        return ("promote", self.d, "--seat", SEAT, "--category", CAT, "--approver", OWNER)

    def test_a_promotion_is_not_finished_past_a_cap_a_stop_or_a_pause_set_since(self):
        """What blocks finishing a half-written promotion is a cap, stop, demotion or pause recorded since the
        promotion that is still in force now. Lifting any of them lets it finish, and the message says so."""
        finish = self.half()
        self.tick()
        path = os.path.join(self.d, "record", "decisions.jsonl")
        with open(path) as f:
            held = f.read()
        about = {"seat": SEAT, "category": CAT, "by": OWNER}
        failures = [("carried_out", dict(about, ref=f"r{i:06d}", outcome="failed")) for i in range(1, 4)]
        moved = dict(about, trigger="counter_measure", categories=["another"], changes=[])
        cases = (
            ("stopped", [("stop", dict(seat=SEAT, by=OWNER))], [("resume", dict(seat=SEAT, by=OWNER))]),
            (
                "demoted",
                [("demotion", moved)],
                [("promotion", dict(seat=SEAT, category="another", to_level=1))],
            ),
            ("paused", failures, [("acknowledged", dict(ref=None, by=OWNER))]),
        )
        with open(self.seatfile, "rb") as f:
            file = f.read()
        for said, entries, lifting in cases:
            for type_, fields in entries:
                record.append(self.d, type_, **fields)
            p = self.inproc(*finish, ok=1)
            self.assertIn(said, p.stderr)
            self.assertIn("demote", p.stderr)
            self.assertIn("Once that is lifted", p.stderr)
            self.assertEqual(self.level(), 0)
            last = self.record()[-1]["id"]
            for type_, fields in lifting:
                record.append(self.d, type_, **{**fields, **({"ref": last} if "ref" in fields else {})})
            self.inproc(*finish, ok=0)
            self.assertEqual(self.level(), 1, said)
            with open(path, "w") as f:
                f.write(held)
            with open(self.seatfile, "wb") as f:
                f.write(file)
        cap = ("set", self.d, "max_level", "--seat", SEAT, "--category", CAT, "--by", OWNER, "--value")
        self.inproc(*cap, "0", ok=0)
        self.assertIn("max_level for this category is now 0", self.inproc(*finish, ok=1).stderr)
        self.assertEqual(self.level(), 0)
        self.inproc(*cap, "1", "--reason", "looked at", ok=0)  # what the cap refused, lifting the cap allows
        self.inproc(*finish, ok=0)
        self.assertEqual(self.level(), 1)

    def test_a_demotion_after_a_half_written_promotion_is_recorded_and_mends_the_two(self):
        """A demotion starts from the level the record holds, so an event that demotes is never lost because the
        seat file had not caught up, and the gate can answer the seat again."""
        finish = self.half()
        self.tick()
        self.inproc(
            "demote", self.d, "--seat", SEAT, "--category", CAT, "--trigger", "counter_measure", "--by", OWNER,
            ok=0,
        )  # fmt: skip
        e = self.record()[-1]
        self.assertEqual((e["type"], e["changes"]), ("demotion", [{"category": CAT, "from": 1, "to": 0}]))
        self.inproc(*finish, ok=1)
        self.assertEqual(self.level(), 0)
        self.assertEqual(self.gate(reach="internal", stakes=2, summary="a note")[1]["decision"], "shadow")

    def test_a_write_that_fails_part_way_leaves_no_part_of_an_entry(self):
        self.ready()
        path = os.path.join(self.d, "record", "decisions.jsonl")
        with open(path, "rb") as f:
            before = f.read()
        real, calls = os.write, []

        def short(fd, data):
            calls.append(fd)
            if len(calls) > 1:
                raise OSError(errno.ENOSPC, "No space left on device")
            return real(fd, data[:20])

        with mock.patch.object(record.os, "write", side_effect=short), self.assertRaises(OSError):
            record.append(self.d, "lever", lever="x", by=OWNER)
        with open(path, "rb") as f:
            self.assertEqual(f.read(), before)
        unmoved = mock.patch.object(record, "move_anchor", side_effect=OSError(errno.EACCES, "no"))
        with unmoved, self.assertRaises(OSError):
            record.append(self.d, "lever", lever="x", by=OWNER)
        with open(path, "rb") as f:
            self.assertEqual(f.read(), before)
        self.run_tool("verify", self.d, ok=0)

    def test_a_fault_in_the_ramp_terms_leaves_no_approval_behind(self):
        self.ready()
        from core import levels

        n = len(self.record())
        broken = mock.patch.object(levels, "ramp_terms", side_effect=RuntimeError("fault"))
        with broken, self.assertRaises(RuntimeError):
            self.approve()
        self.assertEqual(len(self.record()), n)


if __name__ == "__main__":
    unittest.main()
