# SPDX-License-Identifier: Apache-2.0
"""Replay: a preview of which past gate decisions a proposed change to the rules would have changed (spec §8).

`replay` takes a business folder and a proposed change, stated file by file (`--replace policy.json=NEW` or
`--remove BOUNDARIES.json`), and puts each past request through the gate's own decision path twice: under the
folder's files as they stand, and under them with the change made. It decides nothing itself and writes nothing
in the folder.

The clock. Each request is judged at the moment it was made. The record is read only up to that entry and the
clock is set to its time, so the seat's level, budgets, stops, queue, approvals, failures and hourly counts are
those of that moment, all of which the record holds. The rules are the two sets of files compared, since the
folder does not keep the files of that time. A seat file repeats three things the record decides (the
level, the budgets and whether the seat is stopped). Where the file agrees with the record today, the copy is
set to the record's value at that moment. Where it does not, it is left, and the gate refuses it as it would.

A request made during a ramp after a promotion is judged at both of the ramp's levels. Neither the draw nor the
recorded answer, which would show it, is given.

The routes. One request could have reached the gate in more than one way: by its action's name with `act`, as a
call to the action's tool, or put to `gate` as it stands, with the values and paths it stated. A change can leave
the answer on one of them alone and loosen it on another, as when a selector moves the same arguments to an
action with lower stakes. So each request is judged by every one of these the record holds enough for, under both
sets of rules. Where any of them loosens, the entry is reported as loosened and says by which. Otherwise the
answer shown is that of the route the entry records. The first two are built again from the catalogue and the
arguments by the function `act` uses. The last is the request as it was stated.

Earlier askings of the same request, with the approvals people gave them, are read in two ways where these rules
would have given them another form: as if the rules had held then, for those that came by the same route, and as the
record has them. A loosening by either is reported.

An entry written before the route was recorded, or whose route goes against its other fields, does not say which
of these it was. All are judged and the line says so. Where the record does not hold enough to decide a request
again, it is counted with the reason and never guessed at."""

import datetime as dt
import hashlib
import json
import os
import shutil
import tempfile
import types
import typing

from .base import (
    AS_OF,
    clean,
    fail,
    load,
    local_date,
    read_json,
    runs_as_seat,
    seat_path,
    ts,
    wrong_seat_file,
)
from .binding import act_request, as_first_asked, catalogue
from .extend import each, lacking
from .ramp import RAMP_PREFIX, ramp_state
from .record import (
    read_record,
    recorded_levels,
    recorded_limits,
    request_hash,
    same_request,
    stopped_seats,
    verify_chain,
)
from .rehearse import rehearse_one
from .routes import ACT, GATE, HOOK, RULE_FOLDERS, RULES, as_stated, route_of, rules_hash
from .selectors import naming
from .zones import SAFE_SEAT, listed_action, overlay

# From what lets a seat do most to what lets it do least. At Level 0 the only answers are the last three.
OPENNESS = ("allow", "needs_approval", "paused", "person_leads", "shadow", "person_does", "deny")
FAULTS = (KeyError, TypeError, AttributeError, ValueError, IndexError, OSError, SystemExit)
CLOCK = (
    "Each request was judged at the moment it was made: the level, budgets, stops, queue, approvals and counts "
    "are the record's at that time, and the rules are the folder's files now, without and with the change."
)
PREVIEW = (
    "This is a PREVIEW that judges each past request alone. Read what is listed as loosened as a minimum, and not as "
    "the complete effect of the change."
)
NOT_SHOWN = (
    "Each past request is judged alone. A different answer to one would have changed what followed, and that is "
    "not followed through.",
    "The rules in force at the time are not kept, so an answer under the rules now can differ from the recorded "
    "one. That is shown apart from what the proposal changes.",
    "The record does not hold requests the gate refused without an entry (a secret, contact details, the hourly "
    "limit) or that `act` or the hook refused before the gate, so a change that would now admit one is not seen.",
    "A change to levels, budgets, stops, a ramp's terms or RIGHTS.json takes effect by a recorded or signed act, "
    "so it is not judged here.",
    "A request put to `gate` directly, by a hook rule written by hand or by a seat, is judged on the values and "
    "paths it stated then. Where the record holds its arguments it is judged through the catalogue as well.",
)


