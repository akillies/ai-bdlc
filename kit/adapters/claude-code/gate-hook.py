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
request and the call. Where several actions name one tool, each rule carries the
action's `select`, and a call no selector matches is refused as unlisted.

Started with `--done ok` or `--done failed`, as a post-tool hook, it records
what became of a call the gate allowed and blocks nothing.

Before any rule, every path the call names is found, at any depth of its input
and in a command string, and refused when it is inside a closed location of
BOUNDARIES.json or, for a write, outside the seat's workspace.

The hook governs what the seat does through its tools. A harness that also gives
the seat an ungoverned route to the file system is outside what the hook can do.
"""

import hashlib
import json
import os
import re
import subprocess
import sys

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
    "select",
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
    "moves_money",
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
    "moves_money",
)


sys.path.insert(0, os.path.join(HERE, "..", ".."))


def inside(path, root):
    """True when the fully resolved path sits inside the resolved root."""
    path, root = os.path.realpath(path), os.path.realpath(root)
    return path == root or path.startswith(root + os.sep)


def bad_text(text, limit):
    return len(text.encode()) > limit or any(not c.isprintable() for c in text)


def touched(tool, tin):
    """The paths the call names and those it writes, as the kit derives them for the gate. Raises
    ValueError for input that cannot be read."""
    from core.binding import touched as derive

    return derive(tool, tin)


def rule_fault(rules):
    """Why the rules of the map cannot be used, or None."""
    for r in rules:
        if not isinstance(r, dict) or set(r) - RULE_KEYS or "tool" not in r:
            return "the hook map has a rule with an unknown or missing key. A person must correct it"
        if "select" in r and "action" not in r:
            return (
                "the hook map has a rule with `select` and no `action`. A person must correct it: `arg_match` is "
                "the key for a rule written by hand"
            )
    return None


def decide(payload, folder, seat, rules):
    if not isinstance(payload, dict):
        return (
            2,
            "the hook was given something other than a tool call. "
            "It expects a JSON object with tool_name and tool_input.",
        )
    tool, tin = payload.get("tool_name", ""), payload.get("tool_input") or {}
    if not isinstance(tool, str) or not isinstance(tin, dict):
        return 2, "malformed payload: tool_name must be text and tool_input an object."
    command = tin.get("command", "")
    try:
        paths, writes = touched(tool, tin)
    except ValueError as e:
        return 2, f"{e}."
    if not isinstance(command, str):
        return 2, "malformed path or command"
    raw = paths[0] if paths else ""
    if bad_text(command, 4096) or any(bad_text(x, 1024) for x in paths):
        return 2, "the path or command is too long or contains control characters"
    fault = rule_fault(rules)
    if fault:
        return 2, fault
    from core.base import load, wrong_seat_file
    from core.binding import buried, encloses, unreadable, watched
    from core.switches import seat_is_stopped
    from core.zones import out_of_bounds

    path = os.path.join(folder, "seats", seat + ".json")
    held = load(path)
    if wrong_seat_file(path, held):
        return 2, wrong_seat_file(path, held) + "."
    if seat_is_stopped(held):  # as the gate reads it
        return 2, "this seat is stopped."
    exact = any(names_exactly(r, tool, command) for r in rules)
    try:  # a word that cannot be split, at any depth of the command, is refused and never passed
        paths += [
            x for x in watched(folder, seat, tin) if x not in paths
        ]  # a closed place, whatever the argument is named
        shaky = unreadable(folder, command, seat)
        hidden = buried(folder, command)  # a closed name inside a larger word of the command
    except ValueError as e:
        return 2, f"{e}."
    if shaky and not exact:
        return 2, shaky + "."
    # Every path the call names, at any depth and in its command, against what the boundaries close and
    # the seat's workspace. This holds for a rule that skips the gate as much as for one that asks it.
    refused = (
        out_of_bounds(folder, seat, {"paths": paths, "writes": writes})
        or encloses(folder, tin)
        or ramp_key_reached(folder, seat, tin, command)
    )
    if refused:
        return 2, refused + "."
    if hidden and not exact:
        return 2, hidden + "."

    def absolute(x):
        return os.path.join(folder, os.path.expanduser(x)) if x and not os.path.isabs(x) else x

    r, held = governing(rules, tool, tin, command, [absolute(x) for x in paths], folder)
    if r is None and held:
        return ask_unselected(folder, seat, tool, tin)
    if r is None:
        return 2, f"no rule covers this use of '{tool}' for this seat."
    if "action" in r:
        return ask_bound(r, folder, seat, tool, tin, paths, writes)
    if r.get("skip"):
        return 0, ""
    return ask_gate(r, folder, seat, tool, tin, raw or command, paths, writes)


def governing(rules, tool, tin, command, targets, folder):
    """The first rule that covers a call, or None, and whether the tool is held by rules with a selector.
    Once a rule with a selector names the tool, only another such rule can cover the call, so a call no
    selector matches never falls to a wider rule further down."""
    held = False
    for r in rules:
        if held and "select" not in r:
            continue
        if matches(r, tool, tin, command, targets, folder):
            return r, held
        held = held or ("select" in r and re.fullmatch(r["tool"], tool) is not None)
    return None, held


def ramp_key_reached(folder, seat, tin, command):
    """Why a call could reach the ramp key named by BDLC_RAMP_KEY, or None. The key is closed to the seat
    as a closed location is: a value naming it or a folder above it, its path inside a word, a command that
    names the variable, or a command with a character that leaves its words unsure. No rule of the map lets
    it through, an exact one included. Commands that read the whole environment or hide the path can still
    reveal it, and the real protection is a key file the seat's account cannot read. The settings line sets
    the variable for this process alone, so a command of the seat inherits it only where the harness was
    started from a shell that exports it."""
    from core.binding import UNSURE, as_path, command_words, every_text, plain_path
    from core.zones import contained, resolved, workspace_of

    named = os.environ.get("BDLC_RAMP_KEY")
    if not named:
        return None
    key = os.path.realpath(os.path.expanduser(named))
    bases = [folder, resolved(folder, workspace_of(folder, seat))]
    words = command_words(command) if isinstance(command, str) and command else []
    if words and any("BDLC_RAMP_KEY" in w.upper() for w in [command, *words]):
        return (
            "this command names BDLC_RAMP_KEY, the variable that says where the ramp key is, and the key is "
            "closed to every seat"
        )
    for text in list(every_text(tin)) + words:
        if plain_path(key) in plain_path(text):
            return "the call names the ramp key, which is closed to every seat"
        for form in as_path(text):
            for base in bases:
                got = os.path.realpath(os.path.join(base, os.path.expanduser(form)))
                if contained(got, key, fold=True) or contained(key, got, fold=True):
                    return (
                        "the call names the ramp key or a folder that holds it, which is closed to every seat"
                    )
    if words and UNSURE.search(command):
        return (
            "this command has a glob character, a variable, a command substitution, a backslash or a `#`, so "
            "what it reaches cannot be read with certainty, and the ramp key is closed to every seat"
        )
    return None


def names_exactly(r, tool, command):
    """Whether a rule's `command` is this exact command and no other, as `re.escape` writes it."""
    return (
        "action" not in r
        and re.fullmatch(r["tool"], tool) is not None
        and r.get("command") == re.escape(command)
        and re.fullmatch(r["command"], command) is not None
    )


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
    if "select" in r:  # read as the gate reads it
        from core.selectors import selects

        if not selects(r["select"], tin):
            return False
    if "arg_match" in r:  # for connector tools: match on an argument, such as a channel or a folder id
        wanted = r["arg_match"]
        if not isinstance(wanted, dict):
            return False
        return all(isinstance(tin.get(k), str) and re.fullmatch(str(v), tin[k]) for k, v in wanted.items())
    return True


