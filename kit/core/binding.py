# SPDX-License-Identifier: Apache-2.0
"""A seat's catalogue action, the tool call that carries it out, and what became of it (spec §8).

`act` is how a seat asks to take a named action from its catalogue. A pre-tool hook asks the same way
when the seat makes the tool call the action names, so the seat's request and the call are one request
and a person approves once. `done` records what became of an action the gate allowed."""

import hashlib
import json
import os
import re
import shlex
import sys
import unicodedata
from urllib.parse import unquote

from .base import clean, declared_actor, fail, home, load, person, policy, read_json, seat_path
from .gate import HOOKED, cmd_gate, released
from .outcomes import RECORDED_AS, SAID, follows, reference, reporter, voice
from .record import append, pending, read_record, same_request
from .rightsparts import outside
from .routes import ACT, HOOK
from .schemas import validate_file
from .screen import carries_a_secret, names_someone
from .selectors import call_action, call_label, selector_faults
from .zones import WRITE_TOOLS, boundaries_of, contained, doubled_actions, resolved, workspace_of


def cmd_act(a):
    """A seat asks to take a named action from its catalogue. The risk inputs come
    from the catalogue a person wrote, never from the seat (spec §8). The
    arguments are hashed and shown to the approver in full, so a person's
    approval covers exactly what they saw."""

    def refuse(reason, unlisted=None):
        if unlisted is not None:  # what the seat asked for that its catalogue does not list, for a person
            append(a.dir, "unlisted_request", seat=a.seat, action=clean(unlisted, 120))
        print(json.dumps({"decision": "deny", "reasons": [reason]}, indent=2))
        sys.exit(3)

    a.route = HOOK if getattr(a, "tool", None) is not None else ACT
    a.request = json.dumps(
        as_first_asked(a.dir, act_request(a, refuse), getattr(a, "tool", None) is not None)
    )
    cmd_gate(a)


def act_request(a, refuse):
    """The request the gate is asked for a catalogue action, or a call to `refuse`, which does not return.
    It writes nothing itself, so `replay` builds a past request through it as `act` does."""
    d = a.dir
    actions, why = catalogue(d, a.seat)
    if why:
        refuse(why)
    entry = next((x for x in actions if x["name"] == a.action), None)
    tool = getattr(a, "tool", None)
    if tool is not None:
        # The hook's path. The catalogue decides which action a tool call is, and the hook map only
        # repeats it. A map that has fallen behind the catalogue is refused, never followed.
        if a.action is not None and (entry is None or entry.get("tool") != tool):
            refuse(
                f"the hook map binds the tool '{clean(tool, 120)}' to the action '{clean(a.action, 120)}', and "
                "this seat's catalogue does not. A person must run `harness` again"
            )
    elif a.action is None:
        fail("name the action with --action, or the tool call with --tool and --args")
    elif entry is None:
        refuse(
            "no such action in this seat's catalogue. If the work needs it, use ask_person to request that it be added",
            unlisted=unlisted_label(d, a.action, {"action": a.action}),
        )
    args = arguments_of(a, refuse)
    if tool is not None or "select" in entry:  # both routes read the selectors, so both name one action
        entry = selected_entry(d, a, actions, entry, args, refuse)
        a.action = entry["name"]
    given = {"action": a.action, "arguments": args, "summary": a.summary}
    held = carries_a_secret(given) or names_someone(d, dict(given, data_class=entry.get("data_class")))
    if held:  # looked at as given: once the arguments are text, the name of a field is lost
        refuse(held)
    shown = json.dumps(args, sort_keys=True, ensure_ascii=False)
    if len(shown) > policy(d)["max_detail_chars"]:
        refuse(
            f"the arguments are too long to show a person in full ({len(shown)} characters). Shorten them, or put "
            f"the content in a workspace file and refer to it"
        )
    req = {
        k: entry[k]
        for k in (
            "category",
            "reach",
            "reversible",
            "correctable",
            "in_coverage",
            "stakes",
            "kind",
            "data_beyond_need",
            "data_class",
            "tokens",
            "standing",
            "subject_effect",
            "moves_money",
        )
        if k in entry
    }
    try:  # the paths come from the arguments and the tool the catalogue names, so both routes agree
        paths, writes = touched(entry.get("tool"), args if isinstance(args, dict) else {})
    except ValueError as e:
        refuse(str(e))
    try:  # a closed location is refused wherever the call names it, whatever the argument is called
        inside = watched(d, a.seat, args)
        paths += [x for x in inside if x not in paths]
        command = args.get("command") if isinstance(args, dict) else None
        shaky = unreadable(d, command, a.seat) or encloses(d, args) or (not inside and buried(d, command))
    except ValueError as e:
        refuse(str(e))
    if shaky:
        refuse(shaky)
    if paths:
        req["paths"] = paths
    if writes:
        req["writes"] = writes
    req.update(
        seat=a.seat,
        action=entry["name"],
        summary=clean(a.summary or entry.get("description", entry["name"]), 200),
        action_hash=hashlib.sha256(json.dumps(args, sort_keys=True).encode()).hexdigest(),
        detail=clean(shown, 4000),
    )
    return req


