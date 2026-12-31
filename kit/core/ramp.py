# SPDX-License-Identifier: Apache-2.0
"""The ramp after a promotion: for a set number of days, only a share of a seat's requests in the category
are judged at its new level, and the rest at the level it left.

The terms come from `ramp` in policy.json (`fraction`, from 0.05 to 1, and `days`, from 1 to 90). They are
stamped on the promotion entry when it is written and read from there, so an edit to policy.json after a
promotion changes no ramp in force. Terms in a form the kit cannot read are a `validate` fault and are read
as the most cautious terms (the smallest fraction for the longest period), never as no ramp. A ramp ends on
its day, at a demotion, at the next promotion, or when the decider ends it early with a recorded act
(`ramp end`), which where the folder requires signed acts counts only with a valid signature.

The draw. Each request gets a number from 0 to 1, and is judged at the new level when the number falls
below the fraction. The number is an HMAC-SHA256, under a key the seat cannot read, of the promotion's
entry id and the digest of the request as the gate judges it (the catalogue entry laid over it). The key is
a file named by BDLC_RAMP_KEY, outside the business folder, kept where only the gate's account can read it,
as the anchor is kept where a seat cannot write; `ramp key` makes one. The promotion records the key's id
(a digest of the key, from which the key cannot be found) and never the key. The same request asked twice
gets the same answer, and a request a person has approved keeps its approval at either level.

Where no key is set, the key cannot be read, it lies inside the folder, its file can be read or written by
an account other than its owner, or it is not the key whose id the promotion recorded, nothing is drawn:
every request during the ramp is judged at the earlier level, and `trust` says why.

The limit. Without the key, a seat cannot tell beforehand which of two requests lands inside the fraction,
because every field it chooses (a summary, a figure) only changes the input of a keyed hash it cannot
compute. It can still learn afterwards: each request it sends is answered, so a seat that changes its
request and asks again gets a fresh draw each time. Every such try is a request in the record, counted
against the hourly limit, and `trust` shows how many requests in the ramp were judged at the earlier level.
The key protects nothing from an account that can read it, which is why it belongs to the gate's account and
not to the seat's. Where the seat's own account runs the gate (its MCP server or its hook), the seat can
read the key and compute every draw, and the ramp then gives its full protection only where the gate runs
under an account the seat cannot use. The gate's reason line says, request by request, whether it drew, and
`trust` shows what the gate last saw. `rehearse` shows both answers and never says which one a request
draws."""

import datetime as dt
import hashlib
import hmac
import os
import re
import secrets
import shutil
import stat
import tempfile

from .base import (
    fail,
    load,
    load_seat,
    local_date,
    locked,
    now,
    person,
    policy,
    runs_as_seat,
    save,
    seat_path,
    seats,
    ts,
)
from .breaker import paused_reason
from .evidence import level_start
from .record import append, is_level, read_record, request_hash, stopped_seats, verify_chain
from .signing import unsigned_grant
from .zones import SAFE_SEAT, contained

RAMP_KEY_ENV = "BDLC_RAMP_KEY"
RAMP_CAUTIOUS = {"fraction": 0.05, "days": 90}  # how terms the kit cannot read are taken
RAMP_PREFIX = "the seat is in its ramp after promotion, and "
RAMP_LINE = "the seat is in its ramp after promotion, and this request was judged at the earlier level"
RAMP_DRAWN = (
    "the seat is in its ramp after promotion, and the gate's draw judged this request at the new level"
)


def ramp_read(value):
    """Ramp terms as (terms, read_cautiously). Anything but an object holding exactly a fraction from
    0.05 to 1 and a whole number of days from 1 to 90 is read as the most cautious terms."""
    if isinstance(value, dict) and set(value) == {"fraction", "days"}:
        f, n = value["fraction"], value["days"]
        number = isinstance(f, (int, float)) and not isinstance(f, bool)
        whole = isinstance(n, int) and not isinstance(n, bool)
        if number and 0.05 <= f <= 1 and whole and 1 <= n <= 90:
            return {"fraction": f, "days": n}, False
    return dict(RAMP_CAUTIOUS), True


def in_folder(path, d):
    """Whether a path lies in the business folder, compared without regard to letter case or Unicode form,
    since a file system may ignore both."""
    return contained(os.path.realpath(path), os.path.realpath(d), fold=True)


