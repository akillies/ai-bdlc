# SPDX-License-Identifier: Apache-2.0
"""The kit's core: the rules of the AI-BDLC specification, as a set of small modules.

This package is the object a layer receives as `core` (see kit/EXTENDING.md). Every public name of every
module is available on it, so `core.load`, `core.append` and the rest work wherever they live.
"""

import types

from . import (
    adoption,
    approvals,
    base,
    binding,
    breaker,
    checks,
    demotion,
    desk,
    deskfields,
    deskkeys,
    deskstate,
    desktools,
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
    outcomes,
    packs,
    ramp,
    ranking,
    reconcile,
    record,
    rehearse,
    replay,
    rights,
    roster,
    routes,
    schemas,
    screen,
    seal,
    selectors,
    signing,
    statement,
    stop,
    switches,
    terminal,
    verbatim,
    wiring,
    zones,
)

MODULES = (
    base, extend, schemas, seal, screen, record, rights, packs, export, ranking, zones, selectors, gate, outcomes,
    binding, reconcile, breaker, approvals, ramp, rehearse, replay, documents, ontology, roster,
    engineering, checks, entry, metering, demotion, levels, log, stop, learning, adoption, levers, inventory, statement,
    signing, deskkeys, switches, terminal, deskfields, desktools, deskstate, desk, wiring,
    verbatim, routes,
)  # fmt: skip

for _module in MODULES:
    for _name, _value in vars(_module).items():
        if _name.startswith("_") or _name == "register" or isinstance(_value, types.ModuleType):
            continue
        if globals().get(_name, _value) is not _value:
            raise ImportError(f"core: '{_name}' is defined in more than one module")
        globals()[_name] = _value