HOOK_MAP = (
    "A tool call was judged as if the hook map already followed the proposed catalogue. `harness` writes that map, "
    "so run it again after the catalogue changes: until then the hook follows the old one."
)


class Way(typing.NamedTuple):
    """One way a request could have reached the gate: the route, and the tool where it is a tool call."""

    route: str
    tool: str = None
    filled: bool = True  # with no route recorded: whether values the catalogue may have filled in are kept
    # Whether earlier askings of the same thing by the same route are taken in the form these rules give it, as if
    # the rules had held then. Otherwise they stand as the record has them, as the gate would find them.
    carried: bool = False

    def told(self):
        return {
            ACT: "asked by the action's name",
            HOOK: f"asked as a call to the tool '{clean(self.tool, 120)}'",
            GATE: "put to `gate` directly, with the values and paths recorded",
        }[self.route] + ("" if self.carried else ", after the earlier requests as the record has them")


class Refused(Exception):
    """`act` would have refused the request before the gate."""


class Unknown(Exception):
    """The record does not hold enough to decide the request again. The text says why."""


def spelled(d, rel):
    """Whether each part of a path is written as the folder has it. A file system that ignores letter case
    would otherwise take `Policy.json` for `policy.json` and the change for another file's."""
    at = d
    for part in rel.split(os.sep):
        if os.path.lexists(os.path.join(at, part)) and part not in os.listdir(at):
            return False
        at = os.path.join(at, part)
    return True


def governed(d, rel):
    """The path of a file the change names, checked to be one whose content the gate reads as a rule."""
    path = os.path.normpath(rel)
    if not rel or os.path.isabs(path) or path.split(os.sep)[0] in ("..", ".", "record"):
        fail(
            f"'{clean(rel)}' is not a rule file of the business folder. Name it as policy.json or seats/ID.json"
        )
    if not spelled(d, path):
        fail(f"'{clean(rel)}' is spelled differently in the folder. Give it as the folder has it")
    if path == "RIGHTS.json":
        fail(
            "RIGHTS.json counts only once the person who decides has signed it, so the gate would take no notice "
            "of an unsigned table and a replay of it would show nothing"
        )
    folder, name = os.path.split(path)
    known = path in RULES or (folder in RULE_FOLDERS and name.endswith(".json"))
    if not known and not each("caution", d):  # a module's caution may read any file of the folder
        fail(f"the gate reads no rule from '{clean(rel)}', so a replay of a change to it would show nothing")
    return path


def stated_changes(d, replace, remove):
    """The proposed change as {path in the folder: the file that takes its place, or None when removed}."""
    out = {}
    for given in replace or []:
        rel, sep, source = given.partition("=")
        if not sep or not source:
            fail("give --replace as PATH=FILE: a file of the business folder, and the file to take its place")
        path = governed(d, rel)
        try:
            doc = load(source)
        except (OSError, ValueError) as e:
            fail(
                f"the file '{clean(source)}' cannot be read as JSON ({clean(e, 120)}), so it is not a proposal"
            )
        why = wrong_seat_file(path, doc) if path.startswith("seats" + os.sep) else None
        if why:
            fail("the proposal is not replayed: " + why)
        if path in out:
            fail(f"'{path}' is changed twice. State each file once")
        out[path] = source
    for rel in remove or []:
        path = governed(d, rel)
        if path in out:
            fail(f"'{path}' is changed twice. State each file once")
        if not os.path.lexists(os.path.join(d, path)):
            fail(f"'{path}' is not in the folder, so it cannot be removed")
        out[path] = None
    if not out:
        fail("state the proposed change with --replace PATH=FILE or --remove PATH (either may be repeated)")
    return out


