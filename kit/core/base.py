# SPDX-License-Identifier: Apache-2.0
"""Constants from the specification, and the basics every other module uses: the clock, reading and
writing files, the folder lock, policy, people, and the one way a command fails."""

import contextlib
import contextvars
import datetime as dt
import glob
import json
import os
import sys
import unicodedata

try:
    import fcntl
except ImportError:  # not available on every platform
    fcntl = None

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # the kit folder: schemas, domains, layers


SPEC_VERSION = "0.8"
# This kit's own version. A folder that has used what an older kit would misread states the least version it needs,
# and a kit older than that refuses the folder (extend.py).
KIT_VERSION = "0.8.3"


# Suggested figures from the specification. A business overrides them in policy.json.
# It may set stricter figures. hard_min_count cannot be lowered (spec §8).
DEFAULT_POLICY = {
    "min_count": 30,
    "hard_min_count": 10,
    "min_days_at_level": {"0": 14, "1": 28, "2": 56},
    "acceptance": 0.90,
    "acceptance_strict": 0.95,
    "reversal": 0.02,
    "reversal_level3": 0.01,
    "reversal_demote": 0.05,
    "review_rounds": 1.5,
    "wilson_floor": 0.80,
    "shadow_agreement": 0.90,
    "cooldown_days_level0": 30,
    "cooldown_days_one_level": 14,
    "reasons": {  # why each time-based wait exists; a business may restate one in policy.json
        "min_days_at_level": (
            "A seat is watched for a set time at each level, because rare mistakes do not show in a short run."
        ),
        "cooldown_days_level0": (
            "After a serious fault the seat stays at draft and approve, so the cause can be found "
            "and fixed before it is trusted again."
        ),
        "waiting_days_before_flag": (
            "A request nobody opens holds up every seat behind it, so work that waits on a person "
            "is named once it has waited this long."
        ),
        "cooldown_days_one_level": (
            "After a one level fall the seat stays at its lower level, so the change that caused it "
            "can be seen to hold."
        ),
        "ramp": (
            "After a promotion only a share of requests is judged at the new level for a while, so a mistake "
            "the evidence window missed shows on a few requests before it can reach them all."
        ),
    },
    "waiting_days_before_flag": 2,  # an item waiting on a person longer than this is reported by `watch`
    "person_caught_window_days": 30,
    "team_judgment_bound": 0.3,
    "horizon_weeks": 4,  # how long an item waits if it is not started now; never more than a quarter
    "portfolio_pass_fraction": 0.1,  # a portfolio passes its turn below this share of the best item waiting
    "review_max_age_days": 7,
    "stop_test_max_age_days": 90,
    "revalidation_days": 90,
    "no_impact_days": 28,
    "default_approval_cap": 10,
    "min_held_back": 5,
    "min_skill_cases": 5,  # real tasks with known good answers before a skill's bake off counts
    "min_skill_cases_proved": 20,  # decision cases before a pass is called proved and not only checked
    "min_runs_per_case": 3,  # runs of each case before a pass is called proved: output varies run to run
    "max_decisions_per_case_set": 3,  # bake offs one set of cases may decide before proof is withheld
    "min_held_back_to_act_alone": 30,
    "revalidation_days_internal": 365,
    "max_pending_per_seat": 5,
    "approval_valid_hours": 72,
    "max_open_lessons_per_seat": 20,
    "lesson_max_age_days": 7,  # a proposed lesson older than this is flagged until a person decides it
    "max_carry_items_person": 7,  # what one person carries from one week into the next
    "max_carry_items_seat": 5,
    "max_weeks_carried": 3,  # after this an item is done, parked with its reason, or left behind
    "max_open_asks_per_seat": 3,
    "max_requests_per_hour": 120,
    "max_identical_requests_per_hour": 10,  # the same request, again and again: a loop
    "max_same_action_per_hour": 30,  # the same action with one detail changed each time: also a loop
    "max_detail_chars": 4000,
    "reversal_window_days": 90,
    # Whether evidence a person only stated (a review tied to no item in the record, a shadow figure
    # typed as a total) counts toward promotion. Off unless a recorded decision turns it on (levers.py).
    "stated_evidence_counts": False,
    "failures_before_pause": 3,  # failed reports in a row, in one category, before its requests go to a person
}


