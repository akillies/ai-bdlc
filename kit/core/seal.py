# SPDX-License-Identifier: Apache-2.0
"""How a record entry is hashed, and how its text can be erased without the chain changing.

The record has had three forms. An entry's form is fixed when it is written and never changes, and a
record never goes back to an earlier form.

  form 1  the entry is hashed whole. Nothing in it can be erased.
  form 2  each field's text is replaced by a salted digest before hashing. Keys and numbers are hashed
          as they are, so they cannot be erased.
  form 3  as form 2, and: the hash is taken under a prefix no other form uses; dictionary keys a seat
          chose are digested too; and everything a seat supplied in free form (text, keys, numbers) can
          be erased. The few request fields the kit computes from stay readable.

The rules of a form are part of the record's format. Changing them changes every hash, so a change is
a new form and never an edit to an old one. `tests/test_record_form.py` pins a known hash for each."""

import hashlib
import json
import re

ERASED = "[erased]"
FORM = 3
PREFIX = b"bdlc-entry/3\n"
ENVELOPE = ("id", "ts", "type", "prev", "hash", "salts", "erased", "v", "sealed")

# What an entry needs to stay an account of who decided what. `erase` never removes these, and an
# entry that shows one of them as erased does not verify.
KEPT_2 = frozenset(
    (
        "by",
        "approver",
        "approvers",
        "seat",
        "seats",
        "category",
        "categories",
        "decision",
        "ref",
        "doc",
        "file_hash",
        "request_hash",
        "edited_action_hash",
        "role",
        "from_role",
        "to_role",
        "person",
        "deputy",
        "successor",
        "outside_person",
        "answers_to",
        "name",
        "level",
        "levels",
        "to_level",
        "changes",
        "pending",
        "approval",
        "passed",
        "status",
        "until",
        "what",
        "item",
        "lever",
        "goal",
        "experiment",
        "signal",
        "kind",
        "pack",
        "packs",
        "added",
        "from_version",
        "to_version",
        "model_version",
        "set_version",
        "attribution_key",
        "scorer",
        "outcome",
        "trigger",
        "fields",
        "missing",
        "seats_moved",
        "seats_stopped",
        "rates",
        "winner",
        "skill",
        "origin",
        "reasons",
        "stage",
        "title",
    )
)
KEPT = KEPT_2 | {"to", "on_behalf_of", "bench_hash", "skill_hash", "set_sha", "set_hash", "runs_in"}
KEPT = KEPT | {"retro_hash", "carry_hash", "week", "briefcase", "repeats", "reverses"}
# Reserved before form 3 is first released, for work that reaches or comes from a party outside the
# organization: who it was, under which relationship, through which door, what kind of answer it was,
# and the receipt two records hold of one exchange. No rule reads them yet. They are named now because
# naming one later would change which entries verify, and that is a new form.
RESERVED = frozenset(
    (
        "channel",
        "via",
        "party",
        "relationship",
        "exposure",
        "standing",
        "subject_effect",
        "unit",
        "work",
        "exchange",
        "counterparty",
        "payload_digest",
        "acknowledges",
    )
)
KEPT = KEPT | RESERVED
# In form 2 these two were unsalted digests of text, so there they go when the text goes.
KEPT_2 = KEPT_2 - {"request_hash", "edited_action_hash"}
# A digest is only as hard to guess as its salt. When a field is erased, the salt field beside it goes too.
SALT_OF = {"request": "request_salt", "edited_action": "edited_salt"}

# Form 3. The request fields the kit itself reads. Anything else in a request is free form.
REQUEST_FIELDS = frozenset(
    (
        "seat",
        "category",
        "action",
        "summary",
        "detail",
        "action_hash",
        "reach",
        "reversible",
        "correctable",
        "in_coverage",
        "stakes",
        "kind",
        "data_beyond_need",
        "data_class",
        "tokens",
        # reserved with the names above: a request may state them, and the kit keeps them readable
        "channel",
        "via",
        "party",
        "relationship",
        "exposure",
        "standing",
        "subject_effect",
        "unit",
    )
)
# Form 3. Request text the kit computes from. It stays readable after an erasure when it is a plain
# token (an identifier), and is digested like any other text when it is not.
READ = frozenset(
    (
        "seat",
        "category",
        "action",
        "reach",
        "kind",
        "data_class",
        "channel",
        "via",
        "party",
        "relationship",
        "exposure",
        "standing",
        "subject_effect",
        "unit",
    )
)
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
PLAIN_KEY = re.compile(r"[a-z0-9][a-z0-9_.-]{0,47}")


def digest(salt, tag, text):
    return f"{tag}:" + hashlib.sha256(f"{salt}\n{tag}\n{text}".encode()).hexdigest()


