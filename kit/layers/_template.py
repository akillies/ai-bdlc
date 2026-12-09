# SPDX-License-Identifier: Apache-2.0
"""One line saying what this layer adds. Shown by `bdlc.py layers`.

To make a layer: copy this file to kit/layers/<name>.py (no leading underscore),
keep the functions you need and delete the rest. Every function is optional.
`core` is the kit's main module: use core.load, core.save, core.append,
core.read_record, core.person, core.people, core.fail, core.now, core.ts,
core.validate_file. A layer never writes the record except through core.append,
and never accepts a person's name without core.person.
"""


def register(core, cmd):
    """Add commands. `cmd(name, function, help)` returns an argparse parser that
    already takes the business folder as its first argument."""

    def hello(a):
        print(f"{len(core.people(a.dir))} listed people in {a.dir}")

    cmd("hello", hello, "an example command")


def validate(core, d, errs):
    """Append a plain sentence to `errs` for each problem in the folder's files."""


def caution(core, d, request):
    """Return None, or (decision, reason) to make the gate more cautious about one request: "deny",
    "person_does", "person_leads" or "needs_approval". A layer cannot make the gate less cautious."""
    return None


def watch(core, d):
    """Return a list of flags for the scheduled check, each a plain sentence."""
    return []


def score(core, d, item):
    """Return (multiplier, inputs) for one priority item. `inputs` maps each
    dimension this layer covers to {"value": ..., "from": ...}. A dimension must
    have one source and must not repeat a dimension another layer covers."""
    return 1.0, {}


def order(core, d, first, ranked, parked):
    """Reorder or park ranked items. Return the three lists."""
    return first, ranked, parked


def brief(core, d, people):
    """Return lines to add to a person's brief. `people` is who they decide for."""
    return []


def levers(core, d):
    """Return lines to add to the one-page view."""
    return []
