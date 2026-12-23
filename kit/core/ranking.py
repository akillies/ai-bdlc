# SPDX-License-Identifier: Apache-2.0
"""The priority list: what the business should work on next, and why (spec §6)."""

import hashlib
import json
import os
import statistics

from .base import fail, load, people, person, policy, save
from .extend import core, each
from .record import append, read_record

# Figures a person states on an item that move the item's own place.
WEIGHTS = (
    "team_judgment",
    "customer_voice",
    "environment",
    "entropy_tax",
    "constraint_units",
    "relieves_constraint",
    "responds_to",
)


def figures(item):
    """The figures a second person stands behind, as one fingerprint. Change any of them, or the
    proposer, and the confirmation no longer covers the item."""
    stated = {k: item[k] for k in ("id", "title", "proposed_by", *WEIGHTS) if item.get(k)}
    return hashlib.sha256(json.dumps(stated, sort_keys=True).encode()).hexdigest()


def confirmations(d):
    """The last recorded confirmation of each item: who gave it, and for which figures."""
    return {e["item"]: (e["by"], e["figures"]) for e in read_record(d) if e["type"] == "scored"}


def confirmed(d, item, names=None, scores=None):
    """A figure that moves an item's own place counts only when the item names the person who proposed
    it, and a different person has confirmed these exact figures with `score`, which the record holds
    (spec §5). A name typed onto the item is not a confirmation."""
    names = known(d) if names is None else names
    scores = confirmations(d) if scores is None else scores
    who, by = item.get("proposed_by"), item.get("scored_by")
    if who not in names or by not in names or scores.get(item.get("id")) != (by, figures(item)):
        return False
    return who != by or alone(d) == who


def alone(d):
    """The one listed person of a business that lists one, or None. A rule that asks for two different
    people cannot be met by one. Such a business is exempt while it lists one person, the record says
    so on each act, and the exemption ends the day a second person is listed."""
    listed = list(people(d))
    return listed[0] if len(listed) == 1 else None


def cmd_score(a):
    """A second person confirms the figures stated on an item. The proposer cannot, and the
    confirmation covers the figures as they stand: change one and it is given again."""
    d = a.dir
    person(d, a.by, "confirm an item's figures")
    path = os.path.join(d, "PRIORITIES.json")
    pri = load(path)
    item = next((i for i in pri["items"] if i["id"] == a.item), None) or fail(
        "no such item on the priority list"
    )
    if item.get("proposed_by") not in people(d):
        fail("the item must first name the listed person who proposed it (proposed_by)")
    solo = alone(d) == a.by
    if item["proposed_by"] == a.by and not solo:
        fail("the figures on an item are confirmed by someone other than the person who proposed it")
    stated = [k for k in WEIGHTS if item.get(k)]
    if not stated:
        fail("this item states no figure that needs a second person")
    item["scored_by"] = a.by
    save(path, pri)
    said = {"alone": True} if item["proposed_by"] == a.by else {}
    e = append(d, "scored", item=item["id"], by=a.by, figures=figures(item), stated=stated, **said)
    print(f"{e['id']}: {a.by} confirmed {', '.join(stated)} on {item['id']}")
    if said:
        print(
            "Recorded as confirmed alone: this business lists one person. The confirmation stops "
            "counting when a second person is listed, and is then given by them."
        )
    print("The list changed, so it waits for its weekly review again.")


def known(d):
    """Everyone listed now or once. A person who has left stays the proposer or the scorer of what they
    proposed or scored while they were here."""
    return set(people(d)) | {e["name"] for e in read_record(d) if e["type"] == "person_removed"}


def engineering_returns(rec):
    """The latest return from engineering for each item sent across, with the item and who sent it.
    Older returns carry no item, so it is read from the item as sent under the same key."""
    sent = {e["attribution_key"]: e for e in rec if e["type"] == "to_engineering"}
    latest = {}
    for e in rec:
        if e["type"] == "from_engineering":
            latest[e["attribution_key"]] = e
    out = []
    for key, e in latest.items():
        origin = sent.get(key, {})
        out.append({**e, "item": e.get("item") or origin.get("item"), "sent_by": origin.get("by")})
    return out


def worth(item, pol):
    """Contribution, and what each week of waiting costs over the weeks the item would wait."""
    return item.get("contribution", 0) + max(0, item.get("urgency_per_week", 0)) * pol["horizon_weeks"]


