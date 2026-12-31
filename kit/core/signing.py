# SPDX-License-Identifier: Apache-2.0
"""Signed acts. Where a folder requires them, an act by a person is accepted only with a signature made
by a key registered for that person, and each entry the act writes carries a signature that anyone can
check later.

The signatures are OpenSSH's own, made and checked by `ssh-keygen -Y sign` and `ssh-keygen -Y verify`.
The kit holds no cryptography of its own and never opens a private key. It gives `ssh-keygen` the path
named in BDLC_SIGNING_KEY: a private key file, or a public key file when ssh-agent holds the private one.

The record is the authority for the keys, as it is for levels and stops. A key is in force when the
record holds a `key_registered` entry for it that was itself validly signed, so a key cannot be added
by editing a file. The first key in a folder is taken on trust (see `cmd_keys`)."""

import hashlib
import json
import os
import re
import secrets
import shlex
import shutil
import subprocess
import sys
import tempfile

from .base import SIGNERS, SIGNING, clean, fail, load, people, person, policy, read_json, runs_as_seat, seats
from .extend import required_kit
from .record import append, read_record, record_path, verify_chain
from .rights import table
from .seal import ENVELOPE, split

NAMESPACE = (
    "ai-bdlc"  # the namespace every signature is made under, so one made for another purpose never passes
)
KEY_ENV = "BDLC_SIGNING_KEY"
PUBLIC_KEY = re.compile(r"[a-z0-9@.-]{1,64} [A-Za-z0-9+/]{16,}={0,3}")  # a key's type and the key, no comment
MARKS = ("signed", "signature")  # the two fields a signed entry carries; the record never erases them

# The kinds of entry that give or change authority, or are evidence a promotion rests on. Only a
# command run by a listed person writes one. Once a folder's record requires signed acts, one of these
# counts only with a valid signature. Other kinds are checked when they carry one.
AUTHORITY_TYPES = frozenset(
    {
        "absence",
        "absence_ended",
        "acknowledged",
        "agreement",
        "answer",
        "attestation",
        "document_approved",
        "document_changed",
        "erased",
        "evaluation",
        "evidence_imported",
        "key_registered",
        "lesson_decided",
        "lever",
        "measure",
        "module_declared",
        "outcome",
        "outside_finding",
        "person_added",
        "person_removed",
        "promotion",
        "promotion_approval",
        "ramp_ended",
        "reconciliation",
        "release",
        "resume",
        "review",
        "role_taken",
        "scored",
        "seat_registered",
        "second_approval_waived",
        "shadow",
        "signing_ended",
        "stop_test",
    }
)


def ssh_keygen():
    return shutil.which("ssh-keygen")


