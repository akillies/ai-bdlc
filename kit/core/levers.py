# SPDX-License-Identifier: Apache-2.0
"""One view of the business and every control a person can move, on the command line or as a local page."""

import html
import json
import os

from .adoption import conformance
from .base import DEFAULT_POLICY, fail, load, people, person, policy, save, seat_path, seats
from .extend import core, each
from .gate import week_tokens
from .learning import lessons
from .metering import compute
from .ranking import rank
from .record import append, pending, read_record, stopped_seats

LEVERS = {  # name: (where, tighter means lower?)
    "tokens_per_run": ("seat", True),
    "tokens_per_day": ("seat", True),
    "tokens_per_week": ("seat", True),
    "spend_per_week": ("seat", True),
    "approval_cap": ("person", True),
    "max_level": ("category", True),
    "runway_band": ("priorities", None),
    "baseline": ("category", None),
    "model_version": ("seat", None),
    "runs_in": ("seat", None),
    "min_count": ("policy", False),
    "wilson_floor": ("policy", False),
    "acceptance": ("policy", False),
    "no_impact_days": ("policy", True),
}


def state(d):
    rec = read_record(d)
    pri = load(os.path.join(d, "PRIORITIES.json"))
    level, missing = conformance(d)
    roc = {r["key"]: r for r in compute(d)}
    wait, halted = pending(rec), stopped_seats(rec)
    rows = []
    for s in seats(d):
        used = week_tokens(rec, s["id"])
        r = roc.get(s["id"], {})
        rows.append(
            {
                "seat": s["id"],
                "accountable": s["accountable_person"],
                "stopped": s["stopped"] or s["id"] in halted,  # the record decides; the file is a copy
                "tier": s["model"].get("tier", ""),
                "tokens_week": used,
                "budget_week": s["limits"]["tokens_per_week"],
                "return_on_compute": r.get("return_on_compute"),
                "flag": r.get("flag", ""),
                "categories": {c: v["level"] for c, v in s["categories"].items()},
                "waiting": sum(1 for e in wait if e["seat"] == s["id"]),
            }
        )
    first, ranked, parked = rank(d)
    return {
        "conformance": level,
        "next": next((m for n in (1, 2, 3, 4) for m in missing[n]), ""),
        "scoreboard": pri["scoreboard"],
        "runway_band": pri.get("runway_band"),
        "seats": rows,
        "top": [i["title"] for i in (first + ranked)[:5]],
        "parked": len(parked),
        "lessons": sum(1 for e in lessons(rec) if not e["decided"]),
        "waiting": {p: sum(1 for e in wait if e.get("approver") == p) for p in people(d)},
    }


def cmd_levers(a):
    """One view of the whole business and every control a person can move."""
    st = state(a.dir)
    lv = "OJSP"
    if a.html:
        with open(a.html, "w") as f:
            f.write(levers_html(st))
        print(a.html)
        return
    print(f"Conformance level {st['conformance']}   next: {st['next'] or 'nothing outstanding'}")
    print(f"Scoreboard {st['scoreboard']}   runway band: {st['runway_band']}   parked: {st['parked']}")
    print("Top of the list: " + "; ".join(st["top"]))
    print(
        "Waiting on people: "
        + ", ".join(f"{k} {v}" for k, v in st["waiting"].items())
        + f"   lessons to decide: {st['lessons']}"
    )
    for fn in each("levers", a.dir):
        for line in fn(core(), a.dir):
            print(line)
    print(f"\n{'seat':<22}{'state':<9}{'tokens this week':<22}{'return':<9}levels by category")
    for r in st["seats"]:
        cats = "  ".join(f"{c}:{lv[v]}{v}" for c, v in r["categories"].items())
        print(
            f"{r['seat']:<22}{'STOPPED' if r['stopped'] else 'running':<9}"
            f"{str(r['tokens_week']) + ' / ' + str(r['budget_week']):<22}{str(r['return_on_compute']):<9}{cats}  {r['flag']}"
        )
    print("\nLevers (each change is recorded with who and why):")
    print("  set DIR tokens_per_run|tokens_per_week|spend_per_week --seat S --value N --by PERSON")
    print("  set DIR max_level --seat S --category C --value 0..3 --by PERSON    cap how far a seat can rise")
    print(
        "  set DIR approval_cap --person P --value N --by PERSON               how many approvals may wait on someone"
    )
    print("  set DIR runway_band --value emergency|lean|steady|strong --by PERSON")
    print("  set DIR min_count|acceptance|wilson_floor|no_impact_days --value N --by PERSON")
    print(
        "  stop DIR --seat S | --all --by PERSON        promote / demote / approve / to-engineering as listed in --help"
    )


