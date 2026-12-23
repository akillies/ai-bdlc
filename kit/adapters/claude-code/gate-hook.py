#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Pre-tool-use hook: ask the AI-BDLC gate before a seat's tool call runs.

Reads the hook payload on standard input, builds a gate request from the hook
map, and exits 0 to let the call proceed or 2 to block it with the gate's
reasons. Any error blocks the call. Environment: BDLC_DIR (the business folder),
BDLC_SEAT (the seat), BDLC_HOOK_MAP (path to the map; defaults to
<BDLC_DIR>/hook-map.json), BDLC_ANCHOR (where the head of the record is kept).

A rule that carries `action` binds its tool to that action of the seat's
catalogue. The gate is then asked about the catalogue action, with the tool's
input as its arguments, exactly as `act` asks, so one approval covers the
request and the call.

Started with `--done ok` or `--done failed`, as a post-tool hook, it records
what became of a call the gate allowed and blocks nothing.

The hook governs what the seat does through its tools. A harness that also gives
the seat an ungoverned route to the file system is outside what the hook can do.
"""

import hashlib
import json
import os
import re
import subprocess
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.join(HERE, "..", "..", "bdlc.py")
SCHEMA = os.path.join(HERE, "..", "..", "schemas", "hook-map.schema.json")
RULE_KEYS = {
    "tool",
    "action",
    "path_prefix",
    "command",
    "skip",
    "arg_match",
    "category",
    "reach",
    "reversible",
    "correctable",
    "stakes",
    "kind",
    "in_coverage",
    "data_beyond_need",
    "data_class",
    "tokens",
}
PASS_ON = (
    "category",
    "reach",
    "reversible",
    "correctable",
    "stakes",
    "kind",
    "in_coverage",
    "data_beyond_need",
    "data_class",
    "tokens",
)


def inside(path, root, fold=False):
    """True when the fully resolved path sits inside the resolved root. With fold,
    compare without regard to case or Unicode form, for file systems that ignore them."""
    path, root = os.path.realpath(path), os.path.realpath(root)
    if fold:
        path, root = (unicodedata.normalize("NFC", x).casefold() for x in (path, root))
    return path == root or path.startswith(root + os.sep)


# An argument whose name suggests a location. A call may name several (move, copy, upload), and the
# seat chooses their order, so every one is checked against closed zones and against a rule's prefix.
LOCATION = re.compile(r"path|file|dir|folder|dest|target|source|location", re.IGNORECASE)


def bad_text(text, limit):
    return len(text.encode()) > limit or any(not c.isprintable() for c in text)


def decide(payload, folder, seat, rules):
    tool, tin = payload.get("tool_name", ""), payload.get("tool_input") or {}
    if not isinstance(tool, str) or not isinstance(tin, dict):
        return 2, "malformed payload"
    paths = [v for k, v in tin.items() if LOCATION.search(k)]
    command = tin.get("command", "")
    if any(not isinstance(v, str) for v in paths) or not isinstance(command, str):
        return 2, "malformed path or command"
    raw = paths[0] if paths else ""
    if bad_text(raw, 1024) or bad_text(command, 4096):
        return 2, "the path or command is too long or contains control characters"
    for r in rules:
        if not isinstance(r, dict) or set(r) - RULE_KEYS or "tool" not in r:
            return 2, "the hook map has a rule with an unknown or missing key. A person must correct it"
    with open(os.path.join(folder, "seats", seat + ".json")) as f:
        if json.load(f).get("stopped"):
            return 2, "this seat is stopped."

    def absolute(x):
        return os.path.join(folder, x) if x and not os.path.isabs(x) else x

    with open(os.path.join(folder, "BOUNDARIES.json")) as f:
        closed = json.load(f).get("closed", [])
    for x in paths:  # every path the call names is checked, whatever its argument is called
        if bad_text(x, 1024):
            return 2, "a path is too long or contains control characters"
        if x and any(
            inside(absolute(x), z if os.path.isabs(z) else os.path.join(folder, z), fold=True) for z in closed
        ):
            return 2, "that location is closed to every seat."
    for r in rules:
        if not matches(r, tool, tin, command, [absolute(x) for x in paths], folder):
            continue
        if "action" in r:
            return ask_bound(r, folder, seat, tool, tin)
        if r.get("skip"):
            return 0, ""
        return ask_gate(r, folder, seat, tool, tin, raw or command)
    return 2, f"no rule covers this use of '{tool}' for this seat."


def matches(r, tool, tin, command, targets, folder):
    """Whether one rule of the hook map covers this call."""
    if not re.fullmatch(r["tool"], tool):
        return False
    if "path_prefix" in r:
        # Every location the call names must sit under the prefix. Links and ".." are resolved
        # before comparing, so a path cannot climb out.
        allowed = os.path.join(folder, r["path_prefix"])
        if not targets or not all(t and inside(t, allowed) for t in targets):
            return False
    if "command" in r and not re.fullmatch(r["command"], command):  # the exact string the shell would run
        return False
    if "arg_match" in r:  # for connector tools: match on an argument, such as a channel or a folder id
        wanted = r["arg_match"]
        if not isinstance(wanted, dict):
            return False
        return all(isinstance(tin.get(k), str) and re.fullmatch(str(v), tin[k]) for k, v in wanted.items())
    return True


def ask_gate(r, folder, seat, tool, tin, subject):
    """Put the call to the gate, with the risk figures a person wrote into the rule."""
    req = {k: r[k] for k in PASS_ON if k in r}
    # The approval a person gives is for this content and no other.
    digest = hashlib.sha256(json.dumps(tin, sort_keys=True).encode()).hexdigest()
    shown = json.dumps(tin, sort_keys=True, ensure_ascii=False)
    if len(shown) > 4000:
        return 2, (
            "the call is too long to show a person in full. Shorten it, or write the content to a "
            "workspace file first."
        )
    req.update(
        seat=seat,
        action=tool,
        summary=f"{tool}: {subject}"[:200],
        action_hash=digest,
        detail="".join(c if c.isprintable() else " " for c in shown),
    )
    p = subprocess.run(
        [sys.executable, KIT, "gate", folder, "--request", json.dumps(req)],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if p.returncode == 0:
        return 0, ""
    try:
        shadow = json.loads(p.stdout).get("decision") == "shadow"
    except ValueError:
        shadow = False
    if shadow and r.get("path_prefix", "").startswith("workspace/"):
        return 0, ""  # an Observer may write shadow output to its own workspace, and nowhere else
    return 2, "this action may not proceed now.\n" + p.stdout


def ask_bound(r, folder, seat, tool, tin):
    """Put the call to the gate as the catalogue action the rule names. The catalogue supplies the
    risk figures and `act` builds the request, so the request is the one the seat's own
    `request_action` makes for the same arguments. Nothing here is taken from the caller but the
    tool's name and its input."""
    if r.get("skip"):
        return (
            2,
            "the hook map has a rule that both skips the gate and names an action. A person must correct it",
        )
    with open(os.path.join(folder, "actions", seat + ".json")) as f:
        listed = [x for x in json.load(f)["actions"] if x.get("name") == r["action"]]
    if len(listed) != 1 or listed[0].get("tool") != tool:
        return 2, (
            f"the hook map binds '{tool}' to the action '{r['action']}', and this seat's catalogue does not. "
            "A person must run `harness` again."
        )
    stale = sorted(k for k in PASS_ON if k in r and r[k] != listed[0].get(k))
    if stale:
        return 2, (
            f"the hook map and the catalogue disagree about {', '.join(stale)} for the action '{r['action']}'. "
            "The catalogue is the source. A person must run `harness` again."
        )
    given = json.dumps(tin, sort_keys=True)
    if len(given) > 16384:
        return 2, "the call is too long to show a person in full. Shorten it."
    # Each value is joined to its option, so a value that begins with a dash is still read as a value.
    call = [f"--seat={seat}", f"--action={r['action']}", f"--tool={tool}", f"--args={given}"]
    p = subprocess.run(
        [sys.executable, KIT, "act", folder, *call],
        capture_output=True,
        text=True,
        timeout=30,
    )
    try:
        allowed = json.loads(p.stdout).get("decision") == "allow"
    except ValueError:
        allowed = False
    if p.returncode == 0 and allowed:
        return 0, ""
    # A Level 0 answer of `shadow` is a refusal here: a bound tool acts outside the workspace.
    return 2, "this action may not proceed now.\n" + p.stdout


