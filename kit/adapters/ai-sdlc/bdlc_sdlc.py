#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""bdlc_sdlc: carry work and records between an AI-BDLC business folder and an
AI-SDLC repository. Standard library only. Independent of the AI-SDLC project:
it writes files in formats that project publishes, and changes nothing in it.

  task          turn a work item sent with `to-engineering` into an AI-SDLC backlog task file
  status        read a backlog task file and record its state with `from-engineering`
  audit-export  write the decision record as an AI-SDLC audit chain (schemaVersion "2")
  audit-verify  check an audit chain written to that rule
  audit-import  bring a verified chain of reviewed verdicts in as outside evidence, as counts and hashes

The audit chain follows AI-SDLC specification section 12: SHA-256 over the
RFC 8785 (JCS) form of each entry, the first entry carrying no previousHash.
Only final outcomes are exported, because that format's decision field takes
allowed, denied or overridden. The business record stays the source; the export
is a second file and never replaces it.
"""

import argparse
import datetime as dt
import hashlib
import io
import json
import os
import re
import stat
import subprocess
import sys
import unicodedata
from decimal import Decimal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))

from core.base import TOO_DEEP, read_json  # noqa: E402

TOOL = os.path.join(HERE, "..", "..", "bdlc.py")


# ------------------------------------------------------------------ RFC 8785


def _number(x):
    if isinstance(x, bool):
        raise TypeError("not a number")
    if isinstance(x, int):
        return str(x)
    if x != x or x in (float("inf"), float("-inf")):
        raise ValueError("JCS cannot represent NaN or infinity")
    if x == 0:
        return "0"
    sign = "-" if x < 0 else ""
    _, digits, exp = Decimal(repr(abs(x))).as_tuple()
    digits = "".join(map(str, digits)).rstrip("0") or "0"
    exp += len("".join(map(str, Decimal(repr(abs(x))).as_tuple()[1]))) - len(digits)
    k, n = len(digits), exp + len(digits)  # n: position of the decimal point
    if k <= n <= 21:
        body = digits + "0" * (n - k)
    elif 0 < n <= 21:
        body = digits[:n] + "." + digits[n:]
    elif -6 < n <= 0:
        body = "0." + "0" * (-n) + digits
    else:
        e = n - 1
        body = digits[0] + ("." + digits[1:] if k > 1 else "") + "e" + ("+" if e >= 0 else "-") + str(abs(e))
    return sign + body


def canonical(v):
    """Serialize a JSON value as RFC 8785 prescribes."""
    if v is None:
        return "null"
    if v is True:
        return "true"
    if v is False:
        return "false"
    if isinstance(v, (int, float)):
        return _number(v)
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v, (list, tuple)):
        return "[" + ",".join(canonical(x) for x in v) + "]"
    if isinstance(v, dict):
        keys = sorted(v, key=lambda k: k.encode("utf-16-be"))
        return "{" + ",".join(json.dumps(k, ensure_ascii=False) + ":" + canonical(v[k]) for k in keys) + "}"
    raise TypeError(f"cannot serialize {type(v).__name__}")


def entry_hash(entry):
    body = {k: v for k, v in entry.items() if k != "hash"}
    return hashlib.sha256(canonical(body).encode("utf-8")).hexdigest()


def chain(entries):
    """Give each entry its previousHash and hash, in order."""
    out, prev = [], None
    for e in entries:
        e = dict(e, schemaVersion="2")
        e.pop("hash", None)
        e.pop("previousHash", None)
        if prev is not None:
            e["previousHash"] = prev
        e["hash"] = prev = entry_hash(e)
        out.append(e)
    return out


def verify(entries):
    prev = None
    for i, e in enumerate(entries):
        if e.get("schemaVersion") != "2":
            return False, f"entry {i + 1} is not schemaVersion 2"
        if ("previousHash" in e) != (prev is not None) or e.get("previousHash", None) != prev:
            return False, f"entry {i + 1} does not chain to the one before it"
        if entry_hash(e) != e.get("hash"):
            return False, f"entry {i + 1} has been altered"
        prev = e["hash"]
    return True, f"{len(entries)} entries verify"


# ------------------------------------------------------------------ record -> audit entries


def read_record(folder):
    path = os.path.join(folder, "record", "decisions.jsonl")
    with open(path) as f:
        return [read_json(line) for line in f if line.strip()]


def folder_mark(rec):
    """What identifies the business folder a chain was exported from: the hash of its record's first
    entry, which no other record shares. Every exported entry carries it, so `audit-import` can refuse a
    chain that came from the folder it is importing into."""
    return rec[0].get("hash") if rec else None


def to_audit(e, mark=None):
    """Map one business record entry to an audit entry, or None when it is not a final outcome."""
    t = e["type"]
    seat, by = e.get("seat"), e.get("by")
    base = {"id": "bdlc-" + e["id"], "timestamp": e["ts"][:19] + ".000Z"}
    details = {"bdlc": {"id": e["id"], "type": t, "hash": e.get("hash"), "folder": mark}}
    if t == "gate" and e.get("decision") in ("allow", "deny"):
        req = e.get("request") or {}
        details["bdlc"].update({k: req[k] for k in ("action", "action_hash", "reach", "stakes") if k in req})
        if e.get("approval"):
            details["bdlc"]["approval"] = e["approval"]
        return dict(
            base,
            actor=f"agent/{seat}",
            action="execute",
            resource=f"category/{e.get('category')}",
            decision="allowed" if e["decision"] == "allow" else "denied",
            details=details,
        )
    if t == "review":
        d = {"approved": "allowed", "minor_edit": "overridden"}.get(e.get("outcome"), "denied")
        details["bdlc"].update(
            outcome=e.get("outcome"), ref=e.get("ref"), seat=seat, category=e.get("category")
        )
        return dict(
            base, actor=f"user/{by}", action="review", resource=f"seat/{seat}", decision=d, details=details
        )
    if t == "promotion":
        details["bdlc"].update(
            category=e.get("category"), toLevel=e.get("to_level"), approvers=e.get("approvers")
        )
        return dict(
            base,
            actor=f"user/{(e.get('approvers') or ['unknown'])[0]}",
            action="promote",
            resource=f"seat/{seat}",
            decision="allowed",
            details=details,
        )
    if t == "demotion":
        details["bdlc"].update(trigger=e.get("trigger"), changes=e.get("changes"))
        return dict(
            base,
            actor="system/watch",
            action="demote",
            resource=f"seat/{seat}",
            decision="denied",
            details=details,
        )
    if t in ("stop", "resume"):
        return dict(
            base,
            actor=f"user/{by}",
            action=t,
            resource=f"seat/{seat}",
            decision="denied" if t == "stop" else "allowed",
            details=details,
        )
    if t == "document_approved":
        details["bdlc"].update(documentHash=e.get("hash"))
        return dict(
            base,
            actor=f"user/{by}",
            action="approve",
            resource=f"document/{e.get('doc')}",
            decision="allowed",
            details=details,
        )
    if t == "lever":
        details["bdlc"].update(old=e.get("old"), new=e.get("new"))
        return dict(
            base,
            actor=f"user/{by}",
            action="set",
            resource=f"lever/{e.get('lever')}",
            decision="allowed",
            details=details,
        )
    return None


def cmd_audit_export(a):
    rec = read_record(a.dir)
    entries = chain([x for x in (to_audit(e, folder_mark(rec)) for e in rec) if x])
    with open(a.out, "w") as f:
        for e in entries:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    print(f"wrote {len(entries)} audit entries to {a.out}")


def cmd_audit_verify(a):
    with open(a.file, encoding="utf-8") as f:
        try:
            entries = [read_json(line) for line in f if line.strip()]
        except ValueError as e:
            sys.exit(f"error: the chain {a.file} cannot be read as JSON on each line ({e})")
    ok, msg = verify(entries)
    print(msg)
    sys.exit(0 if ok else 1)


# Words a foreign chain may use for a verdict, and the outcome each stands for. Anything else is unmapped.
# The outcomes this kit's own reviews use are read as `trust` reads them: approved and minor_edit are
# acceptances, and a rewrite or a caught mistake is not, so neither is a major edit.
VERDICTS = {
    "accepted": ["approved", "approve", "accepted", "accept", "allowed", "allow", "pass", "passed"],
    "minor_edit": ["minor_edit", "minor edit", "edited", "overridden", "override", "approved_with_edits"],
    "rejected": [
        "rejected",
        "reject",
        "denied",
        "deny",
        "refused",
        "failed",
        "fail",
        "rewritten",
        "caught_auto",
        "caught_person",
        "major_edit",
        "major edit",
        "changes_requested",
        "changes requested",
        "request_changes",
        "request changes",
        "declined",
    ],
}


BUILT_IN = {w: k for k, words in VERDICTS.items() for w in words}


MAX_CHAIN, MAX_MAP = 50_000_000, 1_000_000  # bytes read of a chain and of a map


def file_bytes(path, what, limit):
    """The bytes of a chain or a map, or one sentence saying why it is not read. It is opened without
    waiting and only an ordinary file is read, since a named pipe would hold the command until somebody
    wrote to it. Windows has neither constant."""
    try:
        fd = os.open(
            path,
            os.O_RDONLY
            | getattr(os, "O_NONBLOCK", 0)
            | getattr(os, "O_NOCTTY", 0)
            | getattr(os, "O_BINARY", 0),
        )
        with os.fdopen(fd, "rb") as f:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                sys.exit(
                    f"error: the {what} {path} is not an ordinary file. Give a file. Nothing was imported"
                )
            raw = f.read(limit + 1)
    except OSError:
        sys.exit(f"error: the {what} {path} cannot be read. Check the path. Nothing was imported")
    if len(raw) > limit:
        sys.exit(
            f"error: the {what} {path} is larger than {limit} bytes. Give a shorter one. Nothing was imported"
        )
    return raw


def verdict_table(path):
    """The built-in table of verdict words with a person's file laid over it, and the hash of that file.
    The file is one JSON object from a word to accepted, minor_edit or rejected."""
    if not path:
        return dict(BUILT_IN), None
    raw = file_bytes(path, "map", MAX_MAP)
    try:
        given = read_json(raw.decode("utf-8"), refuse_constant)
    except ValueError:
        sys.exit(f"error: the map {path} is not JSON in UTF-8. Nothing was imported")
    if not isinstance(given, dict) or any(
        not isinstance(v, str) or v not in VERDICTS or NOT_TEXT in k for k, v in given.items()
    ):
        sys.exit(
            f"error: the map {path} must be one JSON object from a word to accepted, minor_edit or rejected. "
            "Nothing was imported"
        )
    return {**BUILT_IN, **{str(k).strip().lower(): v for k, v in given.items()}}, hashlib.sha256(
        raw
    ).hexdigest()


def refuse_constant(name):
    raise ValueError(f"{name} is not a JSON number")


NOT_TEXT = "\x00"  # the word for a verdict stated in no text. `verdict_table` lets no map name it


def stated_verdicts(e):
    """The outcome and the decision a review states, in that order, each as its word in lower case. One that
    is there and is not plain text, or that stands where its own container is not an object, is NOT_TEXT."""
    given = []
    d = e.get("details")
    inner = d.get("bdlc") if isinstance(d, dict) else None
    if any(x is not None and not isinstance(x, dict) for x in (d, inner)):
        given.append(NOT_TEXT)
    elif inner and "outcome" in inner:
        given.append(inner["outcome"])
    if "decision" in e:
        given.append(e["decision"])
    return [w.strip().lower() if isinstance(w, str) and w != NOT_TEXT else NOT_TEXT for w in given]


def verdict_word(e, table=BUILT_IN):
    """The word an entry is read by, where it is a review: the outcome the chain names in its details, else
    its decision. Where the two disagree and the table reads either as a rejection, it is that one, so an
    entry that states a rejection anywhere is never read as an acceptance. A verdict that is there and is not
    plain text is never read past: the entry is then unmapped, unless its other word is a rejection. None
    where it is not a review."""
    if str(e.get("action", "")).strip().lower() != "review":
        return None
    words = [w for w in stated_verdicts(e) if w]
    rejected = next((w for w in words if table.get(w) == "rejected"), None)
    return rejected or (NOT_TEXT if NOT_TEXT in words else words[0] if words else "")


def instant(t):
    """A timestamp in ISO 8601 form as a time in UTC, or None for any other: a date alone, or a date and a
    time parted by `T` or a space, with `Z`, `z`, `+05:00`, `+0500` or no offset, which is read as UTC."""
    if not isinstance(t, str) or not re.fullmatch(
        r"\d{4}-\d{2}-\d{2}([T ][0-9:.]+([Zz]|[+-]\d{2}:?\d{2})?)?", t
    ):
        return None
    try:
        t = re.sub(r"(:\d{2}(?:\.\d+)?[+-]\d{2})(\d{2})$", r"\1:\2", re.sub("[Zz]$", "+00:00", t))
        # Older Pythons read a fraction of a second only when it has three or six digits.
        t = re.sub(r"\.(\d+)", lambda m: "." + (m.group(1) + "000000")[:6], t)
        when = dt.datetime.fromisoformat(t)
        return when.astimezone(dt.timezone.utc).replace(tzinfo=None) if when.tzinfo else when
    except (ValueError, OverflowError):  # OverflowError: in UTC it falls outside the years a date can hold
        return None


def day(e):
    """The date in UTC, as YYYY-MM-DD, of an entry. None where its timestamp cannot be read as a date and
    time, so such a verdict is undated."""
    when = instant(e.get("timestamp"))
    return when.date().isoformat() if when else None


def read_chain(path):
    """The entries of a chain file, or one plain sentence naming the file and what is wrong with it."""
    raw = file_bytes(path, "chain", MAX_CHAIN)
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        sys.exit(f"error: the chain {path} is not text in UTF-8. Nothing was imported")
    entries = []
    # Lines end where `audit-verify` ends them. `splitlines` would also break at U+2028 inside a text.
    for n, line in enumerate(io.StringIO(text, newline=None), 1):
        if line.strip():
            try:
                entries.append(read_json(line, refuse_constant))
            except ValueError as e:
                if str(e) == TOO_DEEP:
                    sys.exit(
                        f"error: line {n} of the chain {path} is nested too deeply to read. Nothing was imported"
                    )
                sys.exit(
                    f"error: line {n} of the chain {path} is not JSON, holds NaN or Infinity, which JSON does "
                    "not allow, or states a key twice. Nothing was imported"
                )
    for n, e in enumerate(entries, 1):
        if not isinstance(e, dict):
            sys.exit(f"error: entry {n} of the chain {path} is not an object. Nothing was imported")
    if not entries:
        sys.exit(f"error: the chain {path} holds no entries. Nothing was imported")
    try:
        ok, msg = verify(entries)
    except RecursionError:
        sys.exit(f"error: the chain {path} is nested too deeply to verify. Nothing was imported")
    except (TypeError, ValueError) as e:
        sys.exit(
            f"error: the chain {path} holds a value its hash cannot be computed over ({e}). Nothing was imported"
        )
    if not ok:
        sys.exit(f"error: the chain {path} does not verify: {msg}. Nothing was imported")
    return raw, entries


def inner(e):
    d = e.get("details")
    found = d.get("bdlc") if isinstance(d, dict) else None
    return found if isinstance(found, dict) else {}


def plain_id(v):
    """A review's id in the one form ids are compared in: no spaces around it, no invisible character, no
    difference of letter case or Unicode form, and without the `bdlc-` that `audit-export` puts before one."""
    text = unicodedata.normalize("NFC", v if isinstance(v, str) else canonical(v))
    # Control and format characters, and the fillers and selectors that print as nothing.
    text = "".join(c for c in text if unicodedata.category(c) not in ("Cc", "Cf") and not UNSEEN.match(c))
    text = unicodedata.normalize("NFC", text.strip().casefold())
    return re.sub(r"^(bdlc-\s*)+", "", text).strip()


UNSEEN = re.compile(
    "[\u034f\u115f\u1160\u17b4\u17b5\u180b-\u180f\u2800\u3164\ufe00-\ufe0f\uffa0\U000e0100-\U000e01ef]"
)


def review_ids(e):
    """Every id an entry gives itself, its own and the one in its details, as `plain_id` reads them."""
    given = (v for v in (e.get("id"), inner(e).get("id")) if v is not None)
    return sorted({plain_id(v) for v in given} - {""})


def second(e):
    """The time of an entry in UTC, to the second, as text. None where it cannot be read as a time."""
    when = instant(e.get("timestamp"))
    return when.replace(microsecond=0).isoformat() if when else None


def said(e):
    """What a review entry says, its ids and its place in the chain aside and its time read to the second."""
    body = {k: v for k, v in e.items() if k not in ("id", "hash", "previousHash")}
    body["timestamp"] = second(e) or e.get("timestamp")
    body["action"] = str(e.get("action", "")).strip().lower()  # as `verdict_word` reads it
    if isinstance(e.get("details"), dict):
        own = {k: v for k, v in inner(e).items() if k != "id"}
        rest = {k: v for k, v in e["details"].items() if k != "bdlc" or not inner(e)}
        body["details"] = {**rest, **({"bdlc": own} if own else {})}
    return canonical({k: v for k, v in body.items() if v not in (None, {})})


def digests(e):
    """The digests a counted review leaves in the import entry, so that the same review is known in another
    chain: one for each of its ids with its time to the second, and one for what it says. They are hashes
    and hold no text of the chain."""
    marks = [f"id\n{x}\n{second(e)}" for x in review_ids(e)] + ["content\n" + said(e)]
    return [hashlib.sha256(b"bdlc-review/1\n" + m.encode()).hexdigest()[:32] for m in marks]


def shown(text):
    """A word from a chain or a map as an error prints it: short, and only what is printable."""
    return "".join(c if c.isprintable() else " " for c in text)[:60]


def repeated(entries):
    """The first review entry that repeats an earlier one, in words, or None. Two are the same review where
    any id of one is an id of the other, or where they say the same with their ids left out."""
    seen = {}
    for n, e in enumerate(entries, 1):
        if verdict_word(e) is None:
            continue
        for key in [("id", x) for x in review_ids(e)] + [("content", said(e))]:
            if seen.setdefault(key, n) != n:
                if key[0] == "id":
                    return (
                        f"review entry {n} has the same id '{shown(key[1])}' as entry {seen[key]}, so one review "
                        "would count twice"
                    )
                return (
                    f"review entry {n} says the same as entry {seen[key]} at the same second, ids aside, so one "
                    "review would count twice. Where they are two, the log has to state what each one reviewed"
                )
    return None


def folder_of(e):
    """The business folder an entry says it was exported from, by the mark `audit-export` writes, or None
    where it carries none or something else in its place. It is a statement of whoever built the chain."""
    mark = inner(e).get("folder")
    mark = mark.strip().lower() if isinstance(mark, str) else ""
    return mark if re.fullmatch(r"[0-9a-f]{64}", mark) else None


def seen_before(reviews, rec):
    """Why a review of this chain was already counted by an earlier import into this folder, whichever
    seat and kind of task it was for, or None. `reviews` holds pairs of an entry's place and its digests."""
    held = {}
    for old in rec:
        if old["type"] == "evidence_imported" and isinstance(old.get("review_digests"), list):
            for x in old["review_digests"]:
                if isinstance(x, str):
                    held.setdefault(x, old["id"])
    for n, marks in reviews:
        was = next((held[x] for x in marks if x in held), None)
        if was:
            return f"review entry {n} was already imported as part of {was}, so it would count twice"
    return None