def ask_gate(r, folder, seat, tool, tin, subject, paths=(), writes=()):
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
    if paths:
        req["paths"] = list(paths)
    if writes:
        req["writes"] = list(writes)
    p = subprocess.run(
        [sys.executable, KIT, "gate", folder, "--request", json.dumps(req)],
        capture_output=True,
        text=True,
        timeout=30,
        env=dict(os.environ, BDLC_ACTOR="seat:" + seat),
    )
    if p.returncode == 0:
        return 0, ""
    try:
        shadow = json.loads(p.stdout).get("decision") == "shadow"
    except ValueError:
        shadow = False
    if shadow and draft(folder, seat, req):
        return 0, ""  # an Observer may write shadow output to its own workspace, and nowhere else
    return 2, refusal(p.stdout)


def draft(folder, seat, req):
    """Whether the call writes only inside the seat's own workspace, with a built-in file tool: the
    shadow output a seat at Level 0 produces. The gate applies the same test."""
    from core.zones import drafting

    return drafting(folder, seat, req)


def refusal(out):
    """The gate's answer as the seat is shown it, with what to run where the anchor is not started."""
    text = "this action may not proceed now.\n" + out
    if "anchor file is missing" in out:
        text += (
            "\nThe anchor named by BDLC_ANCHOR does not exist yet. A listed person starts it with "
            "`bdlc.py anchor <folder> --by NAME`, run with the same BDLC_ANCHOR."
        )
    return text


