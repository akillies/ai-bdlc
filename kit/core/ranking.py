# SPDX-License-Identifier: Apache-2.0
"""The priority list: what the business should work on next, and why (spec §6)."""

import json
import os

from .base import load, policy
from .extend import core, each


def rank(d):
    pri = load(os.path.join(d, "PRIORITIES.json"))
    pol = policy(d)
    items = pri["items"]
    first = sorted([i for i in items if i.get("obligation")], key=lambda i: i.get("due", "9999"))
    rest = [i for i in items if not i.get("obligation")]
    ranked, parked = [], []
    if pri["mode"] == "tiered":  # spec §5
        size = {"large": 0, "medium": 1, "small": 2}
        first += sorted([i for i in rest if i.get("tier") == 1], key=lambda i: i.get("due", "9999"))
        ranked = sorted(
            [i for i in rest if i.get("tier") == 2],
            key=lambda i: (size.get(i.get("size"), 3), i.get("due", "9999")),
        )
        parked = [{**i, "why": i.get("parked_reason", "")} for i in rest if i.get("tier") not in (1, 2)]
    else:  # spec §5: multiplicative, so a zero on fit or capacity stops the item
        for i in rest:
            fit, cap = i.get("compass_fit", 0), i.get("capacity", 0)
            # Urgency is what each week of waiting costs, over the weeks the item would wait.
            value = i.get("contribution", 0) + i.get("urgency_per_week", 0) * pol["horizon_weeks"]
            tj = max(-pol["team_judgment_bound"], min(pol["team_judgment_bound"], i.get("team_judgment", 0)))
            units = i.get("constraint_units")  # spec §5: yield per unit of the binding constraint
            if units:
                value = value / units
            # The business priority score. Customer voice, entropy tax and calibration are neutral unless stated.
            # Layers may each contribute one multiplier and say which inputs it covers.
            mult, inputs = 1.0, {}
            for fn in each("score"):
                m, covered = fn(core(), d, i)
                mult *= m
                inputs.update(covered)
            # An input no layer covers is neutral unless a person stated it on the item.
            for key, field, as_tax in (
                ("customer_voice", "customer_voice", False),
                ("market_force", "environment", False),
                ("entropy_tax", "entropy_tax", True),
                ("calibration", "calibration", False),
            ):
                if key not in inputs and field in i:
                    mult *= (1 - i[field]) if as_tax else i[field]
            score = fit * value * cap * (1 + tj) * mult
            i = {**i, "inputs": inputs}
            if fit == 0 or cap == 0 or value <= 0:
                why = (
                    "Compass fit is zero" if fit == 0 else "no capacity" if cap == 0 else "no positive value"
                )
                parked.append({**i, "why": i.get("parked_reason") or why})
            else:
                ranked.append({**i, "priority": round(score, 2)})
        ranked.sort(key=lambda i: -i["priority"])
    for fn in each("order"):
        first, ranked, parked = fn(core(), d, first, ranked, parked)
    return first, ranked, parked


def cmd_rank(a):
    first, ranked, parked = rank(a.dir)
    if a.json:
        print(json.dumps({"scheduled_first": first, "ranked": ranked, "parked": parked}, indent=2))
        return
    print("Scheduled first (obligations and must do)")
    for i in first:
        print(f"  {i['id']:<14} {i.get('due', ''):<11} {i['title']}")

    def line(n, i):
        score = str(i.get("priority", i.get("size", "")))
        print(f"  {n:>2}. {i['id']:<14} {score:<12} {i['lane']:<19} {i['title']}")

    if any("portfolio" in i for i in ranked):
        # Shares of effort are budgets. Each portfolio has its own ranking, and a place in one says
        # nothing about a place in another (direction §7).
        groups = {}
        for i in ranked:
            groups.setdefault(i["portfolio"], []).append(i)
        for name, items in sorted(groups.items(), key=lambda g: -(g[1][0].get("portfolio_share") or 0)):
            print(f"Ranked: {name}, {items[0].get('portfolio_share') or 0:.0%} of effort")
            for n, i in enumerate(items, 1):
                line(n, i)
    else:
        print("Ranked")
        for n, i in enumerate(ranked, 1):
            line(n, i)
    print("Parked")
    for i in parked:
        print(f"  {i['id']:<14} {i['why']}  (look again: {i.get('recheck', 'no date set')})")


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd("rank", cmd_rank, "produce the priority list")
    p.add_argument("--json", action="store_true")