def arguments_of(a, refuse):
    """The arguments a request or a tool call was given. Text that is not JSON is taken as it stands from a
    seat and refused from a hook. A key stated twice is refused, since the tool may read the other one."""
    hooked = getattr(a, "tool", None) is not None
    try:
        args = read_json(a.args) if a.args else {}
    except json.JSONDecodeError:
        args = {"raw": a.args} if not hooked else None
    except ValueError as e:
        refuse(f"the arguments could not be read. {clean(e, 200)}")
    if hooked and not isinstance(args, dict):
        refuse("the tool's input could not be read")
    return args


def selected_entry(d, a, actions, entry, args, refuse):
    """The catalogue entry these arguments select, which must be the one the request names, if it names one."""
    tool = getattr(a, "tool", None)
    over = tool if tool is not None else entry.get("tool")
    got, why, unlisted = call_action(actions, over, args)
    if got is None:
        label = call_label(actions, over, args) if unlisted else None
        refuse(why, unlisted=unlisted_label(d, label, {"arguments": args}, over) if unlisted else None)
    if entry is not None and got is not entry:
        refuse(
            f"these arguments select the action '{clean(got['name'], 120)}' in this seat's catalogue, and the "
            f"request names '{clean(a.action, 120)}'. "
            + ("Ask for the action they select" if tool is None else "A person must run `harness` again")
        )
    return got


def unlisted_label(d, label, given, plain=None):
    """What the record notes of a request for something not listed, which is a fair request and not
    misconduct. Where what the seat gave holds a secret or a contact it is `plain`, or None for no note. It
    is passed to `refuse` and written by `cmd_act` alone, since a replay may write nothing."""
    given = dict(given, label=label)
    return plain if carries_a_secret(given) or names_someone(d, given) else label


# An argument whose name suggests a location. A call may name several (move, copy, upload) and nest them
# (a list of edits, each with its file), so every one is found, at any depth.
LOCATION = re.compile(r"path|file|dir|folder|dest|target|source|location", re.IGNORECASE)
PUNCTUATION = set("<>|&;()")


def split_command(command):
    """A command split into words as a POSIX shell splits it, with its operators as words of their own.
    The lexer keeps no comment character: a shell treats `#` inside a word (`a#`) as part of the word and
    runs what follows, so the reader must see it too. A command with a quotation mark left open cannot be
    split and raises ValueError, so it is refused and never passed."""
    lex = shlex.shlex(command, posix=True, punctuation_chars=True)
    lex.whitespace_split = True
    lex.commenters = ""
    try:
        return list(lex)
    except ValueError:
        raise ValueError("the command could not be split into words. Check its quotation marks") from None


def named_paths(value, located=False, out=None):
    """Every text value found under an argument whose name suggests a location, at any depth. A number
    given where a location belongs is refused, since a location is text."""
    out = [] if out is None else out
    if isinstance(value, dict):
        for k, v in value.items():
            named_paths(v, located or bool(LOCATION.search(str(k))), out)
    elif isinstance(value, list):
        for v in value:
            named_paths(v, located, out)
    elif located and isinstance(value, str):
        if value:
            out.append(value)
    elif located and isinstance(value, (int, float)) and not isinstance(value, bool):
        raise ValueError("a location in the tool's input is a number. A path is given as text")
    return out


