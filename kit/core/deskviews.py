# SPDX-License-Identifier: Apache-2.0
"""Read-only views for the desk: the rehearsal table, the wiring audit and the ontology.

Each answers one GET route. The rehearsal and the wiring audit are the kit's own commands run as a
separate process with a fixed argument list, so the desk reads what the command prints and writes
nothing. The ontology is read from its file."""

import json
import os
import subprocess
import sys

from .base import KIT, load, seats
from .deskfields import DESK_ID, DeskRefusal
from .switches import restricts

TOOL = os.path.join(KIT, "bdlc.py")
HEADS = (
    ("faults", "Faults: declared, and nothing can reach it"),
    ("notices", "Notices: worth a look, and no fault"),
    ("stored_not_acted_on", "The kit stores these and does not act on them yet"),
    ("candidates_to_retire", "Candidates to retire: nothing in the record names them lately"),
)


def _json_of(d, argv):
    """What one read-only command prints as JSON. A command that exits 1 for a fault still printed it."""
    try:
        p = subprocess.run(
            [sys.executable, TOOL, argv[0], d, *argv[1:]],
            capture_output=True,
            text=True,
            timeout=120,
            stdin=subprocess.DEVNULL,
        )
        return json.loads(p.stdout)
    except (subprocess.TimeoutExpired, ValueError, OSError):
        pass
    raise DeskRefusal("The kit could not produce this view. Open Check and run Check the files.")


def desk_rehearse(d, seat):
    """For one seat, the gate's answer for each catalogue action at each level. Nothing is recorded."""
    if not isinstance(seat, str) or not DESK_ID.fullmatch(seat) or seat not in {s["id"] for s in seats(d)}:
        raise DeskRefusal(f"There is no seat called '{str(seat)[:40]}'.")
    return _json_of(d, ["rehearse", f"--seat={seat}", "--json"])


def desk_wiring(d):
    """The wiring audit as the command prints it, with the headings the command uses."""
    got = _json_of(d, ["wiring", "--json"])
    return {"ok": True, "heads": [[k, h] for k, h in HEADS], **{k: got.get(k, []) for k, _ in HEADS}}


def desk_ontology(d):
    """The kinds the business knows about, which are personal data, and which wait for approval."""
    path = os.path.join(d, "ONTOLOGY.json")
    try:
        kinds = load(path).get("kinds") or []
    except (OSError, ValueError, AttributeError):
        raise DeskRefusal("This business has no readable ontology file. Open Check.") from None
    rows = [
        {
            "kind": k["kind"],
            "status": k.get("status", ""),
            "personal_data": restricts(k, "personal_data"),  # as the gate reads it
            "description": str(k.get("description") or "")[:300],
            "proposed_by": k.get("proposed_by") or "",
        }
        for k in kinds
        if isinstance(k, dict) and isinstance(k.get("kind"), str)
    ]
    return {"ok": True, "kinds": rows, "pending": [r["kind"] for r in rows if r["status"] == "proposed"]}