def foreign_to(entries, rec, seat, category):
    """Why this chain cannot come in for this seat and category, or None. A chain exported from this
    folder, or holding any entry of this record, would count verdicts this record already counts, and one
    that repeats a review would count it twice. All of this reads what the chain says of itself. A review
    that names another seat or another kind of task, where the chain states one, is someone else's."""
    mark, hashes = (rec[0].get("hash") if rec else None), {x.get("hash") for x in rec if x.get("hash")}
    reviews = {plain_id(x["id"]) for x in rec if x["type"] == "review"}
    for n, e in enumerate(entries, 1):
        b = inner(e)
        if mark and folder_of(e) == mark:
            return f"entry {n} was exported from this business folder, so its verdicts are already in this record"
        if isinstance(b.get("hash"), str) and b["hash"] in hashes:
            return f"entry {n} is entry {b.get('id')} of this record, so its verdict is already counted here"
        # Every folder numbers its record alike, so an id says nothing of a review marked as another folder's.
        unmarked = verdict_word(e) is not None and not folder_of(e)
        own = next((x for x in review_ids(e) if x in reviews), None) if unmarked else None
        if own:
            return (
                f"entry {n} has the id of review {own} of this record and does not say which folder it came "
                "from. If it came from another business folder, export the chain again there with this kit's "
                "`audit-export`, so that it carries that folder's mark"
            )
    again = repeated(entries)
    if again:
        return again
    for n, e in enumerate(entries, 1):
        if verdict_word(e) is None:
            continue
        b, res = inner(e), str(e.get("resource") or "")
        named_seat = b.get("seat") or (res[5:] if res.startswith("seat/") else None)
        named_cat = b.get("category") or (res[9:] if res.startswith("category/") else None)
        if named_seat and named_seat != seat:
            return f"review entry {n} names the seat '{str(named_seat)[:60]}', and this import is for {seat}"
        if named_cat and named_cat != category:
            return f"review entry {n} names the kind of task '{str(named_cat)[:60]}', and this import is for {category}"
    return None