def view(d, changes, out):
    """A temporary folder that reads as the business folder with the changes made. Unchanged files are links
    to the folder's own, and nothing is ever written through one. The record is left out: `judged` supplies it."""
    for rel, source in changes.items():  # first, while the view holds no link a copy could follow
        if source is not None:
            os.makedirs(os.path.dirname(os.path.join(out, rel)), exist_ok=True)
            shutil.copyfile(source, os.path.join(out, rel))

    def lay(folder):
        os.makedirs(os.path.join(out, folder), exist_ok=True)
        for name in os.listdir(os.path.join(d, folder)):
            rel = os.path.join(folder, name)
            if rel == "record" or rel in changes:
                continue
            if rel == "seats" or any(c.startswith(rel + os.sep) for c in changes):
                lay(rel)
            else:
                os.symlink(os.path.join(d, rel), os.path.join(out, rel))

    lay("")
    return out


class Rules:
    """One set of rules: the folder as it stands, or as it would be."""

    def __init__(self, d, changes, out, rec):
        self.home, self.rec, self.dir = d, rec, view(d, changes, out)
        self.levels, self.stopped = recorded_levels(rec), stopped_seats(rec)
        self.files, self.hashes, self.rewrote = {}, {}, False

    def hash_for(self, seat_id):
        """The hash of the rule files for a seat in the folder itself, as a gate entry records it."""
        if seat_id not in self.hashes:
            self.hashes[seat_id] = rules_hash(self.home, seat_id)
        return self.hashes[seat_id]

    def seat_then(self, seat_id, levels, past):
        """Put the seat's file in the view with the copies it keeps of the record set to that moment."""
        if not SAFE_SEAT.fullmatch(seat_id):  # the gate refuses it, and its path could lead out of the view
            return
        path = seat_path(self.dir, seat_id)
        if seat_id not in self.files:
            self.files[seat_id] = load(path) if os.path.exists(path) else None
        if self.files[seat_id] is None:
            return
        seat = json.loads(json.dumps(self.files[seat_id]))
        for c, cat in seat["categories"].items():
            key = (seat["id"], c)
            if type(cat.get("level")) is int and cat["level"] == self.levels.get(key) and key in levels:
                cat["level"] = levels[key]
        if seat.get("stopped") is True and seat["id"] in self.stopped:
            seat["stopped"] = seat["id"] in stopped_seats(past)
        now_, then = recorded_limits(self.rec, seat["id"]), recorded_limits(past, seat["id"])
        if then is not None and now_ == {k: v for k, v in seat["limits"].items() if v is not None}:
            seat["limits"] = {**dict.fromkeys(seat["limits"]), **then}
        os.unlink(path)  # removes the link or the last copy; the folder's own file stays
        with open(path, "x") as f:
            json.dump(seat, f)

    def judged(self, e, past, way):
        """The gate's answers to one past request, asked this way under these rules, as [{level, decision,
        reasons, action}]: one, or during a ramp one at each of its levels, lower first."""
        levels = recorded_levels(past)
        held = types.SimpleNamespace(dir=self.dir, home=self.home, record=past, at=ts(e["ts"]))
        token = AS_OF.set(held)
        try:
            self.seat_then(e["seat"], levels, past)
            try:
                req = overlay(self.dir, asked(self.dir, e, way))[0]
            except Refused as why:
                return [{"level": None, "decision": "deny", "reasons": [str(why)], "action": None}]
            if way.carried:
                held.record = in_this_form(past, e["request"], req, way.route)
                self.rewrote = self.rewrote or held.record is not past
            if way.route != GATE:  # as `act` does: the words a person saw, where they wait or were approved
                req = as_first_asked(self.dir, req, way.route == HOOK)
            level = levels.get((e["seat"], req.get("category")))
            ramp = ramp_state(self.dir, past, e["seat"], req["category"]) if level is not None else None
            both = ramp and ramp["to_level"] == level
            return [
                dict(rehearse_one(self.dir, req, n, hooked=way.route == HOOK), action=req.get("action"))
                for n in ([ramp["from_level"], level] if both else [level])
            ]
        finally:
            AS_OF.reset(token)


