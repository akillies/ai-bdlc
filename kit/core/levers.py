# SPDX-License-Identifier: Apache-2.0
"""One view of the business and every control a person can move, on the command line or as a local page."""

import html
import json
import os

from .adoption import conformance
from .base import DEFAULT_POLICY, fail, load, people, person, policy, save, seat_file, seat_path, seats
from .extend import core, each
from .freshness import reason_key
from .gate import week_tokens
from .learning import lessons
from .metering import compute
from .ranking import rank
from .record import append, is_level, levels_of, pending, read_record, stopped_seats
from .switches import seat_is_stopped, switch_word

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
    "cooldown_days_level0": ("policy", False),
    "cooldown_days_one_level": ("policy", False),
    "min_days_at_level_0": ("policy", False),
    "min_days_at_level_1": ("policy", False),
    "min_days_at_level_2": ("policy", False),
    "stated_evidence": ("policy", None),
}

TIME_LEVERS = tuple(k for k in LEVERS if k.startswith(("cooldown_days", "min_days_at_level")))

# Figures a promotion is decided on. Lowering one is the decider's to do, where the role map names one.
PROMOTION_FIGURES = ("min_count", "wilson_floor", "acceptance")

# What each figure a lever sets may be, as (least, most, whole number). A figure outside its range is
# refused: policy() would apply the specification's figure in its place, and the lever would look moved
# and change nothing. A business may be stricter than the specification and never looser (spec §8).
RANGES = {
    "min_count": (DEFAULT_POLICY["min_count"], None, True),
    "wilson_floor": (DEFAULT_POLICY["wilson_floor"], 1, False),
    "acceptance": (DEFAULT_POLICY["acceptance"], 1, False),
    "no_impact_days": (0, None, True),
    "cooldown_days_level0": (DEFAULT_POLICY["cooldown_days_level0"], None, True),
    "cooldown_days_one_level": (DEFAULT_POLICY["cooldown_days_one_level"], None, True),
    **{f"min_days_at_level_{n}": (DEFAULT_POLICY["min_days_at_level"][str(n)], None, True) for n in range(3)},
    "max_level": (0, 3, True),
    "approval_cap": (0, None, True),
    "tokens_per_run": (0, None, True),
    "tokens_per_day": (0, None, True),
    "tokens_per_week": (0, None, True),
    "spend_per_week": (0, None, False),
}


def in_range(lever, new):
    """Refuse a figure this lever cannot take, saying what it can."""
    least, most, whole = RANGES[lever]
    if (whole and new != int(new)) or new < least or (most is not None and new > most):
        kind = "a whole number" if whole else "a number"
        span = f"from {least} to {most}" if most is not None else f"of {least} or more"
        why = (
            " The specification's figure is the least a business may set (spec §8)."
            if lever in PROMOTION_FIGURES
            else ""
        )
        fail(f"{lever} takes {kind} {span}, so {a_figure(new)} is refused and nothing was changed.{why}")
    return int(new) if whole else new


def a_figure(v):
    return str(int(v)) if v == int(v) else str(v)


def decider_of(d):
    return load(os.path.join(d, "roles", "role-map.json")).get("decider")