def usable_folder(d):
    """Refuse a path that is no business folder, and a folder that needs a later kit than this one."""
    from core.extend import too_old

    if not any(os.path.exists(os.path.join(d, f)) for f in ("bdlc.json", "COMPASS.json")):
        sys.exit(f"error: '{d}' is not a business folder. Check the name, or create one with `init`")
    if too_old(d):
        sys.exit(f"error: {too_old(d)}. Nothing was imported")


def cmd_audit_import(a):
    """Bring a chain of reviewed verdicts kept elsewhere in as outside evidence. One entry is written,
    holding counts and hashes and nothing the chain says in words. A chain proves its entries were not
    altered after they were written. It does not prove who wrote them or that the reviews happened. The
    refusals of repeated reviews and of this record's own read what the chain states about itself, so they
    are no guarantee. What limits an import is that it can only count against the seat: a rejection lowers
    the acceptance rate and its bound where stated evidence counts, and an acceptance is shown and adds to
    nothing. Each dated review leaves its digests in the entry, for the check on later chains."""
    from core import signing  # noqa: F401  (its check on a named person is registered when it loads)
    from core.base import clean, load_seat, locked, person, seat_path
    from core.evidence import IMPORT_BOUND, IMPORT_REVIEWS
    from core.record import append, read_record, verify_chain

    d = a.dir
    usable_folder(d)
    raw, entries = read_chain(a.chain)
    if len(entries) >= IMPORT_BOUND:
        sys.exit(
            f"error: the chain holds {len(entries)} entries, and one import takes fewer than {IMPORT_BOUND}. "
            "Nothing was imported"
        )
    table, map_hash = verdict_table(a.map)
    good, reason = ("accepted", "minor_edit"), (a.map_reason or "").strip()
    raised = sorted(w for w, k in table.items() if k in good and BUILT_IN.get(w) not in good)
    if raised and not reason:
        was = "a rejection in" if raised[0] in BUILT_IN else "which is not in"
        sys.exit(
            f"error: the map reads '{shown(raised[0])}', {was} the built-in table, as {table[raised[0]]}. Give the "
            "reason with --map-reason, which is recorded, or correct "
            "the map. Nothing was imported"
        )
    if not re.fullmatch(r"[A-Za-z0-9._-]+", a.seat) or not os.path.exists(seat_path(d, a.seat)):
        sys.exit("error: no such seat. Name a seat of this folder with --seat")
    if a.category not in load_seat(d, a.seat).get("categories", {}):
        sys.exit(f"error: {a.seat} has no kind of task '{a.category}'")
    person(d, a.by, "import evidence")
    counts = {"accepted": 0, "minor_edit": 0, "rejected": 0, "unmapped": 0}
    words, by_day, undated, counted = {}, {}, 0, []
    for n, e in enumerate(entries, 1):
        word, plain_word = verdict_word(e, table), verdict_word(e)
        if word is None:
            continue
        got = table.get(word, "unmapped")
        counts[got] += 1
        if got != BUILT_IN.get(plain_word, "unmapped"):  # the map changed this verdict, by one of its words
            by = word if got != BUILT_IN.get(word, "unmapped") else plain_word
            words[by] = words.get(by, 0) + 1
        if got != "unmapped":
            when = day(e)
            if when:
                by_day.setdefault(when, {}).setdefault(got, 0)
                by_day[when][got] += 1
                counted.append((n, digests(e)))
            else:
                undated += 1
    if len(counted) > IMPORT_REVIEWS:
        sys.exit(
            f"error: the chain holds {len(counted)} dated reviews, and one import takes at most {IMPORT_REVIEWS}, "
            "since each leaves its digests in the record. Export shorter periods and import them one by one. "
            "Nothing was imported"
        )
    changes = [
        {"word": clean(w, 60), "built_in": BUILT_IN.get(w, "unmapped"), "mapped": table[w], "count": n}
        for w, n in sorted(words.items())
    ]
    days = sorted(by_day) or sorted(x for x in map(day, entries) if x)
    hashes = {e["hash"] for e in entries}
    with locked(d):
        ok, msg = verify_chain(d)
        if not ok:
            sys.exit(
                f"error: the decision record is not intact: {msg}. A person must look at it, with `verify`, before "
                "evidence is added. Nothing was imported"
            )
        rec = read_record(d)
        why = foreign_to(entries, rec, a.seat, a.category)
        if why:
            sys.exit(f"error: {why}. Nothing was imported")
        for old in (x for x in rec if x["type"] == "evidence_imported" and "by_day" in x):
            if old.get("head_hash") == entries[-1]["hash"]:
                sys.exit(f"error: this chain was already imported as {old['id']}. Nothing was imported")
            if {old.get("head_hash"), old.get("first_hash")} & hashes:
                sys.exit(
                    f"error: this chain shares entries with the one imported as {old['id']}, so some of its "
                    "verdicts would count twice. Nothing was imported"
                )
        why = seen_before(counted, rec)
        if why:
            sys.exit(f"error: {why}. Nothing was imported")
        unmarked = [
            x["id"]
            for x in rec
            if x["type"] == "evidence_imported" and not isinstance(x.get("review_digests"), list)
        ]
        e = append(
            d,
            "evidence_imported",
            seat=a.seat,
            category=a.category,
            by=a.by,
            source="audit-chain",
            chain_file_hash=hashlib.sha256(raw).hexdigest(),
            first_hash=entries[0]["hash"],
            head_hash=entries[-1]["hash"],
            entries=len(entries),
            first_date=days[0] if days else None,
            last_date=days[-1] if days else None,
            verdicts=counts,
            by_day=dict(sorted(by_day.items())),
            review_digests=sorted({x for _, marks in counted for x in marks}),
            undated=undated or None,
            map_hash=map_hash,
            map_changes=changes or None,
            map_override_reason=clean(reason, 300) if raised else None,
        )
    print(
        f"{e['id']}: imported {len(entries)} entries, {sum(counts.values())} verdicts "
        f"({counts['accepted']} accepted, {counts['minor_edit']} minor edit, {counts['rejected']} rejected, "
        f"{counts['unmapped']} unmapped)"
        + (f", {undated} with no date, which count nowhere" if undated else "")
        + (f". A map changed the reading of {sum(x['count'] for x in changes)} verdict(s)" if changes else "")
        + ". This is outside evidence, and it can only count against the seat. Accepted and minor edit verdicts "
        "are shown in `trust` and add to no promotion criterion. Rejected ones dated after the seat's current "
        "level began lower the acceptance rate and its confidence bound, where stated evidence counts"
        + (
            f". {', '.join(unmarked)} came in before imports kept a digest of each review, so whether this chain "
            "repeats a review of theirs could not be checked"
            if unmarked
            else ""
        )
    )