def rank(d):
    pri = load(os.path.join(d, "PRIORITIES.json"))
    pol = policy(d)
    items = pri["items"]
    first = sorted([i for i in items if i.get("obligation")], key=lambda i: i.get("due", "9999"))
    rest = [i for i in items if not i.get("obligation")]
    ranked, parked = [], []
    names, scores = known(d), confirmations(d)
    # Items that consume the binding constraint are compared by yield per unit. The yield is taken
    # against the median of such items, so the unit it is counted in does not change the list.
    # Only work that will be ranked, and that a layer says consumes a binding constraint, takes part.
    yields = {
        i["id"]: worth(i, pol) / i["constraint_units"]
        for i in rest
        if (i.get("constraint_units") or 0) > 0
        and confirmed(d, i, names, scores)
        and i.get("compass_fit", 0) > 0
        and i.get("capacity", 0) > 0
        and i.get("contribution", 0) >= 0
        and worth(i, pol) > 0
        and any(fn(core(), d, i) for fn in each("consumes", d))
    }
    middle = statistics.median(yields.values()) if len(yields) >= 3 else 0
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
            value, ok = worth(i, pol), confirmed(d, i, names, scores)
            stated_tj = i.get("team_judgment", 0)
            if not ok:  # a figure nobody else stands behind cannot raise an item; a markdown still holds
                stated_tj = min(0, stated_tj)
            tj = max(-pol["team_judgment_bound"], min(pol["team_judgment_bound"], stated_tj))
            relative = None
            if i["id"] in yields and middle > 0:  # spec §5: the better use of the scarce unit ranks higher
                relative = round(max(0.75, min(1.33, yields[i["id"]] / middle)), 3)
                value = value * relative
            # The business priority score. Customer voice and entropy tax are neutral unless stated.
            # Layers may each contribute one multiplier and say which inputs it covers.
            mult, inputs = 1.0, {}
            for fn in each("score", d):
                m, covered = fn(core(), d, i)
                mult *= m
                inputs.update(covered)
            # An input no layer covers is neutral unless a person stated it on the item.
            for key, field, as_tax in (
                ("customer_voice", "customer_voice", False),
                ("market_force", "environment", False),
                ("entropy_tax", "entropy_tax", True),
            ):
                if key not in inputs and field in i and ok:
                    mult *= (1 - i[field]) if as_tax else i[field]
            if relative is not None:
                inputs["constraint_yield"] = {
                    "value": relative,
                    "from": "yield per unit of the constraint, against the median of the items that consume it",
                }
            score = fit * value * cap * (1 + tj) * mult
            i = {**i, "inputs": inputs}
            if fit == 0 or cap == 0 or value <= 0 or i.get("contribution", 0) < 0:
                why = (
                    "Compass fit is zero" if fit == 0 else "no capacity" if cap == 0 else "no positive value"
                )
                parked.append({**i, "why": i.get("parked_reason") or why})
            else:
                ranked.append({**i, "priority": round(score, 2)})
        ranked.sort(key=lambda i: -i["priority"])
    for fn in each("order", d):
        first, ranked, parked = fn(core(), d, first, ranked, parked)
    # Engineering's word that it stopped an item stays on the item until engineering returns another status.
    stopped = {r["item"]: r for r in engineering_returns(read_record(d)) if r["status"] == "stopped"}
    if stopped:

        def mark(i):
            return {**i, "engineering_stopped": stopped[i["id"]]} if i["id"] in stopped else i

        first, ranked, parked = [mark(i) for i in first], [mark(i) for i in ranked], [mark(i) for i in parked]
    return first, ranked, parked


def stopped_line(i, indent):
    r = i.get("engineering_stopped")
    if r:
        said = f": {r['note']}" if r.get("note") else ""
        print(f"{indent}STOPPED BY ENGINEERING on {str(r['ts'])[:10]}{said}")


def cmd_rank(a):
    first, ranked, parked = rank(a.dir)
    if a.json:
        print(json.dumps({"scheduled_first": first, "ranked": ranked, "parked": parked}, indent=2))
        return
    for fn in each("notes", a.dir):
        for note in fn(core(), a.dir):
            print("NOTE: " + note)
    print("Scheduled first (obligations and must do)")
    for i in first:
        print(f"  {i['id']:<14} {i.get('due', ''):<11} {i['title']}")
        stopped_line(i, "    ")

    def line(n, i):
        score = str(i.get("priority", i.get("size", "")))
        print(f"  {n:>2}. {i['id']:<14} {score:<12} {i['lane']:<19} {i['title']}")
        # What the person signing the list is asked to stand behind: whose figures, and what moved them.
        who = [f"proposed by {i['proposed_by']}"] if i.get("proposed_by") else []
        who += [f"figures confirmed by {i['scored_by']}"] if i.get("scored_by") else []
        who += [f"lever {i['lever']}"] if i.get("lever") else []
        moved = [
            f"{k.replace('_', ' ')} {v['value']} ({v['from']})"
            for k, v in (i.get("inputs") or {}).items()
            if v["value"] not in (1.0, 0.0) or str(v["from"]).startswith("reported")
        ]
        for part in ("; ".join(who), *moved):
            if part:
                print(f"        {part}")
        stopped_line(i, "        ")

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
        stopped_line(i, "    ")


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd("rank", cmd_rank, "produce the priority list")
    p.add_argument("--json", action="store_true")
    p = cmd("score", cmd_score, "confirm the figures another person stated on a priority item")
    p.add_argument("--item", required=True)
    p.add_argument("--by", required=True)