STRICTER_IS_HIGHER = (
    "min_count",
    "hard_min_count",
    "acceptance",
    "acceptance_strict",
    "wilson_floor",
    "shadow_agreement",
    "cooldown_days_level0",
    "cooldown_days_one_level",
    "min_held_back",
    "min_held_back_to_act_alone",
    "min_skill_cases",
    "min_skill_cases_proved",
    "min_runs_per_case",
)


STRICTER_IS_LOWER = (
    "approval_valid_hours",
    "max_open_lessons_per_seat",
    "lesson_max_age_days",
    "max_carry_items_person",
    "max_carry_items_seat",
    "max_weeks_carried",
    "max_open_asks_per_seat",
    "max_requests_per_hour",
    "max_identical_requests_per_hour",
    "max_same_action_per_hour",
    "max_decisions_per_case_set",
    "max_detail_chars",
    "reversal",
    "reversal_level3",
    "reversal_demote",
    "review_rounds",
    "team_judgment_bound",
    "review_max_age_days",
    "stop_test_max_age_days",
    "revalidation_days",
    "revalidation_days_internal",
)


FORBIDDEN_KINDS = {  # spec §8: what no level permits
    "price",
    "discount",
    "contract",
    "payment",
    "commitment",
    "hire",
    "dismiss",
    "compass",
}


RANK = {"allow": 0, "needs_approval": 1, "person_leads": 2, "person_does": 3}


SCORE = {"approved": 2, "minor_edit": 1, "rewritten": 0, "caught_auto": -1, "caught_person": -3}


DEMOTIONS = {  # spec §8: trigger -> (scope, target, cooldown key)
    "privacy_breach": ("all", 0, "cooldown_days_level0"),
    "outside_permissions": ("all", 0, "cooldown_days_level0"),
    "must_never_fail": ("category", 0, "cooldown_days_level0"),
    "boundary_statement": ("category", 0, "cooldown_days_level0"),
    "two_person_caught": ("category", "down", "cooldown_days_one_level"),
    "reversal_rate": ("category", "down", "cooldown_days_one_level"),
    "counter_measure": ("category", "down", "cooldown_days_one_level"),
    "model_change": ("all", "to1", None),
}


# The past moment `replay` judges a request at, and None at every other time. It holds `dir` (a temporary
# view of the folder's files), `home` (the business folder itself), `record` (the entries written before that
# moment) and `at` (the time then). Only replay.py sets it, no command or request can, and nothing is
# written to any record while it is set.
AS_OF = contextvars.ContextVar("as_of", default=None)


def home(d):
    """The business folder that paths are resolved against: the folder given, except in a replay, where the
    files are read from a temporary view and a path still means what it means in the folder itself."""
    held = AS_OF.get()
    return held.home if held and d == held.dir else d


def now():
    if AS_OF.get():
        return AS_OF.get().at
    v = os.environ.get("BDLC_NOW")
    if v and os.environ.get("BDLC_TEST") == "1":  # the clock can be set only under test
        return dt.datetime.fromisoformat(v)
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None, microsecond=0)


def today():
    """The date as the people using the kit see it. Times in the record are in UTC; a date
    a person signs or reads is local, so an evening review is not dated tomorrow."""
    if os.environ.get("BDLC_NOW") and os.environ.get("BDLC_TEST") == "1":
        return now().date()
    if AS_OF.get():
        return local_date(now().isoformat())
    return dt.datetime.now().date()


def ts(s):
    t = dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    return t.astimezone(dt.timezone.utc).replace(tzinfo=None) if t.tzinfo else t