# ------------------------------------------------------------------ work items


def one_line(s):
    """Text from the business as one line of plain prose. A task file is read by people and by tools, so
    nothing the business typed may start a line, a heading, a checked box or a front-matter key of its own."""
    text = re.sub(r"\s+", " ", str(s)).strip()
    text = text.replace("[x]", "(x)").replace("[X]", "(X)").replace("[ ]", "( )")
    return re.sub(r"^[#>\-*+|=`~\s]+", "", text) or "(nothing stated)"


def plain(v):
    """Every string in what the business sent, as one line. Done once where the handoff is read, so no
    field can be forgotten further down."""
    if isinstance(v, dict):
        return {k: plain(x) for k, x in v.items()}
    if isinstance(v, list):
        return [plain(x) for x in v]
    return " ".join(str(v).split()) if isinstance(v, str) else v


def named(v):
    """A value from the Compass as words: a name where an entry has one, never the raw structure."""
    if isinstance(v, dict):
        return str(v.get("name") or v.get("text") or "; ".join(named(x) for x in v.values()))
    if isinstance(v, list):
        return "; ".join(named(x) for x in v)
    return str(v)


def yaml_str(s):
    return "'" + one_line(s).replace("'", "''") + "'"


def built(b):
    """What the business defined: the thing, its users, and the parts of the business it has to fit."""
    c = b["compass"]
    users = "; ".join(one_line(u) for u in b["users"])
    out = [f"**To be built:** {one_line(b['kind'])}, for {users}.", "", "## Business context", ""]
    out += [f"- Why the business exists: {one_line(c.get('why_we_exist', ''))}"]
    for label, part in (("Who it serves best", "who_we_serve_best"), ("What it offers", "what_we_offer")):
        said = one_line(named(c.get(part) or {})) if c.get(part) else ""
        if said:
            out.append(f"- {label}: {said}")
    vp = b.get("value_proposition")
    if vp:
        said = f"for {vp['for']}, we {vp['we']}, unlike {vp['unlike']}, because {vp['because']}"
        out.append(f"- Value proposition: {one_line(said)}")
    voice = b.get("voice") or {}
    for label, key in (
        ("Its voice is", "is"),
        ("Its voice is not", "is_not"),
        ("It never says", "never_say"),
    ):
        if voice.get(key):
            out.append(f"- {label}: {one_line('; '.join(voice[key]))}")
    return out + [""]