def canonical(obj):
    """One spelling for one value, so the text that is signed can be rebuilt exactly."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def signature_of(text):
    """`text` signed with the key BDLC_SIGNING_KEY names, as (signature, None) or (None, why not)."""
    tool, key = ssh_keygen(), os.environ.get(KEY_ENV)
    if not tool:
        return None, "ssh-keygen is not installed here, so no signature can be made or checked"
    if not key:
        return None, f"{KEY_ENV} names no key file, so nothing was signed"
    try:
        p = subprocess.run(
            [tool, "-Y", "sign", "-f", key, "-n", NAMESPACE], input=text.encode(), capture_output=True
        )
    except OSError as e:
        return None, f"ssh-keygen could not be run ({e})"
    if p.returncode != 0 or b"BEGIN SSH SIGNATURE" not in p.stdout:
        said = clean((p.stderr.decode(errors="replace").strip().splitlines() or ["no reason given"])[-1], 200)
        return None, f"ssh-keygen could not sign with the key {KEY_ENV} names: {said}"
    return p.stdout.decode(), None


_HELD = {}


def signature_holds(text, signature, keys):
    """True when `signature` is a signature of `text`, under the kit's namespace, by one of these
    public keys. Anything that cannot be checked does not hold."""
    tool = ssh_keygen()
    if not tool or not keys or not isinstance(signature, str):
        return False
    if any(not isinstance(k, str) or not PUBLIC_KEY.fullmatch(k) for k in keys):
        return False
    asked = (text, signature, tuple(keys))
    if asked not in _HELD:  # one command may rest on the same entry more than once
        with tempfile.TemporaryDirectory() as tmp:
            allowed, sig = os.path.join(tmp, "allowed"), os.path.join(tmp, "signature")
            with open(allowed, "w") as f:
                f.write("".join(f'signer namespaces="{NAMESPACE}" {k}\n' for k in keys))
            with open(sig, "w") as f:
                f.write(signature)
            args = [tool, "-Y", "verify", "-f", allowed, "-I", "signer", "-n", NAMESPACE, "-s", sig]
            try:
                _HELD[asked] = subprocess.run(args, input=text.encode(), capture_output=True).returncode == 0
            except OSError:
                return False
    return _HELD[asked]


def entry_statement(rec, e, name, command):
    """The statement a person's key signs for one entry, as canonical text. It names the folder (by the
    hash of the record's first entry), the person, the command, the entry's place in the record (its id,
    time, kind and the hash of the entry before it), what the entry refers to, and a digest of everything
    else the entry says. A signature over it cannot be moved to another entry, another folder, other
    content or a later state of the record.

    The digest is taken over the sealed form the chain hashes, so it is unchanged when the entry's
    text is erased later."""
    gone = e.get("erased") or {}
    seal = {
        k: gone[k] if k in gone else split(v, e["salts"][k], (k,))[0]
        for k, v in e.items()
        if k not in ENVELOPE and k not in MARKS
    }
    about, ref = {}, e.get("ref")
    n = int(ref[1:]) if isinstance(ref, str) and re.fullmatch(r"r\d{6,9}", ref) else 0
    if 0 < n < int(e["id"][1:]) and n <= len(rec):  # an earlier entry: for an approval, the request itself
        about = {"ref": ref, "ref_hash": rec[n - 1].get("hash")}
        if rec[n - 1].get("request_hash"):
            about["request_hash"] = rec[n - 1]["request_hash"]
    if e.get("file_hash"):
        about["file_hash"] = e["file_hash"]
    return canonical(
        {
            "statement": "ai-bdlc signed act 1",
            "folder": rec[0]["hash"] if rec else "",
            "person": name,
            "command": command,
            "id": e["id"],
            "ts": e["ts"],
            "type": e["type"],
            "prev": e["prev"],
            "about": about,
            "content": hashlib.sha256(canonical(seal).encode()).hexdigest(),
        }
    )


def sign_entry(rec, e):
    """Sign an entry that a signed act is about to write. The record calls this as it makes the entry,
    before the entry is hashed, so the chain covers the signature as it covers every other field."""
    text = entry_statement(rec, e, SIGNING["person"], SIGNING["command"])
    signature, why = signature_of(text)
    if not signature:
        fail("the entry could not be signed, so it is not written: " + why)
    e["signed"], e["signature"] = text, signature
    for k in MARKS:
        e["salts"][k] = secrets.token_hex(16)


def names_a_person(by):
    """True when an entry's `by` is a person's name. A seat, a pack and the gate are written with a
    mark of their own."""
    return isinstance(by, str) and bool(by) and by != "the gate" and not by.startswith(("seat:", "pack:"))


def entry_fault(rec, e, keys):
    """Why this entry's signature does not hold, or None. `keys` are the public keys in force for each
    person at this point in the record."""
    text, signature = e.get("signed"), e.get("signature")
    if not isinstance(text, str) or not isinstance(signature, str):
        return "carries no signature"
    try:
        said = read_json(text)
        name = said["person"]
        rebuilt = entry_statement(rec, e, name, said["command"])
    except (ValueError, KeyError, TypeError, IndexError, AttributeError):
        return "carries a signed statement that cannot be read"
    if text != rebuilt or not isinstance(name, str):
        return "carries a signature made for another entry, another folder or other content"
    by = e.get("by")
    if (names_a_person(by) and by != name) or ("by" not in e and name not in e.get("approvers", [name])):
        return f"is signed for {clean(name, 80)} and names someone else"
    if not ssh_keygen():
        return "cannot be checked: ssh-keygen is not installed here"
    if not signature_holds(text, signature, keys.get(name, [])):
        return f"carries a signature that no key registered for {clean(name, 80)} made"
    return None


def signer_of(e):
    """The person and command an entry's signed statement names, or None when it carries none."""
    try:
        said = read_json(e["signed"])
        return str(said["person"]), str(said["command"])
    except (ValueError, KeyError, TypeError):
        return None


