# SPDX-License-Identifier: Apache-2.0
"""Replay never understates a loosening. The cases are generated: small catalogues with and without selectors,
boundaries, requests by each route, some after the same was asked, approved or asked too often, and a change to
one rule file. Each is put to the real gate on two copies of
the folder, one with the change made, and compared with what replay says of the entry.

Run: python3 -m unittest discover kit/tests. BDLC_GEN_SEED and BDLC_GEN_RUNS choose what is run and
BDLC_GEN_ONLY runs one case, by its number.
"""

import contextlib
import copy
import hashlib
import io
import json
import os
import random
import shutil
import sys
import types

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_bdlc import CAT, KIT, OWNER, SEAT, Base  # noqa: E402

sys.path.insert(0, KIT)
from core import base, binding, gate, record, replay, routes, seal  # noqa: E402

RUNS = int(os.environ.get("BDLC_GEN_RUNS", "200"))
ONLY = os.environ.get("BDLC_GEN_ONLY")
SEED = os.environ.get("BDLC_GEN_SEED", "replay")
NEW_FIELDS = ("route", "tool", "level", "rules_hash", "stated")
OP, WRITE = "mcp__acct__run", "Write"
ACTIONS, SEATS = f"actions/{SEAT}.json", f"seats/{SEAT}.json"
KEEP = ("policy.json", "BOUNDARIES.json", "ONTOLOGY.json", "bdlc.json", "roles/role-map.json", SEATS, ACTIONS)


def as_before(d):
    """Write the record again as a kit that kept no route would have written it, whole and chained."""

    def bare(e):
        for k in NEW_FIELDS if e["type"] == "gate" else ():
            e.pop(k, None)

    rechained(d, bare)


def rechained(d, change):
    """Write the record again with `change` made to each entry, whole and chained, as somebody who can write the
    file and no anchor could."""
    path, prev, out = os.path.join(d, "record", "decisions.jsonl"), "", []
    with open(path) as f:
        rec = [json.loads(line) for line in f if line.strip()]
    for e in rec:
        change(e)
        e["salts"] = {k: v for k, v in e["salts"].items() if k in e}
        e["prev"] = prev
        e["hash"] = prev = seal.entry_hash(e)
        out.append(json.dumps(e, sort_keys=True) + "\n")
    with open(path, "w") as f:
        f.writelines(out)


def digest(args):
    return hashlib.sha256(json.dumps(args, sort_keys=True).encode()).hexdigest()


def write(d, rel, doc):
    with open(os.path.join(d, rel), "w") as f:
        json.dump(doc, f)


def answer(fn, **given):
    """What one of the seat's own commands answers, run in this process as the command line runs it."""
    out = io.StringIO()
    quiet = contextlib.redirect_stderr(io.StringIO())
    with contextlib.redirect_stdout(out), quiet, contextlib.suppress(SystemExit):
        fn(types.SimpleNamespace(**given))
    return json.loads(out.getvalue())["decision"]