MAX_KEY_FILE = 1024  # bytes: a key is 64 characters, and a larger file is something else


def key_file(path):
    """The mode of the key file and its first bytes, one more than a key file may hold, or None where the
    path is not an ordinary file. It is opened without waiting, since a named pipe would hold the gate, and
    the folder's lock with it, until somebody wrote to it. A link is followed, as key stores hand files out
    by link. Windows has neither constant."""
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_NOCTTY", 0))
    try:
        mode = os.fstat(fd).st_mode
        return (mode, os.read(fd, MAX_KEY_FILE + 1)) if stat.S_ISREG(mode) else None
    finally:
        os.close(fd)


def ramp_key(d):
    """The key the draw is made with, as (key, key id, why there is none)."""
    path = os.environ.get(RAMP_KEY_ENV)
    if not path:
        return None, None, f"no ramp key is set ({RAMP_KEY_ENV})"
    if in_folder(path, d):
        return None, None, "the ramp key is inside the business folder, where a seat can read it"
    try:
        found = key_file(path)
        if found is None:
            return None, None, f"the ramp key named by {RAMP_KEY_ENV} is not an ordinary file"
        if len(found[1]) > MAX_KEY_FILE:
            return (
                None,
                None,
                f"the ramp key file is larger than {MAX_KEY_FILE} bytes, so it is not a ramp key",
            )
        mode, text = found[0], found[1].decode().strip()
    except (OSError, ValueError):  # ValueError: bytes that are not text
        return None, None, f"the ramp key named by {RAMP_KEY_ENV} cannot be read"
    if os.name != "nt" and mode & 0o077:
        return (
            None,
            None,
            (
                f"the ramp key file can be read or written by accounts other than its owner (mode {mode & 0o777:o}), "
                "so it is not used: make it readable by its owner only, with `chmod 600`"
            ),
        )
    if not re.fullmatch(r"[0-9a-f]{64}", text):
        return None, None, "the ramp key is not 64 hexadecimal characters, as `ramp key` writes it"
    key = bytes.fromhex(text)
    return key, hashlib.sha256(b"bdlc-ramp-key\n" + key).hexdigest()[:16], None


def ramp_draw(key, promotion_id, content):
    """A number from 0 up to 1 for one request in one ramp. Without the key it cannot be computed."""
    mac = hmac.new(key, f"bdlc-ramp/1\n{promotion_id}\n{content}".encode(), hashlib.sha256).digest()
    return int.from_bytes(mac[:8], "big") / 2**64


def ramp_terms(d):
    """What a promotion written now stamps on its entry, or None where policy.json states no ramp."""
    stated = policy(d)
    if "ramp" not in stated:
        return None
    terms, cautious = ramp_read(stated["ramp"])
    _, key_id, why = ramp_key(d)
    if cautious:
        print(
            "policy.json: the ramp could not be read, so the most cautious terms apply. `validate` names the fault."
        )
    if why:
        print(f"A ramp applies, and {why}, so every request in it is judged at the earlier level.")
    return {**terms, **({"key": key_id} if key_id else {}), **({"read_cautiously": True} if cautious else {})}


def record_promotion(d, seat_id, seat, **fields):
    """Write the `promotion` entry and the seat file it speaks of, or neither. The new seat file is made
    beside the old one and takes its place only once the entry is in the record, so a record that cannot
    be written leaves the seat file with its earlier content. Where the entry is written and the seat file
    then cannot be replaced, the record holds the promotion and `promote` run again finishes it."""
    path, new = os.path.realpath(seat_path(d, seat_id)), None
    try:
        try:
            fd, new = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".tmp-")
            os.close(fd)
            save(new, seat)
            shutil.copymode(path, new)
            e = append(d, "promotion", seat=seat_id, **fields)
        except OSError as err:
            fail(
                f"the promotion could not be written ({err.strerror or err}), so seats/{seat_id}.json keeps its "
                "earlier content and the level has not changed. Approvals already recorded stand. Put the cause "
                "right and run `promote` again"
            )
        try:
            os.replace(new, path)
        except OSError as err:
            fail(
                f"{e['id']} records the promotion, and seats/{seat_id}.json in {d} could not be written "
                f"({err.strerror or err}), so the gate refuses this seat's requests until it is. Put the cause right, "
                f"then finish it with `promote {d} --seat {seat_id} --category {fields['category']} --approver NAME`"
            )
        return e
    finally:
        if new and os.path.exists(new):
            os.remove(new)


