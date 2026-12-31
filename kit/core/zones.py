# SPDX-License-Identifier: Apache-2.0
"""What a seat's own declarations keep from it, in a form the gate can test: the names on its `may_never`
list, the places the boundaries close and its workspace, and the kinds the ontology marks as personal data
(spec §7, §8, §9.1). The gate and the hook both read these, so a tool call and a request are held to the
same places."""

import json
import os
import re
import unicodedata

from .base import FORBIDDEN_KINDS, clean, home, load
from .screen import CONTACT, has_contact
from .switches import restricts

SAFE_SEAT = re.compile(r"[A-Za-z0-9._-]+")


def plain_name(text):
    """A name as the gate compares it: letter case, the Unicode form and any run of spaces, hyphens and
    underscores do not count, so `Send invoices`, `send-invoices` and `send_invoices` are one name."""
    text = unicodedata.normalize("NFKC", str(text)).casefold()
    return re.sub(r"[\s_-]+", "-", text).strip("-")


def nonprinting(text):
    """Whether a name holds a character that does not print: a zero-width mark, a non-breaking space or a
    control character. The gate refuses a request that carries one (`has_control`), so a catalogue entry
    named with one can never be asked for."""
    return isinstance(text, str) and any(not c.isprintable() for c in text)


def tool_names(tool):
    """The names a tool is known by: its full name, and for a tool of an MCP server the part after the
    server's name, as `send_reminder` for `mcp__accounts__send_reminder`."""
    if not isinstance(tool, str) or not tool:
        return []
    return [tool] + ([tool.rsplit("__", 1)[1]] if tool.startswith("mcp__") and tool.count("__") >= 2 else [])


def action_key(name):
    """An action's name as two names are told apart: Unicode form, letter case and surrounding space do not
    count, so `Send invoice` and ` send invoice` are one name and a catalogue may not hold both."""
    return unicodedata.normalize("NFKC", name).strip().casefold() if isinstance(name, str) else None


def doubled_actions(actions):
    """The names that appear more than once in a list of catalogue entries, as `action_key` compares them."""
    seen, twice = {}, []
    for x in actions if isinstance(actions, list) else []:
        key = action_key(x.get("name")) if isinstance(x, dict) else None
        if key is not None and key in seen and seen[key] not in twice:
            twice.append(seen[key])
        seen.setdefault(key, x.get("name") if isinstance(x, dict) else None)
    return twice


def catalogue_fault(d, seat_id):
    """Why the seat's action catalogue cannot be used, or None where it can or there is none. A catalogue
    that does not fit its schema, or names one action twice, leaves no way to tell which entry a request
    means, so the gate takes none of its stated values on trust."""
    from .schemas import validate_file  # the schemas module reads the base module, as this one does
    from .selectors import selector_faults  # which reads this module

    path = os.path.join(d, "actions", str(seat_id) + ".json")
    if not SAFE_SEAT.fullmatch(str(seat_id)) or not os.path.lexists(path):
        return None
    errs = []
    try:
        found = validate_file(path, "actions", errs)
    except OSError as e:
        errs.append(str(e.strerror or e))
        found = None
    twice = doubled_actions(found.get("actions") or [] if isinstance(found, dict) else [])
    if errs or twice:
        what = (
            f"names the action '{clean(twice[0], 100)}' twice"
            if twice
            else "is not valid: " + clean(errs[0], 200)
        )
        return (
            f"this seat's action catalogue actions/{seat_id}.json {what}, so the gate cannot tell which entry a "
            "request means. A person corrects it (run `validate`)"
        )
    unclear = selector_faults(found["actions"])
    if unclear:
        return (
            f"this seat's action catalogue actions/{seat_id}.json does not say which action a tool call is: "
            f"{unclear[0]}. A person corrects it (run `validate`)"
        )
    return None


def listed_actions(d, seat_id):
    """The entries of the seat's catalogue, or none where it cannot be read, and the gate refuses its requests."""
    path = os.path.join(d, "actions", seat_id + ".json")
    try:
        found = load(path) if os.path.lexists(path) else {}
        return [x for x in found.get("actions", []) if isinstance(x, dict)]
    except (ValueError, AttributeError, OSError, TypeError):
        return []