def in_this_form(past, was, req, route):
    """The record before the request, with earlier askings of the same request by the same route in the form these
    rules give it, so that an approval a person gave, or a place in the queue, is matched as it was. One that
    came by another route is left as it is: these rules would have given it another form."""
    if req == was:
        return past
    return [
        dict(x, request=req, request_hash=request_hash(req, x.get("request_salt", "")))
        if x["type"] == "gate" and same_request(x, was) and route_of(x) in (None, route)
        else x
        for x in past
    ]


def arguments(req):
    """The arguments a request holds, as (in full, arguments). They are held in full when what the record shows
    of them has the digest the request carries."""
    try:
        args = read_json(req["detail"])
    except (KeyError, TypeError, ValueError):
        return False, None
    digest = hashlib.sha256(json.dumps(args, sort_keys=True).encode()).hexdigest()
    return digest == req.get("action_hash"), args


def asked(d, e, way):
    """The request as it would be put this way under the rules in `d`."""
    if way.route == GATE:
        return as_stated(e, way.filled)

    def refuse(reason, unlisted=None):  # `act` would note an unlisted request here, and a replay does not
        raise Refused(reason)

    # A tool call is the action its arguments select, which a changed selector can alter. A request the seat
    # made by name stays that action.
    req = e["request"]
    return act_request(
        types.SimpleNamespace(
            dir=d, seat=e["seat"], action=None if way.tool else req["action"], args=json.dumps(arguments(req)[1]),
            summary=req.get("summary"), tool=way.tool,
        ),
        refuse,
    )  # fmt: skip


def before(rec, i):
    """The record as the gate read it for the entry at `i`. The gate writes that a waiting request is replaced
    after it has decided and before the entry itself, so those entries are not part of what it read."""
    while i and rec[i - 1]["type"] == "superseded" and rec[i - 1].get("seat") == rec[i]["seat"]:
        i -= 1
    return rec[:i]


def ways(d, now_, then, e):
    """The ways the request of an entry could have been put, the one it took first. Earlier askings are taken in
    the form of these rules for that one alone, or for each where the route is not known."""
    found, route = possible(d, now_, then, e), route_of(e)
    return [w._replace(carried=route is None or w.route == route) for w in found]


def possible(d, now_, then, e):
    """The ways the request of an entry could have been put, the one it took first. Raises Unknown with the
    reason where the record does not hold enough to decide it again."""
    req = e.get("request")
    if {"request", "stated"} & set(e.get("erased") or {}):
        raise Unknown("the text of the request has been erased")
    if not isinstance(req, dict) or not isinstance(req.get("category"), str) or req.get("seat") != e["seat"]:
        raise Unknown("the entry does not hold a request in a form the gate can read")
    if not os.path.exists(seat_path(d, e["seat"])):
        raise Unknown("the seat's file is no longer in the folder")
    route, action = route_of(e), req.get("action")
    old, new = (listed_action(r.dir, e["seat"], action) for r in (now_, then))
    tools = [e.get("tool"), *((x or {}).get("tool") for x in (old, new))]
    if any(naming(catalogue(r.dir, e["seat"])[0] or [], action) for r in (now_, then)):
        tools.append(action)  # a hook rule written by hand gives the tool's name as the action
    tools = [t for t in dict.fromkeys(tools) if isinstance(t, str) and t]
    direct = Way(GATE)
    if not old and not new and not tools and route != HOOK:
        return [direct]  # the catalogue holds nothing of it before or after, so no other way was open
    held, args = arguments(req)
    if not held and route is None and "action_hash" not in req:
        if old != new:
            raise Unknown(
                "it was put to `gate` directly for an action whose catalogue entry the proposal changes, and the "
                "record holds its values only after the catalogue was laid over them"
            )
        return [direct]
    if route == GATE and args is None and "action_hash" not in req:
        return [direct]  # it was put with no arguments, so there is no call or named request to judge
    if not held and (route != GATE or args is None):
        raise Unknown("the arguments of the action are not held in full")
    calls = [Way(HOOK, t) for t in tools]
    named = [Way(ACT)] if isinstance(action, str) else []
    if route == HOOK:
        return [*calls, *named, direct]
    if route is None and old != new:
        return [*named, direct, Way(GATE, filled=False), *calls]
    return [direct, *named, *calls] if route == GATE else [*named, direct, *calls]