def split(value, salt, path):
    """One field of a form 3 entry as (seal, blank): what the chain hashes, and what is left in the
    file once the field is erased. `salt` may be None when only the blank is wanted."""
    free = len(path) > 1 and path[0] == "request" and path[1] not in REQUEST_FIELDS

    def mark(tag, text):
        return digest(salt, tag, text) if salt is not None else None

    if isinstance(value, dict):
        seal, blank = {}, {}
        for k, v in value.items():
            under_request = path == ("request",)
            plain = PLAIN_KEY.fullmatch(k) and not free and (not under_request or k in REQUEST_FIELDS)
            # A key the kit did not choose is digested. The blank carries the digest as its key, so the
            # shape still matches the seal. Without the salt the blank cannot be made, only checked.
            name = k if plain else mark("k", k)
            s, b = split(v, salt, path + (k,))
            seal[name], blank[name] = s, b
        return seal, blank
    if isinstance(value, list):
        pairs = [split(v, salt, path) for v in value]
        return [s for s, _ in pairs], [b for _, b in pairs]
    if isinstance(value, str):
        if len(path) == 2 and path[0] == "request" and path[1] in READ and TOKEN.fullmatch(value):
            return value, value
        return mark("s", value), ERASED
    if free:  # a number a seat supplied in free form may be an identifier, so it can go
        return mark("n", json.dumps(value)), ERASED
    return value, value


def is_digest(x):
    return isinstance(x, str) and x[:2] in ("s:", "n:", "k:") and len(x) == 66


def fits(value, seal):
    """True when what is left of an erased form 3 field is exactly what its seal allows: every digested
    piece reads as erased, and everything else is unchanged."""
    if isinstance(seal, dict):
        return (
            isinstance(value, dict)
            and value.keys() == seal.keys()
            and all(fits(v, seal[k]) for k, v in value.items())
        )
    if isinstance(seal, list):
        return isinstance(value, list) and len(value) == len(seal) and all(map(fits, value, seal))
    if is_digest(seal):
        return value == ERASED
    return value == seal and type(value) is type(seal)


def holds_text(value, path):
    """True when a form 3 field still holds something an erasure would remove."""
    return split(value, None, path)[1] != value


# Form 2, kept so that a record written under it still verifies.


def sealed_2(value, salt):
    if isinstance(value, str):
        return "s:" + hashlib.sha256((salt + value).encode()).hexdigest()
    if isinstance(value, dict):
        return {k: sealed_2(v, salt) for k, v in value.items()}
    if isinstance(value, list):
        return [sealed_2(v, salt) for v in value]
    return value


def blanked_2(value):
    if isinstance(value, str):
        return ERASED
    if isinstance(value, dict):
        return {k: blanked_2(v) for k, v in value.items()}
    if isinstance(value, list):
        return [blanked_2(v) for v in value]
    return value


def fits_2(value, seal):
    if isinstance(value, str):
        return value == ERASED and isinstance(seal, str) and seal.startswith("s:")
    if isinstance(value, dict):
        return (
            isinstance(seal, dict)
            and value.keys() == seal.keys()
            and all(fits_2(v, seal[k]) for k, v in value.items())
        )
    if isinstance(value, list):
        return isinstance(seal, list) and len(value) == len(seal) and all(map(fits_2, value, seal))
    return value == seal and type(value) is type(seal)


def holds_text_2(value):
    return blanked_2(value) != value


def form_of(e):
    if e.get("v") == FORM:
        return 3
    return 2 if "salts" in e else 1


def entry_hash(e):
    """The hash that chains an entry, or "" when the entry is not a well-formed entry of its form."""
    form = form_of(e)
    if form == 1:
        if "v" in e or "sealed" in e or "erased" in e:
            return ""  # a later entry stripped down to pass as an early one
        body = {k: v for k, v in e.items() if k != "hash"}
        return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    salts, gone = e.get("salts"), e.get("erased") or {}
    if not isinstance(salts, dict) or not isinstance(gone, dict) or "sealed" in e:
        return ""
    if set(gone) & (KEPT if form == 3 else KEPT_2) or set(gone) - set(e) or set(salts) - set(e):
        return ""
    seal = {}
    for k, v in e.items():
        if k in ENVELOPE:
            continue
        if k in gone:
            ok = fits(v, gone[k]) if form == 3 else fits_2(v, gone[k])
            if k in salts or not ok:
                return ""  # an erased field keeps no salt, and what is left of it must match its seal
            seal[k] = gone[k]
        elif isinstance(salts.get(k), str):
            seal[k] = split(v, salts[k], (k,))[0] if form == 3 else sealed_2(v, salts[k])
        else:
            return ""
    body = {"id": e["id"], "ts": e["ts"], "type": e["type"], "prev": e.get("prev", ""), "sealed": seal}
    if form == 2:
        return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    body["v"] = FORM
    return hashlib.sha256(PREFIX + json.dumps(body, sort_keys=True).encode()).hexdigest()


def blank_field(e, k):
    """Erase one field of an entry in place: its seal moves to `erased` and its salt is dropped."""
    salt = e["salts"].pop(k)
    if form_of(e) == 3:
        seal, blank = split(e[k], salt, (k,))
    else:
        seal, blank = sealed_2(e[k], salt), blanked_2(e[k])
    e.setdefault("erased", {})[k] = seal
    e[k] = blank