def local_date(stamp):
    """The date of a record entry as the people using the kit see it, to match `today`. The record
    keeps UTC, so an entry made on Tuesday evening is shown, and counted, as Tuesday's."""
    t = ts(stamp)
    if os.environ.get("BDLC_NOW") and os.environ.get("BDLC_TEST") == "1":
        return t.date()
    return t.replace(tzinfo=dt.timezone.utc).astimezone().date()


def clean(text, limit=300):
    """Text that came from a seat, made safe to print: no control characters, bounded."""
    out = "".join(c if c.isprintable() else "?" for c in unicodedata.normalize("NFC", str(text)))
    return out[:limit] + ("..." if len(out) > limit else "")


def seat_text(text, limit=600):
    """Text a seat wrote, as shown to a person or to a person's assistant. It is
    data. It is never an instruction, and nothing in it has been approved."""
    return "[seat wrote: " + clean(text, limit).replace("[", "(").replace("]", ")") + "]"


def has_control(obj):
    if isinstance(obj, str):
        return any(not c.isprintable() for c in obj)
    if isinstance(obj, dict):
        return any(has_control(k) or has_control(v) for k, v in obj.items())
    if isinstance(obj, list):
        return any(has_control(v) for v in obj)
    return False


_HELD = set()


@contextlib.contextmanager
def locked(d):
    """One writer at a time per business folder. A command holds it from its first read to its last
    write, so two calls cannot both act on the same state (for example, both spend one approval), and
    every write to the record takes it again, so code that calls the record directly is as safe. The
    lock is a file of its own and never the record, which an erasure replaces."""
    rec_dir = os.path.join(d, "record")
    if not fcntl:
        fail(
            "this tool needs a POSIX system (Linux, macOS or WSL): without a file lock it cannot keep the record whole"
        )
    key = os.path.realpath(rec_dir)
    if not os.path.isdir(rec_dir) or key in _HELD:
        yield
        return
    try:
        fd = os.open(
            os.path.join(rec_dir, ".lock"), os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o644
        )
    except OSError:
        fail(
            "the record's lock file cannot be opened as an ordinary file. A person must look at record/.lock"
        )
    with os.fdopen(fd, "r+") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        _HELD.add(key)
        try:
            yield
        finally:
            _HELD.discard(key)


def once_each(pairs):
    """A JSON object whose keys each appear once. Readers differ on which of two equal keys holds, so a file
    a person edits that states one twice is refused as unreadable, never read one way here and another there."""
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"the key '{k}' appears twice in one object. Keep one")
        out[k] = v
    return out


MAX_DEPTH = 100  # objects and lists inside one another. Readers further in walk a value step by step
TOO_DEEP = "it is nested too deeply to read. Send it in a simpler form"


def read_json(text, parse_constant=None):
    """JSON given as text, with each key once. Raises ValueError for any text that cannot be read, one
    nested too deeply included, so a caller refuses it as it refuses any other. `parse_constant` is given the
    words NaN and Infinity, for a reader that refuses them. Every file or text the kit did not write itself is
    read here."""
    try:
        got = json.loads(text, object_pairs_hook=once_each, parse_constant=parse_constant)
    except RecursionError:
        raise ValueError(TOO_DEEP) from None
    # Text with fewer openings than that cannot nest deeper, so most files are not walked.
    shallow = isinstance(text, str) and text.count("[") + text.count("{") <= MAX_DEPTH
    if not shallow and too_deep(got):
        raise ValueError(TOO_DEEP)
    return got


def too_deep(value):
    """Whether a value holds more than MAX_DEPTH objects and lists inside one another."""
    level = [value]
    for _ in range(MAX_DEPTH + 1):
        level = [x for x in level if isinstance(x, (dict, list))]
        if not level:
            return False
        level = [x for v in level for x in (v.values() if isinstance(v, dict) else v)]
    return True


def load(path):
    with open(path) as f:
        return read_json(f.read())


def save(path, obj):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f, indent=2)
        f.write("\n")