def direction(now_, then):
    """Whether the second decision lets the seat do more than the first, or less."""
    a, b = OPENNESS.index(now_), OPENNESS.index(then)
    return "loosens" if b < a else "tightens" if b > a else "same"


def beside(now_, then):
    """The answers to one request asked one way, side by side, and the direction of the whole."""
    answers = []
    for i in range(max(len(now_), len(then))):
        a, b = now_[min(i, len(now_) - 1)], then[min(i, len(then) - 1)]
        answers.append(
            {
                "level_now": a["level"],
                "level_proposed": b["level"],
                "now": {k: a[k] for k in ("decision", "reasons")},
                "proposed": {k: b[k] for k in ("decision", "reasons")},
                "change": direction(a["decision"], b["decision"]),
            }
        )
    said = {x["change"] for x in answers}
    return {
        "answers": answers,
        "change": next((c for c in ("loosens", "tightens") if c in said), "same"),
        "now_allowed": any(
            x["proposed"]["decision"] == "allow" and x["now"]["decision"] != "allow" for x in answers
        ),
        "taken_by": next((b["action"] for b in then if b["action"]), None),
    }


def way_to_show(judged, route):
    """Which of the ways a request was judged is the one to show, from [(way, answers side by side)] with the
    way it took first. One that loosens comes before all, a plain allow and then the most open answer first.
    Otherwise it is the way it took, or where the route was not recorded, one that tightens if any does."""
    loose = [x for x in judged if x[1]["change"] == "loosens"]
    if loose:
        most = lambda x: min(OPENNESS.index(y["proposed"]["decision"]) for y in x[1]["answers"])  # noqa: E731
        return min(loose, key=lambda x: (not x[1]["now_allowed"], most(x)))
    if route is None:
        return next((x for x in judged if x[1]["change"] == "tightens"), judged[0])
    return judged[0]


def compared(e, judged, same_rules):
    """One past request with its answers, side by side, from [(way, answers now, answers as proposed)]."""
    sides = [(way, beside(a, b)) for way, a, b in judged]
    ramp = any(max(len(a), len(b)) > 1 for _, a, b in judged) or any(
        str(r).startswith(RAMP_PREFIX) for r in e.get("reasons") or []
    )
    route, asks = route_of(e), e["request"].get("action")
    way, found = way_to_show(sides, route)
    # Where the route was not recorded, the answer now that agrees with the recorded one is the likelier.
    now_ = [x["answers"][0]["now"]["decision"] for w, x in sides if w == sides[0][0] or not route]
    return {
        "id": e["id"],
        "ts": e["ts"],
        "seat": e["seat"],
        "action": asks,
        "category": e["request"]["category"],
        "route": route,
        "judged_as": way.told(),
        "other_route": way != sides[0][0],
        "in_ramp": ramp,
        "recorded": None if ramp else {"decision": e.get("decision"), "reasons": e.get("reasons") or []},
        "rules_now": e["decision"] if e.get("decision") in now_ else now_[0],
        "same_rules_as_then": same_rules,
        **found,
        "taken_by": found["taken_by"] if found["taken_by"] != asks else None,
    }


