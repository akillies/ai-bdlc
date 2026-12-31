# SPDX-License-Identifier: Apache-2.0
"""The command line."""

import argparse
import os

from . import (
    adoption,
    approvals,
    binding,
    checks,
    desk,
    documents,
    engineering,
    entry,
    export,
    extend,
    gate,
    inventory,
    learning,
    levels,
    levers,
    log,
    metering,
    ontology,
    packs,
    ramp,
    ranking,
    reconcile,
    record,
    rehearse,
    replay,
    rights,
    roster,
    signing,
    statement,
    stop,
    week,
    wiring,
)
from .base import declared_actor, fail, locked
from .extend import LAYER_COMMANDS, core

MODULES = (
    packs,
    export,
    ontology,
    documents,
    roster,
    engineering,
    checks,
    adoption,
    ranking,
    gate,
    rehearse,
    replay,
    ramp,
    binding,
    reconcile,
    approvals,
    rights,
    log,
    levels,
    metering,
    stop,
    entry,
    inventory,
    levers,
    learning,
    week,
    record,
    statement,
    signing,
    desk,
    wiring,
)


def main():
    ap = argparse.ArgumentParser(
        prog="bdlc.py",
        description="bdlc: reference tool for the AI-BDLC specification.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="To start: init, then compass, then brief each morning, approve what waits, and sign priorities "
        "each week.\n\nProvided as is, with no warranty. The tool applies rules; it does not authenticate people or "
        "isolate an agent. See the trust model in kit/README.md.",
    )
    sub = ap.add_subparsers(dest="cmd", required=True)

    def cmd(name, fn, help_):
        p = sub.add_parser(name, help=help_)
        p.add_argument("dir", help="the business folder")
        p.set_defaults(fn=fn)
        return p

    for module in MODULES:
        module.register(cmd)
    before, owner = set(sub.choices), {}
    for m in extend.LAYERS:
        if hasattr(m, "register"):
            had = set(sub.choices)
            m.register(core(), cmd)
            owner.update({c: m.LAYER for c in set(sub.choices) - had})
    LAYER_COMMANDS[:] = sorted(set(sub.choices) - before)
    extend.register(cmd)
    a = ap.parse_args()
    try:
        declared_actor()  # a value that is no seat is refused before any command reads it as nobody
        # A seat can always be stopped, and `validate` shows what is wrong. Neither lets a seat act.
        still = a.cmd in ("init", "validate") or a.cmd == "stop" and not a.resume
        if not still and extend.too_old(a.dir):
            fail(extend.too_old(a.dir))
        if a.cmd in ("hud", "desk", "init", "anchor"):
            a.fn(a)
            return
        if not any(os.path.exists(os.path.join(a.dir, f)) for f in ("bdlc.json", "COMPASS.json")):
            fail(f"'{a.dir}' is not a business folder. Check the name, or create one with `init`")
        if a.cmd != "layers" and extend.lacking(a.dir):
            fail(
                "this folder declares a module this kit does not have: "
                + ", ".join(extend.lacking(a.dir))
                + ". The module carries rules the folder's people agreed to, so nothing is done without "
                "it. Install the module, or run a kit that has it (`layers` lists what this one has)"
            )
        if a.cmd in owner and owner[a.cmd] not in {m.LAYER for m in extend.applied(a.dir)}:
            fail(
                f"`{a.cmd}` belongs to the module '{owner[a.cmd]}', which this folder does not declare. "
                f"The person who decides adds it with `modules {a.dir} --declare {owner[a.cmd]} --by NAME`"
            )
        actor = declared_actor()
        if actor.startswith("seat:") and getattr(a, "seat", None) not in (None, actor[5:]):
            fail("a seat speaks for itself only, and this names another seat")
        with locked(a.dir):
            a.fn(a)
    except (KeyError, TypeError, AttributeError, ValueError, IndexError, OSError, RecursionError) as e:
        if os.environ.get("BDLC_DEBUG") == "1":
            raise
        # A fault the kit did not foresee: almost always a file, a date or a figure in a shape it cannot read.
        fail(
            f"`{a.cmd}` could not finish: a file, a date or a figure is not in the form the kit expects "
            f"({type(e).__name__}: {e}). Run `validate` on the folder. If it reports nothing, this is a "
            "defect to report; BDLC_DEBUG=1 shows the full trace"
        )