def set_stated_evidence(d, a):
    """Whether evidence that is only stated counts toward promotion. Turning it on is a recorded decision
    by a named person, with a reason, and the decider's where one is named. Turning it off needs neither."""
    value = switch_word(a.value, ("on", "off"))  # trimmed and lower-cased; any other word is refused
    if value is None:
        fail("--value must be on or off. Nothing was changed")
    path = os.path.join(d, "policy.json")
    obj = load(path) if os.path.exists(path) else {}
    old = "on" if policy(d)["stated_evidence_counts"] else "off"
    if value == "on":
        decider = decider_of(d)
        if decider and a.by != decider:
            fail(f"letting stated evidence count is decided by {decider}, who decides for this business")
        if not a.reason:
            fail(
                "letting stated evidence count needs --reason: say why this business records work outside "
                "the gate. Each promotion made on it will say so"
            )
    obj["stated_evidence_counts"] = value == "on"
    save(path, obj)
    e = append(d, "lever", lever="stated_evidence", old=old, new=value, by=a.by, reason=a.reason)
    print(
        f"{e['id']}: stated evidence {'counts' if value == 'on' else 'does not count'} toward promotion."
        + (" Every promotion that rests on it says so in its record entry." if value == "on" else "")
    )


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
                "stopped": seat_is_stopped(s) or s["id"] in halted,  # the record decides; the file is a copy
                "tier": s["model"].get("tier", ""),
                "tokens_week": used,
                "budget_week": s["limits"]["tokens_per_week"],
                "return_on_compute": r.get("return_on_compute"),
                "flag": r.get("flag", ""),
                "categories": levels_of(rec, s),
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
        "  set DIR min_days_at_level_0|1|2|cooldown_days_level0|cooldown_days_one_level --value N --by PERSON [--reason WHY]"
    )
    print("  set DIR stated_evidence --value on|off --by PERSON --reason WHY   let stated evidence count")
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

    def window(title, body, cls=""):
        return (
            f"<section class='win {cls}'><h2><i class=sys></i><span>{title}</span><i class=dn></i><i class=up></i></h2>"
            f"<div class=in>{body}</div></section>"
        )

    def tile(label, value, note=""):
        value = "not set" if value is None else value
        return f"<div class=tile><b>{value}</b>{label}{'<small>' + note + '</small>' if note else ''}</div>"

    waiting = "".join(f"<tr><td>{k}</td><td class=n>{v}</td></tr>" for k, v in st["waiting"].items())
    top = "".join(f"<li>{t}</li>" for t in st["top"]) or "<li>Nothing is ranked yet.</li>"
    standing = (
        tile("Conformance", f"Level {st['conformance']}", st["next"])
        + tile("Money", sb.get("money"))
        + tile("Trust", sb.get("trust"))
        + tile("Runway band", st["runway_band"])
        + tile("Parked", st["parked"])
        + tile("Lessons to decide", st["lessons"])
    )
    seats_table = (
        "<table><tr><th>Seat</th><th>State</th><th>Tokens this week</th><th>Return on compute</th>"
        f"<th>Level by task category</th><th>Waiting</th></tr>{rows}</table>"
    )
    return f"""<!doctype html><meta charset=utf-8><title>Levers</title><style>{PAGE_STYLE}</style>
<main class=win><h1><i class=sys></i><span>AI-BDLC - Levers</span><i class=dn></i><i class=up></i></h1>
<nav><u>S</u>tanding &nbsp; <u>L</u>ist &nbsp; <u>P</u>eople &nbsp; S<u>e</u>ats</nav><div class=desk>
{window("Standing", "<div class=tiles>" + standing + "</div>", "wide")}
{window("Top of the list", "<ol>" + top + "</ol>")}
{window("Waiting on people", "<table class=plain><tr><th>Person</th><th class=n>" + str(sum(st["waiting"].values())) + "</th></tr>" + waiting + "</table>")}
{window("Seats", seats_table, "wide")}
</div><footer>Read-only view written by <code>bdlc.py levers --html</code>. Change a lever with <code>bdlc.py set</code>; every change is written to the decision record.</footer></main>"""


