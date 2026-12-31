#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""bdlc_policy: export a business folder's rules for a policy engine to enforce.

  table   a plain decision table as JSON: one row per seat and action, with the
          effect at the seat's current level. Any engine can load it.
  cedar   the same table rendered as Cedar policies, as an illustration. Entity
          and action names must be adapted to the schema your gateway generates.

The business folder stays the one source of truth. Run the export again after
every promotion, demotion, stop or change to a catalogue, and load the result
into the gateway. The engine then refuses what the folder does not permit,
outside the agent's code.
"""

import argparse
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import core as bdlc  # noqa: E402  the reference rules, used read-only
from core.ramp import ramp_state  # noqa: E402
from core.rehearse import rehearse_one  # noqa: E402
from core.selectors import values_of  # noqa: E402
from core.zones import nonprinting  # noqa: E402

EFFECT = {
    "allow": "allow",
    "needs_approval": "allow_with_approval",
    "paused": "allow_with_approval",
    "shadow": "workspace_only",
    "person_leads": "person",
    "person_does": "person",
    "deny": "deny",
}


def table(folder):
    if bdlc.too_old(folder):
        bdlc.fail(bdlc.too_old(folder))
    rows = []
    bnd = bdlc.load(os.path.join(folder, "BOUNDARIES.json"))
    for path in sorted(glob.glob(os.path.join(folder, "actions", "*.json"))):
        sid = os.path.basename(path)[:-5]
        sp = bdlc.seat_path(folder, sid)
        if not os.path.exists(sp):
            continue
        seat = bdlc.load_seat(folder, sid)
        for act in bdlc.load(path)["actions"]:
            req = {
                k: act[k]
                for k in (
                    "category",
                    "reach",
                    "reversible",
                    "correctable",
                    "in_coverage",
                    "stakes",
                    "kind",
                    "data_beyond_need",
                    "data_class",
                )
                if k in act
            }
            req.update(seat=sid, action=act["name"])
            ramp = ramp_state(folder, bdlc.read_record(folder), sid, act["category"])
            if ramp:
                # In a ramp the export shows the earlier level's answer, and the new level's beside it, the way
                # `rehearse` does. Which one a request draws is the gate's alone and is never exported.
                old, new = (rehearse_one(folder, req, ramp[k]) for k in ("from_level", "to_level"))
                decision, reasons = old["decision"], old["reasons"]
                new, new_reasons = new["decision"], new["reasons"]
            else:
                decision, reasons, _ = bdlc.decide(folder, req)
            row = {
                "seat": sid,
                "action": act["name"],
                "tool": act.get("tool"),
                **({"select": act["select"]} if "select" in act else {}),
                "category": act["category"],
                "level": ramp["from_level"]
                if ramp
                else bdlc.levels_of(bdlc.read_record(folder), seat).get(act["category"]),
                "reach": act["reach"],
                "effect": EFFECT.get(decision, "deny"),
                "because": reasons,
            }
            if ramp:
                row["ramp"] = {
                    "until": ramp["ends_on"],
                    "fraction": ramp["fraction"],
                    "new_level": ramp["to_level"],
                    "effect_at_new_level": EFFECT.get(new, "deny"),
                    "because_at_new_level": new_reasons,
                    "note": "the effect above is the earlier level's; the gate draws which requests are judged "
                    "at the new level, and the draw is not exported",
                }
            rows.append(row)
    return {
        "generated_from": os.path.abspath(folder),
        "head_of_record": (bdlc.read_record(folder) or [{}])[-1].get("hash"),
        "closed_zones": bnd.get("closed", []),
        "stopped_seats": sorted(
            {s["id"] for s in bdlc.seats(folder) if bdlc.seat_is_stopped(s)}
            | bdlc.stopped_seats(bdlc.read_record(folder))
        ),
        "default": "deny",
        "rows": rows,
        "effects": {
            "allow": "the seat may proceed",
            "allow_with_approval": "only with a named person's approval of this exact content",
            "workspace_only": "output to the seat's workspace; nothing is acted on",
            "person": "a person does this",
            "deny": "refused",
        },
    }


def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'


def selected(select):
    """A selector as a Cedar condition on `context.arguments`, or None where Cedar cannot state it: it has
    no fractions, its whole numbers are limited, and a text that does not print matches no call."""
    tests = []
    for path, wanted in select.items():
        values, at = values_of(wanted), "context"
        for v in [path, *values]:
            if isinstance(v, float) or nonprinting(v) or (isinstance(v, int) and not -(2**63) <= v < 2**63):
                return None
        for step in ["arguments", *path.split(".")]:
            tests.append(f"{at} has {q(step)}")
            at += f"[{q(step)}]"
        said = [q(v) if isinstance(v, str) else json.dumps(v) for v in values]
        tests.append("(" + " || ".join(f"{at} == {v}" for v in said) + ")")
    return " && ".join(dict.fromkeys(tests))


def cedar(t):
    out = [
        "// Generated from an AI-BDLC business folder. Illustrative: adapt the entity types and action names",
        "// to the schema your gateway generates from its tool manifest. The default is deny.",
        f"// Head of the decision record when generated: {t['head_of_record']}",
        "// A rule that reads `context.arguments` states a catalogue selector. The kit's hook also refuses a call",
        "// that gives a selected argument twice under names that nearly agree, which Cedar cannot test.",
        "",
    ]
    for z in t["closed_zones"]:
        out += [
            f"// Closed to every seat: {z}",
            f"forbid (principal, action, resource) when {{ resource has zone && resource.zone == {q(z)} }};",
            "",
        ]
    for s in t["stopped_seats"]:
        out += [f"// Stopped: {s}", f"forbid (principal == Seat::{q(s)}, action, resource);", ""]
    bare = [(r["seat"], r["tool"]) for r in t["rows"] if r["tool"] and "select" not in r]
    for r in t["rows"]:
        head = f"// {r['seat']} / {r['action']} (category {r['category']}, level {r['level']}): {r['effect']}"
        who = f"principal == Seat::{q(r['seat'])}, action == Action::{q(r['tool'] or r['action'])}, resource"
        only = selected(r["select"]) if "select" in r else ""
        if only is None or bare.count((r["seat"], r["tool"])) > 1:
            why = "Its selector cannot be written here" if only is None else "Another action names its tool"
            out += [f"{head}. {why}, so no permit is written and the default refuses it.", ""]
            continue
        if only:
            who += f")\nwhen {{ {only} }}"
        else:
            who += ")"
        if r["effect"] == "allow":
            out += [head, f"permit ({who};", ""]
        elif r["effect"] == "allow_with_approval":
            out += [
                head,
                f"permit ({who}",
                "when { context has approved_content_hash && context.approved_content_hash == context.content_hash };",
                "",
            ]
        elif r["effect"] == "workspace_only":
            out += [
                head,
                f"permit ({who}",
                'when { resource has zone && resource.zone == "workspace" };',
                "",
            ]
        else:
            out += [head + ". No permit is written, so the default refuses it.", ""]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("format", choices=["table", "cedar"])
    ap.add_argument("dir")
    a = ap.parse_args()
    t = table(a.dir)
    print(json.dumps(t, indent=2) if a.format == "table" else cedar(t))


if __name__ == "__main__":
    main()
