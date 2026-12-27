# SPDX-License-Identifier: Apache-2.0
"""The handover to and from engineering (see spec/ai-sdlc-bridge.md)."""

import glob
import os
import re

from .base import fail, load, now, person, save, today
from .ranking import rank
from .record import append, read_record, unchanged_since

KINDS = ("website", "back-office", "internal-tool", "integration", "data", "other")


def as_signed(d, name, doc):
    """A governed document as a person approved it, or nothing if it is unapproved or was edited since."""
    path = os.path.join(d, name)
    if not os.path.exists(path):
        return None
    found = load(path)
    approved = (found.get("approval") or {}).get("approved_by")
    return found if approved and unchanged_since(d, path, "document_approved", doc) else None


def definition(d, a):
    """What the business asks engineering to build, in terms engineering can test: what kind of
    thing, who uses it, what it must do, and the parts of the business it has to fit. The fit is
    taken from documents approved as they stand, so a site or a back office is built to the
    Compass a person signed and not to somebody's memory of it."""
    if not a.kind:
        if a.user or a.must or a.data_class:
            fail("say what kind of thing is to be built with --kind")
        return None
    if not all(x.strip() for x in (a.user or [""]) + (a.must or [""])):
        fail(
            "something to be built needs who will use it (--user) and what it must do (--must), "
            "so that engineering can test what it builds"
        )
    compass = as_signed(d, "COMPASS.json", "compass")
    if not compass:
        fail(
            "the Compass is not approved as it stands. What is built has to fit it, so approve it "
            "before the business defines something to be built"
        )

    def part(doc, key):
        return {k: v for k, v in (doc.get(key) or {}).items() if k != "class"}

    out = {
        "kind": a.kind,
        "users": a.user,
        "must": a.must,
        "compass": {
            "why_we_exist": compass["why_we_exist"].get("text", ""),
            "who_we_serve_best": part(compass, "who_we_serve_best"),
            "what_we_offer": part(compass, "what_we_offer"),
            "what_we_will_not_do": compass["what_we_will_not_do"].get("items", []),
        },
    }
    voice = as_signed(d, "VOICE.json", "voice")
    if voice:
        out["voice"] = {**voice.get("voice", {}), "claims": [c["claim"] for c in voice.get("claims", [])]}
    position = as_signed(d, "POSITION.json", "position")
    if position:
        out["value_proposition"] = position.get("value_proposition")
    for name, found in (("VOICE.json", voice), ("POSITION.json", position)):
        if not found and os.path.exists(os.path.join(d, name)):
            print(f"note: {name} is not approved as it stands, so it does not cross. Approve it with `sign`")
    # The rules on data cross only from boundaries a person approved, like everything else here.
    boundaries = as_signed(d, "BOUNDARIES.json", "boundaries")
    classes = ((boundaries or {}).get("inference") or {}).get("classes") or {}
    if a.data_class and not classes:
        fail(
            "to name the classes of data it will hold, the boundaries must name them (`inference`) and be "
            "approved as they stand. Otherwise engineering is handed a rule nobody can test"
        )
    unknown = [c for c in a.data_class or [] if c not in classes]
    if unknown:
        fail(f"the boundaries name no data class called {', '.join(unknown)}. Named: {', '.join(classes)}")
    out["data"] = [{"class": c, "may_be_processed_in": classes[c]} for c in a.data_class or []]
    out["closed_locations"] = (boundaries or {}).get("closed", [])
    if not boundaries:
        print("note: the boundaries are not approved as they stand, so no data rules cross")
    return out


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
        "goal": item.get("serves"),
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
        "build": definition(d, a),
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
    if os.path.exists(os.path.join(d, "to-engineering", key + ".json")):
        fail(f"an item was already sent with the key '{key}'. Give another with --key")
    save(os.path.join(d, "to-engineering", key + ".json"), out)
    e = append(
        d, "to_engineering", attribution_key=key, item=item["id"], by=a.by, budget=a.budget, kind=a.kind
    )
    print(f"{e['id']}: wrote to-engineering/{key}.json")


def cmd_from_engineering(a):
    """the bridge: what engineering returns to the business record. A person records it, by name,
    because the record then says who reported the return; a seat may not, since a return moves the
    brief, the priority list and the compute figures."""
    d = a.dir
    person(d, a.by, "record what engineering returned")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,80}", a.key) or not os.path.exists(
        os.path.join(d, "to-engineering", a.key + ".json")
    ):
        known = sorted(
            os.path.basename(x)[:-5] for x in glob.glob(os.path.join(d, "to-engineering", "*.json"))
        )
        fail("no item was sent with that attribution key. Keys sent: " + (", ".join(known) or "none"))
    sent = next(
        (
            x
            for x in reversed(read_record(d))
            if x["type"] == "to_engineering" and x.get("attribution_key") == a.key
        ),
        {},
    )
    e = append(
        d,
        "from_engineering",
        attribution_key=a.key,
        item=sent.get("item"),
        by=a.by,
        status=a.status,
        estimate=a.estimate,
        readiness=a.readiness,
        cost=a.cost,
        note=a.note,
    )
    if a.status == "stopped":
        print(
            "engineering stopped this item. `rank` now shows it as stopped by engineering and the owner's "
            "brief lists it. Park it on the priority list if the business agrees (the bridge)"
        )
    if a.status == "waiting":
        print(
            "engineering is waiting on a precondition for this item. It is not marked stopped, and `brief` "
            "shows the reason to the owner until acknowledged"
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
    p.add_argument(
        "--kind", choices=KINDS, help="what is to be built, where the item asks for something built"
    )
    p.add_argument("--user", action="append", help="who will use it; give once for each")
    p.add_argument("--must", action="append", help="what it must do, as something that can be tested")
    p.add_argument(
        "--data-class", action="append", help="a class of data it will hold, as the boundaries name it"
    )
    p.add_argument("--budget", type=float)
    p.add_argument("--key")
    p = cmd("from-engineering", cmd_from_engineering, "record what engineering returns")
    p.add_argument("--key", required=True)
    p.add_argument("--by", required=True, help="the listed person recording the return")
    p.add_argument(
        "--status",
        required=True,
        choices=[
            "accepted",
            "needs_clarification",
            "waiting",
            "ready",
            "in_progress",
            "shipped",
            "stopped",
        ],
    )
    p.add_argument("--estimate")
    p.add_argument("--readiness")
    p.add_argument("--cost", type=float)
    p.add_argument("--note")