def levers_html(st):
    names = ["Observer", "Junior", "Senior", "Principal"]

    def x(v):  # everything shown comes from files; none of it is trusted as markup
        return html.escape(str(v))

    st = json.loads(
        json.dumps(st),
        object_hook=lambda o: {x(k): (x(v) if isinstance(v, str) else v) for k, v in o.items()},
    )
    st["top"] = [x(t) for t in st["top"]]
    rows = ""
    for r in st["seats"]:
        pct = min(100, round(100 * r["tokens_week"] / r["budget_week"])) if r["budget_week"] else 0
        cats = "".join(f"<span class='l{v}'>{c}: {names[v]}</span>" for c, v in r["categories"].items())
        rows += (
            f"<tr><td><b>{r['seat']}</b><br><small>{r['accountable']}</small></td>"
            f"<td>{'<b class=stop>stopped</b>' if r['stopped'] else 'running'}</td>"
            f"<td><div class=bar><i style='width:{pct}%'></i></div><small>{r['tokens_week']:,} of "
            f"{r['budget_week']:,}</small></td>"
            f"<td>{r['return_on_compute'] if r['return_on_compute'] is not None else ''}<br><small>{r['flag']}</small></td>"
            f"<td>{cats}</td><td>{r['waiting']}</td></tr>"
        )
    sb = st["scoreboard"]
    return f"""<!doctype html><meta charset=utf-8><title>Levers</title><style>
body{{font:15px/1.45 system-ui,sans-serif;margin:2rem auto;max-width:1100px;padding:0 1rem;color:#1c1c1c}}
.cards{{display:flex;gap:1rem;flex-wrap:wrap}}.card{{border:1px solid #ccc;border-radius:8px;padding:.7rem 1rem;min-width:150px}}
.card b{{display:block;font-size:1.5rem}}table{{border-collapse:collapse;width:100%;margin-top:1.2rem}}
td,th{{border-bottom:1px solid #ddd;padding:.5rem;text-align:left;vertical-align:top}}small{{color:#666}}
.bar{{background:#eee;border-radius:4px;height:8px;width:160px}}.bar i{{display:block;height:8px;border-radius:4px;background:#356}}
span{{display:inline-block;border-radius:4px;padding:.1rem .45rem;margin:.1rem;font-size:.85rem;border:1px solid #bbb}}
.l0{{background:#f3f3f3}}.l1{{background:#e8eef7}}.l2{{background:#dcebdc}}.l3{{background:#f6ecc9}}.stop{{color:#a00}}
</style><h1>Levers</h1><div class=cards>
<div class=card>Conformance<b>Level {st["conformance"]}</b><small>{st["next"]}</small></div>
<div class=card>Money<b>{sb.get("money")}</b></div><div class=card>Trust<b>{sb.get("trust")}</b></div>
<div class=card>Runway band<b>{st["runway_band"]}</b></div><div class=card>Parked<b>{st["parked"]}</b></div>
<div class=card>Lessons to decide<b>{st["lessons"]}</b></div>
<div class=card>Waiting on people<b>{sum(st["waiting"].values())}</b><small>{", ".join(f"{k}: {v}" for k, v in st["waiting"].items())}</small></div></div>
<p><b>Top of the list:</b> {"; ".join(st["top"])}</p>
<table><tr><th>Seat</th><th>State</th><th>Tokens this week</th><th>Return on compute</th><th>Level by task category</th><th>Waiting</th></tr>{rows}</table>
<p><small>Read-only view written by <code>bdlc.py levers --html</code>. Change a lever with <code>bdlc.py set</code>; every change is written to the decision record.</small></p>"""


def set_on_seat(d, a):
    """A change to one seat: its baseline, the model it runs on, or where that model runs."""
    path = seat_path(d, a.seat or fail("--seat is required"))
    if not os.path.exists(path):
        fail(f"there is no seat called '{a.seat}'")
    obj = load(path)
    if a.lever == "baseline" and a.category not in obj["categories"]:
        fail(f"seat '{a.seat}' has no kind of task called '{a.category}'. Give one with --category")
    if a.lever == "baseline":  # recorded during the Observer period (spec §8)
        cm = obj["categories"][a.category or fail("--category is required")]["counter_measure"]
        old, new = cm["baseline"], float(a.value)
        cm["baseline"] = new
        if a.margin is not None:
            cm["margin"] = a.margin
    elif a.lever == "runs_in":  # where the seat's model runs, a place the boundaries declare
        rules = load(os.path.join(d, "BOUNDARIES.json")).get("inference") or {}
        if a.value not in (rules.get("places") or {}):
            fail("--value must be a place the boundaries declare under inference")
        old, new = obj["model"].get("runs_in"), a.value
        obj["model"]["runs_in"] = new
    else:  # a person confirms the model a seat now runs on; evidence must be rebuilt on it
        old, new = obj["model"]["version"], a.value
        obj["model"]["version"] = new
    save(path, obj)
    e = append(
        d,
        "lever",
        lever=a.lever,
        seat=a.seat,
        category=a.category,
        old=old,
        new=new,
        by=a.by,
        reason=a.reason,
    )
    print(f"{e['id']}: {a.lever} {old} -> {new}")