def report(payload, folder, seat, rules, outcome):
    """After a call: record what became of it against the gate entry that allowed it. A call a rule
    lets through without the gate has no entry, and nothing is recorded for it."""
    tool, tin = payload.get("tool_name", ""), payload.get("tool_input") or {}
    if not isinstance(tool, str) or not isinstance(tin, dict):
        return 1, "malformed payload"
    paths = [v for k, v in tin.items() if LOCATION.search(k)]
    command = tin.get("command", "")
    if any(not isinstance(v, str) for v in paths) or not isinstance(command, str):
        return 1, "malformed path or command"
    targets = [os.path.join(folder, x) if x and not os.path.isabs(x) else x for x in paths]
    rule = next((r for r in rules if matches(r, tool, tin, command, targets, folder)), None)
    if rule is None or (rule.get("skip") and "action" not in rule):
        return 0, ""
    p = subprocess.run(
        [sys.executable, KIT, "done", folder, f"--seat={seat}", f"--tool={tool}", f"--outcome={outcome}"]
        + ["--args=" + json.dumps(tin, sort_keys=True)],
        capture_output=True,
        text=True,
        timeout=30,
    )
    return (
        (0, "") if p.returncode == 0 else (1, "the outcome was not recorded. " + (p.stderr or p.stdout)[:300])
    )


