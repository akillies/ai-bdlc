# SPDX-License-Identifier: Apache-2.0
"""The decision record: an append-only, hash-chained file. Everything the kit decides is written here,
and most of what it knows is read back from here."""

import datetime as dt
import hashlib
import json
import os
import secrets
import sys

from .base import KIT, fail, fcntl, load, now, person, ts
from .extend import LAYERS


def record_path(d):
    return os.path.join(d, "record", "decisions.jsonl")


def read_record(d):
    p = record_path(d)
    if not os.path.exists(p):
        return []
    with open(p) as f:
        return parse_lines(f)


def parse_lines(f):
    """A line cut short by a crash or a full disk is reported in one sentence, and never read past."""
    out = []
    for n, line in enumerate(f, 1):
        if not line.strip():
            continue
        try:
            out.append(json.loads(line))
        except ValueError:
            fail(
                f"the decision record has a damaged line ({n}). Nothing is decided on a damaged record. "
                "A person must look at record/decisions.jsonl before work goes on"
            )
    return out


ENVELOPE = ("id", "ts", "type", "prev", "hash", "salts", "erased")
ERASED = "[erased]"
# What an entry needs to stay an account of who decided what. `erase` never removes these.
KEPT = frozenset(
    (
        "by",
        "approver",
        "approvers",
        "seat",
        "seats",
        "category",
        "categories",
        "decision",
        "ref",
        "doc",
        "file_hash",
        "request_hash",
        "edited_action_hash",
        "role",
        "from_role",
        "to_role",
        "person",
        "deputy",
        "successor",
        "outside_person",
        "answers_to",
        "name",
        "level",
        "levels",
        "to_level",
        "changes",
        "pending",
        "approval",
        "passed",
        "status",
        "until",
        "what",
        "item",
        "lever",
        "goal",
        "experiment",
        "signal",
        "kind",
        "pack",
        "packs",
        "added",
        "from_version",
        "to_version",
        "model_version",
        "set_version",
        "attribution_key",
        "scorer",
        "outcome",
        "trigger",
        "fields",
        "missing",
        "seats_moved",
        "seats_stopped",
        "rates",
        "winner",
        "skill",
        "origin",
        "reasons",
        "stage",
        "title",
    )
)


def sealed(value, salt):
    """A value as the chain sees it: every piece of text replaced by a salted digest, and every number,
    key and shape left as it is. The text can later be erased and the digest still stands for it."""
    if isinstance(value, str):
        return "s:" + hashlib.sha256((salt + value).encode()).hexdigest()
    if isinstance(value, dict):
        return {k: sealed(v, salt) for k, v in value.items()}
    if isinstance(value, list):
        return [sealed(v, salt) for v in value]
    return value


def blanked(value):
    """The value with its text removed. Numbers, keys and shape stay, so sums and counts still hold."""
    if isinstance(value, str):
        return ERASED
    if isinstance(value, dict):
        return {k: blanked(v) for k, v in value.items()}
    if isinstance(value, list):
        return [blanked(v) for v in value]
    return value


def same_shape(value, seal):
    """True when a blanked value still has the keys, order and numbers its seal was made from."""
    if isinstance(value, str):
        return value == ERASED and isinstance(seal, str) and seal.startswith("s:")
    if isinstance(value, dict):
        return (
            isinstance(seal, dict)
            and value.keys() == seal.keys()
            and all(same_shape(v, seal[k]) for k, v in value.items())
        )
    if isinstance(value, list):
        return isinstance(seal, list) and len(value) == len(seal) and all(map(same_shape, value, seal))
    return value == seal and type(value) is type(seal)


def entry_hash(e):
    """The hash that chains an entry. An entry written with salts is hashed over its sealed form, so
    its text can be erased without the chain changing. An older entry is hashed whole."""
    if "salts" not in e:
        body = {k: v for k, v in e.items() if k != "hash"}
        return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    salts, gone = e["salts"], e.get("erased") or {}
    if not isinstance(salts, dict) or not isinstance(gone, dict):
        return ""
    seal = {}
    for k, v in e.items():
        if k in ENVELOPE:
            continue
        if k in gone:
            if k in salts or not same_shape(v, gone[k]):
                return ""  # an erased field keeps no salt, and what is left of it must match its seal
            seal[k] = gone[k]
        elif isinstance(salts.get(k), str):
            seal[k] = sealed(v, salts[k])
        else:
            return ""
    if set(gone) - set(e) or set(salts) - set(e):
        return ""
    body = {"id": e["id"], "ts": e["ts"], "type": e["type"], "prev": e.get("prev", ""), "sealed": seal}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


