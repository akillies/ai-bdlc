# SPDX-License-Identifier: Apache-2.0
"""Which action of a seat's catalogue a tool call is, where one tool carries out several (spec §8).

An action may state beside its `tool` a `select`: for each named argument of the call, the exact value or
values that make a call this action. Every reader that maps a tool call to an action asks `call_action`,
so the gate, the hook and the views over them read a selector one way."""

import json
import os
import unicodedata

from .base import clean, load, read_json
from .zones import SAFE_SEAT, listed_action, nonprinting


def values_of(wanted):
    """The values a selector allows for one argument, as a list."""
    return wanted if isinstance(wanted, list) else [wanted]


def exact(value):
    """A value as a selector compares it: its type and itself, or None for one that is not a single text,
    number, true or false. `1`, `1.0`, `"1"` and `true` are four different values."""
    return (type(value).__name__, value) if isinstance(value, (str, int, float)) else None


def folded(name):
    """An argument's name as two names are told apart: letter case, Unicode form, separators and characters
    that do not print do not count, so `operation_type` and `Operation-Type` are one name."""
    text = unicodedata.normalize("NFKC", unicodedata.normalize("NFKC", str(name)).casefold())
    return "".join(c for c in text if c.isalnum()) or text


def argument(args, path):
    """The value of one argument of a call as (value, None), or (None, why it cannot be read). A dot in the
    path steps into a nested object. An argument that is missing, that is not a single value, or that the
    call also gives under a name differing only in case or separators is not read, since the tool may read
    the other one."""
    steps, here = path.split("."), args
    for i, step in enumerate(steps):
        if not isinstance(here, dict) or step not in here:
            return None, f"'{path}' is missing"
        same = {folded("".join(steps[i:j])) for j in range(i + 1, len(steps) + 1)}
        if any(k != step and folded(k) in same for k in here):
            return None, f"'{path}' is given more than once under names that nearly agree"
        here = here[step]
    if exact(here) is None:
        return None, f"'{path}' is not a single text, number, true or false"
    return here, None


def selects(select, args):
    """Whether a call's arguments are the ones a selector states: every argument it names is present once
    and holds exactly one of the values stated. A value with a character that does not print never matches."""
    if not isinstance(select, dict) or not select:
        return False
    for path, wanted in select.items():
        value, why = argument(args, path)
        if why or nonprinting(value) or nonprinting(path):
            return False
        if exact(value) not in [exact(v) for v in values_of(wanted)]:
            return False
    return True


def as_text(select):
    """A selector as text, for telling whether a hook map still says what the catalogue says."""
    return json.dumps(select, sort_keys=True)


def naming(actions, tool):
    """The catalogue entries that name this tool."""
    return [x for x in actions if x.get("tool") == tool]


def call_action(actions, tool, args):
    """The one catalogue action a tool call is, as (entry, None, False), or (None, why, unlisted). `unlisted`
    is true where the tool is in the catalogue and its selectors match no such call: the seat has asked for
    something its catalogue does not list."""
    mine = naming(actions, tool)
    if not mine:
        why = f"no action in this seat's catalogue names the tool '{clean(tool, 120)}'"
        return None, why + ". A person must run `harness` again", False
    if any("select" in x for x in mine):
        hit = [x for x in mine if selects(x.get("select"), args)]
        if not hit:
            said = "; ".join(told for _, told in read_for(mine, args))
            return (
                None,
                f"no action in this seat's catalogue is selected by these arguments for the tool "
                f"'{clean(tool, 120)}' ({said}). If the work needs it, use ask_person to request that it be added",
                True,
            )
    else:
        hit = mine
    if len(hit) != 1:
        return (
            None,
            f"more than one action in this seat's catalogue names the tool '{clean(tool, 120)}', so a call "
            "to it cannot be bound to one of them. A person must correct the catalogue",
            False,
        )
    return hit[0], None, False


def as_shown(actions):
    """The catalogue with its selectors spelled as a request's `detail` spells arguments, which `act` writes in
    the composed Unicode form a person reads."""
    spelled = lambda v: unicodedata.normalize("NFC", v) if isinstance(v, str) else v  # noqa: E731
    return [
        dict(x, select={spelled(p): [spelled(v) for v in values_of(w)] for p, w in x["select"].items()})
        if x.get("select")
        else x
        for x in actions
    ]


def wrong_action(d, req):
    """Why a request names an action of the catalogue that its own arguments do not select, or None. It holds
    whichever way the request came, so no route takes an action's name with another's arguments. A request
    that holds no arguments (`detail`) cannot be checked, and one whose `detail` cannot be read is refused."""
    if not SAFE_SEAT.fullmatch(req["seat"]) or req.get("detail") is None:
        return None
    entry = listed_action(d, req["seat"], req.get("action"))
    if not entry or not entry.get("select"):
        return None
    try:
        args = read_json(req["detail"])
    except (TypeError, ValueError):
        return (
            f"the action '{clean(entry['name'], 120)}' is told from others by its arguments, and this request's "
            "`detail` cannot be read as its arguments. Give them as one JSON object"
        )
    actions = load(os.path.join(d, "actions", req["seat"] + ".json"))["actions"]
    for listed in (as_shown(actions), actions):
        got, why, _ = call_action(listed, entry.get("tool"), args)
        if got and got["name"] == entry["name"]:
            return None
    if got:
        why = (
            f"these arguments select the action '{clean(got['name'], 120)}' in this seat's catalogue, and the "
            f"request names '{clean(entry['name'], 120)}'. Ask for the action they select"
        )
    return why