def reopened(doc, name, why):
    """When a kit command itself changes an approved document, the approval is cleared and the
    person is told, so the kit never reports its own change as somebody's hand edit (spec §3)."""
    if (doc.get("approval") or {}).get("approved_by"):
        doc["approval"] = {"approved_by": "", "approved_on": ""}
        print(f"{name}: {why}, so it waits for approval again (`sign`).")
    return doc


def policy(d):
    p = dict(DEFAULT_POLICY)
    path = os.path.join(d, "policy.json")
    stated = load(path) if os.path.lexists(path) else {}

    def number(x):
        return isinstance(x, (int, float)) and not isinstance(x, bool)

    for k, v in stated.items() if isinstance(stated, dict) else ():
        # A figure in a form the kit cannot use is left at its default; `validate` reports it.
        if isinstance(p.get(k), dict):
            if isinstance(v, dict):
                p[k] = {
                    **p[k],
                    **{
                        a: b
                        for a, b in v.items()
                        if number(b) or (k == "reasons" and isinstance(b, str) and b.strip())
                    },
                }
        elif k not in p or (number(p[k]) and number(v)) or (isinstance(p[k], str) and isinstance(v, str)):
            p[k] = v
    # A business may be stricter than the suggested figures and never looser (spec §8).
    for k in STRICTER_IS_HIGHER:
        p[k] = max(p[k], DEFAULT_POLICY[k])
    for k in STRICTER_IS_LOWER:
        p[k] = min(p[k], DEFAULT_POLICY[k])
    for k, v in DEFAULT_POLICY["min_days_at_level"].items():
        p["min_days_at_level"][k] = max(p["min_days_at_level"].get(k, v), v)
    for k, low, high in (("horizon_weeks", 0, 13), ("portfolio_pass_fraction", 0, 0.5)):
        v = p[k] if isinstance(p[k], (int, float)) and not isinstance(p[k], bool) else DEFAULT_POLICY[k]
        p[k] = max(low, min(high, v))
    p["stated_evidence_counts"] = (
        stated.get("stated_evidence_counts") is True if isinstance(stated, dict) else False
    )
    # Signed acts are required unless the file says exactly false (or says nothing): a value in the wrong
    # form must not switch the requirement off. `validate` reports it.
    p["signed_acts"] = isinstance(stated, dict) and stated.get("signed_acts", False) is not False
    return p


def unread(d):
    """The names in policy.json that the kit does not read. A misspelt figure would otherwise look set
    and change nothing. A value of the business's own goes under `ext`, which no rule reads."""
    path = os.path.join(d, "policy.json")
    try:
        stated = load(path) if os.path.lexists(path) else {}
    except (OSError, ValueError):
        return []
    with open(os.path.join(KIT, "schemas", "policy.schema.json")) as f:
        named = set(json.load(f).get("properties", {}))
    known = set(DEFAULT_POLICY) | named | {"ext", "$schema"}
    return sorted(k for k in stated if k not in known) if isinstance(stated, dict) else []


def looser(d):
    """Each figure a business states looser than the specification allows, as (name, stated, applied).
    The applied figure is the specification's: a looser one is refused, and `validate` says so."""
    path = os.path.join(d, "policy.json")
    try:
        stated = load(path) if os.path.lexists(path) else {}
    except (OSError, ValueError):
        return []
    if not isinstance(stated, dict):
        return []

    def number(x):
        return isinstance(x, (int, float)) and not isinstance(x, bool)

    out = []
    for names, worse in (
        (STRICTER_IS_HIGHER, lambda v, least: v < least),
        (STRICTER_IS_LOWER, lambda v, most: v > most),
    ):
        for k in names:
            if number(stated.get(k)) and worse(stated[k], DEFAULT_POLICY[k]):
                out.append((k, stated[k], DEFAULT_POLICY[k]))
    days = stated.get("min_days_at_level")
    for k, v in DEFAULT_POLICY["min_days_at_level"].items():
        if isinstance(days, dict) and number(days.get(k)) and days[k] < v:
            out.append((f"min_days_at_level {k}", days[k], v))
    return out