def replayed(d, rec, wanted, changes):
    """Every wanted entry judged under both sets of rules: (rows, [{id, seat, reason}] not replayable)."""
    rows, unknown = [], []
    top = os.path.realpath(tempfile.mkdtemp(prefix="bdlc-replay-"))
    try:
        now_ = Rules(d, {}, os.path.join(top, "now"), rec)
        then = Rules(d, changes, os.path.join(top, "proposed"), rec)
        if lacking(then.dir):
            fail("the proposal declares what this kit does not have: " + ", ".join(lacking(then.dir)))
        for i in wanted:
            e, side, judged = rec[i], "now", []
            try:
                past = before(rec, i)
                todo = ways(d, now_, then, e)
                while todo:
                    way = todo.pop(0)
                    now_.rewrote = then.rewrote = False
                    side = "now"
                    a = now_.judged(e, past, way)
                    side = "as proposed"
                    judged.append((way, a, then.judged(e, past, way)))
                    if now_.rewrote or then.rewrote:  # the two readings of the earlier askings can differ
                        todo.append(way._replace(carried=False))
                known = e.get("rules_hash") and e["rules_hash"] == now_.hash_for(e["seat"])
                rows.append(compared(e, judged, known))
            except Unknown as why:
                unknown.append({"id": e["id"], "seat": e.get("seat"), "reason": str(why)})
            except FAULTS as fault:
                what = f"the gate cannot read the rules {side} ({type(fault).__name__}: {clean(fault, 120)})"
                unknown.append({"id": e["id"], "seat": e.get("seat"), "reason": what})
    finally:
        shutil.rmtree(top, ignore_errors=True)
    return rows, unknown


def day(text, name):
    try:
        return dt.date.fromisoformat(text) if text else None
    except ValueError:
        fail(f"give --{name} as a date, for example 2027-01-31")


def chosen(rec, a):
    """The places in the record of the gate entries the filters ask for. Both dates are included."""
    since, until = day(a.since, "since"), day(a.until, "until")
    return [
        i
        for i, e in enumerate(rec)
        if e["type"] == "gate"
        and (not a.seat or e.get("seat") == a.seat)
        and (not a.action or not isinstance(e.get("request"), dict) or e["request"].get("action") in a.action)
        and (not since or local_date(e["ts"]) >= since)
        and (not until or local_date(e["ts"]) <= until)
    ]


def cmd_replay(a):
    d = os.path.realpath(a.dir)
    if runs_as_seat():
        fail("a replay is for the person who approves a change to the rules. A seat may not run it")
    changes = stated_changes(d, a.replace, a.remove)
    ok, why = verify_chain(d)
    if not ok:
        fail("the decision record is not intact, so nothing is replayed from it: " + why)
    rec = read_record(d)
    if a.seat and not os.path.exists(seat_path(d, a.seat)) and not any(e.get("seat") == a.seat for e in rec):
        fail("no such seat. Check the name against `roster`")
    wanted = chosen(rec, a)
    rows, unknown = replayed(d, rec, wanted, changes)
    # Only an answer to a tool call, for a seat whose catalogue is changed, rests on the map.
    called = {rec[i].get("seat") for i in wanted if route_of(rec[i]) == HOOK}
    called |= {r["seat"] for r in rows if r["other_route"] and "a call to the tool" in r["judged_as"]}
    mapped = any(os.path.join("actions", f"{s}.json") in changes for s in called)
    loose = sorted((r for r in rows if r["change"] == "loosens"), key=lambda r: not r["now_allowed"])
    tight = [r for r in rows if r["change"] == "tightens"]
    since = [r for r in rows if r["recorded"] and r["recorded"]["decision"] != r["rules_now"]]
    out = {
        "replay": True,
        "recorded": False,
        "changes": [{"file": k, "replaced_by": v, "removed": v is None} for k, v in changes.items()],
        "judged_as_of": CLOCK,
        "counts": {
            "entries": len(rows) + len(unknown),
            "replayed": len(rows),
            "loosens": len(loose),
            "now_allowed": sum(r["now_allowed"] for r in loose),
            "tightens": len(tight),
            "same": len(rows) - len(loose) - len(tight),
            "differ_from_record_now": len(since),
            "not_replayable": len(unknown),
        },
        "loosened": loose,
        "tightened": tight,
        "differ_from_record_now": since,
        "not_replayable": unknown,
        "preview": PREVIEW,
        "limits": [*NOT_SHOWN, *([HOOK_MAP] if mapped else [])],
    }
    print(json.dumps(out, indent=2) if a.json else "\n".join(told(out)))


def because(answer):
    return f"{answer['decision']}: " + clean("; ".join(map(str, answer["reasons"])), 400)


