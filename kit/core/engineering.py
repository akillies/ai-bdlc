# SPDX-License-Identifier: Apache-2.0
"""The handover to and from engineering (see spec/ai-sdlc-bridge.md)."""

import glob
import os
import re

from .base import fail, now, person, save, today
from .ranking import rank
from .record import append


def cmd_to_engineering(a):
    """the bridge: a business item that needs software crosses with its
    Compass fit, contribution, deadline, constraints and attribution key. The file
    written here is what an agent or person turns into an AI-SDLC backlog task."""
    d = a.dir
    person(d, a.by, "send work to engineering")
    first, ranked, parked = rank(d)
    item = next((i for i in first + ranked if i["id"] == a.item), None)
    if not item:
        if any(i["id"] == a.item for i in parked):
            fail("that item is parked. An item the business has stopped must not be advanced (the bridge)")
        fail("no such item on the priority list")
    key = a.key or f"{a.item}-{today().isoformat()}"
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,80}", key):
        fail("the attribution key may hold only letters, digits, dots, dashes and underscores")
    out = {
        "schema_version": "1",
        "attribution_key": key,
        "business_item": item["id"],
        "title": item["title"],
        "intent": a.intent,
        "compass_fit": item.get("compass_fit"),
        "contribution": item.get("contribution"),
        "tier": item.get("tier"),
        "business_size": item.get("size"),
        "obligation": item.get("obligation", False),
        "line": item.get("line"),
        "deadline": item.get("due"),
        "constraints": a.constraint or [],
        "budget": a.budget,
        "lane": item["lane"],
        "sent_by": a.by,
        "sent_on": now().isoformat(),
        "environment_already_applied": item.get("environment", 1.0) != 1.0,
        "note": (
            "If environment_already_applied is true, do not feed the same market signal into "
            "AI-SDLC's market force (the bridge)."
        ),
    }
    save(os.path.join(d, "to-engineering", key + ".json"), out)
    e = append(d, "to_engineering", attribution_key=key, item=item["id"], by=a.by, budget=a.budget)
    print(f"{e['id']}: wrote to-engineering/{key}.json")


def cmd_from_engineering(a):
    """the bridge: what engineering returns to the business record."""
    d = a.dir
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,80}", a.key) or not os.path.exists(
        os.path.join(d, "to-engineering", a.key + ".json")
    ):
        known = sorted(
            os.path.basename(x)[:-5] for x in glob.glob(os.path.join(d, "to-engineering", "*.json"))
        )
        fail("no item was sent with that attribution key. Keys sent: " + (", ".join(known) or "none"))
    e = append(
        d,
        "from_engineering",
        attribution_key=a.key,
        status=a.status,
        estimate=a.estimate,
        readiness=a.readiness,
        cost=a.cost,
        note=a.note,
    )
    if a.status == "stopped":
        print(
            "engineering stopped this item. Add it to the parked list so the business can see it (the bridge)"
        )
    print(e["id"])


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd(
        "to-engineering", cmd_to_engineering, "send a priority item to engineering with its business context"
    )
    p.add_argument("--item", required=True)
    p.add_argument("--by", required=True)
    p.add_argument("--intent", required=True)
    p.add_argument("--constraint", action="append")
    p.add_argument("--budget", type=float)
    p.add_argument("--key")
    p = cmd("from-engineering", cmd_from_engineering, "record what engineering returns")
    p.add_argument("--key", required=True)
    p.add_argument(
        "--status",
        required=True,
        choices=["accepted", "needs_clarification", "ready", "in_progress", "shipped", "stopped"],
    )
    p.add_argument("--estimate")
    p.add_argument("--readiness")
    p.add_argument("--cost", type=float)
    p.add_argument("--note")