def undone_since(d, rec, at, seat, category):
    """Why the promotion at `at` in the record, which the seat file did not take, may not be finished now, or
    None: a cap below its level, or a stop, a demotion or a pause recorded since that is still in force. Each is
    a reason to trust the seat with less, given by someone who saw the lower level in the file. One that was
    lifted since, by a named person or by a new promotion, blocks nothing."""
    e, cap, sid = rec[at], seat["categories"][category].get("max_level", 3), seat["id"]
    if cap < e["to_level"]:
        return f"max_level for this category is now {cap}, below the promotion's level {e['to_level']}"
    since = rec[at + 1 :]
    stops = [
        x
        for x in since
        if x["type"] == "stop" and x.get("seat") == sid or sid in (x.get("seats_stopped") or [])
    ]
    if stops and sid in stopped_seats(rec):
        return f"the seat was stopped after it ({stops[-1]['id']}) and has not been resumed"
    for i, x in enumerate(since):
        if x["type"] == "demotion" and x.get("seat") == sid:
            raised = {y["category"] for y in since[i:] if y["type"] == "promotion" and y.get("seat") == sid}
            if not x.get("categories") or not raised.issuperset(x["categories"]):
                return f"the seat was demoted after it ({x['id']}) and has not been promoted again there"
    told = [x for x in since if x["type"] == "carried_out" and x.get("seat") == sid]
    if told and paused_reason(rec, policy(d), seat, category):
        return f"the seat is paused after repeated failures since it ({told[-1]['id']})"
    return None


def finished_promotion(d, seat_id, category, approvers):
    """Finish a promotion the record holds and the seat file does not show, as when the disk filled between
    the two. True where there was one. The approvals are in the record, so none is asked for again, and
    nothing is recorded: the seat file is brought to what the record already says."""
    if runs_as_seat() or not SAFE_SEAT.fullmatch(seat_id):
        return False  # `promote` refuses both in its own words
    path = os.path.realpath(seat_path(d, seat_id))
    if not os.path.exists(path):
        return False
    with locked(d):
        seat, rec = load_seat(d, seat_id), read_record(d)
        at, cat = level_start(rec, seat_id, category), seat["categories"].get(category)
        e = rec[at] if at is not None else None
        if not cat or not e or e["type"] != "promotion":
            return False
        if not is_level(cat.get("level")) or not is_level(e["to_level"]) or cat["level"] != e["to_level"] - 1:
            return False
        for x in approvers:
            person(d, x, "finish a promotion")
        ok, why = verify_chain(d)
        if not ok:
            fail("the record is not intact, so no promotion is finished from it: " + why)
        undone = undone_since(d, rec, at, seat, category)
        if undone:
            fail(
                f"{e['id']} records a promotion the seat file does not show, and it is not finished now: {undone}. "
                "Once that is lifted, this command finishes it. To give the promotion up instead, bring the record "
                f"back to the file's level with `demote {d} --seat {seat_id} --category {category} --trigger TRIGGER "
                "--by NAME`, which every trigger does. The seat can then be promoted again on what it does from there"
            )
        cat.update(level=e["to_level"], since=e["ts"], count_from=e["ts"], demoted_at_set_version=None)
        fd, new = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".tmp-")
        os.close(fd)
        try:
            save(new, seat)
            shutil.copymode(path, new)
            os.replace(new, path)
        except OSError as err:
            fail(
                f"seats/{seat_id}.json in {d} still cannot be written ({err.strerror or err}). Run this again"
            )
        finally:
            if os.path.exists(new):
                os.remove(new)
    print(
        f"{e['id']}: {seat_id}/{category} is now level {e['to_level']}. The record already held this promotion, and "
        "the seat file now says so too. No new promotion was made."
    )
    return True