def fit(b):
    """Criteria that follow from the business's own approved documents, so they are tested like any other."""
    if not b:
        return []
    out = []
    wont = b["compass"].get("what_we_will_not_do") or []
    if wont:
        out.append("Nothing in it does or offers what the business will not do: " + "; ".join(wont))
    voice = b.get("voice") or {}
    if voice.get("claims"):
        out.append("It makes only the claims the business has approved: " + "; ".join(voice["claims"]))
    for d in b.get("data") or []:
        places = d.get("may_be_processed_in")
        where = (
            "only in: " + ", ".join(places) if places else "where the business states, which it has not yet"
        )
        out.append(f"Data of class '{d['class']}' is processed {where}")
    if b.get("closed_locations"):
        out.append(
            "It does not read or write the business's closed locations: " + ", ".join(b["closed_locations"])
        )
    return out


MAX_CRITERIA = 20

# Phrases the AI-SDLC readiness check reads as unfinished work when they appear in a task body.
UNFINISHED = [
    r"(?i:\bTBD\b)",
    r"\bTODO\b",
    r"\bXXX\b",
    r"(?i:\bFIXME\b)",
    r"\?\?\?+",
    r"(?i:\bnot\s+sure\b)",
    r"(?i:\bwe'?ll\s+figure\s+(?:it|that|this)\s+out\b)",
    r"(?i:\bdecide\s+later\b)",
    r"(?i:\bup\s+to\s+(?:the\s+dev|whoever)\b)",
    r"(?i:\bto\s+be\s+determined\b)",
    r"(?i:\bto\s+be\s+decided\b)",
    r"(?i:\bplaceholder\b)",
]