def signing_state(rec, check=()):
    """What the record establishes about signing, read in order: the public keys in force for each
    person, the person whose key the others rest on, whether the record requires signed acts, and each
    entry whose signature does not hold, as (keys, root, on, faults).

    Entries that change the keys are always checked. Of the rest, those whose ids are in `check` are
    checked, or every one when `check` is None. Rules for a key:
      the first key in a record is its holder's own, signed with that key, and that person becomes the
        root: the first use is taken on trust;
      a later key is registered by the root, or by its holder with a key already in force for them;
      a person's keys stop counting when the person is removed, once the command that removed them
        has written its last entry;
      the root passes to a named successor when the root is removed."""
    keys, root, on, faults = {}, None, False, []
    # A person who has just removed themselves, as (the signer and command, their keys): the command
    # that removed them still has entries to write.
    leaving = None
    for e in rec:
        t, fault, signer = e["type"], None, signer_of(e)
        leaving = leaving if leaving and signer == leaving[0] else None
        trusted = {signer[0]: leaving[1]} if leaving else keys
        if t == "key_registered":
            who, by, key = e.get("person"), e.get("by"), e.get("public_key")
            if not isinstance(who, str) or not isinstance(key, str) or not PUBLIC_KEY.fullmatch(key):
                fault = "does not hold a person and a public key"
            elif root is None:
                fault = None if by == who else "is a folder's first key and was not registered by its holder"
                fault = fault or entry_fault(rec, e, {who: [key]})
            elif by == root or (by == who and who in keys):
                fault = entry_fault(rec, e, keys)
            else:
                fault = "registers a key for a person and is by neither that person nor " + clean(root, 80)
            if not fault:
                root, on = root or who, True
                keys[who] = ([] if e.get("replaces") else keys.get(who, [])) + [key]
        elif t == "signing_ended" and on:
            fault = entry_fault(rec, e, keys)
            fault = fault or (None if e.get("by") == root else f"is not by {clean(root, 80)}")
            on = bool(fault)
        elif (on and t in AUTHORITY_TYPES) or "signed" in e:
            if t == "person_removed" or check is None or e["id"] in check:
                fault = entry_fault(rec, e, trusted)
            elif signer and signer[0] not in trusted:  # seen without running ssh-keygen
                fault = f"is signed for {clean(signer[0], 80)}, who has no key in force"
        if t == "person_removed" and not fault:
            gone = keys.pop(e.get("name"), None)
            if gone and signer and signer[0] == e.get("name"):
                leaving = (signer, gone)
            if e.get("name") == root and e.get("successor"):
                root = e["successor"]
        if fault:
            faults.append((e["id"], fault))
    return keys, root, on, faults


def signing_required(d, rec):
    """Signed acts are required when policy.json says so, and from then on for as long as the record
    says so: once a key is registered, changing the policy file does not lift the requirement. Only
    the root lifts it, with a signed entry (`keys --end`). A record whose key entries do not hold, or
    cannot be checked here, is read as requiring them."""
    _, _, on, faults = signing_state(rec)
    return on or bool(faults) or policy(d).get("signed_acts") is True


def unsigned_grant(rec, relied):
    """For the gate, and for a promotion. Why an entry the decision rests on cannot be relied on, or
    None. `relied` holds the ids of those entries: the approval about to be spent, a promotion, a
    resume, a seat's evidence. An entry written after the record began to require signed acts counts
    only with a valid signature, so one typed into the record file gives a seat nothing."""
    faults = signing_state(rec, relied)[3]
    if not faults:
        return None
    return f"record entry {faults[0][0]} {faults[0][1]}, so nothing that rests on it is allowed. Run `verify`"


def cmd_verify(a):
    """Check that the record has not been altered: its chain and its anchor, then every signature in
    it against the keys that were in force when the signed entry was written."""
    rec = read_record(a.dir) if os.path.exists(record_path(a.dir)) else []
    if not rec:
        print(f"no record found at {record_path(a.dir)}")
        sys.exit(1)
    ok, msg = verify_chain(a.dir)
    print(msg)
    version, uses = required_kit(a.dir)
    if version:
        print(f"this folder needs kit {version} or later, since it uses {', '.join(uses)}")
    if ok:
        faults = signing_state(rec, None)[3]
        for i, why in faults:
            print(f"{i} {why}")
        signed = sum(1 for e in rec if "signed" in e)
        if signed and not faults:
            print(f"{signed} signed entries match the keys registered when each was written")
        ok = not faults
    sys.exit(0 if ok else 1)


