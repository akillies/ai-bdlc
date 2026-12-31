# SPDX-License-Identifier: Apache-2.0
"""The decision record: an append-only, hash-chained file. Everything the kit decides is written here,
and most of what it knows is read back from here."""

import datetime as dt
import glob
import hashlib
import json
import os
import secrets
import tempfile

from .base import AS_OF, KIT, SIGNING, clean, declared_actor, fail, load, locked, now, person, ts
from .extend import LAYERS, with_need
from .screen import unwritable
from .seal import (
    ENVELOPE,
    ERASED,
    FORM,
    KEPT,
    KEPT_2,
    SALT_OF,
    blank_field,
    entry_hash,
    form_of,
    holds_text,
    holds_text_2,
)


def record_path(d):
    return os.path.join(d, "record", "decisions.jsonl")


def read_record(d):
    held = AS_OF.get()
    if held and d == held.dir:  # a replay: the record as it stood when the request was made
        return held.record
    p = record_path(d)
    if not os.path.lexists(p):
        return []
    with opened(p, os.O_RDONLY) as f:
        return parse_lines(f)


def opened(path, flags):
    """The record file itself and never a link put in its place."""
    try:
        return os.fdopen(
            os.open(path, flags | getattr(os, "O_NOFOLLOW", 0), 0o644), "r+" if flags & os.O_RDWR else "r"
        )
    except OSError:
        fail(
            "the decision record cannot be opened as an ordinary file (it may have been replaced by a link). "
            "A person must look at record/decisions.jsonl before work goes on"
        )


def replaced(path, text):
    """Write a file whole, through a new file of its own beside it, so a half-written copy or a link
    left at a name someone could guess is never what gets put in place."""
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path) or ".", prefix=".tmp-")
    with os.fdopen(fd, "w") as out:
        out.write(text)
        out.flush()
        os.fsync(out.fileno())
    os.replace(tmp, path)


def parse_lines(f):
    """A line cut short by a crash or a full disk is reported in one sentence, and never read past."""
    out = []
    for n, line in enumerate(f, 1):
        if not line.strip():
            continue
        try:
            out.append(json.loads(line))
        except (ValueError, RecursionError):
            fail(
                f"the decision record has a damaged line ({n}). Nothing is decided on a damaged record. "
                "A person must look at record/decisions.jsonl before work goes on"
            )
    return out


def business_id(d):
    """What tells one business folder from another: the start of the hash of the first entry in its
    record. Every folder that was started with `init` has one, it never changes, and a copy of the
    whole folder keeps it. Empty where there is no record to read."""
    p = record_path(d)
    if not os.path.lexists(p):
        return ""
    with opened(p, os.O_RDONLY) as f:
        for line in f:
            if line.strip():
                try:
                    return str(json.loads(line).get("hash") or "")[:16]
                except (ValueError, AttributeError, RecursionError):
                    return ""
    return ""


def from_elsewhere(d, doc):
    """The cases of an evaluation set that state they were collected in another business. A case with
    no origin of its own has the set's. A set or a case that states no origin, as every one written by
    an earlier kit, is taken as this business's own."""
    here = business_id(d)
    if not here or not isinstance(doc, dict):
        return []
    of_set = doc.get("business")
    return [
        c
        for c in doc.get("cases") or []
        if isinstance(c, dict) and (c.get("business") or of_set or here) != here
    ]


_RECORD_TYPES = None


def record_types(seat_text=False):
    """Every kind of entry the record may hold: the core's, and each layer's. With `seat_text`, the
    kinds that carry what a seat wrote."""
    global _RECORD_TYPES
    if _RECORD_TYPES is None:
        stated = load(os.path.join(KIT, "schemas", "record-types.json"))
        _RECORD_TYPES = dict(stated["types"]), set(stated["carries_seat_text"])
        for m in LAYERS:
            _RECORD_TYPES[0].update(getattr(m, "RECORD_TYPES", {}))
            _RECORD_TYPES[1].update(getattr(m, "SEAT_TEXT_TYPES", ()))
    return _RECORD_TYPES[1 if seat_text else 0]