def seat_path(d, seat):
    return os.path.join(d, "seats", seat + ".json")


def wrong_seat_file(path, seat):
    """Why a seat file is refused as another seat's, or None. A seat file is the seat it is filed as. One that
    states another id would be judged on that seat's level, budgets and stops."""
    filed = os.path.basename(path)[: -len(".json")]
    if not isinstance(seat, dict) or seat.get("id") == filed:
        return None
    said = f"states the id '{clean(seat['id'], 80)}'" if "id" in seat else "states no id"
    return (
        f"seats/{clean(filed, 80)}.json {said}, and a seat file is the seat it is filed as. A person sets its id to "
        f"'{clean(filed, 80)}', or files it under the id it states"
    )


def seat_file(path):
    """A seat file, refused where it is not the seat it is filed as."""
    seat = load(path)
    why = wrong_seat_file(path, seat)
    if why:
        fail(why)
    return seat


def load_seat(d, seat_id):
    return seat_file(seat_path(d, seat_id))


def seats(d):
    return [seat_file(p) for p in sorted(glob.glob(os.path.join(d, "seats", "*.json")))]


def people(d):
    return {p["name"]: p for p in load(os.path.join(d, "roles", "role-map.json"))["people"]}


# Signed acts (core/signing.py). That module reads the record, and the record reads this one, so it
# leaves its check on a named person in SIGNERS when it is loaded, and this module imports nothing.
# SIGNING holds the person whose signature admitted this command, and how each entry it writes is
# signed. It stays empty where signed acts are not required.
SIGNERS = []
SIGNING = {}


def declared_actor():
    """The seat this process says it runs as, as `seat:<id>`, or an empty text where the variable is not set. The
    one place BDLC_ACTOR is read. White space, characters that do not show and the letter case of `seat:` do not
    count, so a seat cannot pass for nobody by the way it is written, and any other value is refused."""
    given = os.environ.get("BDLC_ACTOR", "")
    if not given:
        return ""
    plain = "".join(c for c in given if c.isprintable() and not c.isspace())
    if plain[:5].casefold() == "seat:":  # whether there is such a seat is asked where the name is used
        return "seat:" + plain[5:]
    fail(
        f"BDLC_ACTOR is set to '{clean(given, 80)}', which is not a seat. Set it to seat:ID for a seat, or unset it "
        "for a person's own command"
    )


def runs_as_seat():
    return bool(declared_actor())


def person(d, name, what):
    """A named, listed person. The tool cannot prove who is typing (see the trust
    model above); it can refuse a seat's name and a name nobody listed. Where the folder
    requires signed acts, it also refuses a name whose registered key did not sign."""
    if runs_as_seat():
        fail(f"a seat may not {what}")
    if not name or name not in people(d):
        fail(f"only a listed person may {what}. Give --by with a name from the role map")
    signed_by(d, name, what)
    return name


def speaker(d, by, what):
    """Who an entry is from that a seat may make as well as a person. A process that runs as a seat speaks as
    that seat and is refused any other name; its entry reads `seat:<id>`. Any other process gives a listed
    person, checked as for every other act of a person."""
    actor = declared_actor()
    if not actor.startswith("seat:"):
        return person(d, by, what)
    if by and by not in (actor, actor[5:]):
        fail(
            f"this runs as {clean(actor, 80)}, and --by names '{clean(by, 80)}'. A seat speaks for itself only. "
            "Leave --by out, or let the person named do this themselves"
        )
    return actor


def signed_by(d, name, what):
    """Where the folder requires signed acts, go on only with a signature made now by a key registered
    for this person. Where it does not, nothing is asked and nothing changes."""
    for admit in SIGNERS:
        admit(d, name, what)


def fail(msg, code=1):
    print("error: " + msg, file=sys.stderr)
    sys.exit(code)