def _stamped(rec, seat_id, category):
    """The promotion that set the current level, its terms and when its ramp ends, or None."""
    at = level_start(rec, seat_id, category)
    e = rec[at] if at is not None else None
    if not e or e["type"] != "promotion" or "ramp" not in e:
        return None
    stamp = e["ramp"] if isinstance(e["ramp"], dict) else {}
    terms, cautious = ramp_read({k: v for k, v in stamp.items() if k in ("fraction", "days")} or e["ramp"])
    ends = ts(e["ts"]) + dt.timedelta(days=terms["days"])
    early, unsigned = None, None
    for x in rec[at + 1 :]:
        if x["type"] == "ramp_ended" and x.get("ref") == e["id"]:
            if unsigned_grant(rec, {x["id"]}):
                unsigned = x["id"]  # typed into the record: the ramp goes on
            else:
                early = early or x
    cautious = cautious or stamp.get("read_cautiously") is not None
    return e, stamp, terms, cautious, ends, early, unsigned


def _ramp(d, rec, seat_id, category):
    """The ramp in force for this seat and category as (state, key), or (None, None)."""
    found = _stamped(rec, seat_id, category)
    if not found or found[5] or now() >= found[4]:
        return None, None
    e, stamp, terms, cautious, ends, _, unsigned = found
    key, key_id, why = ramp_key(d)
    if not why and not stamp.get("key"):
        why = "no ramp key was set when the seat was promoted"
    elif not why and key_id != stamp.get("key"):
        why = "the ramp key is not the one in force when the seat was promoted"
    gates = [
        x
        for x in rec
        if x["type"] == "gate"
        and x.get("seat") == seat_id
        and x.get("category") == category
        and x["id"] > e["id"]
    ]
    ramped = [x for x in gates if any(str(r).startswith(RAMP_PREFIX) for r in x.get("reasons") or [])]
    state = {
        "gate_last_saw": gate_saw(ramped[-1] if ramped else None),
        "promotion": e["id"],
        "from_level": e["to_level"] - 1,
        "to_level": e["to_level"],
        "fraction": terms["fraction"],
        "days": terms["days"],
        "ends": ends.isoformat(),
        "ends_on": local_date(ends.isoformat()).isoformat(),
        "read_cautiously": cautious,
        "drawn": why is None,
        "why": why,
        "unsigned_end": unsigned,
        "requests": len(gates),
        "judged_earlier": sum(
            1 for x in gates if any(str(r).startswith(RAMP_LINE) for r in x.get("reasons") or [])
        ),
    }
    return state, (key if why is None else None)


def gate_saw(g):
    """What the gate itself had at its last request in the ramp: the entry, whether it drew, and why not.
    The gate runs in its own environment, which may hold another key than the shell `trust` runs in."""
    if g is None:
        return None
    lines = [str(r) for r in g.get("reasons") or []]
    drew = any(r.startswith(RAMP_DRAWN) for r in lines)
    line = next((r for r in lines if r.startswith(RAMP_LINE)), "")
    why = None if drew else (line[len(RAMP_LINE) :].strip()[1:-1] or None)
    return {"entry": g["id"], "drew": drew or (line == RAMP_LINE), "why": why}


def ramp_state(d, rec, seat_id, category):
    """The ramp in force for this seat and category, for `trust`, `rehearse` and the desk, or None."""
    return _ramp(d, rec, seat_id, category)[0]


def ramp_judged(d, req, admitted, rehearsing):
    """For the gate: the level this request is judged at, and the reason line when it is the earlier one.
    A rehearsal names its own level, so the ramp leaves it alone."""
    seat, rec, level = admitted
    if rehearsing:
        return admitted, []
    state, key = _ramp(d, rec, seat["id"], req["category"])
    if state is None or state["to_level"] != level:
        return admitted, []
    if key is not None and ramp_draw(key, state["promotion"], request_hash(req)) < state["fraction"]:
        return admitted, [RAMP_DRAWN]
    why = f" ({state['why']})" if state["why"] else ""
    return (seat, rec, state["from_level"]), [RAMP_LINE + why]