def command_paths(command):
    """The paths plainly present in a command string: a word with a slash in it, one that begins with
    `~`, `.` or `..` alone, the value of an `--option=value` that is such a word, and the target of a
    `>` or `>>` redirection, which is written. A command that cannot be split into words is refused."""
    words = split_command(command)
    paths, writes, redirect = [], [], None
    for w in words:
        if w and set(w) <= PUNCTUATION:
            redirect = w if ">" in w else None
            continue
        if redirect and "&" in redirect and w.isdigit():  # 2>&1 joins two outputs and names no file
            redirect = None
            continue
        for x in ([w.split("=", 1)[1]] if w.startswith("-") and "=" in w else []) + [w]:
            if redirect or "/" in x or x.startswith("~") or x in (".", ".."):
                paths.append(x)
                if redirect:
                    writes.append(x)
                break
        redirect = None
    return paths, writes


MAX_VALUE = 1024  # a value longer than this, or with a line break or other control character, is not a path
MAX_VALUES = 2000
UNSURE = re.compile(r"[*?\[\]{}$`\\#]")


def every_text(value):
    """Every text in a tool's input, the names of its arguments included, at any depth."""
    out, stack = [], [value]
    while stack:
        v = stack.pop()
        if isinstance(v, str):
            out.append(v)
        elif isinstance(v, dict):
            stack += list(v) + list(v.values())
        elif isinstance(v, list):
            stack += v
        if len(out) > MAX_VALUES:
            raise ValueError(
                f"the tool's input holds more than {MAX_VALUES} text values, too many to check against the "
                "closed locations. Send fewer"
            )
    return out


def as_path(text):
    """The forms a text may take as a path: as given, and with a `file://` prefix taken off. Nothing for a
    text that cannot be a path, so the file system is not asked about prose or long content."""
    if not 0 < len(text) <= MAX_VALUE or any(unicodedata.category(c) == "Cc" for c in text):
        return []
    forms = [text]
    if text[:7].lower() == "file://":
        rest = unquote(text[7:])
        forms.append(rest[9:] if rest.lower().startswith("localhost/") else rest)
    return forms


DEPTH = 8  # a command nested in more shells than this is not read, and is refused


class Nested(ValueError):
    """A command quoted inside more commands than the reader follows."""


def command_words(command, depth=DEPTH):
    """Every word of a command, with and without a slash, the value of each `name=value` word, and the
    words of any word that is itself a command (`sh -c "cat x"`), however deeply it is quoted. Each level
    of quoting is read until no word holds a space, so a name split by quotation marks three shells deep
    is read as the shell at that depth reads it. Raises ValueError where the command cannot be split,
    where a word handed to a shell or a program to run (`-c`, `-e`, `eval`) cannot, or where the quoting
    runs deeper than the reader follows. Any other quoted word that cannot be split as a command of its
    own, such as a sentence with an apostrophe, is read by its plain words."""
    words = split_command(command)
    out, before = [], ""
    for w in words:
        if not w or set(w) <= PUNCTUATION:
            continue
        out.append(w)
        if "=" in w:
            out.append(w.split("=", 1)[1])
        if re.search(r"\s", w):
            if not depth:
                raise Nested("the command quotes a command inside a command too many times to be read")
            try:
                out += command_words(w, depth - 1)
            except Nested:
                raise
            except ValueError:
                if before in ("-c", "-lc", "-ic", "-e", "eval", "exec"):
                    raise  # handed to a shell or a program as its text to run
                out += w.split()  # quoted prose with an apostrophe: read its plain words
        before = w
    return out


def watched(d, seat_id, args):
    """Every value in a tool's input that lands inside a closed location of BOUNDARIES.json, whatever the
    argument holding it is called: an argument named `from`, `to`, `url` or `items[].id` is read as
    much as one named `path`. A text is tested as a whole path, never word by word, against the business
    folder, as given when absolute, after `~` and after a `file://` prefix. So `evaluations/x.json` is
    found and `see the evaluations folder` is not. The words of a `command` are each tested too, against
    the business folder and the seat's workspace. The result is for the gate's `paths`. A text is not a
    write because it resembles a path, so the workspace check does not use it."""
    bounds = boundaries_of(d)
    closed = [z for z in bounds.get("closed") or [] if isinstance(z, str) and z.strip()]
    if not closed or not isinstance(args, dict):
        return []
    roots = [resolved(d, z) for z in closed]
    bases = [home(d), resolved(d, workspace_of(d, seat_id, bounds))]
    found = []

    def test(text, bases):
        for form in as_path(text):
            for i, base in enumerate(bases):
                got = os.path.realpath(os.path.join(base, os.path.expanduser(form)))
                if any(contained(got, r, fold=True) for r in roots):
                    found.append(form if i == 0 else got)
                    return

    for text in every_text(args):
        test(text, bases[:1])
    command = args.get("command")
    for w in command_words(command) if isinstance(command, str) else []:
        test(w, bases)
    return list(dict.fromkeys(found))


