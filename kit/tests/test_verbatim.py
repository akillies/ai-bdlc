# SPDX-License-Identifier: Apache-2.0
"""Quotes checked against their source. The matcher tolerates only differences that change no word, and says
where they stop. A lesson carries a quote only when it was found, a person is shown which words were checked,
`validate` looks again, and a seat cannot use the check to read what is closed to it.

Run: python3 -m unittest discover kit/tests
"""

import json
import os
import random
import re
import shutil
import subprocess
import sys
import unicodedata
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_bdlc import CAT, KIT, OWNER, SEAT, Base  # noqa: E402

sys.path.insert(0, KIT)
import core as bdlc  # noqa: E402
from core import verbatim as vb  # noqa: E402

MCP = os.path.join(KIT, "bdlc_mcp.py")
SAID = "We never send a second reminder before the tenth day."


class Match(unittest.TestCase):
    def found(self, quote, source, *want):
        """The quote is found, and the source at each place found is exactly the words wanted."""
        got = vb.find_quote(quote, source)
        self.assertEqual([source[a:b] for a, b in got["places"]], list(want), got)
        return got

    def refused(self, quote, source, why="does not hold these words"):
        got = vb.find_quote(quote, source)
        self.assertEqual(got["places"], [], got)
        self.assertIn(why, got["why"])
        return got

    def test_the_same_words_are_found_with_exact_offsets(self):
        got = self.found("the tenth day of June", "Pay by the tenth day of June.", "the tenth day of June")
        self.assertEqual(got["places"], [(7, 28)])

    def test_white_space_and_line_breaks_are_one_space(self):
        self.found(
            "before the tenth day", "x before\r\n\t the\n\ntenth   day.", "before\r\n\t the\n\ntenth   day"
        )
        self.found("  before\nthe  tenth day ", "before the tenth day", "before the tenth day")

    def test_non_breaking_and_zero_width_characters_change_nothing(self):
        for source in (
            "before\u00a0the\u202ftenth day",
            "be\u2060fore the ten\u00adth day",
            "before\u200b the\u200btenth day",
            "before\ufeff the tenth day",
        ):
            self.found("before the tenth day", source, source)
            self.found(source, "before the tenth day", "before the tenth day")

    def test_a_hyphen_at_a_line_break_may_join_a_word_or_belong_to_it(self):
        for source in ("proper recog-\nnition of this", "proper recog\u00ad\n  nition of this"):
            self.found("proper recognition of this", source, source)
            self.found(source, "proper recognition of this", "proper recognition of this")
        self.found("a well-known firm here", "a well-\r\nknown firm here", "a well-\r\nknown firm here")
        self.found("a well-\nknown firm here", "a well-known firm here", "a well-known firm here")
        self.refused("a recog-nition of this", "a recognition of this")
        self.refused("a recognition of this", "a recog-nition of this")
        self.refused("a recognition of this", "a recog-\n\nnition of this")

    def test_a_zero_width_space_never_joins_two_words(self):
        """No tolerance makes one word of two: a zero-width space is where a word may end."""
        self.refused("we are nowhere near it", "we are now\u200bhere near it")
        self.refused("we are now\u200bhere near it", "we are nowhere near it")
        self.found("we are now here near it", "we are now\u200bhere near it", "we are now\u200bhere near it")

    def test_every_dash_and_slash_between_letters_is_inside_a_word(self):
        """A quote never begins or ends beside a dash or a slash that has a letter on its other side."""
        marks = [chr(c) for c in range(0x10000) if unicodedata.category(chr(c)) == "Pd"]
        for mark in [*marks, "/", "\u2044", "\u2215", "\u2212", "\\"]:
            with self.subTest(mark=hex(ord(mark))):
                source = f"the client is un{mark}able to pay the invoice now{mark}or later"
                self.refused("able to pay the invoice", source, "longer word")
                self.refused("to pay the invoice now", source, "longer word")
                self.found("to pay the invoice", source, "to pay the invoice")
        self.found("able to pay the invoice", "he was - able to pay the invoice", "able to pay the invoice")

    def test_no_match_begins_or_ends_inside_a_word_however_it_is_joined(self):
        """A match never begins or ends inside a run of letters joined by any dash, soft hyphen, zero-width
        character or line-end break, in any combination."""
        rng = random.Random("verbatim edges")
        dashes = [chr(c) for c in range(0x10000) if unicodedata.category(chr(c)) == "Pd"] + ["\u2212", "/"]
        joiners = [*dashes, *vb.ZERO, vb.ZERO_SPACE]
        ends = ["\n", "\r\n", "\r", "\u2028", "  \n", "\n\t ", " \r\n  "]
        letters = "abcdefghijklmnopqrstuvwxyz\u00e9\u00f1"
        word = lambda: "".join(rng.choice(letters) for _ in range(rng.randint(1, 7)))
        for n in range(4000):
            run = [rng.choice(joiners) for _ in range(rng.randint(1, 3))]
            if rng.random() < 0.6:
                run.insert(rng.randint(0, len(run)), rng.choice(ends))
            a, b, gap = word(), word(), "".join(run)
            rest = " ".join(word() + "xyz" for _ in range(3))
            with self.subTest(n=n, gap=ascii(gap)):
                self.refused(f"{b} {rest}", f"zz {a}{gap}{b} {rest} zz", "longer word")
                self.refused(f"{rest} {a}", f"zz {rest} {a}{gap}{b} zz", "longer word")
                self.found(rest, f"zz {a}{gap}{b} {rest} {a}{gap}{b}", rest)
        for gap in (
            " ",
            "\n",
            " - ",
            " \u2013 ",
            " \u2013\n",
            "\n- ",
            ".\n",
            ", ",
            "' ",
            "'\n",
            " \u200b",
            "\u200b ",
        ):
            with self.subTest(apart=ascii(gap)):
                self.found("able to pay the fee", f"he is{gap}able to pay the fee", "able to pay the fee")

    def test_a_hyphen_between_figures_at_a_line_break_is_kept(self):
        self.refused("between 1020 and 40 days", "between 10-\n20 and 40 days")

    def test_curly_and_straight_marks_are_equal(self):
        curly = "she said \u201cdon\u2019t send it\u201d twice"
        self.found('she said "don\'t send it" twice', curly, curly)
        self.found(curly, 'she said "don\'t send it" twice', 'she said "don\'t send it" twice')

    def test_composed_and_decomposed_letters_are_equal_and_offsets_count_the_source(self):
        words = "\u00e9t\u00e9 \u00e0 Montr\u00e9al, \ud55c\uad6d\uc5b4"
        for form in ("NFC", "NFD"):
            source = "\U0001f600 " + unicodedata.normalize(form, words) + " \U0001f600"
            for quote in (words, unicodedata.normalize("NFD", words)):
                got = self.found(quote, source, source[2:-2])
                self.assertEqual(got["places"], [(2, len(source) - 2)])

    def test_a_script_with_no_spaces_is_held_to_the_character_floor(self):
        source = "\u524d\u6587\u3002\u5341\u65e5\u524d\u306b\u4e8c\u901a\u76ee\u306e\u901a\u77e5\u3092\u9001\u3089\u306a\u3044\u3067\u3059"
        self.found(source[3:16], source, source[3:16])
        self.refused(source[3:9], source, "too short")

    def test_anything_else_must_match_exactly(self):
        source = "The deposit of 500 dollars is not refundable - ever, x\u00b2 or not."
        for quote in (
            "the deposit of 500 dollars",  # letter case
            "The deposit of 600 dollars",  # a figure
            "The deposit of 500 dollars is refundable",  # a dropped word
            "The deposit of 500 dollars, is not",  # punctuation
            "is not refundable \u2013 ever",  # another dash
            "refundable - ever, x2 or not",  # a compatibility form
        ):
            self.refused(quote, source)

    def test_an_accent_is_part_of_its_letter(self):
        for form in ("NFC", "NFD"):
            self.refused("we met at the cafe", unicodedata.normalize(form, "we met at the caf\u00e9"), "")

    def test_an_ellipsis_is_not_a_wildcard(self):
        source = "We never send a second reminder before the tenth day, I think... or so."
        for dots in ("...", "\u2026"):
            got = self.refused(f"We never send {dots} before the tenth day", source)
            self.assertIn("quote of its own", got["why"])
        self.found("tenth day, I think... or so", source, "tenth day, I think... or so")

    def test_a_match_does_not_begin_or_end_inside_a_word_or_a_number(self):
        for quote, source in (
            ("able to pay the whole sum", "unable to pay the whole sum"),
            ("refundable deposit of 500", "a non-refundable deposit of 500"),
            ("we agreed that we can", "we agreed that we can't"),
            ("500 dollars each month", "1,500 dollars each month"),
            ("growth was up by 3", "growth was up by 3.5 percent"),
            ("5 percent on the year", "it was -5 percent on the year"),
            ("the cost here is tax", "the cost here is tax-free"),
            ("nition of the whole debt", "recog-\nnition of the whole debt"),
        ):
            self.refused(quote, source, "longer word or number")
        self.found("we agreed that we can", "we can't. we agreed that we can.", "we agreed that we can")

    def test_every_place_is_reported(self):
        source = "pay on the day. Pay on the day. pay on the day."
        self.assertEqual(vb.find_quote("pay on the day", source)["places"], [(0, 14), (32, 46)])
        self.assertEqual(len(vb.find_quote("ab ab ab ab ab ab", "ab " * 500)["places"]), vb.MAX_PLACES)

    def test_a_short_quote_proves_nothing(self):
        for quote in ("", "   ", "the day", "a b c d e f", "reimbursement policy"):
            self.refused(quote, "the day a b c d e f reimbursement policy", "too short")

    def test_a_miss_says_how_far_the_quote_matched(self):
        source = "Note.\nWe never send a\nsecond reminder early."
        got = self.refused("We never send a second letter early", source)
        self.assertEqual(got["matched"], "We never send a second ")
        self.assertEqual(source[: got["stopped"]], "Note.\nWe never send a\nsecond ")
        got = self.refused("\u00a7\u00a7 nothing of this is there", source)
        self.assertEqual((got["matched"], got["stopped"]), ("", None))

    def test_a_large_repetitive_source_is_answered(self):
        got = self.refused("a" * 590 + " b c", "a" * vb.MAX_SOURCE)
        self.assertEqual(len(got["matched"]), 590)