def admit_signer(d, name, what, keys=None):
    """Go on only if the named person signs for this command now. A statement naming the folder, the
    person, the command and the head of the record is signed with the key BDLC_SIGNING_KEY names and
    checked against the keys registered for that person. It is asked before the command changes
    anything, and a refusal is recorded. Where the folder does not require signed acts, nothing is asked.

    `keys` is given only when a folder's first key is registered: the key being registered."""
    rec = read_record(d)
    if keys is None:
        if not signing_required(d, rec):
            return
        keys = signing_state(rec)[0].get(name, [])
    if SIGNING.get("person") == name:
        return
    SIGNING.clear()
    command, key = (sys.argv[1] if len(sys.argv) > 1 else ""), os.environ.get(KEY_ENV)
    text = canonical(
        {
            "statement": "ai-bdlc admission 1",
            "folder": rec[0]["hash"] if rec else "",
            "person": name,
            "command": command,
            "what": what,
            "head": rec[-1]["hash"] if rec else "",
        }
    )
    if not ssh_keygen():
        why = "ssh-keygen is not installed here, so no signature can be made or checked"
    elif not keys:
        why = f"no key is registered for {name}"
    elif key and os.path.realpath(key).startswith(os.path.realpath(d) + os.sep):
        why = f"{KEY_ENV} names a file inside the business folder, and a signing key is kept outside it"
    else:
        signature, why = signature_of(text)
        if signature and not signature_holds(text, signature, keys):
            why = f"the signature was not made by a key registered for {name}"
    if why:
        append(d, "unsigned_act", person=name, command=command, what=what, reason=why)
        fail(
            f"this folder accepts an act by a person only with that person's signature, and {why}. "
            f"Nothing was done, and the refusal is recorded. To sign, {name} runs the command from a "
            f"terminal with {KEY_ENV} naming their SSH key file, kept outside this folder (the private "
            "key, or the public key when ssh-agent holds the private one): bdlc.py "
            + shlex.join(sys.argv[1:])
        )
    SIGNING.update(person=name, command=command, sign=sign_entry)


def public_key_in(path):
    """The public key a file holds, as its type and the key with the comment left off, and its
    fingerprint. Only the first line is read, and a file that is not a public key is refused."""
    tool = ssh_keygen() or fail("ssh-keygen is not installed here, so a key cannot be read or checked")
    try:
        with open(path) as f:
            key = " ".join(f.readline(16384).split()[:2])
    except (OSError, UnicodeDecodeError):
        key = ""
    shown = subprocess.run([tool, "-l", "-f", path], capture_output=True, text=True).stdout.split()
    if not PUBLIC_KEY.fullmatch(key) or len(shown) < 2:
        fail(
            "that file does not hold a public key. Give the public half (the file ending .pub); a "
            "private key is never given to the kit"
        )
    return key, shown[1]


def root_handover(rec, leaving, successor):
    """Refuse to remove the root unless the successor already has a key. Every other key rests on the
    root's, so without one nobody could register or change a key afterwards."""
    keys, root, on, _ = signing_state(rec)
    if on and leaving == root and successor not in keys:
        fail(
            f"every key in this folder rests on {root}'s. Register a key for the successor first "
            "(`keys --add`), so that someone can still register and change keys"
        )