def listed_action(d, seat_id, name):
    """The entry of the seat's catalogue with this name, as `action_key` compares names, or None. A catalogue
    that cannot be read, or that holds the name more than once, gives none, and the gate refuses its requests."""
    key = action_key(name)
    listed = [x for x in listed_actions(d, seat_id) if action_key(x.get("name")) == key]
    return listed[0] if key is not None and len(listed) == 1 else None


def never(d, seat, req):
    """The reason this request is refused by the seat's `may_never` list, or None. The request's action,
    its kind and the tool its catalogue action names are compared with each entry by `plain_name`, in
    full. A hook-made request for a tool no action names carries the tool's name as its action."""
    entries = {plain_name(e): e for e in seat.get("may_never") or [] if isinstance(e, str) and plain_name(e)}
    if not entries:
        return None
    entry = listed_action(d, seat["id"], req.get("action"))
    asked = [req.get("action"), req.get("kind")] + tool_names(req.get("action"))
    asked += tool_names((entry or {}).get("tool"))
    for x in asked:
        if isinstance(x, str) and plain_name(x) in entries:
            return (
                f"the seat's file says it may never '{entries[plain_name(x)]}' (seats/{seat['id']}.json, "
                f"may_never), and this request is for '{x}'. A person does this if it is to be done"
            )
    return None


REACH = ("internal", "one_party", "many_parties", "public")
# The names the first releases used. A client is one kind of outside party; a member, a resident, a
# partner and a funder are others. Both spellings are accepted and mean the same.
REACH_WAS = {"one_client": "one_party", "many_clients": "many_parties"}


def reach_of(value):
    """A stated reach in its current spelling, or None when it is not a reach."""
    value = REACH_WAS.get(value, value) if isinstance(value, str) else None
    return value if value in REACH else None


LOWERING = ("reach", "stakes", "reversible", "correctable", "in_coverage", "data_beyond_need")
LOWERING += ("subject_effect", "standing")


def taken_from(entry, req):
    """The values of a catalogue entry that replace what a request states: its category, data class and
    kind, and its token estimate where the request states a smaller one or none."""
    used = {f: entry.get(f) for f in ("category", "data_class", "kind") if isinstance(entry.get(f), str)}
    if req.get("kind") in FORBIDDEN_KINDS:
        used.pop("kind", None)  # a stated forbidden kind only sends the action to a person
    tokens = entry.get("tokens")
    if isinstance(tokens, int) and not isinstance(tokens, bool) and tokens >= 0:
        asked = req.get("tokens")
        if not (isinstance(asked, int) and not isinstance(asked, bool) and asked >= tokens):
            used["tokens"] = tokens
    return used