# Commands that change what a later word of the same command means: a change of directory, a link, a
# move, a mount, an alias, a shell setting or a command run in the shell's own place.
CHANGES_PLACE = {"cd", "pushd", "popd", "eval", "source", ".", "exec", "chroot", "mount", "ln", "link", "mv"}
CHANGES_PLACE |= {"rename", "alias", "unalias", "export", "set", "unset", "declare", "typeset"}


def program(word):
    """A word as the name of the program it would run: its last path step, with Unicode form and letter case
    folded, so `/bin/mv` and `MV` on a file system that ignores case are both `mv`."""
    return unicodedata.normalize("NFKC", word.rsplit("/", 1)[-1]).casefold()


RELEASE = (
    "It is refused unless a hook-map rule names exactly this command, written out in full with its special "
    "characters escaped"
)


def closed_roots(d):
    """The closed locations of BOUNDARIES.json as written and as the file system resolves them."""
    closed = [z for z in boundaries_of(d).get("closed") or [] if isinstance(z, str) and z.strip()]
    return [(z, resolved(d, z)) for z in closed]


def above(d, text, bases, roots):
    """The closed location a text holds when read as a folder above it, or None. `.` in the business folder
    holds every closed location in it, and so does `..` from the seat's workspace."""
    for form in as_path(text):
        for base in bases:
            got = os.path.realpath(os.path.join(base, os.path.expanduser(form)))
            for z, root in roots:
                if contained(root, got, fold=True) and not contained(got, root, fold=True):
                    return z
    return None


def plain_path(text):
    """A text as the closed names are looked for in it: Unicode form and letter case folded, a backslash
    read as a slash, and runs of slashes and `./` steps taken out."""
    text = unicodedata.normalize("NFKC", text).casefold().replace("\\", "/")
    text = re.sub(r"/+", "/", text)
    while "/./" in text:
        text = text.replace("/./", "/")
    return text[2:] if text.startswith("./") else text


def closed_names(d, roots):
    """Each closed location as a name to look for inside a word: as written, and relative to the folder."""
    names, folder = set(), os.path.realpath(home(d))
    for z, root in roots:
        names.add(plain_path(z).strip("/"))
        if contained(root, folder):
            names.add(plain_path(os.path.relpath(root, folder)))
    return {n for n in names if n not in ("", ".")}


def unreadable(d, command, seat_id=None):
    """Why a shell command cannot be read with certainty where closed locations exist, or None. A glob
    character, a variable, a command substitution, a backslash or a command that changes what a later word
    means can make a word mean something other than what it shows. A word that names a folder holding a
    closed location (`.` in the business folder, `../..` from the workspace) reaches it as well. A program
    that changes place is found by its base name wherever it stands, so `/bin/mv`, `command cd` and
    `env mv` are all read. A `#` is unsure as well, since a shell starts a comment only at the start of a
    word, and a reader that guessed otherwise would miss what runs after it."""
    if not isinstance(command, str) or not command:
        return None
    roots = closed_roots(d)
    if not roots:
        return None
    words = command_words(command)
    bases = [home(d)] + ([resolved(d, workspace_of(d, seat_id))] if seat_id else [])
    for w in words:
        held = above(d, w, bases, roots)
        if held:
            return (
                f"the word '{clean(w, 200)}' in this command names a folder that holds '{clean(held, 200)}', "
                "which BOUNDARIES.json closes to every seat, so the command could reach it. Name a path inside "
                "the seat's workspace instead. " + RELEASE
            )
    if UNSURE.search(command) or CHANGES_PLACE & {program(w) for w in words}:
        return (
            "this command has a glob character, a variable, a command substitution, a backslash, a `#`, or a command "
            "that changes what a later word means (a change of directory, a link, a move, a mount, an alias or "
            "a shell setting), so what it reaches cannot be read with certainty, and BOUNDARIES.json closes "
            "locations. " + RELEASE
        )
    return None