def unfinished_phrases(body):
    """The phrases in a task body that the readiness check would read as unfinished. Fenced code is not read."""
    body = re.sub(r"```[\s\S]*?```", "", body)
    found = []
    for pat in UNFINISHED:
        m = re.search(pat, body)
        if m:
            found.append(m.group(0))
    return found


def cmd_task(a):
    """Write a backlog task file. Business fields ride in a `bdlc` block of the
    front matter, which AI-SDLC preserves and does not score: Compass fit and
    contribution inform a reader and are never inputs to its priority algorithm."""
    sent = os.path.join(a.dir, "to-engineering", a.key + ".json")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,80}", a.key) or not os.path.exists(sent):
        sys.exit(f"error: nothing was sent to engineering with the key '{a.key}'. See {a.dir}/to-engineering")
    with open(sent) as f:
        item = plain(read_json(f.read()))
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]*-[0-9]+(\.[0-9]+)?", a.id):
        sys.exit("error: --id must look like PREFIX-123")
    title = re.sub(r"\s+", " ", item["title"]).strip()
    priority = "high" if item.get("obligation") or item.get("tier") == 1 else "medium"
    lines = [
        "---",
        f"id: {a.id}",
        f"title: {yaml_str(title)}",
        "status: To Do",
        "assignee: []",
        f"created_date: {yaml_str(item.get('sent_on', '')[:10])}",
        "labels:",
        "  - from-business",
        f"priority: {priority}",
        "bdlc:",
        f"  key: {yaml_str(item['attribution_key'])}",
        f"  item: {yaml_str(item['business_item'])}",
    ]
    for k, name in (("compass_fit", "compassFit"), ("contribution", "contribution"), ("budget", "budget")):
        if item.get(k) is not None:
            lines.append(f"  {name}: {item[k]}")
    for k, name in (("goal", "goal"), ("deadline", "deadline"), ("line", "line"), ("sent_by", "sentBy")):
        if item.get(k):
            lines.append(f"  {name}: {yaml_str(item[k])}")
    lines += [
        "---",
        "",
        "## Description",
        "",
        one_line(item["intent"]),
        "",
        "**Why (from the business).** "
        + f"Priority item `{item['business_item']}`, sent by {item.get('sent_by', 'the business')}. "
        "The business fields in the front matter are context for a reader. They are not inputs to this "
        "project's priority scoring.",
        "",
    ]
    if item.get("deadline"):
        lines += [
            f"**Needed by:** {item['deadline']} (a business date; this project sets its own schedule).",
            "",
        ]
    build = item.get("build") or {}
    if build:
        lines += built(build)
    crit = (build.get("must") or []) + (item.get("constraints") or []) + fit(build)
    if len(crit) > MAX_CRITERIA:
        # The readiness check allows twenty. The rest stay in the task as plain text, none dropped.
        extra = crit[MAX_CRITERIA:]
        crit = crit[:MAX_CRITERIA]
        lines += [
            "## Further requirements",
            "",
            f"These follow the first {MAX_CRITERIA} acceptance criteria. The readiness check allows "
            f"{MAX_CRITERIA}, so they are listed here.",
            "",
        ]
        lines += [f"- {one_line(c)}" for c in extra] + [""]
        print(
            f"note: {len(extra)} requirements beyond the first {MAX_CRITERIA} are in the description under "
            "'Further requirements'. Consider splitting this into two tasks"
        )
    lines += ["## Acceptance Criteria", ""]
    if crit:
        lines += [f"- [ ] #{i} {one_line(c)}" for i, c in enumerate(crit, 1)]
    else:
        # No checklist line at all: the readiness check then fails the task on its own count.
        lines += [
            "The business sent no testable criteria. Add them here as a checklist before this task is checked."
        ]
    if not crit:
        lines[lines.index("status: To Do")] = "status: Draft"
    name = f"{a.id} - {re.sub(r'[^A-Za-z0-9 ._-]', '', title).lower()[:80].strip()}.md"
    out_dir = a.out or os.path.join(a.repo, "backlog", "tasks")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, name)
    if os.path.exists(path):
        sys.exit(f"error: {path} exists. Nothing was overwritten")
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")
    print(path)
    if not crit:
        print(
            "note: no acceptance criteria were sent, so the task is written with status Draft and no "
            "checklist, and the readiness check fails it until a person adds criteria"
        )
    for phrase in unfinished_phrases("\n".join(lines[lines.index("---", 1) :])):
        print(
            f"note: the text '{phrase}' came from the business and reads as unfinished to the readiness "
            "check, which would fail the task. Reword it in the business folder and send again, or edit the task"
        )