def cmd_keys(a):
    """List the keys in force, register a public key for a person, or end the requirement.

    The first key in a folder is the key of the person the role map names to decide, registered by
    that person and signed with that key. Nothing in the folder can vouch for it, so it is taken on
    trust: whoever registers first holds the root. The decider registers it before any seat is given
    access, and afterwards compares the fingerprint shown here with `ssh-keygen -lf` on their own key.
    A person's first key is registered by the root. A later key is registered by its holder, signed
    with a key they already have, or by the root."""
    d = a.dir
    rec = read_record(d)
    keys, root, on, _ = signing_state(rec)
    if a.end:
        person(d, a.by, "end the requirement for signed acts")
        if not on or a.by != root:
            fail(f"the requirement is ended only by {root}" if on else "the record requires no signed acts")
        e = append(d, "signing_ended", by=a.by, reason=a.why)
        print(
            f"{e['id']}: the record no longer requires signed acts. While policy.json says "
            '"signed_acts": true they are still required; set it to false to lift the requirement'
        )
        return
    if not a.add:
        marks = {e.get("public_key"): e.get("fingerprint") for e in rec if e["type"] == "key_registered"}
        stated = policy(d).get("signed_acts") is True
        print(
            "signed acts are required"
            + (" by the record" if on else " by policy.json" if stated else ": no")
            + (f". Keys rest on the key of {root}" if root else "")
        )
        for name in sorted(keys):
            for k in keys[name]:
                print(f"  {name}   {marks.get(k)}   {k.split()[0]}")
        return
    if not on and policy(d).get("signed_acts") is not True:
        fail('this folder does not require signed acts. Set "signed_acts": true in policy.json first')
    key, mark = public_key_in(a.add)
    who = a.person or a.by
    if not a.by or who not in people(d):
        fail("give --by, and --person where the key is someone else's, each a name from the role map")
    if key in keys.get(who, []):
        fail(f"that key is already registered for {who}")
    if root is None:
        decider = load(os.path.join(d, "roles", "role-map.json")).get("decider")
        if runs_as_seat():
            fail("a seat may not register a key")
        if a.by != decider or who != a.by:
            fail(
                f"the first key in a folder is the key of {decider or 'the named decider'}, who decides "
                "for this business, and they register it themselves"
            )
        admit_signer(d, a.by, "register a key", [key])
        how = "first_use"
    else:
        person(d, a.by, "register a key")
        if who not in keys and a.by != root:
            fail(f"a person's first key is registered by {root}, on whose key the others rest")
        if a.by not in (who, root):
            fail(f"a key is changed by its holder, signed with a key they already have, or by {root}")
        how = "signed" if who in keys else "first_use"
    e = append(
        d,
        "key_registered",
        person=who,
        public_key=key,
        fingerprint=mark,
        how=how,
        replaces=True if a.replace else None,
        by=a.by,
    )
    print(
        f"{e['id']}: registered a key for {who}, {mark}" + (", in place of earlier keys" if a.replace else "")
    )
    if how == "first_use":
        print(
            "This key is taken on trust at its first use. Compare the fingerprint with `ssh-keygen -lf` "
            "on the key itself before relying on it."
        )


def check_signing(d, rm, errs):
    """For `validate`. Where signed acts are required: a person named to decide or to approve who has
    no key cannot act, and is reported, with anything else that would leave the requirement unmet."""
    rec = read_record(d)
    keys, root, on, faults = signing_state(rec)
    stated = policy(d).get("signed_acts") is True
    if not on and not stated and not faults:
        return
    if on and not stated:
        errs.append(
            "policy.json: the record requires signed acts and the policy does not state it. Acts are still "
            'refused without a signature. Set "signed_acts": true, or end the requirement with `keys --end`'
        )
    if not ssh_keygen():
        errs.append("signed acts: ssh-keygen is not installed here, so every act by a person is refused")
    anchor = os.environ.get("BDLC_ANCHOR")
    if not anchor:
        errs.append(
            "signed acts: no anchor is set, so a record rewritten whole could lose its keys and its "
            "signatures unseen. Set BDLC_ANCHOR to a file the seats' account cannot write, then run `anchor`"
        )
    elif os.path.realpath(anchor).startswith(os.path.realpath(d) + os.sep):
        errs.append(
            "signed acts: the anchor is inside the business folder, within a seat's reach. Keep it outside"
        )
    named = {rm.get("decider"): "is named to decide for the business"}
    for doc, names in (rm.get("approvers") or {}).items():
        named.update({n: f"is named to approve {doc}" for n in names if n not in named})
    for s in seats(d):
        named.setdefault(s.get("accountable_person"), f"approves the work of {s.get('id')}")
    for row in table(d)[0]:
        for n in [row.get("decides"), *row.get("must_agree", [])]:
            named.setdefault(n, f"is named in the decision rights ({row.get('id')})")
    listed = people(d)
    for n in sorted(n for n in named if n in listed and n not in keys):
        errs.append(
            f"signed acts: {n} {named[n]} and has no key registered, so cannot act. Register one with `keys --add`"
        )
    if root and rm.get("decider") != root:
        errs.append(
            f"signed acts: the keys in this folder rest on the key of {root}, and the role map names "
            f"{rm.get('decider') or 'nobody'} to decide. The person who decides is changed with "
            "`people --remove --successor`, which passes the root on"
        )
    errs += [f"record: {i} {why}" for i, why in faults]


SIGNERS.append(admit_signer)


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    cmd("verify", cmd_verify, "check the decision record has not been altered")
    p = cmd("keys", cmd_keys, "list the public keys people sign with, register one, or end the requirement")
    p.add_argument("--add", metavar="FILE", help="a public key file (.pub) to register")
    p.add_argument("--person", help="with --add: whose key it is; defaults to --by")
    p.add_argument("--replace", action="store_true", help="with --add: the key replaces that person's others")
    p.add_argument("--end", action="store_true", help="the record stops requiring signed acts")
    p.add_argument("--by")
    p.add_argument("--why", help="with --end: the reason")