def told_row(r):
    """One past request whose answer the proposal changes, in lines."""
    label = "NOW ALLOWED" if r["now_allowed"] else r["change"].upper()
    what = clean(r["action"] or r["category"], 120)
    lines = [f"\n  {label}  {r['id']}  {r['ts']}  {r['seat']}  {what}"]
    if r["in_ramp"]:
        lines.append(
            "    recorded      not shown: the seat was in its ramp, and the answer would show the draw"
        )
    else:
        lines.append("    recorded      " + because(r["recorded"]))
    if r["route"] is None:
        lines.append("    route         not recorded, or not to be believed, so it was judged by every route")
    if r["other_route"] or r["taken_by"]:
        took = (
            f", and the proposal makes it the action '{clean(r['taken_by'], 120)}'" if r["taken_by"] else ""
        )
        lines.append(f"    judged as     {r['judged_as']}{took}")
    for x in r["answers"]:
        if r["in_ramp"]:
            lines.append(f"    at level {x['level_now']} now, {x['level_proposed']} proposed ({x['change']})")
        lines += ["    rules now     " + because(x["now"]), "    as proposed   " + because(x["proposed"])]
    return lines


def told(out):
    """The replay as a person reads it: what loosens first, then what tightens, then what is not known."""
    n = out["counts"]
    lines = [
        "REPLAY. Nothing was recorded and no file of the folder was changed. The change is not made by this."
    ]
    for c in out["changes"]:
        lines.append(
            f"  {c['file']} " + ("removed" if c["removed"] else "replaced by " + clean(c["replaced_by"]))
        )
    lines += [
        CLOCK,
        "",
        f"{n['entries']} past gate decisions: {n['replayed']} replayed, {n['not_replayable']} not replayable.",
        f"  {n['loosens']} would LOOSEN, {n['now_allowed']} of them to a plain allow",
        f"  {n['tightens']} would tighten",
        f"  {n['same']} would have the same answer",
    ]
    for title, rows in (
        ("LOOSENED. The seat could have done more. Look at these before approving:", out["loosened"]),
        ("Tightened. The seat could have done less:", out["tightened"]),
    ):
        if rows:
            lines += ["", title]
            for r in rows:
                lines += told_row(r)
    if out["differ_from_record_now"]:
        lines += [
            "",
            f"{n['differ_from_record_now']} differ from the record under the rules now, before any change:",
        ]
        for r in out["differ_from_record_now"][:10]:
            lines.append(
                f"  {r['id']}  {r['seat']}  recorded {r['recorded']['decision']}, now {r['rules_now']}"
            )
        if n["differ_from_record_now"] > 10:
            lines.append("  and more: --json lists them all")
    if out["not_replayable"]:
        lines += ["", "Not replayable, so nothing is said of how the proposal would answer them:"]
        for why in dict.fromkeys(u["reason"] for u in out["not_replayable"]):
            ids = [u["id"] for u in out["not_replayable"] if u["reason"] == why]
            more = f" and {len(ids) - 5} more" if len(ids) > 5 else ""
            lines.append(f"  {len(ids)}: {why} ({', '.join(ids[:5])}{more})")
    return lines + ["", out["preview"], "", "Limits:"] + ["  " + x for x in out["limits"]]


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd(
        "replay",
        cmd_replay,
        "preview: show past gate decisions a proposed change to the rules would have changed, recording nothing",
    )
    p.add_argument(
        "--replace",
        action="append",
        metavar="PATH=FILE",
        help="a rule file of the folder and the file proposed in its place, as policy.json=new.json (repeatable)",
    )
    p.add_argument("--remove", action="append", metavar="PATH", help="a rule file to take away (repeatable)")
    p.add_argument("--seat", help="only this seat's requests")
    p.add_argument("--action", action="append", help="only requests for this action (repeatable)")
    p.add_argument("--since", metavar="DATE", help="only requests made on this day or later")
    p.add_argument("--until", metavar="DATE", help="only requests made on this day or earlier")
    p.add_argument("--json", action="store_true")