def read_map(path):
    """The rules of the hook map, checked against its schema. A map that does not fit is not used."""
    sys.path.insert(0, os.path.join(HERE, "..", ".."))
    from core.schemas import check

    with open(path) as f:
        found = json.load(f)
    with open(SCHEMA) as f:
        schema = json.load(f)
    errs = []
    check(found, schema, "hook map", errs)
    if errs:
        raise ValueError("the hook map is not in the form its schema states. " + errs[0])
    return found["rules"]


def main():
    # Only the two exact forms make this a post-tool hook. Any other argument refuses the call.
    after = sys.argv[1:] if sys.argv[1:] in (["--done", "ok"], ["--done", "failed"]) else []
    try:
        if sys.argv[1:] and not after:
            raise ValueError("the hook takes no argument, or `--done ok`, or `--done failed`")
        folder, seat = os.environ["BDLC_DIR"], os.environ["BDLC_SEAT"]
        if not re.fullmatch(r"[A-Za-z0-9._-]+", seat):
            raise ValueError("seat")
        map_path = os.environ.get("BDLC_HOOK_MAP") or os.path.join(folder, "hook-map.json")
        if not os.path.exists(map_path):
            raise FileNotFoundError(f"no hook map at {map_path}")
        rules = read_map(map_path)
        if after:
            code, msg = report(json.load(sys.stdin), folder, seat, rules, after[1])
        else:
            code, msg = decide(json.load(sys.stdin), folder, seat, rules)
    except BaseException as e:  # fail closed: an error must never let a call through
        code, msg = 2, f"hook error ({type(e).__name__}: {str(e)[:200]}). Refused."
    if after:  # a post-tool hook cannot block a call that has already run; it reports and no more
        try:
            if code:
                print("AI-BDLC: " + msg, file=sys.stderr)
                sys.stderr.flush()
        except Exception:
            pass
        os._exit(0 if code == 0 else 1)
    try:
        if code:
            print("AI-BDLC gate: " + msg, file=sys.stderr)
            sys.stderr.flush()
    except Exception:
        pass
    os._exit(0 if code == 0 else 2)  # never any code other than 0 or 2


if __name__ == "__main__":
    main()