def read_for(mine, args):
    """For each argument the selectors of these entries name, (its path, what the call gives for it)."""
    out = []
    for path in sorted({p for x in mine for p in x.get("select") or {}}):
        value, why = argument(args, path)
        if why is None:
            why = f"'{path}' is {clean(json.dumps(value, ensure_ascii=False), 80)}"
            if nonprinting(value):
                why += ", which holds an invisible or non-printing character"
        out.append((path, clean(why, 240)))
    return out


def call_label(actions, tool, args):
    """A call no selector matches, in a few words for the record: the tool and what was given to select on."""
    return f"{tool}: " + "; ".join(told for _, told in read_for(naming(actions, tool), args))


def selector_faults(actions):
    """Why the selectors of a catalogue that fits its schema leave a call that could be two actions, or none.
    Two actions that share a tool must both have a selector, and the selectors must name one same argument
    with no value in common. Two actions that share a tool with no selector at all are refused by `harness`
    and at the call, and are not a fault here, since a seat may ask for them by name."""
    out = []
    for i, x in enumerate(actions):
        name = clean(x["name"], 100)
        if "select" in x:
            paths = list(x["select"])
            if not x.get("tool"):
                out.append(
                    f"the action '{name}' has a `select` and names no tool. Name the tool it selects on"
                )
            if not paths or any(not step.strip() for p in paths for step in p.split(".")):
                out.append(
                    f"the `select` of the action '{name}' names no argument, or one with an empty step. "
                    "Name each argument, with a dot between nested names"
                )
            elif crossed(paths):
                out.append(
                    f"the `select` of the action '{name}' names one argument twice, or an argument and one "
                    "inside it, so no call can match it. Keep one of the two"
                )
        for y in actions[i + 1 :]:
            if not x.get("tool") or x["tool"] != y.get("tool") or not ("select" in x or "select" in y):
                continue
            both = (
                f"the actions '{name}' and '{clean(y['name'], 100)}' name the tool '{clean(x['tool'], 120)}'"
            )
            if "select" not in x or "select" not in y:
                bare = clean((y if "select" in x else x)["name"], 100)
                out.append(
                    f"{both}, and '{bare}' has no `select`, so it would take every call. Give it one, or "
                    "remove its tool"
                )
            elif not apart(x["select"], y["select"]):
                out.append(
                    f"{both}, and one call could match the `select` of both. Give both the same argument "
                    "with different values"
                )
    return out


def shared_bare(actions):
    """For `validate`: a notice for each tool that several actions name with no selector. A call to it cannot be
    told to be one of them, so it is refused, while each may still be asked for by its name."""
    held = {}
    for x in actions:
        if x.get("tool") and "select" not in x:
            held.setdefault(x["tool"], []).append(f"'{clean(x['name'], 100)}'")
    return [
        f"the actions {', '.join(names)} name the tool '{clean(tool, 120)}' and have no `select`, so a call to that "
        "tool will be refused until each action has one. Asking for each by its name still works"
        for tool, names in held.items()
        if len(names) > 1
    ]


def crossed(paths):
    """Whether two of these paths name one argument, or one names something inside the other."""
    steps = [[folded(s) for s in p.split(".")] for p in paths]
    return any(
        a[: len(b)] == b or b[: len(a)] == a or "".join(a) == "".join(b)
        for i, a in enumerate(steps)
        for b in steps[i + 1 :]
    )


def apart(one, two):
    """Whether two selectors name one same argument with no value in common, so no call matches both. Equal
    numbers count as one value here however they are written, since a tool may read `1` and `1.0` alike."""
    kind = lambda v: (type(v).__name__ if isinstance(v, (bool, str)) else "number", v)  # noqa: E731
    return any(
        not {kind(v) for v in values_of(one[p])} & {kind(v) for v in values_of(two[p])}
        for p in one
        if p in two
    )


def unprintable_selectors(actions):
    """The (action name, sentence) of each selector that holds a character that does not print. No call
    matches such a value, so the entry cannot be used until it is typed again."""
    out = []
    for x in actions:
        select = x.get("select")
        for path, wanted in select.items() if isinstance(select, dict) else []:
            for text in [path, *values_of(wanted)]:
                if nonprinting(text):
                    out.append(
                        (
                            x["name"],
                            f"the `select` of the action '{clean(x['name'], 80)}' holds an invisible or "
                            f"non-printing character in '{clean(text, 80)}', so no call matches it. Retype it "
                            "with plain characters",
                        )
                    )
    return out