def overlay(d, req):
    """The request with its catalogue entry laid over it, and a line for each field the entry changed. The
    gate applies this before any check reads the request, so every check reads the same values. A request
    that names an action of the seat's catalogue is judged in the entry's category, with the entry's data
    class, kind and token estimate; a data class the entry leaves out is read as every class. A stated
    kind the spec forbids, or a larger token estimate, is kept, since it can only make the answer more
    cautious. A reach, stakes, reversibility, coverage, standing, subject effect or data need that would
    lower the answer is replaced by the entry's value (a value the entry leaves out is read as the most
    cautious one). `moves_money: false` counts only where the catalogue entry says it, whoever the
    request is from. A request that names no catalogue action is taken as it states itself, since it
    comes from a harness whose rule a person wrote."""
    if (
        not isinstance(req, dict)
        or not isinstance(req.get("seat"), str)
        or not SAFE_SEAT.fullmatch(req["seat"])
    ):
        return req, []
    entry = listed_action(d, req["seat"], req.get("action")) or {}
    out, notes = dict(req), []

    def put_back(field, why):
        if field in entry:
            out[field] = entry[field]
        else:
            out.pop(field, None)
        notes.append(
            f"the request stated '{field}' as {json.dumps(req.get(field))}, which would lower the answer, and "
            f"{why}. The value was ignored"
        )

    if entry.get("moves_money") is False and req.get("moves_money") is not True:
        out["moves_money"] = False  # taken from the catalogue
    elif req.get("moves_money") is False:
        put_back("moves_money", "the catalogue entry for this action does not say it moves no money")
    if not entry:
        return out, notes
    used = taken_from(entry, req)
    if "data_class" not in used and "data_class" in req:
        out.pop("data_class")  # the entry names no class, so every class is touched
        notes.append(
            f"the request stated 'data_class' as {json.dumps(req['data_class'])}, and the catalogue entry "
            f"'{entry.get('name')}' names none, so the action is read as touching every class"
        )
    for f, v in used.items():
        if req.get(f) != v:
            out[f] = v
            if f in req:
                notes.append(
                    f"the request stated '{f}' as {json.dumps(req[f])}, and the catalogue entry "
                    f"'{entry.get('name')}' states {json.dumps(v)}. The catalogue's value was used"
                )
    why = f"the catalogue entry '{entry.get('name')}' states {{}}. Only the catalogue lowers it"
    for f in LOWERING:
        asked, listed = req.get(f), entry.get(f)
        if f == "reach":
            lower = (
                asked is not None
                and reach_of(asked) is not None
                and REACH.index(reach_of(asked)) < REACH.index(reach_of(listed) or "public")
            )
        elif f == "stakes":
            ok = lambda v: isinstance(v, int) and not isinstance(v, bool) and 1 <= v <= 10  # noqa: E731
            lower = ok(asked) and asked < (listed if ok(listed) else 10)
        elif f in ("reversible", "correctable", "in_coverage"):
            lower = asked is True and listed is not True
        elif f == "data_beyond_need":
            lower = bool(listed) and not asked
        elif f == "subject_effect":
            lower = listed not in (None, "none") and asked in (None, "none")
        else:
            lower = listed == "commitment" and asked != "commitment"
        if lower and (f in req or f in ("data_beyond_need", "subject_effect", "standing")):
            put_back(f, why.format(json.dumps(listed) if f in entry else "nothing"))
    return out, notes


# The built-in file tools of the harness the kit's pre-tool hook serves. A tool that reads takes paths to
# read, and a tool that writes takes paths it writes. Any other tool's paths are only checked against
# what is closed, since the kit cannot tell what a connector does with a name.
READ_TOOLS = ("Read",)
WRITE_TOOLS = ("Write", "Edit", "MultiEdit", "NotebookEdit")


def boundaries_of(d):
    path = os.path.join(d, "BOUNDARIES.json")
    found = load(path) if os.path.lexists(path) else {}
    return found if isinstance(found, dict) else {}


def workspace_of(d, seat_id, bounds=None):
    """The seat's workspace as the boundaries name it, relative to the folder. A seat they do not name
    has `workspace/<seat>/`, as its entry file tells it."""
    own = ((bounds if bounds is not None else boundaries_of(d)).get("workspaces") or {}).get(seat_id)
    return own if isinstance(own, str) and own.strip() else f"workspace/{seat_id}/"


def resolved(d, path):
    """A path as the file system would reach it from the business folder: `~` expanded, relative to the
    folder, with links and `..` resolved."""
    return os.path.realpath(os.path.join(home(d), os.path.expanduser(path)))


def contained(path, root, fold=False):
    """True when the resolved path sits inside the resolved root. With fold, letter case and Unicode form
    do not count, for a file system that ignores them."""
    if fold:
        path, root = (unicodedata.normalize("NFC", x).casefold() for x in (path, root))
    return path == root or path.startswith(root.rstrip(os.sep) + os.sep)


def touched_paths(req):
    """The paths and the written paths a request states, or None when they are not in a form that can be read."""
    paths, writes = req.get("paths", []), req.get("writes", [])
    for x in (paths, writes):
        if not isinstance(x, list) or not all(isinstance(p, str) and p for p in x):
            return None
    return paths, writes