STATUS = {
    "draft": "needs_clarification",
    "needs clarification": "needs_clarification",
    "to do": "accepted",
    "in progress": "in_progress",
    "done": "shipped",
}


def quoted(v):
    return v.strip().strip("'\"").strip()


def waiting_reason(front):
    """Why a task cannot start yet, where it says so: a dispatchable reason, or the reason under `blocked`."""
    m = re.search(r"^dispatchableReason:\s*(.+?)\s*$", front, re.M)
    if m and quoted(m.group(1)):
        return quoted(m.group(1))
    m = re.search(r"^blocked:\s*\n\s+reason:\s*(.+?)\s*$", front, re.M) or re.search(
        r"^blocked:\s*\{[^}]*reason:\s*(.+?)\s*\}", front, re.M
    )
    return quoted(m.group(1)) if m and quoted(m.group(1)) else None


def find_task(path):
    """A finished task may have moved from backlog/tasks to the archive folder beside it."""
    if os.path.exists(path):
        return path
    tasks = os.path.dirname(os.path.abspath(path))
    if os.path.basename(tasks) == "tasks":
        archived = os.path.join(os.path.dirname(tasks), "completed", os.path.basename(path))
        if os.path.exists(archived):
            return archived
    sys.exit(f"error: {path} is not there, nor in the completed folder beside its tasks folder")


def unquoted(v):
    """A YAML scalar as plain text: a single-quoted or double-quoted value unquoted, any other as written."""
    if len(v) > 1 and v[0] == v[-1] == "'":
        return v[1:-1].replace("''", "'")
    if len(v) > 1 and v[0] == v[-1] == '"':
        try:
            return read_json(v)
        except ValueError:
            return v
    return v


def bdlc_block(front):
    """The fields of the one `bdlc:` block in a task's front matter, as `task` writes it: each indented
    `name: value` line under it, with a single-quoted value unquoted. None where there is no such block,
    or more than one, or a field stated twice in it."""
    lines, block, seen = front.split("\n"), None, 0
    for i, line in enumerate(lines):
        if re.fullmatch(r"bdlc:\s*", line):
            seen += 1
            block = {}
            for inner in lines[i + 1 :]:
                if not inner.startswith((" ", "\t")):
                    break
                f = re.fullmatch(r"\s+([A-Za-z]+):\s*(.*?)\s*", inner)
                if not f or f.group(1) in block:
                    return None
                block[f.group(1)] = unquoted(f.group(2))
    return block if seen == 1 else None