def ask_bound(r, folder, seat, tool, tin, paths=(), writes=()):
    """Put the call to the gate as the catalogue action the rule names. The catalogue supplies the
    risk figures and `act` builds the request, so the request is the one the seat's own
    `request_action` makes for the same arguments. Nothing here is taken from the caller but the
    tool's name and its input."""
    if r.get("skip"):
        return (
            2,
            "the hook map has a rule that both skips the gate and names an action. A person must correct it",
        )
    from core.base import load

    listed = [
        x
        for x in load(os.path.join(folder, "actions", seat + ".json"))["actions"]
        if x.get("name") == r["action"]
    ]
    if len(listed) != 1 or listed[0].get("tool") != tool:
        return 2, (
            f"the hook map binds '{tool}' to the action '{r['action']}', and this seat's catalogue does not. "
            "A person must run `harness` again."
        )
    from core.selectors import as_text

    stale = sorted(k for k in PASS_ON if k in r and r[k] != listed[0].get(k))
    if as_text(r.get("select")) != as_text(listed[0].get("select")):
        stale.append("select")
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
        env=dict(os.environ, BDLC_ACTOR="seat:" + seat),
    )
    try:
        allowed = json.loads(p.stdout).get("decision") == "allow"
    except ValueError:
        allowed = False
    if p.returncode == 0 and allowed:
        return 0, ""
    try:
        shadow = json.loads(p.stdout).get("decision") == "shadow"
    except ValueError:
        shadow = False
    req = {"action": r["action"], "paths": list(paths), "writes": list(writes)}
    if shadow and draft(folder, seat, req):
        return 0, ""  # a draft in the seat's own workspace is what Level 0 produces
    # Any other Level 0 answer of `shadow` is a refusal here: the tool would act outside the workspace.
    return 2, refusal(p.stdout)


def ask_unselected(folder, seat, tool, tin):
    """A call to a tool the map holds with selectors, where none matches. `act` finds no action for it, notes
    the unlisted request for a person and refuses. Nothing here lets a call through: where the catalogue does
    select an action, the map has fallen behind it or limits the action further."""
    from core.base import load
    from core.selectors import call_action

    got, _, _ = call_action(load(os.path.join(folder, "actions", seat + ".json"))["actions"], tool, tin)
    if got is not None:
        return 2, (
            f"this call is the action '{got['name']}' in this seat's catalogue, and no rule of the hook map covers "
            "it. Keep to the paths the map allows, or a person must run `harness` again."
        )
    p = subprocess.run(
        [sys.executable, KIT, "act", folder, f"--seat={seat}", f"--tool={tool}"]
        + ["--args=" + json.dumps(tin, sort_keys=True)],
        capture_output=True,
        text=True,
        timeout=30,
        env=dict(os.environ, BDLC_ACTOR="seat:" + seat),
    )
    return 2, refusal(p.stdout)