def out_of_bounds(d, seat_id, req):
    """The reason a request touches a place the boundaries keep from this seat, or None (spec §7). A path
    inside an entry of `closed` is refused to every seat, compared without regard to letter case. A path
    written outside the seat's own workspace is refused. Links and `..` are resolved before comparing."""
    found = touched_paths(req)
    if found is None:
        return "'paths' and 'writes' must each be a list of paths, given as text"
    paths, writes = found
    if not paths and not writes:
        return None
    bounds = boundaries_of(d)
    closed = [z for z in bounds.get("closed") or [] if isinstance(z, str) and z.strip()]
    for p in paths + writes:
        for z in closed:
            if contained(resolved(d, p), resolved(d, z), fold=True):
                return (
                    f"the path '{clean(p, 200)}' is inside '{clean(z, 200)}', which BOUNDARIES.json lists as "
                    "closed to every seat (spec §7)"
                )
    own = workspace_of(d, seat_id, bounds)
    for w in writes:
        if not contained(resolved(d, w), resolved(d, own)):
            return (
                f"the path '{clean(w, 200)}' would be written outside this seat's workspace '{clean(own, 200)}', "
                "which BOUNDARIES.json names (spec §7). A seat writes only in its workspace. To let it write "
                "elsewhere, a person changes the workspace in BOUNDARIES.json"
            )
    return None


def drafting(d, seat_id, req):
    """True when the request is a built-in file tool writing only inside the seat's own workspace: a draft,
    which touches nothing outside the seat. The tool is the one the catalogue action names, or for a
    request the hook made from a rule written by hand, the action, which is then the tool's name."""
    found = touched_paths(req)
    if not found or not found[1] or not set(found[0]) <= set(found[1]):
        return False
    entry = listed_action(d, seat_id, req.get("action"))
    tool = entry.get("tool") if entry else req.get("action")
    if tool not in WRITE_TOOLS:
        return False
    own = resolved(d, workspace_of(d, seat_id))
    return all(contained(resolved(d, w), own) for w in found[1])


def personal_kinds(d):
    """The kinds the ontology marks as personal data, among those in force: preloaded with the kit or
    approved by a person. A kind still proposed, or retired, has no effect."""
    path = os.path.join(d, "ONTOLOGY.json")
    try:
        kinds = load(path).get("kinds") if os.path.lexists(path) else []
    except (ValueError, AttributeError, OSError):
        return {}
    return {
        plain_name(k["kind"]): k["kind"]
        for k in kinds or []
        if isinstance(k, dict)
        and isinstance(k.get("kind"), str)
        and restricts(k, "personal_data")
        and k.get("status") in ("preloaded", "approved")
    }


def ontology_fault(d):
    """Why ONTOLOGY.json exists and cannot be read as a list of kinds, or None. Where it cannot be read, no
    kind can be shown not to be personal data, so the gate reads every stated kind and class with caution."""
    path = os.path.join(d, "ONTOLOGY.json")
    if not os.path.lexists(path):  # a link to nothing is a file that cannot be read, not no file
        return None
    try:
        kinds = load(path).get("kinds", [])
    except (ValueError, AttributeError, OSError):
        kinds = None
    if isinstance(kinds, list) and all(isinstance(k, dict) for k in kinds):
        return None
    return (
        "ONTOLOGY.json cannot be read as a list of kinds, so no kind or data class this request states can be "
        "shown not to be personal data. A person corrects the file (run `validate`)"
    )


def stated_kind(req):
    """Whether a request states a kind or a data class."""
    return any(isinstance(req.get(f), str) and req.get(f) for f in ("data_class", "kind"))


def personal_kind(d, req):
    """A request whose data class or kind names a kind the ontology marks as personal data is treated as
    data the boundaries name by reference only (spec §9.1): one that carries an email address or a
    telephone number is refused, and is not written to the record. Where ONTOLOGY.json exists and cannot be
    read, every stated kind and class is read as personal data."""
    unread = ontology_fault(d)
    if unread and stated_kind(req) and has_contact(req):
        return "this request is refused: " + unread + ". " + CONTACT[0].upper() + CONTACT[1:]
    kinds = personal_kinds(d)
    for field in ("data_class", "kind"):
        named = req.get(field)
        if isinstance(named, str) and plain_name(named) in kinds and has_contact(req):
            return (
                f"this request is refused: ONTOLOGY.json marks the kind '{kinds[plain_name(named)]}', named as "
                f"its {field}, as personal data. " + CONTACT[0].upper() + CONTACT[1:]
            )
    return None