# The page is drawn in the manner of a 1992 desktop: grey, bevelled, one typeface, no script and no image.
PAGE_STYLE = """
*{box-sizing:border-box}body{margin:0;padding:14px;background:#008080;color:#000;
font:bold 13px/1.35 "MS Sans Serif","Microsoft Sans Serif",Arial,Helvetica,sans-serif}
.win{background:#fff;border:1px solid #000;outline:3px solid #c0c0c0;outline-offset:0;box-shadow:0 0 0 4px #000}
main.win{max-width:1180px;margin:6px auto;background:#c0c0c0}
h1,h2{margin:0;display:flex;align-items:stretch;height:21px;background:#000080;color:#fff;font-size:13px;
border-bottom:1px solid #000}
h1 span,h2 span{flex:1;text-align:center;line-height:20px;white-space:nowrap;overflow:hidden}
h2{background:#000080}section.win:nth-of-type(n+2) h2{background:#fff;color:#000}
.sys,.dn,.up{width:20px;background:#c0c0c0;border-right:1px solid #000;position:relative;flex:none}
.dn,.up{border-right:0;border-left:1px solid #000;box-shadow:inset 1px 1px #fff,inset -1px -1px #808080}
.sys:after{content:"";position:absolute;left:3px;right:4px;top:8px;height:3px;background:#fff;border:1px solid #000;
box-shadow:1px 1px #808080}
.dn:after,.up:after{content:"";position:absolute;left:5px;top:7px;border:4px solid transparent}
.dn:after{border-top-color:#000;top:8px}.up:after{border-bottom-color:#000;top:3px}
nav{background:#fff;border-bottom:1px solid #000;padding:2px 8px;font-weight:bold}
.desk{display:grid;grid-template-columns:1fr 1fr;gap:16px;padding:16px;background:#c0c0c0}
.wide{grid-column:1/-1}.in{padding:10px;overflow-x:auto}
.tiles{display:flex;flex-wrap:wrap;gap:10px}
.tile{min-width:150px;flex:1;padding:6px 8px;background:#c0c0c0;border:1px solid #000;
box-shadow:inset 1px 1px #fff,inset -1px -1px #808080,inset 2px 2px #fff,inset -2px -2px #808080}
.tile b{display:block;font-size:20px}.tile small{display:block;margin-top:2px}
small{font-weight:normal;color:#000}ol{margin:0;padding-left:22px;font-weight:normal}
table{border-collapse:collapse;width:100%;font-weight:normal}
th{background:#c0c0c0;border:1px solid #000;box-shadow:inset 1px 1px #fff,inset -1px -1px #808080;padding:3px 6px;
text-align:left;font-weight:bold}
td{border:1px solid #808080;padding:4px 6px;vertical-align:top}.n{text-align:right;width:60px}
.bar{width:160px;height:14px;background:#fff;border:1px solid #000;padding:1px}
.bar i{display:block;height:10px;background:repeating-linear-gradient(90deg,#000080 0 8px,#fff 8px 10px)}
td span{display:inline-block;margin:1px;padding:1px 6px;border:1px solid #000;background:#c0c0c0;
box-shadow:inset 1px 1px #fff,inset -1px -1px #808080}
td span.l0{background:#fff;box-shadow:none}td span.l1{background:#c0c0c0}
td span.l2{background:#000080;color:#fff;box-shadow:none}td span.l3{background:#000;color:#fff;box-shadow:none}
.stop{background:#000;color:#fff;padding:0 4px}
footer{background:#c0c0c0;border-top:1px solid #000;box-shadow:inset 0 1px #fff;padding:4px 8px;font-weight:normal}
code{font:13px "Fixedsys","Courier New",monospace}
@media(max-width:760px){.desk{grid-template-columns:1fr}}
"""


def set_on_seat(d, a):
    """A change to one seat: its baseline, the model it runs on, or where that model runs."""
    path = seat_path(d, a.seat or fail("--seat is required"))
    if not os.path.exists(path):
        fail(f"there is no seat called '{a.seat}'")
    obj = seat_file(path)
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
    if a.lever == "stated_evidence":
        set_stated_evidence(d, a)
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
        new = in_range(a.lever, new)
        if where == "seat":
            path, obj = seat_path(d, a.seat or fail("--seat is required")), None
            obj = seat_file(path)
            old, obj["limits"][a.lever] = obj["limits"].get(a.lever), new
        elif where == "category":
            path = seat_path(d, a.seat or fail("--seat is required"))
            obj = seat_file(path)
            cat = obj["categories"][a.category or fail("--category is required")]
            old, cat["max_level"] = cat.get("max_level", 3), new
            said, held = cat.get("level"), levels_of(read_record(d), obj)[a.category]
            if (min(said, held) if is_level(said) else held) > new:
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
            if a.lever.startswith("min_days_at_level_"):
                days = obj.setdefault("min_days_at_level", {})
                old, days[a.lever[-1]] = policy(d)["min_days_at_level"][a.lever[-1]], new
            else:
                old, obj[a.lever] = policy(d)[a.lever], new
            if a.reason and a.lever in TIME_LEVERS:  # trust prints this beside the wait while it is unmet
                obj.setdefault("reasons", {})[reason_key(a.lever)] = a.reason
        loosening = old is not None and ((new > old) if lower_is_tighter else (new < old))
        if loosening and not a.reason:
            fail("this loosens a limit. Give --reason")
        decider = decider_of(d)
        if loosening and a.lever in PROMOTION_FIGURES and decider and a.by != decider:
            fail(
                f"lowering a figure a promotion is decided on is for {decider}, who decides for this business"
            )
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
    if not any(os.path.exists(os.path.join(d, f)) for f in ("bdlc.json", "COMPASS.json")):
        fail(f"'{a.dir}' is not a business folder. Check the name, or create one with `init`")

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

    try:
        server = http.server.HTTPServer(("127.0.0.1", a.port), Page)
    except OSError:
        fail(f"port {a.port} is in use on this machine. Give another with --port")
    print(f"http://127.0.0.1:{a.port}  (Ctrl-C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("stopped")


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
