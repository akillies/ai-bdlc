# SPDX-License-Identifier: Apache-2.0
"""Stopping a seat, or all seats, at once, and proving that the stop works."""

import os
import sys

from .base import fail, load, person, save, seat_path, seats
from .gate import decide
from .record import append, read_record, stopped_seats
from .switches import seat_is_stopped


def cmd_stop(a):
    d = a.dir
    person(d, a.by, "stop or resume a seat")
    if not a.all and (not a.seat or not os.path.exists(seat_path(d, a.seat))):
        fail("give --seat with an existing seat, or --all")
    targets = seats(d) if a.all else [load(seat_path(d, a.seat))]
    held = stopped_seats(read_record(d))  # the record says which seats are stopped; the file is a copy
    for s in targets:
        was = s["id"] in held
        if was != a.resume and seat_is_stopped(s) == was:
            print(f"{s['id']}: already {'stopped' if was else 'running'}")
            continue  # nothing to change, so nothing is written to the record
        s["stopped"] = not a.resume
        save(seat_path(d, s["id"]), s)
        append(d, "resume" if a.resume else "stop", seat=s["id"], by=a.by)
        print(f"{s['id']}: {'running' if a.resume else 'stopped'}")


def cmd_stop_test(a):
    """spec §9: the stop must be tested on a schedule. This checks that the
    gate refuses every stopped seat. It cannot see whether a harness calls the gate,
    so the same test should be run through each harness in use."""
    d = a.dir
    ok = True
    for s in seats(d):
        cat = next(iter(s["categories"]), None)
        decision, _, _ = decide(d, {"seat": s["id"], "category": cat}, as_if_stopped={s["id"]})
        ok = ok and decision == "deny"
    person(d, a.by, "run the stop test")
    append(d, "stop_test", passed=ok, by=a.by)
    print("stop test passed" if ok else "STOP TEST FAILED")
    sys.exit(0 if ok else 1)


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd("stop", cmd_stop, "stop a seat, or all seats, at once")
    p.add_argument("--seat")
    p.add_argument("--all", action="store_true")
    p.add_argument("--resume", action="store_true")
    p.add_argument("--by", required=True)
    p = cmd("stop-test", cmd_stop_test, "prove the stop works, and record the test")
    p.add_argument("--by", required=True)