def ramp_lines(d, state):
    """What `trust` prints about a ramp in force."""
    if not state:
        return []
    lines = [
        f"Ramp after promotion {state['promotion']}: until {state['ends_on']}, about {state['fraction']:.0%} of "
        f"requests are judged at level {state['to_level']} and the rest at level {state['from_level']}. So far "
        f"{state['judged_earlier']} of {state['requests']} requests were judged at the earlier level."
    ]
    if state["why"]:
        lines.append(f"Every request is judged at level {state['from_level']} for now: {state['why']}.")
    saw = state.get("gate_last_saw")
    if saw and saw["why"]:
        lines.append(f"The gate itself, at {saw['entry']}, had no key to draw with: {saw['why']}.")
    elif saw:
        lines.append(f"The gate itself, at {saw['entry']}, drew with the key.")
    if saw and (saw["why"] is None) != (state["why"] is None):
        lines.append(
            f"This differs from what this shell finds. Give the hook, the seat's server and this shell the same "
            f"{RAMP_KEY_ENV}, as `harness` writes it."
        )
    if state["read_cautiously"]:
        lines.append(
            "The terms stated when the seat was promoted could not be read, so the most cautious apply."
        )
    if state["unsigned_end"]:
        lines.append(
            f"{state['unsigned_end']} ends this ramp without a valid signature, so it is not counted."
        )
    return lines + ["Why: " + policy(d)["reasons"]["ramp"]]


def ramp_watch(d, rec):
    """For `watch`: each ramp that reached its day since the last watch."""
    last = max((ts(e["ts"]) for e in rec if e["type"] == "watch"), default=None)
    out = []
    for s in seats(d):
        for c in s.get("categories", {}):
            found = _stamped(rec, s["id"], c)
            if not found or found[5]:
                continue
            e, ends = found[0], found[4]
            if ends <= now() and (last is None or ends > last):
                out.append(
                    f"RAMP ENDED {s['id']}/{c}: every request is now judged at level {e['to_level']} ({e['id']})"
                )
    return out


def cmd_ramp(a):
    d = a.dir
    if a.action == "key":
        person(d, a.by, "make the ramp key")
        path = os.environ.get(RAMP_KEY_ENV) or fail(
            f"set {RAMP_KEY_ENV} to a file outside the business folder that the seats' account cannot read, "
            "then run this again"
        )
        if in_folder(path, d):
            fail("the ramp key must be kept outside the business folder, where no seat can read it")
        if os.path.lexists(path):
            fail(
                "a ramp key is already there. It is kept, since a new key would change the draw of every ramp"
            )
        parent = os.path.dirname(os.path.abspath(path))
        if not os.path.isdir(parent):
            fail(
                f"the folder {parent} does not exist, so no ramp key was written. Make that folder, where the "
                f"seats' account cannot read, or set {RAMP_KEY_ENV} to a file in one that exists, and run this again"
            )
        try:
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except OSError as err:
            fail(
                f"the ramp key could not be written in {parent} ({err.strerror}). Let this account write there, "
                f"or set {RAMP_KEY_ENV} to a file elsewhere, and run this again"
            )
        with os.fdopen(fd, "w") as f:
            f.write(secrets.token_hex(32) + "\n")
        print(f"A ramp key was written to {path}, readable by this account only. Its id is {ramp_key(d)[1]}.")
        return
    person(d, a.by, "end a ramp early")
    if not a.seat or not a.category or not a.reason:
        fail("give --seat, --category and --reason")
    if not os.path.exists(seat_path(d, a.seat)):
        fail("no such seat. Check the name against `roster`")
    decider = load(os.path.join(d, "roles", "role-map.json")).get("decider")
    allowed = decider or load_seat(d, a.seat)["accountable_person"]
    if a.by != allowed:
        fail(f"ending a ramp early is for {allowed}, who decides for this business")
    state = ramp_state(d, read_record(d), a.seat, a.category)
    if not state:
        fail("no ramp is in force for this seat and category, so there is nothing to end")
    e = append(
        d,
        "ramp_ended",
        seat=a.seat,
        category=a.category,
        ref=state["promotion"],
        to_level=state["to_level"],
        by=a.by,
        reason=a.reason,
    )
    print(
        f"{e['id']}: the ramp has ended. Every request of {a.seat}/{a.category} is judged at level {e['to_level']}."
    )


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd("ramp", cmd_ramp, "the ramp after a promotion: make its key, or end it early with a reason")
    p.add_argument("action", choices=["key", "end"])
    for f in ("seat", "category", "by", "reason"):
        p.add_argument("--" + f)