def buried(d, command):
    """The closed location a shell command names inside a larger word, or None. Each name is looked for in
    every word and in the command as written, as part of a word (`-Cevaluations`, `open("evaluations/x")`),
    with letter case and separators folded. A word that only mentions the name is refused as well."""
    if not isinstance(command, str) or not command:
        return None
    roots = closed_roots(d)
    names = closed_names(d, roots)
    for text in [command] + command_words(command):
        found = next((n for n in sorted(names) if n in plain_path(text)), None)
        if found:
            return (
                f"this command names the closed location '{clean(found, 200)}' inside a word, so it may reach "
                "what BOUNDARIES.json closes to every seat. " + RELEASE
            )
    return None


def encloses(d, args):
    """Why a tool's input names a folder that holds a closed location, or None. Every text in the input but
    its command is read as a path from the business folder, so a search or a copy of `.` is refused. The
    words of a command are read by `unreadable`."""
    roots = closed_roots(d)
    if not roots or not isinstance(args, dict):
        return None
    for text in every_text({k: v for k, v in args.items() if k != "command"}):
        held = above(d, text, [home(d)], roots)
        if held:
            return (
                f"the value '{clean(text, 200)}' names a folder that holds '{clean(held, 200)}', which "
                "BOUNDARIES.json closes to every seat, so the call could reach it. Name a path inside the seat's "
                "workspace instead"
            )
    return None


def touched(tool, args):
    """The paths a tool call names and those it writes, from its input. The paths are every value under
    an argument whose name suggests a location, at any depth, and those plainly present in a `command`.
    A built-in tool that writes files writes every path it names. Another tool writes only what its
    command redirects to: the kit cannot tell what a connector does with a name, so its paths are
    checked against what is closed and no more. Raises ValueError for input that cannot be read."""
    if not isinstance(args, dict):
        return [], []
    paths = named_paths(args)
    writes = list(paths) if tool in WRITE_TOOLS else []
    command = args.get("command")
    if command is not None and not isinstance(command, str):
        raise ValueError("the command in the tool's input is not text")
    if command:
        more, written = command_paths(command)
        paths += more
        writes += written
    return paths, writes


def catalogue(d, seat):
    """A seat's action catalogue as (actions, None), or (None, why it cannot be used)."""
    path = os.path.join(d, "actions", str(seat) + ".json")
    if (
        not re.fullmatch(r"[A-Za-z0-9._-]+", str(seat))
        or not os.path.exists(path)
        or not os.path.exists(seat_path(d, seat))
    ):
        return None, "this seat has no action catalogue"
    errs = []
    found = validate_file(path, "actions", errs)
    if errs or doubled_actions((found or {}).get("actions", [])):
        return None, "this seat's action catalogue is not valid. A person must correct it (run `validate`)"
    unclear = selector_faults(found["actions"])
    if unclear:
        return None, "this seat's action catalogue cannot be used: " + unclear[0]
    return found["actions"], None


def as_first_asked(d, req, hooked):
    """One act is one request, however often and by whichever route it is asked. The summary is the
    seat's own line about the act and no part of what the act does, and a tool call carries none. Where
    this seat has already asked for the same action with the same arguments, and that request is still
    waiting or holds an approval that would release this one, the request is put in the words a person
    saw. Anything else about it must already be identical: `same_request` is still what decides."""
    rec = read_record(d)
    waiting = {e["id"] for e in pending(rec)}
    seat, pol = load(seat_path(d, req["seat"])), policy(d)  # the gate refuses another seat's file
    for g in reversed(rec):
        r = g.get("request")
        if g["type"] != "gate" or g.get("seat") != req["seat"] or not isinstance(r, dict):
            continue
        if r.get("action") != req["action"] or r.get("action_hash") != req["action_hash"]:
            continue
        if not isinstance(r.get("summary"), str) or r["summary"] == req["summary"]:
            continue
        said = dict(req, summary=r["summary"])
        if same_request(g, said) and (g["id"] in waiting or released(d, rec, pol, seat, said, hooked)):
            return said
    return req


