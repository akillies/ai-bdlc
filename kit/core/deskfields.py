# SPDX-License-Identifier: Apache-2.0
"""What the desk accepts from its page: each field of an action, checked before a command is built.

A value is only ever a value. It is checked for its kind and passed on as one argument, so nothing a
person or a model typed is read as a flag or as a second command."""

import os
import re

from .base import KIT, load
from .terminal import ENV_NAME, MODEL_NAME, PLACE_NAME, endpoint_refusal

DESK_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}")
DESK_REF = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,79}")
_LABEL = "A label is short, in lower case, with no spaces. Use letters, digits, dots or dashes."
DESK_PATTERNS = {  # kind of field: (what it must match, what to say when it does not)
    "id": (
        DESK_ID,
        "The field '{name}' is a short name with no spaces. Use letters, digits, dots or dashes.",
    ),
    "ref": (DESK_REF, "The field '{name}' is the id of a record entry, as the brief shows it."),
    "place": (PLACE_NAME, _LABEL),
    "key": (PLACE_NAME, _LABEL),
    "env": (
        ENV_NAME,
        "Type the NAME of the setting that holds the key, never the key itself. "
        "A name uses letters and digits, with underscores between words.",
    ),
    "model": (MODEL_NAME, "A model name is one word with no spaces, as the service lists it."),
}


class DeskRefusal(Exception):
    """A request the desk will not carry out, with one sentence a person can act on."""


def line_packs():
    """The kinds of business the kit has a line pack for."""
    out = []
    for name in sorted(os.listdir(os.path.join(KIT, "domains"))):
        pack = load(os.path.join(KIT, "domains", name)) if name.endswith(".json") else {}
        if pack.get("layer") == "line":
            out.append({"id": pack["pack"], "title": pack.get("title", pack["pack"])})
    return out


def _line(name, v, limit=500):
    if not isinstance(v, str) or not v.strip() or len(v.strip()) > limit or not v.strip().isprintable():
        raise DeskRefusal(
            f"The field '{name}' takes one line of up to {limit} characters. Take out any line breaks."
        )
    return v.strip()


def _match(name, v, pattern, what):
    if not isinstance(v, str) or not pattern.fullmatch(v):
        raise DeskRefusal(what.format(name=name))
    return v


def desk_checked(name, kind, v):
    """One field, in the form its kind allows. A value is only ever a value: it is never read as a flag."""
    if isinstance(kind, tuple):
        if not isinstance(v, str) or v not in kind:
            raise DeskRefusal(f"The field '{name}' must be one of these: {', '.join(kind)}.")
        return v
    if kind == "flag":
        if v is not True:
            raise DeskRefusal(f"The field '{name}' is either ticked or left out.")
        return True
    if kind == "number":
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v or abs(v) == float("inf"):
            raise DeskRefusal(f"The field '{name}' must be a plain number.")
        return v
    if kind in ("lines", "packs", "bets", "ids", "envs", "models"):
        most = 200 if kind == "models" else 12
        if not isinstance(v, list) or len(v) > most:
            raise DeskRefusal(f"The field '{name}' takes up to {most} lines.")
        each = {"packs": tuple(p["id"] for p in line_packs())}.get(kind, kind[:-1])
        return [desk_checked(name, each, x) for x in v]
    if kind == "bet":
        parts = [p.strip() for p in _line(name, v).split("|")]
        if len(parts) not in (2, 3) or not all(parts):
            raise DeskRefusal(
                "Each bet needs two parts. Write the bet, then what would tell you it has failed."
            )
        return " | ".join(parts)
    if kind in DESK_PATTERNS:
        return _match(name, v, *DESK_PATTERNS[kind])
    if kind == "secret":  # never repeated in a refusal
        if not isinstance(v, str) or not 8 <= len(v) <= 400 or not v.isprintable() or " " in v:
            raise DeskRefusal(
                "A key is one unbroken run of 8 to 400 characters. Paste it again with no spaces."
            )
        return v
    if kind == "url":
        refusal = endpoint_refusal(v)
        if refusal:
            raise DeskRefusal(refusal)
        return v
    return _line(name, v, {"name": 80, "what": 200}.get(kind, 500))


def desk_fields(spec, given):
    """The fields of one action, each checked. A field the action does not have is refused."""
    if not isinstance(given, dict):
        raise DeskRefusal("The desk could not read that request. Reload the page and try again.")
    extra = sorted(set(given) - set(spec))
    if extra:
        raise DeskRefusal(
            "This action has no field called " + ", ".join(repr(str(x)[:40]) for x in extra) + "."
        )
    out = {}
    for name, (kind, required) in spec.items():
        v = given.get(name)
        if v is None or v == "" or v == [] or v is False:
            if required:
                raise DeskRefusal(f"The field '{name}' is needed. Fill it in and try again.")
            continue
        out[name] = desk_checked(name, kind, v)
    return out
