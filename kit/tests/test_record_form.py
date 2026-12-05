"""The record's form: what an entry's hash covers, what an erasure removes, and the ways someone who
can write the file might try to change what the record says without `verify` noticing.

Run: python3 -m unittest discover kit/tests
"""

import hashlib
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_bdlc import KIT, OWNER, SEAT, SECOND, Base  # noqa: E402

sys.path.insert(0, KIT)
from core import seal  # noqa: E402


class RecordForm(Base):
    def path(self):
        return os.path.join(self.d, "record", "decisions.jsonl")

    def record(self):
        with open(self.path()) as f:
            return [json.loads(x) for x in f if x.strip()]

    def write(self, rec):
        with open(self.path(), "w") as f:
            f.write("".join(json.dumps(e, sort_keys=True) + "\n" for e in rec))

    def verifies(self):
        return self.run_tool("verify", self.d).returncode == 0

    def erase(self, entry, *more, ok=0):
        return self.run_tool(
            "erase", self.d, "--entry", entry, "--by", OWNER, "--why", "a request", *more, ok=ok
        )

    def test_each_form_hashes_as_it_always_has(self):
        # These three figures are the record's format. If one changes, every record written under that
        # form stops verifying: the change belongs in a new form, with a figure of its own here.
        one = {
            "id": "r000001",
            "ts": "2027-01-04T09:00:00",
            "type": "note",
            "prev": "",
            "text": "Hello",
            "n": 2,
        }
        two = dict(one, salts={"text": "00" * 16, "n": "11" * 16})
        three = dict(
            two,
            v=3,
            request={"seat": "s", "note to": {"Jane": 5}},
            salts=dict(two["salts"], request="22" * 16),
        )
        got = [seal.entry_hash(x) for x in (one, two, three)]
        self.assertEqual(got, PINNED, got)
        self.assertEqual(len(set(got)), 3)

    def test_an_erased_request_cannot_be_worked_back_from_what_the_record_keeps(self):
        self.init()
        req = dict(
            seat=SEAT, category="invoice-reminders", tokens=500, reversible=True, in_coverage=True,
            action="send_reminder", reach="one_client", summary="Chase Jane Smith about invoice",
            arguments={"Jane Smith, 12 Elm St": {"phone": 2505550142, "dob": 19810412}},
        )  # fmt: skip
        out = json.loads(self.run_tool("gate", self.d, "--request", json.dumps(req)).stdout)
        before = next(e for e in self.record() if e["id"] == out["id"])
        self.erase(out["id"])
        with open(self.path()) as f:
            raw = f.read()
        for gone in ("Jane", "Elm St", "2505550142", "19810412", before["request_salt"], "phone", "dob"):
            self.assertNotIn(gone, raw, gone)
        after = next(e for e in self.record() if e["id"] == out["id"])
        # The digest the record keeps is salted, and the salt went with the text: a right guess at the
        # request can no longer be confirmed against it.
        self.assertEqual(after["request_hash"], before["request_hash"])
        self.assertEqual(after["request_salt"], "[erased]")
        plain = hashlib.sha256(json.dumps(req, sort_keys=True).encode()).hexdigest()
        self.assertNotEqual(after["request_hash"], plain)
        # What the kit computes from is still there.
        kept = {k: after["request"][k] for k in ("action", "reach", "tokens", "reversible", "seat")}
        self.assertEqual(kept, {k: req[k] for k in kept})
        self.assertEqual(after["hash"], before["hash"])
        self.assertTrue(self.verifies())

    def test_an_entry_cannot_be_stripped_down_or_blanked_by_hand(self):
        self.init()
        self.run_tool("attest", self.d, "staff-told", "--by", OWNER, "--note", "Agreed by telephone", ok=0)
        rec = self.record()
        whole, target = json.dumps(rec), rec[-1]
        self.assertEqual(target["v"], 3)

        def forged(change):
            rec = json.loads(whole)
            change(rec[-1])
            self.write(rec)
            return self.verifies()

        def shell(e):  # nothing left but what the hash is taken over
            fields = [k for k in e if k not in seal.ENVELOPE]
            e["sealed"] = {k: seal.split(e[k], e["salts"][k], (k,))[0] for k in fields}
            for k in fields + ["salts"]:
                del e[k]

        def shell_as_early_form(e):
            shell(e)
            del e["v"]

        def blank(k):
            def change(e):
                seal.blank_field(e, k)

            return change

        self.assertTrue(forged(lambda e: None))
        self.assertFalse(forged(shell))
        self.assertFalse(forged(shell_as_early_form))
        self.assertFalse(forged(blank("note")))  # text gone, and no entry says who removed it
        self.assertFalse(forged(blank("by")))  # who decided is never erased
        self.write(json.loads(whole))
        self.erase(target["id"])
        self.assertTrue(self.verifies())
        rec = self.record()
        self.write(rec[:-1])  # the entry that accounts for the erasure, removed
        self.assertFalse(self.verifies())

    def test_no_figure_the_kit_computes_changes_when_every_entry_is_erased(self):
        self.init()
        self.reviews(4)
        for i, reach in enumerate(("internal", "one_client", "public")):
            self.tick()
            self.gate(action="send_reminder", reach=reach, summary=f"Chase client {i}", note={"Jane": i})
        self.log("outcome", "--value", "1200", "--routine", "reminders", "--contribution", "0.5")
        self.run_tool("ask", self.d, "--seat", SEAT, "--purpose", "p", "--question", "q", "--recommendation", "r", "--if-no-answer", "wait", ok=0)  # fmt: skip

        def figures():
            views = (
                ("trust", self.d, "--seat", SEAT, "--category", "invoice-reminders", "--json"),
                ("compute", self.d),
                ("levers", self.d),
                ("brief", self.d),
            )
            return [self.run_tool(*v, ok=0).stdout for v in views[:3]] + [self.run_tool(*views[3]).returncode]

        before = figures()
        erased = sum(self.erase(e["id"], ok=None).returncode == 0 for e in self.record())
        self.assertGreater(erased, 8)
        self.assertEqual(figures(), before)
        self.assertTrue(self.verifies())

    def test_a_record_never_returns_to_an_earlier_form(self):
        self.init()
        rec = self.record()
        early = {"id": f"r{len(rec) + 1:06d}", "ts": rec[-1]["ts"], "type": "note", "prev": rec[-1]["hash"]}
        early.update(text="written by hand", by=SECOND)
        early["hash"] = seal.entry_hash(early)
        self.write(rec + [early])
        p = self.run_tool("verify", self.d)
        self.assertEqual(p.returncode, 1)
        self.assertIn("form", p.stdout)

    def test_a_record_begun_in_an_earlier_form_still_verifies_and_goes_on(self):
        self.init()
        rec = []
        for i, form in enumerate((1, 1, 2, 2)):
            e = {
                "id": f"r{i + 1:06d}",
                "ts": "2027-01-01T09:00:00",
                "type": "note",
                "text": "kept",
                "by": OWNER,
            }
            e["prev"] = rec[-1]["hash"] if rec else ""
            if form == 2:
                e["salts"] = {k: "ab" * 16 for k in ("text", "by")}
            e["hash"] = seal.entry_hash(e)
            rec.append(e)
        self.write(rec)
        self.assertTrue(self.verifies())
        self.run_tool("attest", self.d, "staff-told", "--by", OWNER, "--note", "later", ok=0)
        self.assertEqual([seal.form_of(e) for e in self.record()], [1, 1, 2, 2, 3])
        self.assertTrue(self.verifies())
        self.erase("r000003")  # an entry of the middle form is erased by that form's rules
        self.assertEqual(self.record()[2]["text"], "[erased]")
        self.assertTrue(self.verifies())
        self.erase("r000001", ok=1)

    def test_the_record_is_never_written_through_a_link(self):
        self.init()
        role_map = os.path.join(self.d, "roles", "role-map.json")
        with open(role_map) as f:
            before = f.read()
        self.run_tool("attest", self.d, "staff-told", "--by", OWNER, "--note", "words", ok=0)
        target = self.record()[-1]["id"]
        os.symlink(role_map, self.path() + ".tmp")  # the name an erasure once wrote through
        self.erase(target)
        with open(role_map) as f:
            self.assertEqual(f.read(), before)
        self.assertFalse(os.path.islink(self.path()))
        os.rename(self.path(), self.path() + ".real")
        os.symlink(self.path() + ".real", self.path())
        p = self.run_tool("attest", self.d, "staff-told", "--by", OWNER, "--note", "more")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("link", p.stderr)


PINNED = [
    "a3a51cff90ef0ec64a8908fefcd4e962d5f294974bb75c18541ab39112cc5fab",
    "43cfc7bfcc7211f7cd2c7eefb0fbab4518d130ac529854c2a799da6dc4d297de",
    "4b2f09c2d02997edf22b093bc326b29376a89eb173262aa2396f00786062dcf0",
]

if __name__ == "__main__":
    unittest.main()