def cmd_done(a):
    """What became of an action the gate allowed: it succeeded, failed, was cancelled before it ran, ran
    and was reversed, or is not known. One report for each gate entry, and what `follows` lets a later one
    add or, from a listed person, correct. The gate cannot see the tool run, so this is a report by whoever
    makes it, and the record says who that was."""
    d = a.dir
    rec = read_record(d)
    # What the seat said of a call before the hook did leaves the hook's own report still to come.
    reported = {e.get("ref") for e in rec if e["type"] == "carried_out" and voice(e) != "seat"}
    if a.id:
        if a.tool or a.args:
            fail("name the gate entry with --id, or the call with --seat, --tool and --args. One of the two")
        g = next((e for e in rec if e["id"] == a.id and e["type"] == "gate"), None)
        if not g or g.get("decision") != "allow":
            fail(f"{a.id} is not a gate entry that allowed an action")
        if a.seat and g.get("seat") != a.seat:
            fail(f"{a.id} belongs to another seat")
    else:
        if not (a.seat and a.tool):
            fail("name the gate entry with --id, or the call with --seat, --tool and --args")
        try:
            args = read_json(a.args) if a.args else {}
        except ValueError as e:
            fail(f"--args could not be read as JSON ({clean(e, 200)})")
        digest = hashlib.sha256(json.dumps(args, sort_keys=True).encode()).hexdigest()
        actions, _ = catalogue(d, a.seat)
        names = {a.tool} | {x["name"] for x in actions or [] if x.get("tool") == a.tool}
        g = next(
            (
                e
                for e in reversed(rec)
                if e["type"] == "gate"
                and e.get("seat") == a.seat
                and e.get("decision") == "allow"
                and e["id"] not in reported
                and isinstance(e.get("request"), dict)
                and e["request"].get("action") in names
                and e["request"].get("action_hash") == digest
            ),
            None,
        )
        if not g:
            fail("the gate allowed no such call by this seat that is still without a report")
    actor = declared_actor()
    if actor.startswith("seat:") and actor[5:] != g.get("seat"):
        fail("a seat speaks for itself only, and this names another seat's action")
    if a.by:
        person(d, a.by, "report what became of an action")
    outcome = RECORDED_AS[a.outcome]
    given = reference(d, rec, g["id"], a.system, a.run)
    earlier = [e for e in rec if e["type"] == "carried_out" and e.get("ref") == g["id"]]
    given |= follows(earlier, outcome, given, g["id"], reporter(a.by, a.tool), a.reason)
    off = outside(d, g.get("category"), a.by, g.get("seat"))
    e = append(
        d,
        "carried_out",
        ref=g["id"],
        seat=g.get("seat"),
        category=g.get("category"),
        outcome=outcome,
        by=a.by,
        origin=HOOKED if a.tool else None,
        reported_by=reporter(a.by, a.tool),
        note=clean(a.note, 300) if a.note else None,
        reason=clean(a.reason, 300) if a.reason else None,
        **given,
        **({"outside_carries_out": True} if off else {}),
    )
    print(f"{e['id']}: {g['id']} {'was carried out' if outcome == 'ok' else SAID[outcome]}")
    if given.get("supersedes"):
        print(
            f"This takes the place of {given['supersedes']}. Both stay in the record, and this one is read."
        )
    if off:
        print(
            f"Notice: the decision rights name others to carry out '{g.get('category')}', and this was "
            "reported by someone they do not name. It is recorded as it is, and `validate` lists it."
        )


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd("act", cmd_act, "a seat asks to take a named action from its catalogue")
    p.add_argument("--seat", required=True)
    p.add_argument(
        "--action", help="the action's name; with --tool it may be left out, and the catalogue finds it"
    )
    p.add_argument(
        "--args", help="the action's arguments as JSON; hashed so an approval covers this content only"
    )
    p.add_argument("--summary")
    p.add_argument(
        "--tool",
        help="for a pre-tool hook: the tool being called, which the catalogue's action must name. "
        "--args is then the tool's input",
    )
    p = cmd("done", cmd_done, "record what became of an allowed action, and who says so")
    p.add_argument("--id", help="the gate entry that allowed the action")
    p.add_argument(
        "--outcome", required=True, choices=tuple(RECORDED_AS), help="ok and succeeded are one outcome"
    )
    p.add_argument("--system", help="the outside system that ran it: the id of a system in the register")
    p.add_argument("--run", help="with --system: the identifier that system gave the run, exactly as given")
    p.add_argument("--note")
    p.add_argument("--reason", help="with --by: why an earlier report by a person is corrected")
    p.add_argument("--by", help="the listed person reporting it, where a person does")
    p.add_argument("--seat", help="with --tool and --args, in place of --id: the seat that made the call")
    p.add_argument("--tool", help="the tool that was called")
    p.add_argument("--args", help="the tool's input as JSON, exactly as it was called")