_RECORD_TYPES = None


def record_types():
    """Every kind of entry the record may hold: the core's, and each layer's."""
    global _RECORD_TYPES
    if _RECORD_TYPES is None:
        _RECORD_TYPES = dict(load(os.path.join(KIT, "schemas", "record-types.json"))["types"])
        for m in LAYERS:
            _RECORD_TYPES.update(getattr(m, "RECORD_TYPES", {}))
    return _RECORD_TYPES


def file_hash(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def unchanged_since(d, path, type_, doc=None):
    """True when the file is as it was when a person last signed it: its hash is the one that
    signature recorded. A signature binds what was signed and nothing written into the file later."""
    last = [e for e in read_record(d) if e["type"] == type_ and (doc is None or e.get("doc") == doc)]
    return bool(last) and os.path.exists(path) and last[-1].get("file_hash") == file_hash(path)


def append(d, type_, **fields):
    """Append one entry. Each entry carries the hash of the one before it,
    so an edit or deletion anywhere in the file is detectable (spec §9)."""
    if type_ not in record_types():
        fail(
            f"'{type_}' is not a declared kind of record entry. Declare it in "
            "schemas/record-types.json, or in the layer's RECORD_TYPES"
        )
    taken = set(ENVELOPE) & set(fields)
    if taken:  # the record sets these itself; a caller's value would be lost without a word
        raise TypeError(f"a record entry cannot set {', '.join(sorted(taken))}")
    os.makedirs(os.path.dirname(record_path(d)), exist_ok=True)
    with open(record_path(d), "a+") as f:
        if fcntl:
            fcntl.flock(f, fcntl.LOCK_EX)  # one writer at a time; released when the file closes
        f.seek(0)
        rec = parse_lines(f)
        held = anchor_gap(rec)
        if held:  # a write must never re-anchor a record that no longer matches its anchor
            fail("nothing is written: " + held + ". A person must look at the record before work goes on")
        stamp = now().isoformat()
        if rec and stamp < rec[-1]["ts"]:
            stamp = rec[-1]["ts"]  # the clock stepped back; the record never does
        e = {"id": f"r{len(rec) + 1:06d}", "ts": stamp, "type": type_}
        e.update({k: v for k, v in fields.items() if v is not None})
        e["prev"] = rec[-1]["hash"] if rec else ""
        e["salts"] = {k: secrets.token_hex(16) for k in e if k not in ENVELOPE}
        f.seek(0, 2)
        try:
            e["hash"] = entry_hash(e)
            line = json.dumps(e, sort_keys=True, allow_nan=False)
        except ValueError:
            fail("a figure in that entry is not a finite number, so it is not recorded")
        f.write(line + "\n")
        f.flush()
        os.fsync(f.fileno())  # on disk before the anchor moves
        anchor = os.environ.get("BDLC_ANCHOR")
        if anchor:  # the head of the chain, kept where a seat cannot write
            tmp = anchor + ".tmp"
            with open(tmp, "w") as h:
                h.write(f"{len(rec) + 1} {e['hash']}\n")
            os.replace(tmp, anchor)
    return e


def anchor_gap(rec):
    """Why the record in hand does not match its anchor, or None. Checked before every write, so that
    entries removed or rewritten cannot be covered by the next entry moving the anchor (spec §9)."""
    anchor = os.environ.get("BDLC_ANCHOR")
    if not anchor:
        return None
    if not os.path.exists(anchor):
        return None if not rec else "the anchor file is missing"
    with open(anchor) as h:
        parts = h.read().split()
    if len(parts) != 2 or not parts[0].isdigit():
        return "the anchor file is unreadable"
    if int(parts[0]) != len(rec) or parts[1] != (rec[-1]["hash"] if rec else ""):
        return "the record does not match its anchor: entries were removed or rewritten"
    return None


def verify_chain(d):
    prev, last, rec = "", "", read_record(d)
    for i, e in enumerate(rec):
        if e.get("prev", "") != prev or entry_hash(e) != e.get("hash"):
            return False, f"entry {i + 1} ({e.get('id')}) does not match the chain"
        if e.get("id") != f"r{i + 1:06d}" or e["ts"] < last:
            return False, f"entry {i + 1} is out of order"
        prev, last = e["hash"], e["ts"]
    anchor = os.environ.get("BDLC_ANCHOR")
    if anchor:
        if not os.path.exists(anchor):
            return False, "the anchor file is missing"
        with open(anchor) as h:
            parts = h.read().split()
        if len(parts) != 2 or not parts[0].isdigit():
            return False, "the anchor file is unreadable"
        n, head = parts
        if int(n) != len(rec) or head != prev:
            return False, "the record does not match its anchor: entries were removed or rewritten"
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


def request_hash(req):
    return hashlib.sha256(json.dumps(req, sort_keys=True).encode()).hexdigest()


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
    with open(path, "w") as h:
        h.write(f"{len(rec)} {rec[-1]['hash']}\n")
    print(f"anchored {len(rec)} entries at {path}. Every later write keeps it current.")


def holds_text(value):
    if isinstance(value, str):
        return value != ERASED
    if isinstance(value, dict):
        return any(map(holds_text, value.values()))
    return isinstance(value, list) and any(map(holds_text, value))


def erase(d, entry_id, fields=None):
    """Remove the text of one entry's fields and keep the chain whole. The entry keeps a seal of what
    was there, so `verify` still passes and anyone can see that text was erased and from where.
    Returns the names of the fields erased."""
    path = record_path(d)
    with open(path, "a+") as f:
        if fcntl:
            fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        rec = parse_lines(f)
        e = next((x for x in rec if x["id"] == entry_id), None) or fail(f"the record has no entry {entry_id}")
        if "salts" not in e:
            fail(
                f"{entry_id} was written before the record could be erased from, so its text cannot be removed "
                "without rewriting the chain. Take advice on that entry; every entry written since can be erased"
            )
        if e["type"] == "gate" and any(x["id"] == entry_id for x in pending(rec)):
            fail(f"{entry_id} is still waiting on a person. Decide it first, then erase its text")
        kept = sorted(set(fields or ()) & (KEPT | set(ENVELOPE)))
        if kept:
            fail(
                f"{', '.join(kept)} cannot be erased: the record keeps who decided what. "
                "Text a seat or a person wrote can be"
            )
        missing = sorted(set(fields or ()) - set(e))
        if missing:
            fail(f"{entry_id} has no field {', '.join(missing)}")
        todo = [k for k in (fields or e) if k not in KEPT and k not in ENVELOPE and k in e["salts"]]
        todo = [k for k in todo if holds_text(e[k])]
        if not todo:
            fail(f"{entry_id} holds no text that can be erased")
        for k in todo:
            e.setdefault("erased", {})[k] = sealed(e[k], e["salts"].pop(k))
            e[k] = blanked(e[k])
        if entry_hash(e) != e["hash"]:
            fail("the entry would no longer match the chain, so nothing was erased")
        tmp = path + ".tmp"
        with open(tmp, "w") as out:
            for x in rec:
                out.write(json.dumps(x, sort_keys=True, allow_nan=False) + "\n")
            out.flush()
            os.fsync(out.fileno())
        os.replace(tmp, path)
    return todo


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
    done = erase(d, a.entry, a.field)
    e = append(d, "erased", ref=a.entry, fields=done, by=a.by, reason=a.why)
    print(
        f"{e['id']}: erased {', '.join(done)} from {a.entry}. The record still verifies, and it shows "
        "that text was removed, by whom and why. Copies made before now (backups, exports, a mirror) "
        "are not changed by this"
    )


def cmd_verify(a):
    if not os.path.exists(record_path(a.dir)) or not read_record(a.dir):
        print(f"no record found at {record_path(a.dir)}")
        sys.exit(1)
    ok, msg = verify_chain(a.dir)
    print(msg)
    sys.exit(0 if ok else 1)


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd("anchor", cmd_anchor, "start anchoring an existing record (set BDLC_ANCHOR first)")
    p.add_argument("--by", required=True)
    cmd("verify", cmd_verify, "check the decision record has not been altered")
    p = cmd("erase", cmd_erase, "remove the text of one record entry and keep the record verifiable")
    p.add_argument("--entry", required=True, help="the entry's id, for example r000042")
    p.add_argument("--field", action="append", help="a field to erase; leave out to erase all its text")
    p.add_argument("--by", required=True)
    p.add_argument("--why", required=True, help="the reason, in words that name no one")
