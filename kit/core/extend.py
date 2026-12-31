# SPDX-License-Identifier: Apache-2.0
"""Layers: optional modules that extend the kit without changing it (see kit/EXTENDING.md)."""

import glob
import json
import os
import re
import sys

from .base import KIT, KIT_VERSION, clean, load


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


# The folder's mark, bdlc.json, says what kind of thing the folder is and under which contract it is
# read. A kit that meets a contract it does not know stops, as it does for a module it does not have.
API = "ai-bdlc/v1"
KIND = "BusinessFolder"
# `profile` and `unit` are reserved: a later version reads them, and this one keeps them as written.
MARK_NAMES = (
    "apiVersion", "kind", "specification", "created", "migrated", "modules", "stage", "profile", "unit", "ext",
    "requires_kit",
)  # fmt: skip


def mark(d):
    path = os.path.join(d, "bdlc.json")
    if not os.path.exists(path):
        return {}
    stated = load(path)
    return stated if isinstance(stated, dict) else {}


def declared(d):
    """The modules a folder declares, as (name, version or None), or None where it declares nothing.
    A module is written as its name, or as an object with `id` and, where it matters, `version`."""
    stated = mark(d).get("modules")
    if not isinstance(stated, list):
        return None
    return [(m.get("id"), m.get("version")) if isinstance(m, dict) else (m, None) for m in stated]


def lacking(d):
    """What a folder asks for that this kit cannot give: a contract it does not know, or a declared
    module it has not loaded. A folder made by an earlier kit declares neither, and is read as before.
    A declared module adds rules, so a kit without it would run the folder under fewer rules than its
    people agreed to. That is refused, never worked around."""
    m = mark(d)
    out = []
    if m.get("apiVersion", API) != API:
        out.append(f"the contract {m['apiVersion']!r} (this kit reads {API})")
    if m.get("kind", KIND) != KIND:
        out.append(f"the kind {m['kind']!r} (this kit reads {KIND})")
    if "modules" in m and not isinstance(m["modules"], list):
        return out + ["(the list of modules in bdlc.json is not a list)"]
    have = {x.LAYER: str(getattr(x, "VERSION", "")) for x in LAYERS}
    for name, version in declared(d) or []:
        if name not in have:
            out.append(str(name))
        elif version and have[name] and str(version).split(".")[0] != have[name].split(".")[0]:
            out.append(f"{name} {version} (this kit has {name} {have[name]})")
    return out


# What a folder may hold that an earlier kit would read past or read wrongly, and the version that reads it.
NEEDS = {"ramp": "0.8.3", "selectors": "0.8.3", "superseded reports": "0.8.3", "checked quotes": "0.8.3"}


MALFORMED = "malformed"  # what `required_kit` gives as the version for a value that states none


def as_version(text):
    """A version as numbers that compare, or None for text that is not one."""
    parts = text.split(".") if isinstance(text, str) else []
    return tuple(map(int, parts)) if parts and all(re.fullmatch("[0-9]{1,6}", x) for x in parts) else None


def required_kit(d):
    """The least kit version the folder states it needs and what for, as (version, [features]), or (None, [])."""
    stated = mark(d).get("requires_kit")
    if stated is None:
        return None, []
    fits = (
        isinstance(stated, dict) and as_version(stated.get("version")) and isinstance(stated.get("for"), list)
    )
    return (stated["version"], [str(x) for x in stated["for"]]) if fits else (MALFORMED, [])


def too_old(d):
    """Why this kit may not be used on the folder, or None: the folder has used what a later kit brought, or
    states its need in a form that cannot be read, which is taken as the same."""
    version, uses = required_kit(d)
    if version is None or version != MALFORMED and as_version(version) <= as_version(KIT_VERSION):
        return None
    if version == MALFORMED:
        what = "`requires_kit` in bdlc.json is malformed, so which kit this folder needs cannot be read. This kit is "
        act = "Correct the field"
    else:
        what = f"this folder needs kit {clean(version, 40)} or later (`requires_kit` in bdlc.json), and this kit is "
        act = "Update the kit, or correct the field if somebody typed it"
    return (
        f"{what}{KIT_VERSION}. "
        + (f"It uses {clean(', '.join(uses), 200)}, which this kit would misread. " if uses else "")
        + f"This kit accepts a version up to {KIT_VERSION}, written as "
        f'{{"version": "{KIT_VERSION}", "for": ["ramp"]}}. Only `validate` and `stop` run until then. {act}'
    )


def with_need(d, feature):
    """The folder's mark once `feature` is used in it, or None where the mark says so already, or there is none."""
    m, (version, uses) = mark(d), required_kit(d)
    if not m or feature in uses:
        return None
    least = max([NEEDS[feature], *([version] if as_version(version) else [])], key=as_version)
    return dict(m, requires_kit={"version": least, "for": sorted([*uses, feature])})


def applied(d):
    """The loaded modules whose rules apply to this folder. A folder that declares its modules is run
    under exactly those: a module the kit happens to have and the folder never named changes nothing
    there, so two kits given the same folder reach the same decisions. A folder that declares nothing
    is read as before, under whatever is loaded."""
    names = declared(d) if d else None
    if names is None:
        return list(LAYERS)
    wanted = {n for n, _ in names}
    return [m for m in LAYERS if m.LAYER in wanted]


def core():
    return sys.modules[__package__]


def each(hook, d=None):
    """Every loaded module's `hook`. With a folder, only the modules that folder is run under."""
    return [getattr(m, hook) for m in applied(d) if hasattr(m, hook)]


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


def cmd_modules(a):
    """What the folder is run under, and the one way a module is added to it."""
    from .base import fail, load, person, save
    from .record import append

    d = a.dir
    names = declared(d)
    if not a.declare:
        if names is None:
            print(
                "this folder declares no modules: it is read under the core and whatever the kit has loaded"
            )
        for name, version in names or []:
            here = "" if name in {m.LAYER for m in LAYERS} else "  (this kit does not have it)"
            print(f"  {name}{' ' + str(version) if version else ''}{here}")
        return
    person(d, a.by, "declare a module")
    decider = load(os.path.join(d, "roles", "role-map.json")).get("decider")
    if decider and a.by != decider:
        fail(
            f"a module adds rules to the whole folder, so it is declared by {decider}, who decides for this business"
        )
    if a.declare not in {m.LAYER for m in LAYERS}:
        fail(f"this kit has no module '{a.declare}' (`layers` lists what it has)")
    if a.declare in {n for n, _ in names or []}:
        fail(f"'{a.declare}' is already declared")
    m = mark(d)
    # A folder that declared nothing was read under everything loaded. Its first declaration names all
    # of that, so declaring one module never quietly takes another's rules away.
    was = [x for x, _ in names] if names is not None else [x.LAYER for x in LAYERS if a.declare != x.LAYER]
    m["modules"] = (m["modules"] if names is not None else was) + [a.declare]
    save(os.path.join(d, "bdlc.json"), m)
    e = append(d, "module_declared", name=a.declare, added=[a.declare], by=a.by, note=a.why or "")
    print(f"{e['id']}: this folder is now run under " + ", ".join([*was, a.declare]))


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd("layers", cmd_layers, "list the layers this kit has loaded and what each adds")
    p.add_argument("--json", action="store_true")
    p = cmd("modules", cmd_modules, "list the modules this folder is run under, or declare one")
    p.add_argument("--declare", help="the name of a module this kit has loaded")
    p.add_argument("--by", help="the person who decides for this business")
    p.add_argument("--why", help="a note kept with the entry")