def file_hash(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def unchanged_since(d, path, type_, doc=None):
    """True when the file is as it was when a person last signed it: its hash is the one that
    signature recorded. A signature binds what was signed and nothing written into the file later."""
    last = [e for e in read_record(d) if e["type"] == type_ and (doc is None or e.get("doc") == doc)]
    return bool(last) and os.path.exists(path) and last[-1].get("file_hash") == file_hash(path)


# The field the record itself writes to say who made an entry. A caller cannot set it.
ACTOR_MARK = "seat_actor"


def actor_mark(fields):
    """Who made an entry, as far as the process writing it can tell: True when it runs as the seat the
    entry is about (BDLC_ACTOR=seat:<that seat>, as the seat's MCP server sets it), False when it runs
    as some other seat, None when no seat actor is set, which is a person's command or a hand-made
    entry. The mark is a boolean, so an erasure never removes it and no form of the record changes.
    It says what the process stated: a person who sets BDLC_ACTOR by hand is marked as the seat."""
    actor = declared_actor()
    if not actor.startswith("seat:"):
        return None
    return fields.get("seat") == actor[5:]


def by_the_seat(e):
    """True when an entry was written under the actor of the seat it names. An entry written before the
    record kept this mark has none, and is read as made by hand."""
    return e.get(ACTOR_MARK) is True


def made(rec, type_, fields):
    """The next entry for this record, hashed and chained to the last one."""
    stamp = now().isoformat()
    if rec and stamp < rec[-1]["ts"]:
        stamp = rec[-1]["ts"]  # the clock stepped back; the record never does
    e = {"id": f"r{len(rec) + 1:06d}", "ts": stamp, "type": type_}
    e.update({k: v for k, v in fields.items() if v is not None})
    mark = actor_mark(fields)
    if mark is not None:
        e[ACTOR_MARK] = mark
    e["prev"] = rec[-1]["hash"] if rec else ""
    e["salts"] = {k: secrets.token_hex(16) for k in e if k not in ENVELOPE}
    if SIGNING:  # the command was admitted on a person's signature, and each entry it writes carries one
        SIGNING["sign"](rec, e)
    e["v"] = FORM
    try:
        e["hash"] = entry_hash(e)
        return e, json.dumps(e, sort_keys=True, allow_nan=False) + "\n"
    except ValueError:
        fail("a figure in that entry is not a finite number, so it is not recorded")


def move_anchor(rec):
    anchor = os.environ.get("BDLC_ANCHOR")
    if anchor:  # the head of the chain, kept where a seat cannot write
        replaced(anchor, f"{len(rec)} {rec[-1]['hash']}\n")


def history_path(d, rel):
    """Where a superseded version of a document is kept. An evaluation set's earlier versions hold
    held-back cases, so they stay inside the folder that is closed to seats (spec §7)."""
    folder, name = os.path.split(rel)
    if folder == "evaluations":
        return os.path.join(d, "evaluations", ".history", name)
    return os.path.join(d, "history", rel)


def superseded(d, path, rel):
    """Move the version in place to history, never deleting it. Returns its hash, or None."""
    if not os.path.exists(path):
        return None
    old_hash, kept = file_hash(path), history_path(d, rel)
    n = len(glob.glob(kept + ".v*")) + 1
    os.makedirs(os.path.dirname(kept), exist_ok=True)
    os.replace(path, f"{kept}.v{n}")
    return old_hash


def approved_version(d, path, rel, doc):
    """The document as a person last approved it, and whether that is the file in place. When the file
    has been changed since, the approved version is found among the superseded ones by the hash the
    approval recorded. Returns (None, False) when no approved version can be found."""
    signed = [e for e in read_record(d) if e["type"] == "document_approved" and e.get("doc") == doc]
    if not signed:
        return None, False
    want = signed[-1].get("file_hash")
    if os.path.exists(path) and file_hash(path) == want:
        return load(path), True
    for p in sorted(glob.glob(history_path(d, rel) + ".v*"), key=os.path.getmtime, reverse=True):
        if file_hash(p) == want:
            return load(p), False
    return None, False


def feature_of(type_, fields):
    """What an entry holds that an earlier kit would read past, as `extend.NEEDS` names it, or None."""
    held = {"promotion": ("ramp", "ramp"), "carried_out": ("supersedes", "superseded reports")}
    field, feature = held.get(type_, ("quoted", "checked quotes"))
    return feature if fields.get(field) is not None else None


def state_need(d, feature):
    """Have the folder's mark say which kit it needs, before anything that an earlier one misreads is in it."""
    needed = with_need(d, feature) if feature else None
    if needed:
        replaced(os.path.join(d, "bdlc.json"), json.dumps(needed, indent=2) + "\n")


def append(d, type_, **fields):
    """Append one entry. Each entry carries the hash of the one before it,
    so an edit or deletion anywhere in the file is detectable (spec §9)."""
    return append_many(d, type_, [fields])[0]


def append_many(d, type_, many):
    """Append one entry of this type for each set of fields in `many`, reading the record once, so a
    long list costs no more than the record's length. Each entry is chained to the one before it."""
    if AS_OF.get():
        fail("nothing is written to a record while past decisions are replayed")
    if type_ not in record_types():
        fail(
            f"'{type_}' is not a declared kind of record entry. Declare it in "
            "schemas/record-types.json, or in the layer's RECORD_TYPES"
        )
    for fields in many:
        taken = (set(ENVELOPE) | {ACTOR_MARK}) & set(fields)
        if taken:  # the record sets these itself; a caller's value would be lost without a word
            raise TypeError(f"a record entry cannot set {', '.join(sorted(taken))}")
        held = unwritable(d, type_, fields, record_types(seat_text=True))
        if held:  # the one screen every entry passes, whichever command wrote it
            fail("nothing is written to the record: " + held)
    os.makedirs(os.path.dirname(record_path(d)), exist_ok=True)
    out = []
    with locked(d), opened(record_path(d), os.O_RDWR | os.O_CREAT | os.O_APPEND) as f:
        rec = parse_lines(f)
        held = anchor_gap(rec)
        if held:  # a write must never re-anchor a record that no longer matches its anchor
            fail("nothing is written: " + held + ". A person must look at the record before work goes on")
        lines = []
        for fields in many:
            e, line = made(rec, type_, fields)
            lines.append(line)
            rec.append(e)
            out.append(e)
        for feature in dict.fromkeys(feature_of(type_, fields) for fields in many):
            state_need(d, feature)
        size = os.fstat(f.fileno()).st_size
        try:
            left = "".join(lines).encode()
            while left:
                left = left[os.write(f.fileno(), left) :]
            os.fsync(f.fileno())  # on disk before the anchor moves
            if out:
                move_anchor(rec)
        except BaseException:  # a full disk, or an anchor that cannot be written: no part of a line stays
            os.ftruncate(f.fileno(), size)
            raise
    return out


def anchor_gap(rec, checking=False):
    """Why the record in hand does not match its anchor, or None. Checked before every write, so that
    entries removed or rewritten cannot be covered by the next entry moving the anchor (spec §9)."""
    anchor = os.environ.get("BDLC_ANCHOR")
    if not anchor:
        return None
    if not os.path.exists(anchor):
        return None if not rec and not checking else "the anchor file is missing"
    with open(anchor) as h:
        parts = h.read().split()
    if len(parts) != 2 or not parts[0].isdigit():
        return "the anchor file is unreadable"
    if int(parts[0]) != len(rec) or parts[1] != (rec[-1]["hash"] if rec else ""):
        return "the record does not match its anchor: entries were removed or rewritten"
    return None


def verify_chain(d):
    held = AS_OF.get()
    if held and d == held.dir:  # `replay` checks the whole record, in its own folder, before it begins
        return True, "the record was checked before the replay began"
    prev, last, rec, form = "", "", read_record(d), 1
    blanked, accounted = {}, {}
    for i, e in enumerate(rec):
        if e.get("prev", "") != prev or entry_hash(e) != e.get("hash"):
            return False, f"entry {i + 1} ({e.get('id')}) does not match the chain"
        if e.get("id") != f"r{i + 1:06d}" or e["ts"] < last:
            return False, f"entry {i + 1} is out of order"
        if form_of(e) < form:
            return False, f"entry {i + 1} ({e['id']}) is written in a form the record had already left"
        prev, last, form = e["hash"], e["ts"], form_of(e)
        if e.get("erased"):
            blanked[e["id"]] = set(e["erased"])
        if e["type"] == "erased" and isinstance(e.get("fields"), list):
            accounted.setdefault(e.get("ref"), set()).update(e["fields"])
    for ref, keys in blanked.items():
        if keys - accounted.get(ref, set()):
            return False, f"text is missing from {ref} and the record does not say who removed it"
    held = anchor_gap(rec, checking=True)
    if held:
        return False, held
    if os.environ.get("BDLC_ANCHOR"):
        return True, "record intact and matches its anchor"
    return (
        True,
        "record chain is consistent (no anchor set: removal of the latest entries would not be detected)",
    )


def of(rec, type_, seat=None, category=None, since=None):
    out = []
    for e in rec:
        if e["type"] != type_:
            continue
        if seat and e.get("seat") != seat:
            continue
        if category and e.get("category") != category:
            continue
        if since and ts(e["ts"]) < since:
            continue
        out.append(e)
    return out


def recorded_levels(rec):
    """Levels come from the record: a seat is registered at 0 or 1 and moves only
    by a promotion or a demotion entry. The seat file is a copy."""
    lv = {}
    for e in rec:
        if e["type"] == "seat_registered":
            for c, v in e["levels"].items():
                lv[(e["seat"], c)] = v
        elif e["type"] == "promotion":
            lv[(e["seat"], e["category"])] = e["to_level"]
        elif e["type"] == "demotion":
            for ch in e.get("changes", []):
                lv[(e["seat"], ch["category"])] = ch["to"]
    return lv


def is_level(x):
    """Whether a value is a level: a whole number from 0 to 3, and no truth value, fraction or text."""
    return type(x) is int and 0 <= x <= 3


def above_record(levels, seat):
    """Where a seat file gives the seat something the record does not hold, as {category: (the file's, the
    record's)}. `levels` is `recorded_levels`. A level above the record's, and a value that is no level in either,
    are treated alike: nothing is judged on them until a person puts them right. A category the record does not
    hold at all is left to `register`."""
    out = {}
    for c, cat in seat["categories"].items():
        held, said = levels.get((seat["id"], c)), cat.get("level")
        if held is not None and (not is_level(held) or not is_level(said) or said > held):
            out[c] = (said, held)
    return out


def levels_of(rec, seat):
    """The level the record holds for the seat in each category of its file, and 0 where it holds none, or a
    value that is no level. What is shown or counted as a seat's level is this and never the file's figure."""
    held = recorded_levels(rec)
    got = {c: held.get((seat["id"], c)) for c in seat["categories"]}
    return {c: n if is_level(n) else 0 for c, n in got.items()}


def repair_level(d, seat, above):
    """What a person is told where the seat file and the record need `restore-level`, with that command."""

    def told(x):
        if x is None:
            return "no level"
        return f"level {x}" if is_level(x) else f"{clean(json.dumps(x), 20)}, which is no level,"

    what = ", ".join(
        f"{told(said)} in '{clean(c, 80)}' where the record holds {told(held).rstrip(',')}"
        for c, (said, held) in above.items()
    )
    return (
        f"seats/{seat['id']}.json says {what}. The gate refuses this seat's requests, and it is not demoted from a "
        "level it was never given. A listed person puts it right with "
        f"`restore-level {d} --seat {seat['id']} --by NAME`, then runs this again"
    )


def stopped_seats(rec):
    """Which seats are stopped, read from the record. A seat file says the same, as a copy: changing
    the copy does not start a seat that a person, or the gate, stopped."""
    out = set()
    for e in rec:
        if e["type"] == "stop" and e.get("seat"):
            out.add(e["seat"])
        elif e["type"] == "resume" and e.get("seat"):
            out.discard(e["seat"])
        elif e["type"] == "person_removed":
            out.update(e.get("seats_stopped") or [])
    return out


LIMITS = ("tokens_per_run", "tokens_per_day", "tokens_per_week", "spend_per_week")


def recorded_limits(rec, seat):
    """A seat's budgets as the record has them: those it was registered with, and each lever moved
    since. None for a seat registered before budgets were recorded, which is then held to its file."""
    out = None
    for e in rec:
        if e.get("seat") != seat:
            continue
        if e["type"] == "seat_registered" and out is None and isinstance(e.get("limits"), dict):
            out = dict(e["limits"])
        elif e["type"] == "lever" and e.get("lever") in LIMITS and out is not None:
            out[e["lever"]] = e.get("new")
    return out


def level_since(rec, seat, category):
    """When the seat reached its current level in this category, and any cooldown,
    read from the record and not from the seat file."""
    since, cooldown = None, None
    for e in rec:
        if e["type"] == "seat_registered" and e["seat"] == seat and category in e["levels"]:
            since = e["ts"]
        elif e["type"] == "promotion" and e["seat"] == seat and e["category"] == category:
            since, cooldown = e["ts"], None
        elif e["type"] == "demotion" and e["seat"] == seat and category in e.get("categories", []):
            since = e["ts"]
            days = e.get("cooldown_days") or 0
            cooldown = (ts(e["ts"]) + dt.timedelta(days=days)).isoformat() if days else None
    return since, cooldown


def pending(rec):
    """Gate entries waiting on a person, with whether a demotion has held them."""
    resolved = {e.get("ref") for e in rec if e["type"] == "review"} | {
        e.get("ref") for e in rec if e["type"] == "superseded"
    }
    out = []
    for e in rec:
        if e["type"] == "gate" and e.get("pending") and e["id"] not in resolved:
            held = any(
                x["type"] == "demotion"
                and x["seat"] == e["seat"]
                and x["ts"] >= e["ts"]
                and e["category"] in x.get("categories", [])
                for x in rec
            )
            released = any(x["type"] == "release" and x.get("ref") == e["id"] for x in rec)
            out.append({**e, "held": held and not released})
    return out


def cmd_anchor(a):
    """Write the head of the record to the anchor file. Use once when an anchor is
    first set for a business that already has a record."""
    person(a.dir, a.by, "set the anchor")
    path = os.environ.get("BDLC_ANCHOR")
    if not path:
        fail("set BDLC_ANCHOR to a file path the seat cannot write, then run this again")
    rec = read_record(a.dir)
    os.environ.pop("BDLC_ANCHOR")
    ok, msg = verify_chain(a.dir)
    os.environ["BDLC_ANCHOR"] = path
    if not ok or not rec:
        fail("the record is not consistent, so it is not anchored: " + msg)
    replaced(path, f"{len(rec)} {rec[-1]['hash']}\n")
    print(f"anchored {len(rec)} entries at {path}. Every later write keeps it current.")


# A signature, the statement it signs and a registered public key are never erased: without them the
# entry, and every entry signed with that key, could no longer be checked. Nor are the first and head
# hashes of an imported chain and the digests of its reviews: without them the same chain, or the same
# reviews in another chain, could be imported again. Nor is how a request reached the gate: the route, the
# tool as a person's catalogue names it, and the hash of the rule files hold nothing the seat wrote.
UNERASED = frozenset({"signed", "signature", "public_key", "first_hash", "head_hash", "review_digests"})
UNERASED |= {"route", "tool", "rules_hash"}


def request_hash(req, salt=""):
    """A digest of one request. With the entry's salt, so that the digest the record keeps cannot be
    used to check guesses at a request whose text has been erased."""
    return hashlib.sha256((salt + json.dumps(req, sort_keys=True)).encode()).hexdigest()


def edited_hash(action_hash, salt):
    """The digest a review keeps of the content a person edited an action to. It is salted, so the
    record cannot be used to check guesses at content that has since been erased."""
    if not salt:
        return action_hash  # a review written before the digest was salted
    return hashlib.sha256(f"{salt}{action_hash}".encode()).hexdigest()


def same_request(e, req):
    """True when this gate entry is for exactly this request."""
    salt = e.get("request_salt", "")
    return salt != ERASED and e.get("request_hash") == request_hash(req, salt)


def erase(d, entry_id, fields, by, reason):
    """Remove the text of one entry's fields and keep the chain whole. The entry keeps a seal of what
    was there, so `verify` still passes, and the same write adds an entry saying what was removed, by
    whom and why. Returns that entry and the names of the fields erased."""
    path = record_path(d)
    with locked(d), opened(path, os.O_RDWR) as f:
        rec = parse_lines(f)
        e = next((x for x in rec if x["id"] == entry_id), None) or fail(f"the record has no entry {entry_id}")
        form = form_of(e)
        if form == 1:
            fail(
                f"{entry_id} was written before the record could be erased from, so its text cannot be removed "
                "without rewriting the chain. Take advice on that entry; every entry written since can be erased"
            )
        if e["type"] == "gate" and any(x["id"] == entry_id for x in pending(rec)):
            fail(f"{entry_id} is still waiting on a person. Decide it first, then erase its text")
        keep = (KEPT if form == 3 else KEPT_2) | UNERASED
        kept = sorted(set(fields or ()) & (keep | set(ENVELOPE)))
        if kept:
            fail(
                f"{', '.join(kept)} cannot be erased: the record keeps who decided what. "
                "Text a seat or a person wrote can be"
            )
        missing = sorted(set(fields or ()) - set(e))
        if missing:
            fail(f"{entry_id} has no field {', '.join(missing)}")
        asked = list(fields or e)
        asked += [SALT_OF[k] for k in asked if k in SALT_OF and SALT_OF[k] in e]
        if form == 2 and "request" in asked:
            asked.append("request_hash")  # in this form an unsalted digest of the request
        todo = []
        for k in dict.fromkeys(asked):
            if k in keep or k in ENVELOPE or k not in e["salts"]:
                continue
            if holds_text(e[k], (k,)) if form == 3 else holds_text_2(e[k]):
                todo.append(k)
        if not todo:
            fail(f"{entry_id} holds no text that can be erased")
        for k in todo:
            blank_field(e, k)
        if entry_hash(e) != e["hash"]:
            fail("the entry would no longer match the chain, so nothing was erased")
        also = []
        if (
            e["type"] == "gate"
        ):  # a person's edit of this action is known by a salted digest; its salt goes too
            also = [
                x
                for x in rec
                if x["type"] == "review" and "edited_salt" in x.get("salts", {}) and x["id"] != entry_id
                if x.get("ref") == entry_id or x["id"] == e.get("approval")
            ]
        for x in also:
            blank_field(x, "edited_salt")
        whole = [json.dumps(x, sort_keys=True, allow_nan=False) + "\n" for x in rec]
        note = None
        for ref, names in [(entry_id, todo)] + [(x["id"], ["edited_salt"]) for x in also]:
            last, line = made(rec, "erased", dict(ref=ref, fields=names, by=by, reason=reason))
            rec.append(last)
            whole.append(line)
            note = note or last
        replaced(path, "".join(whole))
        move_anchor(rec)
    return note, todo, form


def cmd_erase(a):
    """Erase what one entry says in words. For a request to remove a person's details, or text that
    should never have been written into the record. Only the decider does this, and it is recorded."""
    d = a.dir
    person(d, a.by, "erase text from the record")
    decider = load(os.path.join(d, "roles", "role-map.json")).get("decider")
    if a.by != decider:
        fail(f"only the decider ({decider or 'none is named'}) erases text from the record")
    ok, msg = verify_chain(d)
    if not ok:
        fail("the record is not intact, so nothing is erased from it: " + msg)
    e, done, form = erase(d, a.entry, a.field, a.by, a.why)
    print(
        f"{e['id']}: erased {', '.join(done)} from {a.entry}. The record still verifies, and it shows "
        "that text was removed, by whom and why. Copies made before now (backups, exports, a mirror) "
        "are not changed by this"
    )
    if form == 2:
        print(
            f"{a.entry} was written in the record's earlier form, which keeps the names of its fields and "
            "every number as they were. If one of those identifies a person, take advice on that entry"
        )


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd("anchor", cmd_anchor, "start anchoring an existing record (set BDLC_ANCHOR first)")
    p.add_argument("--by", required=True)
    p = cmd("erase", cmd_erase, "remove the text of one record entry and keep the record verifiable")
    p.add_argument("--entry", required=True, help="the entry's id, for example r000042")
    p.add_argument("--field", action="append", help="a field to erase; leave out to erase all its text")
    p.add_argument("--by", required=True)
    p.add_argument("--why", required=True, help="the reason, in words that name no one")