def report(payload, folder, seat, rules, outcome):
    """After a call: record what became of it against the gate entry that allowed it. A call a rule
    lets through without the gate has no entry, and nothing is recorded for it."""
    if not isinstance(payload, dict):
        return 1, "the hook was given something other than a tool call"
    tool, tin = payload.get("tool_name", ""), payload.get("tool_input") or {}
    if not isinstance(tool, str) or not isinstance(tin, dict):
        return 1, "malformed payload"
    command = tin.get("command", "")
    try:
        paths, _ = touched(tool, tin)
    except ValueError as e:
        return 1, str(e)
    if not isinstance(command, str):
        return 1, "malformed path or command"
    targets = [
        os.path.join(folder, os.path.expanduser(x)) if x and not os.path.isabs(x) else x for x in paths
    ]
    rule, held = governing(rules, tool, tin, command, targets, folder)
    if (rule is None and not held) or (rule and rule.get("skip") and "action" not in rule):
        return 0, ""
    p = subprocess.run(
        [sys.executable, KIT, "done", folder, f"--seat={seat}", f"--tool={tool}", f"--outcome={outcome}"]
        + ["--args=" + json.dumps(tin, sort_keys=True)],
        capture_output=True,
        text=True,
        timeout=30,
        env=dict(os.environ, BDLC_ACTOR="seat:" + seat),
    )
    return (
        (0, "") if p.returncode == 0 else (1, "the outcome was not recorded. " + (p.stderr or p.stdout)[:300])
    )


def read_map(path):
    """The rules of the hook map, checked against its schema. A map that does not fit is not used."""
    from core.base import load
    from core.schemas import check

    found = load(path)  # a key stated twice is refused, as every reader in the kit refuses it
    with open(SCHEMA) as f:
        schema = json.load(f)
    errs = []
    check(found, schema, "hook map", errs)
    if errs:
        raise ValueError("the hook map is not in the form its schema states. " + errs[0])
    return found["rules"]


class Told(Exception):
    """A fault in how the hook was started or fed, with what to set or run."""


def main():
    # Only the two exact forms make this a post-tool hook. Any other argument refuses the call.
    after = sys.argv[1:] if sys.argv[1:] in (["--done", "ok"], ["--done", "failed"]) else []
    try:
        if sys.argv[1:] and not after:
            raise ValueError("the hook takes no argument, or `--done ok`, or `--done failed`")
        folder, seat = os.environ.get("BDLC_DIR", ""), os.environ.get("BDLC_SEAT", "")
        if not folder or not os.path.isdir(folder):
            raise Told("BDLC_DIR is not set to a business folder. Set it to the folder's full path.")
        if not re.fullmatch(r"[A-Za-z0-9._-]+", seat) or not os.path.exists(
            os.path.join(folder, "seats", seat + ".json")
        ):
            raise Told(
                "BDLC_SEAT is not set to a seat of this folder. Set it to the seat's id, as in seats/<id>.json."
            )
        from core.extend import too_old

        if too_old(folder):
            raise Told(too_old(folder) + ".")
        map_path = os.environ.get("BDLC_HOOK_MAP") or os.path.join(folder, "hook-map.json")
        if not os.path.lexists(map_path):
            raise Told(
                f"there is no hook map at {map_path}. Write one with `bdlc.py harness` and set BDLC_HOOK_MAP to it."
            )
        rules = read_map(map_path)
        try:
            from core.base import read_json

            payload = read_json(sys.stdin.read())
        except ValueError as e:
            if not isinstance(e, json.JSONDecodeError):  # the tool may read the value the gate did not
                raise Told(f"the tool call could not be read: {str(e)[:200]}.") from None
            raise Told(
                "the hook was given input that is not JSON. It expects the tool call as a JSON object."
            ) from None
        if after:
            code, msg = report(payload, folder, seat, rules, after[1])
        else:
            code, msg = decide(payload, folder, seat, rules)
    except Told as e:
        code, msg = 2, f"{e} Refused."
    except (RecursionError, UnicodeError, MemoryError):
        code, msg = 2, "the tool call could not be read and was refused. Send it in a simpler form."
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
