# SPDX-License-Identifier: Apache-2.0
"""The command line."""

import argparse

from . import (
    adoption,
    approvals,
    checks,
    documents,
    engineering,
    entry,
    extend,
    gate,
    inventory,
    learning,
    levels,
    levers,
    log,
    metering,
    packs,
    ranking,
    record,
    roster,
    stop,
)
from .base import locked
from .extend import LAYER_COMMANDS, core, each

MODULES = (
    packs,
    documents,
    roster,
    engineering,
    checks,
    adoption,
    ranking,
    gate,
    approvals,
    log,
    levels,
    metering,
    stop,
    entry,
    inventory,
    levers,
    learning,
    record,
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
    before = set(sub.choices)
    for fn in each("register"):
        fn(core(), cmd)
    LAYER_COMMANDS[:] = sorted(set(sub.choices) - before)
    extend.register(cmd)
    a = ap.parse_args()
    if a.cmd in ("hud", "init", "anchor"):
        a.fn(a)
        return
    with locked(a.dir):
        a.fn(a)
