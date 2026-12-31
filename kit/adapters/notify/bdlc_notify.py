#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""bdlc_notify: tell a person that work waits for them in their brief.

  bdlc_notify.py FOLDER [--person NAME ...] [--to FILE | --command "PROGRAM ARGS"] [--since STATE_FILE]

For each person with an approval or a question waiting, one plain-text message: how many items wait, the
oldest, one line for each with its id and the summary the brief already shows, and the command that opens
the brief. A message is a pointer back to the kit. It carries no request content beyond that summary, no
key or secret, and it approves nothing: a decision is made only in the kit, by the person.

Delivery is the adopter's own. `--to FILE` appends one JSON object per message (person, count, oldest,
text). `--command` runs a program once for each person with the message on standard input and the name in
the environment variable BDLC_NOTIFY_PERSON. With neither, the messages are printed. The program uses no
network code and names no service.

`--since STATE_FILE` keeps, outside the business folder, the ids already announced, so a person is told of
each item once and reminded only when it has waited longer than `waiting_days_before_flag` since the last
message. The adapter writes nothing in the business folder and nothing to the record.
"""

import argparse
import json
import os
import shlex
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.join(HERE, "..", "..")
sys.path.insert(0, KIT)
import core as bdlc  # noqa: E402  the reference rules, used read-only
from core.base import load  # noqa: E402
from core.waitflag import age_days, queue_items, say_item  # noqa: E402

LISTED = 20  # items named in one message; the brief holds the rest


def inside(path, folder):
    path, folder = os.path.realpath(path), os.path.realpath(folder)
    return path == folder or path.startswith(folder + os.sep)


def read_state(path):
    if not path or not os.path.exists(path):
        return {}
    try:
        got = load(path)
        return {str(k): str(v) for k, v in got["announced"].items()}
    except (OSError, ValueError, KeyError, AttributeError):
        sys.exit(f"ERROR the state file {path} could not be read. Move it aside to announce everything again")


def write_state(path, announced):
    folder = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(dir=folder, prefix=".notify-")
    with os.fdopen(fd, "w") as f:
        json.dump({"announced": announced}, f, indent=1, sort_keys=True)
    os.replace(tmp, path)


def due(items, announced, limit):
    """Items the person has not been told of, and those they were told of that have waited past the
    figure since the last message."""
    out = []
    for x in items:
        told = announced.get(x["id"])
        if told is None or (
            age_days(x) > limit and (bdlc.now() - bdlc.ts(told)).total_seconds() / 86400 >= limit
        ):
            out.append(x)
    return out


def message(folder, who, items):
    n = len(items)
    first = items[0]
    days = int(age_days(first))
    shown = items[:LISTED]
    kit_tool = shlex.quote(os.path.join(os.path.realpath(KIT), "bdlc.py"))
    command = f"python3 {kit_tool} brief {shlex.quote(os.path.realpath(folder))} --person {shlex.quote(who)}"
    lines = [
        f"{n} item{'s' if n != 1 else ''} {'wait' if n != 1 else 'waits'} for {who} in the AI-BDLC folder. "
        f"The oldest, {first['id']}, has waited {days} day{'s' if days != 1 else ''}.",
        "",
        *[f"  {say_item(x)}" for x in shown],
    ]
    if n > len(shown):
        lines.append(f"  and {n - len(shown)} more")
    lines += [
        "",
        "To read each in full and decide, run:",
        f"  {command}",
        "This message approves nothing. A decision is made only in the kit, by the person it is for.",
    ]
    return {"person": who, "count": n, "oldest": {"id": first["id"], "days": days}, "text": "\n".join(lines)}


def deliver(msg, args):
    """Hand one message to the adopter's own means. Returns an error text, or None when it was delivered."""
    if args.to:
        try:
            with open(args.to, "a") as f:
                f.write(json.dumps(msg) + "\n")
        except OSError as e:
            return f"could not append to {args.to} ({e.strerror})"
        return None
    if args.command:
        env = dict(os.environ, BDLC_NOTIFY_PERSON=msg["person"], BDLC_NOTIFY_COUNT=str(msg["count"]))
        try:
            p = subprocess.run(
                shlex.split(args.command),
                input=msg["text"],
                env=env,
                capture_output=True,
                text=True,
                timeout=args.timeout,
            )
        except subprocess.TimeoutExpired:
            return f"the program did not finish in {args.timeout} seconds"
        except (OSError, ValueError) as e:
            return f"the program could not be run ({e})"
        return None if p.returncode == 0 else f"the program exited {p.returncode}: {p.stderr.strip()[:200]}"
    print(msg["text"] + "\n")
    return None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("folder", help="the business folder")
    ap.add_argument(
        "--person",
        action="append",
        help="a listed person to notify; repeat for more. Default: everyone with items waiting",
    )
    where = ap.add_mutually_exclusive_group()
    where.add_argument("--to", metavar="FILE", help="append one JSON object per message to this file")
    where.add_argument("--command", help="a program to run once per person, message on standard input")
    ap.add_argument(
        "--since",
        metavar="STATE_FILE",
        help="keep the ids already announced here, outside the business folder",
    )
    ap.add_argument("--timeout", type=int, default=30, help="seconds the program may run (default 30)")
    args = ap.parse_args(argv)
    for path in (args.to, args.since):
        if path and inside(path, args.folder):
            sys.exit(
                "ERROR the output and state files must be outside the business folder. Name a path elsewhere"
            )
    if args.command and not shlex.split(args.command):
        sys.exit("ERROR --command is empty. Name the program to run")
    try:
        listed = bdlc.people(args.folder)
        rec = bdlc.read_record(args.folder)
        limit = bdlc.policy(args.folder)["waiting_days_before_flag"]
    except (OSError, ValueError, KeyError) as e:
        sys.exit(
            f"ERROR the folder could not be read ({type(e).__name__}). Check the path and run `validate`"
        )
    for who in args.person or ():
        if who not in listed:
            sys.exit("ERROR " + who + " is not a listed person. Listed: " + (", ".join(listed) or "nobody"))
    waiting = queue_items(rec)
    announced = read_state(args.since)
    failed = 0
    for who in sorted(args.person or waiting):
        items = due(waiting.get(who, []), announced, limit) if args.since else waiting.get(who, [])
        if not items:
            continue
        err = deliver(message(args.folder, who, items), args)
        if err:
            failed += 1
            print(f"NOT DELIVERED to {who}: {err}", file=sys.stderr)
            continue
        stamp = bdlc.now().isoformat()
        announced.update({x["id"]: stamp for x in items})
    if args.since:
        still = {x["id"] for items in waiting.values() for x in items}
        write_state(args.since, {k: v for k, v in announced.items() if k in still})
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
