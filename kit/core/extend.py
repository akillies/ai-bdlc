# SPDX-License-Identifier: Apache-2.0
"""Layers: optional modules that extend the kit without changing it (see kit/EXTENDING.md)."""

import glob
import json
import os
import sys

from .base import KIT


def load_layers():
    """Layers extend the kit without changing it. Each is a module in
    kit/layers/ and may define any of: register, validate, watch, score, order,
    brief, levers (see kit/EXTENDING.md). Layers load only from the kit's own
    folder, never from a business folder, so a business's files cannot add code."""
    import importlib.util

    out = []
    # An operator may keep further layers outside the kit (for example private ones) and name
    # their folders in BDLC_LAYERS. The operator sets that, never a seat or a business file.
    folders = [os.path.join(KIT, "layers")] + [
        p for p in os.environ.get("BDLC_LAYERS", "").split(os.pathsep) if p
    ]
    for path in [f for folder in folders for f in sorted(glob.glob(os.path.join(folder, "*.py")))]:
        name = os.path.basename(path)[:-3]
        if name.startswith("_"):
            continue
        spec = importlib.util.spec_from_file_location("bdlc_layer_" + name, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.LAYER = name
        out.append(mod)
    return out


LAYERS = load_layers()


def lacking(d):
    """The modules a folder declares that this kit has not loaded. A folder made by an earlier kit
    declares none, and is read as before. A declared module adds rules, so a kit without it would run
    the folder under fewer rules than its people agreed to. That is refused, never worked around."""
    mark = os.path.join(d, "bdlc.json")
    if not os.path.exists(mark):
        return []
    with open(mark) as f:
        declared = json.load(f).get("modules") or []
    if not isinstance(declared, list):
        return ["(the list in bdlc.json is not a list)"]
    have = {m.LAYER for m in LAYERS}
    return [str(m) for m in declared if m not in have]


def core():
    return sys.modules[__package__]


def each(hook):
    return [getattr(m, hook) for m in LAYERS if hasattr(m, hook)]


HOOKS = ("register", "validate", "watch", "score", "order", "consumes", "notes", "brief", "levers", "caution")


LAYER_COMMANDS = []


def cmd_layers(a):
    if getattr(a, "json", False):
        print(json.dumps({"layers": [m.LAYER for m in LAYERS], "commands": LAYER_COMMANDS}))
        return
    for m in LAYERS:
        print(f"  {m.LAYER:<14}{(m.__doc__ or '').strip().splitlines()[0] if m.__doc__ else ''}")
        print(f"  {'':<14}adds: " + ", ".join(h for h in HOOKS if hasattr(m, h)))
    if not LAYERS:
        print("  no layers loaded: the core specification only")


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd("layers", cmd_layers, "list the layers this kit has loaded and what each adds")
    p.add_argument("--json", action="store_true")
