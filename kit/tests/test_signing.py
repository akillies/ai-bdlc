# SPDX-License-Identifier: Apache-2.0
"""Signed acts: where a folder requires them, an act by a person is accepted only with a signature made
by a key registered for that person, and `verify` checks every signature in the record.

The tests make throwaway ed25519 keys with `ssh-keygen` in a temporary directory, and are skipped on a
machine that does not have it.

Run: python3 -m unittest discover kit/tests
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_bdlc import CAT, KIT, OWNER, SEAT, SECOND, Base  # noqa: E402

sys.path.insert(0, KIT)
import core as bdlc  # noqa: E402

MCP = os.path.join(KIT, "bdlc_mcp.py")
REQ = dict(
    reach="internal", stakes=2, summary="post ledger note", action_hash="h1", action="post-ledger-note"
)


@unittest.skipUnless(shutil.which("ssh-keygen"), "ssh-keygen is not on this machine")
class Signed(Base):
    @classmethod
    def setUpClass(cls):
        cls.keys = tempfile.mkdtemp()
        for name in ("ada", "ada2", "ben", "stranger"):
            made = subprocess.run(
                ["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "", "-f", os.path.join(cls.keys, name)],
                capture_output=True,
            )
            if made.returncode != 0:
                raise unittest.SkipTest("ssh-keygen here cannot make an ed25519 key")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.keys, ignore_errors=True)

    def to_junior(self):
        super().to_junior()
        self.add_action(
            "post-ledger-note",
            reach="internal",
            stakes=2,
            reversible=True,
            in_coverage=True,
            moves_money=False,
        )

    def key(self, name):
        return os.path.join(self.keys, name)

    def sign_with(self, name):
        """Run what follows with this private key as the signing key, or with none."""
        self.env.pop("BDLC_SIGNING_KEY", None)
        if name:
            self.env["BDLC_SIGNING_KEY"] = self.key(name)

    def policy(self, **figures):
        path = os.path.join(self.d, "policy.json")
        stated = {}
        if os.path.exists(path):
            with open(path) as f:
                stated = json.load(f)
        with open(path, "w") as f:
            json.dump({**stated, **figures}, f)

    def switch_on(self):
        """A seat at Level 1, signed acts required, and a key registered for each of the two people."""
        self.to_junior()
        self.policy(signed_acts=True)
        self.sign_with("ada")
        self.run_tool("keys", self.d, "--add", self.key("ada.pub"), "--by", OWNER, ok=0)
        self.run_tool("keys", self.d, "--add", self.key("ben.pub"), "--person", SECOND, "--by", OWNER, ok=0)

    def approve(self, item, by=OWNER, ok=None):
        return self.run_tool("approve", self.d, "--id", item, "--by", by, "--outcome", "approved", ok=ok)

    def record(self):
        with open(os.path.join(self.d, "record", "decisions.jsonl")) as f:
            return [json.loads(line) for line in f if line.strip()]

    def rewrite(self, rec):
        """Put a changed record in place with its chain recomputed, as someone with a shell in the
        folder and no anchor could."""
        prev = ""
        for i, e in enumerate(rec):
            e["id"], e["prev"] = f"r{i + 1:06d}", prev
            e["hash"] = prev = bdlc.entry_hash(e)
        with open(os.path.join(self.d, "record", "decisions.jsonl"), "w") as f:
            f.write("".join(json.dumps(e, sort_keys=True) + "\n" for e in rec))
        self.assertEqual(self.run_tool("verify", self.d).stdout.count("record chain is consistent"), 1)

    def test_a_signed_approval_is_accepted_and_verifies(self):
        self.switch_on()
        _, held = self.gate(**REQ)
        self.assertEqual(held["decision"], "needs_approval")
        self.approve(held["id"], ok=0)
        review = self.record()[-1]
        self.assertEqual(review["type"], "review")
        said = json.loads(review["signed"])
        self.assertEqual((said["person"], said["command"], said["prev"]), (OWNER, "approve", review["prev"]))
        gate_entry = next(e for e in self.record() if e["id"] == held["id"])
        self.assertEqual(said["about"]["request_hash"], gate_entry["request_hash"])  # the exact request
        self.assertEqual(said["folder"], self.record()[0]["hash"])
        self.assertIn("BEGIN SSH SIGNATURE", review["signature"])
        self.tick()
        code, out = self.gate(**REQ)
        self.assertEqual((code, out["decision"]), (0, "allow"))
        checked = self.run_tool("verify", self.d, ok=0).stdout
        self.assertIn("signed entries match the keys registered", checked)

    def test_an_unsigned_act_is_refused_and_the_refusal_is_recorded(self):
        self.switch_on()
        _, held = self.gate(**REQ)
        self.sign_with(None)
        before = len(self.record())
        p = self.approve(held["id"], ok=1)
        self.assertIn("only with that person's signature", p.stderr)
        self.assertIn("BDLC_SIGNING_KEY", p.stderr)
        rec = self.record()
        self.assertEqual(len(rec), before + 1)
        self.assertEqual(
            (rec[-1]["type"], rec[-1]["person"], rec[-1]["command"]), ("unsigned_act", OWNER, "approve")
        )
        self.tick()
        self.assertEqual(self.gate(**REQ)[1]["decision"], "needs_approval")  # nothing was released
        # Every other act by a person is held to the same rule, a stop included.
        self.run_tool("stop", self.d, "--seat", SEAT, "--by", OWNER, ok=1)
        self.assertFalse(bdlc_load_seat(self.d)["stopped"])
        self.run_tool("verify", self.d, ok=0)

    def test_another_listed_persons_key_does_not_sign_for_a_name(self):
        self.switch_on()
        _, held = self.gate(**REQ)
        self.sign_with("ben")  # a registered key that belongs to the other person
        p = self.approve(held["id"], ok=1)
        self.assertIn(f"not made by a key registered for {OWNER}", p.stderr)
        self.assertEqual(self.record()[-1]["type"], "unsigned_act")
        self.sign_with("stranger")  # a key nobody registered
        self.approve(held["id"], ok=1)
        self.tick()
        self.assertEqual(self.gate(**REQ)[1]["decision"], "needs_approval")

    def test_a_signing_key_inside_the_folder_is_refused(self):
        self.switch_on()
        _, held = self.gate(**REQ)
        for name in ("ada", "ada.pub"):
            shutil.copy(self.key(name), os.path.join(self.d, name))
        self.env["BDLC_SIGNING_KEY"] = os.path.join(self.d, "ada")
        self.assertIn("inside the business folder", self.approve(held["id"], ok=1).stderr)

    def test_a_signature_replayed_onto_another_request_is_refused(self):
        self.switch_on()
        _, first = self.gate(**REQ)
        self.approve(first["id"], ok=0)
        review = self.record()[-1]
        self.tick()
        other = dict(REQ, summary="pay a supplier", action_hash="h2")
        _, second = self.gate(**other)
        self.assertEqual(second["decision"], "needs_approval")
        # The owner's real signature, copied onto an approval of the second request.
        rec = self.record()
        self.rewrite(rec + [dict(review, ref=second["id"], ts=rec[-1]["ts"])])
        self.tick()
        code, out = self.gate(**other)
        self.assertEqual((code, out["decision"]), (3, "deny"))
        self.assertIn("signature made for another entry", out["reasons"][-1])
        p = self.run_tool("verify", self.d, ok=1)
        self.assertIn("signature made for another entry", p.stdout)

    def test_an_approval_typed_into_the_record_releases_nothing(self):
        self.switch_on()
        _, held = self.gate(**REQ)
        forged = {
            "ts": self.record()[-1]["ts"],
            "type": "review",
            "ref": held["id"],
            "seat": SEAT,
            "category": CAT,
            "outcome": "approved",
            "rounds": 1,
            "by": OWNER,
            "level": 1,
            "v": 3,
        }
        forged["salts"] = {k: "00" * 16 for k in forged if k not in ("ts", "type", "v")}
        self.rewrite(self.record() + [forged])
        self.tick()
        code, out = self.gate(**REQ)
        self.assertEqual((code, out["decision"]), (3, "deny"))
        self.assertIn("carries no signature", out["reasons"][-1])
        self.assertIn("carries no signature", self.run_tool("verify", self.d, ok=1).stdout)

    def test_a_key_is_changed_only_by_its_holder_or_the_first_key_holder(self):
        self.switch_on()
        add = ("keys", self.d, "--add", self.key("ada2.pub"), "--person", OWNER)
        self.sign_with("ben")  # listed, with a key of his own, and neither the holder nor the root
        p = self.run_tool(*add, "--by", SECOND, ok=1)
        self.assertIn("changed by its holder", p.stderr)
        self.sign_with("stranger")  # the holder's name without the holder's key
        self.run_tool(*add, "--by", OWNER, ok=1)
        self.assertEqual([e["type"] for e in self.record()].count("key_registered"), 2)
        self.sign_with("ada")
        self.run_tool(*add, "--by", OWNER, ok=0)
        self.assertEqual(self.record()[-1]["how"], "signed")
        self.sign_with("ada2")  # the new key signs from now on, beside the first
        _, held = self.gate(**REQ)
        self.approve(held["id"], ok=0)
        self.run_tool("verify", self.d, ok=0)
        # A key registration typed into the record, self-signed with a stranger's key, is not a key.
        self.sign_with("stranger")
        rec = self.record()
        fake = dict(rec[-1], type="key_registered", person=OWNER, by=SECOND)
        with open(self.key("stranger.pub")) as f:
            fake["public_key"] = " ".join(f.read().split()[:2])
        fake["salts"] = {**fake["salts"], "person": "00" * 16, "public_key": "00" * 16}
        self.rewrite(rec + [fake])
        _, out = self.gate(**dict(REQ, action_hash="h3"))
        self.assertEqual(out["decision"], "deny")  # a fault in the keys stops the gate
        self.assertIn("registers a key for a person and is by neither", out["reasons"][-1])
        self.assertIn("not made by a key registered", self.approve(held["id"], by=SECOND, ok=1).stderr)

    def test_the_first_key_is_the_deciders_own(self):
        self.to_junior()
        self.policy(signed_acts=True)
        self.sign_with("ben")
        p = self.run_tool("keys", self.d, "--add", self.key("ben.pub"), "--by", SECOND, ok=1)
        self.assertIn("first key in a folder", p.stderr)
        self.sign_with("ada")
        self.run_tool("keys", self.d, "--add", self.key("ben.pub"), "--person", SECOND, "--by", OWNER, ok=1)
        self.sign_with("ben")  # the key registered must be the key that signs
        self.run_tool("keys", self.d, "--add", self.key("ada.pub"), "--by", OWNER, ok=1)
        self.run_tool("keys", self.d, "--add", self.key("ada"), "--by", OWNER, ok=1)  # a private key file
        self.sign_with("ada")
        p = self.run_tool("keys", self.d, "--add", self.key("ada.pub"), "--by", OWNER, ok=0)
        self.assertIn("taken on trust", p.stdout)
        self.assertEqual(self.record()[-1]["how"], "first_use")
        self.assertIn(OWNER, self.run_tool("keys", self.d, ok=0).stdout)

    def test_verify_catches_a_signature_edited_in_the_record(self):
        self.switch_on()
        _, held = self.gate(**REQ)
        self.approve(held["id"], ok=0)
        self.run_tool("verify", self.d, ok=0)
        rec = self.record()
        registered = next(e for e in rec if e["type"] == "key_registered")
        rec[-1]["signature"] = registered["signature"]  # a real signature by the same key, of other text
        self.rewrite(rec)
        p = self.run_tool("verify", self.d, ok=1)
        self.assertIn(
            f"{rec[-1]['id']} carries a signature that no key registered for {OWNER} made", p.stdout
        )
        rec = self.record()
        rec[-1]["outcome"] = "rejected"  # and the content a signature covers cannot be changed under it
        self.rewrite(rec)
        self.assertIn("other content", self.run_tool("verify", self.d, ok=1).stdout)

    def test_with_the_policy_off_nothing_is_asked_and_nothing_is_added(self):
        self.to_junior()
        _, held = self.gate(**REQ)
        self.approve(held["id"], ok=0)
        self.assertFalse([e for e in self.record() if "signed" in e or e["type"] == "unsigned_act"])
        p = self.run_tool("verify", self.d, ok=0)
        self.assertEqual(len(p.stdout.strip().splitlines()), 1)
        self.assertEqual(self.run_tool("validate", self.d).stdout.count("signed acts"), 0)
        self.sign_with("ada")
        p = self.run_tool("keys", self.d, "--add", self.key("ada.pub"), "--by", OWNER, ok=1)
        self.assertIn("does not require signed acts", p.stderr)
        self.tick()
        self.assertEqual(self.gate(**REQ)[1]["decision"], "allow")

    def test_without_ssh_keygen_every_act_is_refused(self):
        self.switch_on()
        _, held = self.gate(**REQ)
        self.approve(held["id"], ok=0)
        self.tick()
        _, waiting = self.gate(**dict(REQ, action_hash="h2"))
        empty = os.path.join(self.tmp, "no-tools")
        os.makedirs(empty)
        self.env["PATH"] = empty
        p = self.approve(waiting["id"], ok=1)
        self.assertIn("ssh-keygen is not installed", p.stderr)
        self.assertIn("ssh-keygen is not installed", self.run_tool("verify", self.d, ok=1).stdout)
        self.tick()
        self.assertEqual(self.gate(**REQ)[1]["decision"], "deny")  # the approval cannot be checked
        self.assertIn("ssh-keygen is not installed", self.run_tool("validate", self.d).stdout)

    def test_validate_reports_a_person_who_decides_and_has_no_key(self):
        self.to_junior()
        self.policy(signed_acts=True)
        out = self.run_tool("validate", self.d).stdout
        self.assertIn(f"signed acts: {OWNER} is named to decide for the business and has no key", out)
        self.sign_with("ada")
        self.run_tool("keys", self.d, "--add", self.key("ada.pub"), "--by", OWNER, ok=0)
        self.edit(f"evaluations/{CAT}.json", lambda s: s)  # untouched: the owner approves this seat's work
        out = self.run_tool("validate", self.d).stdout
        self.assertNotIn("has no key", out)
        self.assertIn("signed acts: no anchor is set", out)
        self.env["BDLC_ANCHOR"] = os.path.join(self.d, "anchor")
        self.assertIn("the anchor is inside the business folder", self.run_tool("validate", self.d).stdout)
        self.env["BDLC_ANCHOR"] = os.path.join(self.keys, "anchor")
        self.run_tool("anchor", self.d, "--by", OWNER, ok=0)
        self.assertNotIn("signed acts", self.run_tool("validate", self.d).stdout)
        del self.env["BDLC_ANCHOR"]
        self.run_tool(
            "put",
            self.d,
            "role-map",
            "--by",
            OWNER,
            stdin=json.dumps({**self.role_map(), "approvers": {"compass": [SECOND]}}),
            ok=0,
        )
        out = self.run_tool("validate", self.d).stdout
        self.assertIn(f"signed acts: {SECOND} is named to approve compass and has no key", out)

    def role_map(self):
        with open(os.path.join(self.d, "roles", "role-map.json")) as f:
            return json.load(f)

    def test_a_reconciliation_is_a_signed_act_and_a_typed_finding_is_not_read(self):
        self.switch_on()
        self.run_tool(
            "owns", self.d, "add", "--kind", "system", "--id", "billing", "--name", "Billing", "--owner", OWNER,
            "--by", OWNER, ok=0,
        )  # fmt: skip
        log = os.path.join(self.tmp, "runs.jsonl")
        with open(log, "w") as f:
            f.write(json.dumps({"run": "x", "state": "failed", "time": self.clock.isoformat() + "Z"}) + "\n")
        said = ("reconcile", self.d, "--system", "billing", "--log", log, "--by", OWNER)
        self.sign_with(None)
        self.assertIn("only with that person's signature", self.run_tool(*said, ok=1).stderr)
        self.sign_with("ada")
        self.run_tool(*said, ok=0)
        self.assertIn("signature", self.record()[-1])
        self.run_tool("verify", self.d, ok=0)
        self.assertIn("OUTSIDE LOG", self.run_tool("brief", self.d, "--person", OWNER, ok=0).stdout)
        rec = self.record()
        del rec[-1]["signed"], rec[-1]["signature"]
        rec[-1]["salts"] = {k: v for k, v in rec[-1]["salts"].items() if k in rec[-1]}
        self.rewrite(rec)
        self.assertNotIn("OUTSIDE LOG", self.run_tool("brief", self.d, "--person", OWNER, ok=0).stdout)

    def test_the_requirement_outlasts_an_edit_to_the_policy_file(self):
        self.switch_on()
        _, held = self.gate(**REQ)
        self.policy(signed_acts=False)  # as a seat with a shell in the folder might try
        self.sign_with(None)
        self.approve(held["id"], ok=1)
        self.assertIn("the record requires signed acts", self.run_tool("validate", self.d).stdout)
        self.sign_with("ben")
        self.assertIn("ended only by", self.run_tool("keys", self.d, "--end", "--by", SECOND, ok=1).stderr)
        self.sign_with("ada")
        self.run_tool("keys", self.d, "--end", "--by", OWNER, "--why", "trial over", ok=0)
        self.sign_with(None)
        self.approve(held["id"], ok=0)  # lifted by the person who may lift it, and recorded
        self.assertNotIn("signed", self.record()[-1])
        self.run_tool("verify", self.d, ok=0)

    def test_text_erased_from_a_signed_entry_leaves_its_signature_checkable(self):
        self.switch_on()
        _, held = self.gate(**REQ)
        self.run_tool(
            "approve", self.d, "--id", held["id"], "--by", OWNER, "--outcome", "rejected",
            "--reason", "The client asked us to stop writing to them", ok=0,
        )  # fmt: skip
        review = next(e for e in self.record() if e["type"] == "review" and e.get("ref") == held["id"])
        erase = ("erase", self.d, "--entry", review["id"], "--by", OWNER, "--why", "names a client")
        self.assertIn("cannot be erased", self.run_tool(*erase, "--field", "signature", ok=1).stderr)
        self.run_tool(*erase, ok=0)
        after = next(e for e in self.record() if e["id"] == review["id"])
        self.assertEqual((after["reason"], after["signature"]), ("[erased]", review["signature"]))
        self.run_tool("verify", self.d, ok=0)

    def test_the_root_leaves_only_to_a_successor_who_has_a_key(self):
        self.switch_on()
        self.run_tool("people", self.d, "--name", "Cy Dunn", "--by", OWNER, ok=0)
        leave = ("people", self.d, "--remove", OWNER, "--by", OWNER, "--successor")
        self.assertIn("Register a key for the successor", self.run_tool(*leave, "Cy Dunn", ok=1).stderr)
        self.run_tool(*leave, SECOND, ok=0)
        self.assertIn(f"rest on the key of {SECOND}", self.run_tool("keys", self.d, ok=0).stdout)
        self.sign_with("ben")
        self.run_tool(
            "keys", self.d, "--add", self.key("stranger.pub"), "--person", "Cy Dunn", "--by", SECOND, ok=0
        )
        self.run_tool("verify", self.d, ok=0)

    def test_a_promotion_takes_each_approvers_own_signature(self):
        self.switch_on()
        done = self.evidence(31)
        self.tick(days=31)
        self.shadows(ids=done)
        self.log("measure", "--value", "1")
        self.log("outcome", "--contribution", "100")
        self.assertEqual(self.evaluate().returncode, 0)
        p = self.promote(ok=1)  # two names in one run, and one key
        self.assertIn(f"not made by a key registered for {SECOND}", p.stderr)
        self.assertEqual(self.level(), 1)
        one = ("promote", self.d, "--seat", SEAT, "--category", CAT, "--approver")
        self.run_tool(*one, OWNER, ok=2)
        self.sign_with("ben")
        self.run_tool(*one, SECOND, ok=0)
        self.assertEqual(self.level(), 2)
        promotion = self.record()[-1]
        self.assertEqual(json.loads(promotion["signed"])["person"], SECOND)
        self.run_tool("verify", self.d, ok=0)
        self.tick()
        self.assertEqual(self.gate(**REQ)[1]["decision"], "allow")
        # A promotion, or one approver's part of it, typed into the record gives the seat nothing.
        rec = self.record()
        typed = {k: v for k, v in promotion.items() if k not in ("signed", "signature")}
        typed.update(ts=rec[-1]["ts"], to_level=3, salts={k: "00" * 16 for k in typed["salts"] if k in typed})
        self.rewrite(rec + [typed])
        self.tick()
        out = self.gate(**REQ)[1]
        self.assertEqual(out["decision"], "deny")
        self.assertIn("carries no signature", out["reasons"][-1])
        self.assertIn("no promotion is decided on this record", self.run_tool(*one, SECOND, ok=1).stderr)

    def call(self, who, tool, **arguments):
        """One tool call to the MCP server, started as a seat or as a person."""
        ask = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": tool, "arguments": arguments},
        }
        env = dict(os.environ, BDLC_TEST="1", BDLC_NOW=self.clock.isoformat(), **self.env)
        p = subprocess.run(
            [sys.executable, MCP, "--dir", self.d, *who],
            capture_output=True,
            text=True,
            env=env,
            input=json.dumps(ask) + "\n",
        )
        return json.loads(p.stdout.splitlines()[0])["result"]

    def test_the_person_server_refuses_an_act_it_cannot_sign(self):
        self.switch_on()
        self.run_tool("put", self.d, "actions:" + SEAT, "--by", OWNER, stdin=json.dumps(ACTIONS), ok=0)
        seat, owner = ["--seat", SEAT], ["--person", OWNER]
        asked = self.call(seat, "request_action", action="post-note", arguments={"note": "paid"})
        held = json.loads(asked["content"][0]["text"])
        self.assertEqual(held["decision"], "needs_approval")
        self.sign_with(None)  # the server's process has no key to sign with
        out = self.call(owner, "decide", id=held["id"], outcome="approved")
        self.assertTrue(out["isError"])
        self.assertIn("runs the command from a terminal with BDLC_SIGNING_KEY", out["content"][0]["text"])
        self.assertIn("bdlc.py approve", out["content"][0]["text"])
        self.sign_with("ada")  # with the person's key within its reach, it signs as the command line does
        out = self.call(owner, "decide", id=held["id"], outcome="approved")
        self.assertFalse(out["isError"], out)
        self.assertIn("signed", self.record()[-1])
        self.sign_with(None)  # a seat signs nothing and is served as before
        again = self.call(seat, "request_action", action="post-note", arguments={"note": "paid"})
        self.assertEqual(json.loads(again["content"][0]["text"])["decision"], "allow")


ACTIONS = {
    "actions": [
        {
            "name": "post-note",
            "category": CAT,
            "reach": "internal",
            "reversible": True,
            "in_coverage": True,
            "stakes": 2,
        }
    ]
}


def bdlc_load_seat(d):
    with open(os.path.join(d, "seats", SEAT + ".json")) as f:
        return json.load(f)


if __name__ == "__main__":
    unittest.main()