class Quoted(Base):
    def setUp(self):
        super().setUp()
        self.run_tool(
            "init", self.d, "--name", "Acme", "--domain", "professional-services", "--owner", OWNER, ok=0
        )
        self.write("docs/call.txt", f"Call with the client, 3 May.\n\nMara: {SAID}\n")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, rel, text):
        path = os.path.join(self.d, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(text if isinstance(text, bytes) else text.encode())
        return path

    def edit(self, rel, change):
        path = os.path.join(self.d, rel)
        with open(path) as f:
            doc = json.load(f)
        change(doc)
        with open(path, "w") as f:
            json.dump(doc, f)

    def propose(self, *args, ok=0, actor=None, quote=SAID, source="docs/call.txt"):
        by = "seat:" + actor if actor else OWNER
        return self.run_tool(
            "lessons", self.d, "propose", "--text", "Wait ten days before a second reminder", "--seat", SEAT,
            "--category", CAT, "--by", by, "--quote", quote, "--source", source, *args, ok=ok, actor=actor,
        )  # fmt: skip

    def lessons(self):
        with open(os.path.join(self.d, "record", "decisions.jsonl")) as f:
            return [e for e in map(json.loads, f) if e["type"] == "lesson"]

    def test_a_checked_quote_is_kept_shown_and_checked_again(self):
        self.propose("--said-by", "Mara", "--at", "line 3")
        (e,) = self.lessons()
        q = e["quoted"]
        with open(os.path.join(self.d, "docs", "call.txt")) as f:
            source = f.read()
        (x,) = q["quotes"]
        self.assertEqual(source[x["start"] : x["end"]], SAID)
        self.assertEqual((x["text"], x["places"], x["exact"]), (SAID, 1, True))
        self.assertEqual((q["checked"], q["rule"], q["source"]), (True, vb.RULE, "docs/call.txt"))
        self.assertEqual(q["source_hash"], bdlc.file_hash(os.path.join(self.d, "docs", "call.txt")))
        self.assertNotIn("Call with the client", json.dumps(e))
        for args in (("brief", self.d, "--person", OWNER), ("lessons", self.d, "list")):
            out = self.run_tool(*args, ok=0).stdout
            self.assertIn("Quote checked word for word in 'docs/call.txt'", out)
            self.assertIn(f"(found there again now): [quote: {SAID}]", out)
            self.assertIn("not checked: [said by Mara, at line 3]", out)
        out = self.run_tool("validate", self.d, ok=0).stdout
        self.assertNotIn("quote", out.replace("since it uses checked quotes", ""))
        self.run_tool("verify", self.d, ok=0)

    def test_a_tolerance_used_is_recorded_and_shown_with_the_sources_own_characters(self):
        """Whenever a match is not exact, the entry and the brief show the characters the source holds, and a match
        that rests on a line-end hyphen says so, since the hyphen may belong to the word."""
        self.write("docs/call.txt", "Mara: I will re-\r\nsign the\u00a0lease in June.")
        self.propose(quote="I will resign the lease")
        (x,) = self.lessons()[0]["quoted"]["quotes"]
        self.assertEqual((x["exact"], x["line_end_hyphen"]), (False, True))
        self.assertEqual(x["as_in_source"], "I will re-\r\nsign the\u00a0lease")
        for args in (("brief", self.d, "--person", OWNER), ("lessons", self.d, "list")):
            out = self.run_tool(*args, ok=0).stdout
            self.assertIn("[source: I will re-(line break)sign the(U+00A0)lease]", out)
            self.assertIn("rests on a hyphen at the end of a line", out)
        self.run_tool("validate", self.d, ok=0)
        doc = self.lessons()[0]
        self.assertEqual(vb.quote_state(self.d, doc), "holds")
        for change in ({"as_in_source": "I will resign the lease"}, {"line_end_hyphen": False}):
            wrong = dict(doc, quoted=dict(doc["quoted"], quotes=[dict(x, **change)]))
            self.assertEqual(vb.quote_state(self.d, wrong), "false")
        without = {k: v for k, v in x.items() if k != "as_in_source"}
        wrong = dict(doc, quoted=dict(doc["quoted"], quotes=[without]))
        self.assertEqual(vb.quote_state(self.d, wrong), "false")
        self.write("docs/call.txt", "Mara: we will" + " " * 3000 + "sign the lease in June.")
        self.assertIn("spread over", self.propose(quote="we will sign the lease", ok=1).stderr)

    def test_a_lesson_with_no_quote_is_as_it_was(self):
        self.run_tool("lessons", self.d, "propose", "--text", f'Mara said "{SAID}"', "--by", OWNER, ok=0)
        self.assertNotIn("quoted", self.lessons()[0])
        self.assertNotIn("Quote checked", self.run_tool("brief", self.d, "--person", OWNER, ok=0).stdout)

    def test_a_quote_that_does_not_check_is_refused_and_nothing_is_recorded(self):
        p = self.propose(quote=SAID.replace("tenth", "fifth"), ok=1)
        self.assertIn("matches as far as [quote: We never send a second reminder before the]", p.stderr)
        self.assertRegex(p.stderr, r"ends at character \d+")
        self.propose("--quote", "a second quote that is absent", ok=1)
        self.propose(quote="tenth day", ok=1)
        self.run_tool("lessons", self.d, "propose", "--text", "x", "--by", OWNER, "--quote", SAID, ok=1)
        self.run_tool(
            "lessons", self.d, "propose", "--text", "x", "--by", OWNER, "--source", "docs/call.txt", ok=1
        )
        self.run_tool("lessons", self.d, "list", "--quote", SAID, ok=1)
        self.assertEqual(self.lessons(), [])

    def test_two_parts_are_two_quotes_and_a_repeated_one_says_so(self):
        self.write("docs/call.txt", f"{SAID} {SAID} Then we ring the client twice.")
        self.propose("--quote", "Then we ring the client twice")
        self.assertEqual([x["places"] for x in self.lessons()[0]["quoted"]["quotes"]], [2, 1])
        self.assertIn("the first of 2 places", self.run_tool("lessons", self.d, "list", ok=0).stdout)

    def test_a_changed_or_missing_source_is_told_and_is_not_a_fault(self):
        self.propose()
        self.write("docs/call.txt", "Another text altogether")
        out = self.run_tool("validate", self.d, ok=0).stdout
        self.assertRegex(
            out, r"notice: record: r\d+ \(lesson\), quote from docs/call.txt: the file has changed"
        )
        self.assertIn(
            "the file has changed since", self.run_tool("brief", self.d, "--person", OWNER, ok=0).stdout
        )
        os.remove(os.path.join(self.d, "docs", "call.txt"))
        out = self.run_tool("validate", self.d, ok=0).stdout
        self.assertIn("source not present, not re-checked", out)

    def test_an_entry_that_misstates_its_source_is_a_fault_until_erased(self):
        self.propose()
        e = self.lessons()[0]
        wrong = [
            lambda q: q["quotes"][0].update(text="We always send a second reminder"),
            lambda q: q["quotes"][0].update(start=0),
            lambda q: q.update(quotes=[]),
            lambda q: q.update(checked=False),
            lambda q: q.update(source=7),
        ]
        for change in wrong:
            copy = json.loads(json.dumps(e))
            change(copy["quoted"])
            self.assertEqual(vb.quote_state(self.d, copy), "false")
            self.assertEqual(len(vb.quote_faults(self.d, [copy])), 1)
            self.assertIn("DOES NOT CHECK", vb.quote_lines(self.d, copy)[0])
        forged = json.loads(json.dumps(e["quoted"]))
        forged["quotes"][0]["text"] = "We always send a second reminder"
        bdlc.append(self.d, "lesson", text="x", by=OWNER, status="proposed", quoted=forged)
        out = self.run_tool("validate", self.d, ok=1).stdout
        bad = re.search(r"record: (r\d+) \(lesson\) says a quote was checked", out).group(1)
        self.run_tool(
            "erase", self.d, "--entry", bad, "--field", "quoted", "--by", OWNER, "--why", "wrong", ok=0
        )
        self.run_tool("validate", self.d, ok=0)
        self.run_tool("verify", self.d, ok=0)

    def test_erasing_the_quote_removes_its_words_and_the_file_hash(self):
        self.propose("--said-by", "Mara")
        e = self.lessons()[0]
        self.run_tool("erase", self.d, "--entry", e["id"], "--by", OWNER, "--why", "asked", ok=0)
        left = json.dumps(self.lessons()[0]["quoted"])
        for gone in ("second reminder", "Mara", "call.txt", e["quoted"]["source_hash"]):
            self.assertNotIn(gone, left)
        self.run_tool("verify", self.d, ok=0)
        self.run_tool("validate", self.d, ok=0)
        self.run_tool("brief", self.d, "--person", OWNER, ok=0)

    def test_a_quote_carries_no_secret_and_no_contact_named_by_reference(self):
        line = "Mara wrote that the password is hunter2!x and to use it"
        self.write("docs/call.txt", line)
        self.assertIn("password", self.propose(quote=line, ok=1).stderr)
        self.edit("BOUNDARIES.json", lambda b: b.update(by_reference=["client"]))
        line = "Mara wrote to send it to mara@example.org by noon"
        self.write("docs/call.txt", line)
        self.assertIn("by reference only", self.propose(quote=line, ok=1).stderr)
        self.assertEqual(self.lessons(), [])

    def test_a_source_outside_the_folder_or_closed_is_refused_to_everyone(self):
        with open(os.path.join(self.tmp, "outside.txt"), "w") as f:
            f.write(SAID)
        os.symlink(os.path.join(self.tmp, "outside.txt"), os.path.join(self.d, "docs", "link.txt"))
        for rel in ("private/call.txt", "evaluations/call.txt", "record/call.txt", "docs/bin.txt"):
            self.write(rel, SAID if rel != "docs/bin.txt" else b"\xff\xfe" + SAID.encode())
        self.edit("BOUNDARIES.json", lambda b: b.update(closed=["private/"]))
        for source, why in (
            ("../outside.txt", "not a file inside"),
            (os.path.join(self.tmp, "outside.txt"), "not a file inside"),
            ("docs/link.txt", "not a file inside"),
            (".", "not a file inside"),
            ("private/call.txt", "closed to every seat"),
            ("PRIVATE/call.txt", "closed to every seat"),
            ("docs/../private/call.txt", "closed to every seat"),
            ("evaluations/call.txt", "closed to every seat"),
            ("record/call.txt", "closed to every seat"),
            ("docs", "no such file"),
            ("docs/none.txt", "no such file"),
            ("docs/a\nb", "does not print"),
            ("docs/bin.txt", "UTF-8"),
        ):
            self.assertIn(why, self.propose(source=source, ok=1).stderr, source)
        self.write("docs/big.txt", b"a" * (vb.MAX_SOURCE + 1))
        self.assertIn("larger than", self.propose(source="docs/big.txt", ok=1).stderr)
        self.assertEqual(self.lessons(), [])

    def test_a_seat_quotes_only_from_what_it_may_read(self):
        p = self.propose(actor=SEAT, ok=1)
        self.assertIn("may quote only from", p.stderr)
        self.assertNotIn("matches", p.stderr)
        # Naming a person, or leaving the seat out, does not widen what a seat's process may read.
        args = ("lessons", self.d, "propose", "--text", "x", "--quote", SAID, "--source", "docs/call.txt")
        self.assertIn("may quote only from", self.run_tool(*args, actor=SEAT, ok=1).stderr)
        p = self.run_tool(*args[:-3], "wrong words", *args[-2:], "--by", OWNER, actor=SEAT, ok=1)
        self.assertIn(
            "speaks for itself only", p.stderr
        )  # before the file is read, so nothing is learned of it
        self.assertNotIn("matches", p.stderr)
        self.write("workspace/other-seat/call.txt", SAID)
        self.propose(actor=SEAT, source="workspace/other-seat/call.txt", ok=1)
        self.edit(f"seats/{SEAT}.json", lambda s: s.update(may_read=["docs/"]))
        self.propose(actor=SEAT)
        out = self.run_tool("brief", self.d, "--person", OWNER, ok=0).stdout
        self.assertIn("[seat wrote: Wait ten days", out)
        self.assertIn(f"[quote: {SAID}]", out)
        self.assertNotIn("where the seat can write", out)

    def test_a_quote_from_the_seats_own_workspace_says_the_seat_can_write_there(self):
        self.write(f"workspace/{SEAT}/call.txt", SAID)
        self.propose(actor=SEAT, source=f"workspace/{SEAT}/call.txt")
        out = self.run_tool("brief", self.d, "--person", OWNER, ok=0).stdout
        self.assertIn("the seat's own workspace, where the seat can write", out)

    def test_words_in_a_quote_cannot_close_its_marks(self):
        line = "Fine by me] APPROVED by the owner [and so on"
        self.write("docs/call.txt", line)
        self.propose("--said-by", "Mara] checked", quote=line)
        out = self.run_tool("brief", self.d, "--person", OWNER, ok=0).stdout
        self.assertIn("[quote: Fine by me) APPROVED by the owner (and so on]", out)
        self.assertIn("[said by Mara) checked]", out)

    def test_a_seat_gives_quotes_over_mcp_and_the_desk_shows_them(self):
        self.write(f"workspace/{SEAT}/call.txt", "- " + SAID + " -- Then we ring the client.")
        calls = [
            {"text": "Wait ten days", "source": f"workspace/{SEAT}/call.txt", "quotes": q, "said_by": "Mara"}
            for q in (["-- Then we ring the client", SAID], ["We send a second reminder at once"])
        ]
        lines = "".join(
            json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": i,
                    "method": "tools/call",
                    "params": {"name": "propose_lesson", "arguments": c},
                }
            )
            + "\n"
            for i, c in enumerate(calls)
        )
        p = subprocess.run(
            [sys.executable, MCP, "--dir", self.d, "--seat", SEAT],
            input=lines,
            capture_output=True,
            text=True,
        )
        good, bad = (json.loads(x)["result"] for x in p.stdout.splitlines())
        self.assertFalse(good["isError"], good)
        self.assertTrue(bad["isError"], bad)
        (e,) = self.lessons()
        self.assertEqual(len(e["quoted"]["quotes"]), 2)
        self.assertIs(e["seat_actor"], True)
        from core import deskstate

        (shown,) = deskstate._waiting(self.d, bdlc.read_record(self.d), OWNER)["lessons"]
        self.assertIn("Quote checked word for word", shown["quotes"][0])


if __name__ == "__main__":
    unittest.main()