def cmd_set(a):
    """Move one lever. Tightening takes effect at once. Loosening needs a reason
    (spec §11). Only a listed person moves a lever."""
    d = a.dir
    person(d, a.by, "move a lever")
    where, lower_is_tighter = LEVERS[a.lever]
    if a.lever in ("baseline", "model_version", "runs_in"):
        set_on_seat(d, a)
        return
    if where == "priorities":
        path, obj = os.path.join(d, "PRIORITIES.json"), load(os.path.join(d, "PRIORITIES.json"))
        old, new = obj.get("runway_band"), a.value
        if new not in ("emergency", "lean", "steady", "strong"):
            fail("runway band must be emergency, lean, steady or strong")
        if not a.reason:
            fail("a change of runway band needs --reason")
        obj["runway_band"] = new
        print("The band is part of the priority list, so the list waits for its weekly review again.")
    else:
        try:
            new = float(a.value) if "." in a.value else int(a.value)
        except ValueError:
            fail("--value must be a plain number")
        if new != new or new < 0 or new == float("inf"):
            fail("--value must be a finite number, zero or more")
        if where == "seat":
            path, obj = seat_path(d, a.seat or fail("--seat is required")), None
            obj = load(path)
            old, obj["limits"][a.lever] = obj["limits"].get(a.lever), new
        elif where == "category":
            path = seat_path(d, a.seat or fail("--seat is required"))
            obj = load(path)
            cat = obj["categories"][a.category or fail("--category is required")]
            old, cat["max_level"] = cat.get("max_level", 3), new
            if cat["level"] > new:
                fail("the seat is above that level now. Demote it first")
        elif where == "person":
            path = os.path.join(d, "roles", "role-map.json")
            obj = load(path)
            who = next((p for p in obj["people"] if p["name"] == a.person), None) or fail(
                "--person must be a listed person"
            )
            old, who["approval_cap"] = who.get("approval_cap", DEFAULT_POLICY["default_approval_cap"]), new
        else:
            path = os.path.join(d, "policy.json")
            obj = load(path) if os.path.exists(path) else {}
            old, obj[a.lever] = policy(d)[a.lever], new
            if a.lever == "min_count" and new < DEFAULT_POLICY["hard_min_count"]:
                fail(f"the count cannot go below {DEFAULT_POLICY['hard_min_count']} (spec §8)")
        loosening = old is not None and ((new > old) if lower_is_tighter else (new < old))
        if loosening and not a.reason:
            fail("this loosens a limit. Give --reason")
    save(path, obj)
    e = append(
        d,
        "lever",
        lever=a.lever,
        seat=a.seat,
        category=a.category,
        person=a.person,
        old=old,
        new=new,
        by=a.by,
        reason=a.reason,
    )
    print(f"{e['id']}: {a.lever} {old} -> {new}")


def cmd_hud(a):
    """Serve the levers view on this machine, refreshed as the business changes. Read-only."""
    import http.server

    d = a.dir

    class Page(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            host = (self.headers.get("Host") or "").split(":")[0]
            if host not in ("127.0.0.1", "localhost"):  # refuse requests that arrive under another name
                self.send_error(403)
                return
            body = (
                levers_html(state(d))
                .replace("<meta charset=utf-8>", "<meta charset=utf-8><meta http-equiv=refresh content=10>")
                .encode()
            )
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    print(f"http://127.0.0.1:{a.port}  (Ctrl-C to stop)")
    http.server.HTTPServer(("127.0.0.1", a.port), Page).serve_forever()


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd("levers", cmd_levers, "one view of the business and every control a person can move")
    p.add_argument("--html", help="write the view as a self-contained page")
    p = cmd("set", cmd_set, "move one lever; recorded with who and why")
    p.add_argument("lever", choices=list(LEVERS))
    p.add_argument("--value", required=True)
    p.add_argument("--by", required=True)
    for f in ("seat", "category", "person", "reason"):
        p.add_argument("--" + f)
    p.add_argument("--margin", type=float)
    p = cmd("hud", cmd_hud, "serve the levers view locally, refreshing as things change")
    p.add_argument("--port", type=int, default=8765)