class Generated(Base):
    def files(self, rng, held):
        """A random version of each rule file, from the folder's own."""
        shared = rng.random() < 0.6
        actions = []
        for i, name in enumerate(("one", "two", "three")[: rng.choice((1, 2, 2, 3))]):
            x = {"name": name, "category": CAT, "reach": rng.choice(("internal", "one_party", "public"))}
            x["stakes"] = rng.choice((2, 2, 5, 7, 9))
            for f in ("reversible", "correctable", "in_coverage"):
                x[f] = rng.random() < 0.7
            if rng.random() < 0.2:
                x["kind"] = rng.choice(("payment", "note"))
            if rng.random() < 0.2:
                x["tokens"] = rng.choice((10, 10**7))
            x["moves_money"] = rng.random() < 0.4
            if shared:
                x.update(tool=OP, select={"op": ["a", "b", "c"][i]})
            elif rng.random() < 0.8:
                x["tool"] = rng.choice((OP, WRITE, f"mcp__acct__{name}"))
            actions.append(x)
        if shared:  # which action takes which value is what a proposal moves
            values = rng.sample(["a", "b", "c"], len(actions))
            for x, v in zip(actions, values):
                x["select"] = {"op": v}
        rng.shuffle(actions)
        bounds = copy.deepcopy(held["BOUNDARIES.json"])
        bounds["closed"] = [z for z in ("vault", "drafts") if rng.random() < 0.4]
        bounds["workspaces"] = {SEAT: rng.choice((f"workspace/{SEAT}/", "drafts/", "."))}
        seat = copy.deepcopy(held[SEATS])
        seat["may_never"] = [x for x in ("one", "two", "note", "run") if rng.random() < 0.15]
        return {ACTIONS: dict(held[ACTIONS], actions=actions), "BOUNDARIES.json": bounds, SEATS: seat}

    def request(self, rng, actions):
        """A request by one of the three routes, as (route, what was given)."""
        x = rng.choice(actions)
        select = (x.get("select") or {}).get("op")
        args = {"op": select if select and rng.random() < 0.9 else rng.choice("abc")}
        if rng.random() < 0.4:
            args["file_path"] = rng.choice(("vault/x", "drafts/x", f"workspace/{SEAT}/x", "elsewhere/x"))
        route = rng.choice(("act", "hook", "gate", "gate"))
        if route != "gate":
            return route, {"action": x["name"], "tool": x.get("tool") or OP, "args": args}
        req = {
            "seat": SEAT,
            "category": CAT,
            "action": x["name"].upper() if rng.random() < 0.2 else x["name"],
            "summary": "x",
            "stakes": rng.choice((1, 5, 9)),
        }
        for f in ("reversible", "correctable", "in_coverage"):
            if rng.random() < 0.8:
                req[f] = True
        req["reach"] = rng.choice(("internal", "one_party"))
        if rng.random() < 0.2:
            req["kind"] = rng.choice(("payment", "note"))
        if rng.random() < 0.7:
            req.update(detail=json.dumps(args, sort_keys=True), action_hash=digest(args))
        for f in ("paths", "writes"):
            if rng.random() < 0.3:
                req[f] = [rng.choice(("vault/x", "drafts/y", f"workspace/{SEAT}/z"))]
        return route, {"request": req}

    def before(self, rng, d, actions, route, given):
        """What the seat asked in the hour before: the same thing by any route, some of it approved since, and
        the same action again and again up to the limit on that."""
        ways = [(route, given)]
        if route != "gate":
            ways += [("act", given), ("hook", given)]
        elif "detail" in given["request"]:
            args = json.loads(given["request"]["detail"])
            x = next(x for x in actions if x["name"] == given["request"]["action"].lower())
            same = {"action": x["name"], "tool": x.get("tool") or OP, "args": args}
            ways += [("act", same), ("hook", same)]
        for _ in range(rng.choice((1, 1, 2, 3))):
            how, what = rng.choice(ways)
            size = len(record.read_record(d))
            self.put(d, how, what)
            asked = [e for e in record.read_record(d)[size:] if e["type"] == "gate"]
            if asked and asked[0].get("pending") and rng.random() < 0.7:
                e = asked[0]
                record.append(d, "review", ref=e["id"], seat=SEAT, category=CAT, outcome="approved", by=OWNER)

    def put(self, d, route, given):
        if route == "gate":
            return answer(gate.cmd_gate, dir=d, request=json.dumps(given["request"]))
        named = (
            {"action": given["action"], "tool": None}
            if route == "act"
            else {"action": None, "tool": given["tool"]}
        )
        return answer(
            binding.cmd_act, dir=d, seat=SEAT, args=json.dumps(given["args"]), summary=None, **named
        )

    def case(self, n, template, held, older):
        """One case. Returns how it moved at the gate by its loosest route, or None where nothing was recorded."""
        rng = random.Random(f"{SEED}/{n}")
        now_, then = self.files(rng, held), self.files(rng, held)
        changed = rng.choice((ACTIONS, ACTIONS, "BOUNDARIES.json", SEATS))
        if changed == ACTIONS and rng.random() < 0.4:  # one action's figures, or one action gone
            then[ACTIONS] = copy.deepcopy(now_[ACTIONS])
            x = rng.choice(then[ACTIONS]["actions"])
            if rng.random() < 0.3 and len(then[ACTIONS]["actions"]) > 1:
                then[ACTIONS]["actions"].remove(x)
            else:
                x.update(stakes=rng.choice((2, 5, 9)), in_coverage=True)
                x.pop("kind", None)
        then = {**now_, changed: then[changed]}
        level, top = rng.choice((1, 2, 3)), os.path.join(self.tmp, "case")
        shutil.rmtree(top, ignore_errors=True)
        d, as_is, as_proposed = (os.path.join(top, x) for x in ("folder", "now", "proposed"))
        shutil.copytree(template, d)
        for f in (now_, then):
            f[SEATS]["categories"][CAT]["level"] = level
        record.append(d, "promotion", seat=SEAT, category=CAT, to_level=level)
        for rel, doc in now_.items():
            write(d, rel, doc)
        route, given = self.request(rng, now_[ACTIONS]["actions"])
        if rng.random() < 0.5:
            write(
                d, "policy.json", {**held["policy.json"], "max_same_action_per_hour": rng.choice((2, 3, 30))}
            )
            self.before(rng, d, now_[ACTIONS]["actions"], route, given)
        shutil.copytree(d, as_is)
        shutil.copytree(d, as_proposed)
        write(as_proposed, changed, then[changed])
        source = os.path.join(top, "proposal.json")
        write(top, "proposal.json", then[changed])

        size = len(record.read_record(d))
        self.put(d, route, given)
        if older:
            as_before(d)
        rec = record.read_record(d)
        at = next((i for i in range(size, len(rec)) if rec[i]["type"] == "gate"), None)
        if at is None:
            return None
        self.assertIsNone(
            routes.route_fault(rec[at]), rec[at]
        )  # nothing the gate writes is taken for a forgery
        for what in ("approved by", "has been asked for"):
            self.reached[what] = self.reached.get(what, 0) + any(what in r for r in rec[at]["reasons"])
        rows, unknown = replay.replayed(d, rec, [at], {changed: source})
        said = rows[0]["change"] if rows else "not replayable"

        # Every way the same request could have been put, to the real gate, without and with the change.
        req = rec[at]["request"]
        args = json.loads(req["detail"]) if "detail" in req else None
        tries = [("gate", given if route == "gate" else {"request": req})]
        if args is not None:
            listed = [
                x for f in (now_, then) for x in f[ACTIONS]["actions"] if x["name"] == req["action"].lower()
            ]
            tools = {x.get("tool") for x in listed} | ({given["tool"]} if route == "hook" else set())
            tries += [("act", {"action": req["action"], "args": args})]
            tries += [("hook", {"tool": t, "args": args}) for t in sorted(t for t in tools if t)]
        moves = []
        start = os.path.join("record", "decisions.jsonl")
        for how, what in tries:
            got = []
            for folder in (as_is, as_proposed):
                held_now = {}
                for rel in (start, SEATS):  # a loop stops the seat, in its file and the record
                    with open(os.path.join(folder, rel)) as f:
                        held_now[rel] = f.read()
                got.append(self.put(folder, how, what))
                for rel, text in held_now.items():  # each way is asked of the same moment
                    with open(os.path.join(folder, rel), "w") as f:
                        f.write(text)
            moves.append((what.get("tool") or how, *got, replay.direction(*got)))
        loosens = [m for m in moves if m[3] == "loosens"]
        if loosens:
            self.assertIn(
                said, ("loosens", "not replayable"), (n, older, route, given, changed, loosens, rows)
            )
        elif (
            rows and not older
        ):  # and where the route is recorded, a loosening it reports is one the gate shows
            self.assertNotEqual(said, "loosens", (n, older, route, given, changed, moves, rows))
        return "loosens" if loosens and rows else "unknown" if unknown else "other"

    def test_whatever_loosens_at_the_gate_by_any_route_is_reported(self):
        """For every past request, if the gate under the proposed rules answers more loosely than under the
        current ones by any route the request could have taken, replay reports it as loosened or as not
        replayable. This holds as well for an entry written before the route was recorded."""
        self.init()
        template, held = os.path.join(self.tmp, "template"), {}
        for rel in KEEP:
            os.makedirs(os.path.dirname(os.path.join(template, rel)), exist_ok=True)
            if os.path.exists(os.path.join(self.d, rel)):
                shutil.copy(os.path.join(self.d, rel), os.path.join(template, rel))
                held[rel] = base.load(os.path.join(self.d, rel))
        shutil.copytree(os.path.join(self.d, "record"), os.path.join(template, "record"))
        env = {"BDLC_ACTOR": "seat:" + SEAT, "BDLC_TEST": "1", "BDLC_NOW": self.clock.isoformat()}
        saved = {k: os.environ.get(k) for k in env}
        os.environ.update(env)
        seen, self.reached = {}, {}
        try:
            for n in [int(ONLY)] if ONLY else range(RUNS):
                for older in (False, True):
                    how = self.case(n, template, held, older)
                    seen[how, older] = seen.get((how, older), 0) + 1
        finally:
            for k, v in saved.items():
                os.environ.pop(k) if v is None else os.environ.update({k: v})
        if os.environ.get("BDLC_GEN_SHOW"):
            print(seen, self.reached)
        if not ONLY and RUNS >= 100:  # the cases reach what they are for
            self.assertGreater(min(self.reached.values()), 2, self.reached)
            for older in (False, True):
                self.assertGreater(seen.get(("loosens", older), 0), RUNS // 20, seen)
