# SPDX-License-Identifier: Apache-2.0
"""Return on compute: what each seat or routine costs and what it contributed."""

import datetime as dt
import json

from .base import now, policy, ts
from .record import read_record


def compute(d, by="seat"):
    rec, pol = read_record(d), policy(d)
    since = now() - dt.timedelta(days=pol["no_impact_days"])
    rows = {}
    for e in rec:
        k = e.get(by) or ("the desk" if by == "seat" and e.get("measured_by") == "desk" else None)
        if not k or ts(e["ts"]) < since:
            continue
        r = rows.setdefault(k, {"key": k, "tokens": 0, "cost": 0.0, "contribution": 0.0, "runs": 0})
        if e["type"] in ("review", "run"):
            r["tokens"] += e.get("tokens") or 0
            r["cost"] += e.get("cost") or 0.0
            r["runs"] += 1
        elif e["type"] == "outcome":
            r["contribution"] += e.get("contribution") or 0.0
    for r in rows.values():
        r["return_on_compute"] = round(r["contribution"] / r["cost"], 2) if r["cost"] else None
        r["cost_per_run"] = round(r["cost"] / r["runs"], 4) if r["runs"] else None
        r["flag"] = ""
        if r["cost"] > 0 and r["contribution"] == 0:
            r["flag"] = f"spend of {r['cost']:.2f} with no measured impact in {pol['no_impact_days']} days"
        elif r["cost"] > 0 and r["contribution"] < r["cost"]:
            r["flag"] = "yield is below cost"
    return sorted(rows.values(), key=lambda r: -(r["return_on_compute"] or 0))


def engineering_rows(d):
    """Engineering's cost for each item sent across, kept apart from seat inference spend. Each return may
    restate the running total, so the latest figure stated under a key is the cost of that key."""
    since = now() - dt.timedelta(days=policy(d)["no_impact_days"])
    sent = {e["attribution_key"]: e.get("item") for e in read_record(d) if e["type"] == "to_engineering"}
    cost = {}
    for e in read_record(d):
        if e["type"] == "from_engineering" and e.get("cost") is not None and ts(e["ts"]) >= since:
            cost[e["attribution_key"]] = e["cost"]
    return [
        {
            "key": f"engineering: {sent.get(k) or k}",
            "source": "engineering",
            "attribution_key": k,
            "tokens": 0,
            "cost": c,
            "contribution": 0.0,
            "runs": 0,
            "return_on_compute": None,
            "cost_per_run": None,
            "flag": "",
        }
        for k, c in sorted(cost.items())
    ]


def cmd_compute(a):
    rows = compute(a.dir, a.by) + engineering_rows(a.dir)
    if a.json:
        print(json.dumps(rows, indent=2))
        return
    print(f"{a.by:<24} {'tokens':>10} {'cost':>9} {'contribution':>13} {'return':>8} {'per run':>9}")
    for r in rows:
        print(
            f"{r['key']:<24} {r['tokens']:>10} {r['cost']:>9.2f} {r['contribution']:>13.2f} "
            f"{str(r['return_on_compute']):>8} {str(r['cost_per_run']):>9}  {r['flag']}"
        )


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd("compute", cmd_compute, "return on compute by seat or routine")
    p.add_argument("--by", default="seat", choices=["seat", "routine", "category"])
    p.add_argument("--json", action="store_true")