def sent_key(folder, front):
    """The attribution key a task was sent with, read only from its own `bdlc:` block, once it is checked
    against what `to-engineering` recorded for that key. A task whose block names another item than the
    one sent under its key is refused, so one task cannot report on another's item."""
    block = bdlc_block(front)
    if block is None or not block.get("key"):
        sys.exit(
            "error: that task has no single bdlc block with a key, as `task` writes it, so it did not come "
            "from a business folder or has been edited. Record the status by hand with from-engineering"
        )
    key = block["key"]
    sent = os.path.join(folder, "to-engineering", key + ".json")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,80}", key) or not os.path.exists(sent):
        sys.exit(f"error: nothing was sent to engineering with the key '{key}'. See {folder}/to-engineering")
    with open(sent) as f:
        item = plain(read_json(f.read()))
    if block.get("item") != one_line(item.get("business_item", "")):
        sys.exit(
            f"error: that task's bdlc block names the item '{one_line(block.get('item', ''))}', and the key "
            f"'{key}' was sent for '{one_line(item.get('business_item', ''))}'. Nothing was recorded. Check "
            "which task this is"
        )
    return key


def cmd_status(a):
    task = find_task(a.task)
    with open(
        task, newline=None
    ) as f:  # a file written with CRLF line endings is read as it would be with LF
        text = f.read()
    m = re.match(r"---\n(?:(.*?)\n)?---[ \t]*(?:\n|\Z)", text, re.S)
    if not m:
        sys.exit(
            "error: that file has no closed front matter. It must begin with a line holding only --- and "
            "end the block with another line holding only ---"
        )
    front = m.group(1) or ""
    statuses = re.findall(r"^status:\s*(.+)$", front, re.M)
    if len(statuses) > 1:
        sys.exit("error: that task states its status more than once, so which one holds cannot be told")
    status = (statuses or [""])[0].strip().strip("'\"")
    key = sent_key(a.dir, front)
    mapped = STATUS.get(status.lower())
    note = f"read from {os.path.basename(task)} (status {status})"
    held = re.search(r"^blocked:", front, re.M) or re.search(r"^dispatchable:\s*false", front, re.M)
    if held and mapped != "shipped":
        why = waiting_reason(front)
        # A reason means the task waits on something to be cleared; with none it is held for an unstated cause.
        mapped = "waiting" if why else "stopped"
        note += f"; waiting on: {why}" if why else "; held, no reason given"
    if not mapped:
        sys.exit(f"error: status '{status}' has no mapping. Record it by hand with from-engineering")
    args = [
        sys.executable,
        TOOL,
        "from-engineering",
        a.dir,
        "--key",
        key.strip(),
        "--by",
        a.by,
        "--status",
        mapped,
        "--note",
        note,
    ]
    for k in ("estimate", "readiness", "cost"):
        if getattr(a, k) is not None:
            args += ["--" + k, str(getattr(a, k))]
    sys.exit(subprocess.run(args).returncode)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("task", help="write an AI-SDLC backlog task file from a work item sent to engineering")
    p.add_argument("dir")
    p.add_argument("--key", required=True)
    p.add_argument("--id", required=True, help="the task id to use, as issued by that repository")
    p.add_argument("--repo", help="the code repository; the file is written to its backlog/tasks folder")
    p.add_argument("--out", help="write to this folder instead")
    p.set_defaults(fn=cmd_task)
    p = sub.add_parser("status", help="read a backlog task file and record its state in the business folder")
    p.add_argument("dir")
    p.add_argument("--task", required=True)
    p.add_argument("--by", required=True, help="the listed person recording the return")
    p.add_argument("--estimate")
    p.add_argument("--readiness")
    p.add_argument("--cost", type=float)
    p.set_defaults(fn=cmd_status)
    p = sub.add_parser("audit-export", help="write the decision record as an AI-SDLC audit chain")
    p.add_argument("dir")
    p.add_argument("--out", required=True)
    p.set_defaults(fn=cmd_audit_export)
    p = sub.add_parser("audit-verify", help="check an audit chain")
    p.add_argument("file")
    p.set_defaults(fn=cmd_audit_verify)
    p = sub.add_parser(
        "audit-import", help="import a verified chain of reviewed verdicts as outside evidence"
    )
    p.add_argument("dir")
    p.add_argument("--chain", required=True, help="the audit chain file")
    p.add_argument("--seat", required=True)
    p.add_argument("--category", required=True)
    p.add_argument("--by", required=True, help="the listed person importing it")
    p.add_argument(
        "--map", help="a JSON file from the chain's verdict words to accepted, minor_edit or rejected"
    )
    p.add_argument(
        "--map-reason",
        metavar="REASON",
        help="why the map reads as accepted or minor edit a word the built-in table does not; recorded",
    )
    p.set_defaults(fn=cmd_audit_import)
    a = ap.parse_args()
    if a.cmd == "task" and not (a.repo or a.out):
        ap.error("give --repo or --out")
    try:
        a.fn(a)
    except (KeyError, TypeError, AttributeError, ValueError, IndexError, OSError) as e:
        if os.environ.get("BDLC_DEBUG"):
            raise
        sys.exit(
            f"error: `{a.cmd}` could not finish: a file is missing or not in the form expected "
            f"({type(e).__name__}: {e}). BDLC_DEBUG=1 shows the full trace"
        )


if __name__ == "__main__":
    main()
