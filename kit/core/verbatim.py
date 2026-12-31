# SPDX-License-Identifier: Apache-2.0
"""Quotes that are checked. A lesson may carry words quoted from a file of the business folder, and the kit
records them only after it finds those words in that file. `lessons propose --quote` calls this, `brief` and
`lessons list` show the result, and `validate` looks again.

What the check proves is that the words are in the file. It does not prove that the file is genuine, that the
named speaker said them, or that they support the lesson. A person weighs those.

The match is word for word. These differences, and no others, are tolerated on either side:

  1. A run of white space of any kind, line breaks and non-breaking spaces included, equals one space.
  2. A hyphen (or a soft hyphen) at the end of a line, between two letters, may be the hyphen of a broken word
     or part of the word: `recog-` / `nition` equals `recognition`, and `well-` / `known` equals `well-known`.
     The characters cannot say which was meant (`re-` / `sign` may be `resign` or `re-sign`), so a match that
     rests on this is recorded as resting on it and a person is told.
  3. Curly and straight quotation marks and apostrophes are equal.
  4. Soft hyphens, joiners, non-joiners and byte order marks, which do not show, are passed over. A zero-width
     space marks where a word may end, so it is read as white space and never joins two words into one.
  5. The composed and decomposed Unicode forms of one letter are equal (canonical equivalence: an accent may
     be one character or two). Compatibility forms are not: a superscript two is not a two.

Letter case, punctuation, dashes, digits and every word must agree. An ellipsis stands for itself and never for
words left out: a quote with words left out is given as separate quotes. A match may not begin or end inside a
word, a hyphenated word, a contraction or a number, since `able to pay` is not what `unable to pay` says. A dash
of any kind, a slash, a soft hyphen or a zero-width character with a letter or figure on each side counts as inside
a word, alone or several together, and also where a line ends among them. White space on one line parts two words.

Where a match rests on any tolerance, the entry keeps the source's own characters beside the quote, and a
person is shown both, with each line break and each character that does not show written out."""

import hashlib
import os
import re
import unicodedata

from .base import clean, fail, has_control, load_seat
from .zones import boundaries_of, contained, resolved, workspace_of

RULE = "verbatim/2"  # the tolerances above. A change to them is a new rule, so a recorded check keeps its meaning
MIN_CHARS, MIN_WORDS = 12, 3  # a shorter quote is found in too many places to prove anything
MAX_QUOTE, MAX_QUOTES, MAX_PLACES = 600, 5, 100
MAX_SOURCE = 1_000_000  # bytes
MAX_FOUND = 4 * MAX_QUOTE  # characters of the source one quote may stretch over, white space included

AROUND = 500  # characters read on each side of a recorded place, to see whether it ends inside a word

ZERO_SPACE = "\u200b"
ZERO = frozenset("\u200c\u200d\u2060\ufeff\u00ad")
QUOTE_MARKS = str.maketrans(dict.fromkeys("“”„‟", '"') | dict.fromkeys("‘’‚‛", "'"))
# A hyphen, then one line break with any indent, then a letter.
BROKEN = re.compile(r"[-\u2010\u00ad][ \t]*(?:\r\n|[\n\r\x0b\x0c\x85\u2028\u2029])[ \t]*(?=[^\W\d_])")
JOINT = "\n"  # stands for such a break in a folded text, where every other line break has become a space
HYPHENS = "-\u2010"
# Scripts written with no space between words, where a word's edge cannot be seen from the characters.
UNSPACED = re.compile(
    "[\u0e00-\u0eff\u1000-\u109f\u1780-\u17ff\u3040-\u30ff\u3400-\u9fff\uf900-\ufaff\U00020000-\U0003ffff]"
)


def extends(c):
    """Whether a character belongs to the letter before it: an accent, or the later part of a Hangul syllable."""
    return unicodedata.combining(c) != 0 or "\u1160" <= c <= "\u11ff"


def spacing(c):
    return c.isspace() or c == ZERO_SPACE


def dash(c):
    """Whether a character is a dash or a slash of any kind, which between two letters may be part of a word."""
    return unicodedata.category(c) == "Pd" or c in "\u2212/\u2044\u2215\\"


def folded_text(text):
    """The text with the tolerated differences removed, and for each character of it the `[start, end)` it
    came from in the text as given."""
    out, spans, i = [], [], 0
    while i < len(text):
        c, j = text[i], i + 1
        broken = BROKEN.match(text, i)
        if broken and out and (out[-1].isalpha() or extends(out[-1])):
            piece, j = JOINT, broken.end()
        elif c in ZERO:
            i = j
            continue
        elif spacing(c):
            while j < len(text) and (spacing(text[j]) or text[j] in ZERO):
                j += 1
            piece = " "
        else:
            while j < len(text) and extends(text[j]):
                j += 1
            piece = unicodedata.normalize("NFD", text[i:j]).translate(QUOTE_MARKS)
        out += piece
        spans += [(i, j)] * len(piece)
        i = j
    return "".join(out), spans


def wordy(c):
    return c.isalnum() or c == "_" or extends(c)


APOSTROPHES = "'\u2018\u2019\u201a\u201b"
LINE_ENDS = frozenset("\n\r\x0b\x0c\x85\u2028\u2029")


def links(c):
    """Whether a character may stand between two letters of one word, or between two words."""
    return dash(c) or spacing(c) or c in ZERO or c in APOSTROPHES or c in ".,"


def one_word(a, gap, b):
    """Whether what stands between two letters or figures `a` and `b` makes them parts of one word, hyphenated
    word, contraction or number. A dash of any kind and a character that does not show join them, in any number and
    order, and so do these with a line end among them. White space on one line parts them, whatever is beside it."""
    seen = "".join(c for c in gap if c not in ZERO and c != ZERO_SPACE)
    dashed = any(map(dash, seen))
    if UNSPACED.match(a) and UNSPACED.match(b) and not dashed:
        return False
    if not seen or seen in APOSTROPHES:
        return True
    if seen in ".,":
        return a.isdigit() and b.isdigit()
    if any(c in APOSTROPHES or c in ".," for c in seen):
        return False
    if not all(LINE_ENDS & set(run) for run in re.findall(r"\s+", seen)):
        return False
    return dashed or len(seen) < len(gap)


def inside(source, at):
    """Whether offset `at` of a source falls within a word, a hyphenated word, a contraction or a number. This is
    the one test of a word's edge, and it reads the source's own characters."""
    i = j = at
    while i and links(source[i - 1]):
        i -= 1
    while j < len(source) and links(source[j]):
        j += 1
    beside = i and j < len(source) and wordy(source[i - 1]) and wordy(source[j])
    if beside and one_word(source[i - 1], source[i:j], source[j]):
        return True
    before = [c for c in source[i:at] if c not in ZERO]
    return at == j < len(source) and source[j].isdigit() and bool(before) and before[-1] in "-\u2212"


def pieces(q):
    """One pattern for each character of a folded quote, each allowing a word broken at the end of a line."""

    def letter(k):
        return 0 <= k < len(q) and (q[k].isalpha() or extends(q[k]))

    out = []
    for k, c in enumerate(q):
        if c == JOINT:
            out.append(f"[{JOINT}\u2010-]?")
        elif c in HYPHENS and letter(k - 1) and letter(k + 1):
            out.append(f"[{JOINT}{re.escape(c)}]")
        else:
            out.append((f"{JOINT}?" if letter(k - 1) and letter(k) else "") + re.escape(c))
    return out


def bare(s):
    """A folded text without its hyphens and broken-word marks, the one place two equal texts may differ, and
    where each character left stands in the folded text. Plain search over this finds the places worth
    matching in time that grows with the length of the source, whatever the source holds."""
    at = [i for i, c in enumerate(s) if c != JOINT and c not in HYPHENS]
    return "".join(s[i] for i in at), at


def starts(parts, q, s, thin, at):
    """Each match of the first `len(q)` pieces in the folded source `s`, as the pattern's match object. `thin`
    and `at` are `bare(s)`."""
    whole, want = re.compile("".join(parts[: len(q)])), bare(q)[0]
    lead = len(q) - len(q.lstrip(HYPHENS + JOINT))
    k = thin.find(want)
    while k >= 0:
        m = whole.match(s, max(0, at[k] - lead)) if k < len(at) else None
        if m:
            yield m
        k = thin.find(want, k + 1)


def too_short(q):
    """Why a folded quote is too short to prove anything, or None."""
    n = sum(1 for c in q if c != JOINT and not extends(c))
    words = sum(1 for w in q.split(" ") if any(map(wordy, w)))
    if n < MIN_CHARS or (words < MIN_WORDS and not UNSPACED.search(q)):
        return (
            f"the quote is too short to prove anything. Give at least {MIN_CHARS} characters and "
            f"{MIN_WORDS} words"
        )
    return None


def find_quote(quote, source):
    """Where the quote stands in the source, word for word. Returns a dict:

    places   every `[start, end)`, in characters of the source as given, up to MAX_PLACES
    why      with no place, the reason in words
    matched  with no place, the longest beginning of the quote that the source does hold
    stopped  with no place, where in the source that beginning first ends, or None"""
    q, q_spans = folded_text(quote)
    lead = len(q) - len(q.lstrip(" "))
    q, q_spans = q.strip(" "), q_spans[lead : lead + len(q.strip(" "))]
    none = {"places": [], "matched": "", "stopped": None}
    short = too_short(q)
    if short:
        return dict(none, why=short)
    s, spans = folded_text(source)
    parts, thin = pieces(q), bare(s)
    places, within = [], None
    for m in starts(parts, q, s, *thin):
        a, b = m.span()
        # An accent left behind at either edge would make the quote another word.
        split = (a and spans[a - 1] == spans[a]) or (b < len(s) and spans[b] == spans[b - 1])
        start, end = spans[a][0], spans[b - 1][1]
        if split or inside(source, start) or inside(source, end):
            within = within or b
        else:
            places.append((start, end))
            if len(places) == MAX_PLACES:
                break
    if places:
        return dict(none, places=places, why=None)
    if within:
        why = "the source holds these characters only as part of a longer word or number. Quote whole words"
        return dict(none, why=why, matched=quote.strip(), stopped=spans[within - 1][1])
    low, high, end = 0, len(q), None  # the first `low` characters are in the source; the first `high` are not
    while high - low > 1:
        k = (low + high) // 2
        m = next(starts(parts, q[:k], s, *thin), None)
        low, high, end = (k, high, m.end()) if m else (low, k, end)
    matched = quote[q_spans[0][0] : q_spans[low - 1][1]] if low else ""
    why = "the source does not hold these words"
    if "..." in quote or "\u2026" in quote:
        why += ". An ellipsis does not stand for words left out: give each part as a quote of its own"
    return dict(none, why=why, matched=matched, stopped=spans[end - 1][1] if low and end else None)


def still_there(item, source):
    """Whether a recorded quote stands at its recorded place in the source it was found in. Only that place and
    the characters round it are read, since the file's hash has already shown it is the same file."""
    start, end = item.get("start"), item.get("end")
    if type(start) is not int or type(end) is not int or not 0 <= start < end <= len(source):
        return False
    kept = {k: item[k] for k in ("as_in_source", "line_end_hyphen") if k in item}
    if kept != ({} if source[start:end] == item["text"] else rests_on(item["text"], source[start:end])):
        return False
    first = max(0, start - AROUND)
    return (start - first, end - first) in find_quote(item["text"], source[first : end + AROUND])["places"]


def shown(text, limit=MAX_QUOTE):
    """Words from a file, on one line and marked as data, as `seat_text` marks what a seat wrote."""
    line = " ".join("".join(c for c in str(text).replace(ZERO_SPACE, " ") if c not in ZERO).split())
    return "[quote: " + clean(line, limit).replace("[", "(").replace("]", ")") + "]"


def spelled_out(text):
    """A source's own characters on one line, with each line break and each character that does not show named."""
    text = re.sub("\r\n|[\n\r\x0b\x0c\x85\u2028\u2029]", "\n", str(text))
    line = "".join(
        "(line break)" if c == "\n" else c if c.isprintable() else f"(U+{ord(c):04X})" for c in text
    )
    return "[source: " + clean(line, 2 * MAX_FOUND).replace("[", "(").replace("]", ")") + "]"


def rests_on(quote, found):
    """What a match that is not exact adds to the entry: the source's own characters, and whether it rests on a
    hyphen at the end of a line, in the source or in the quote."""
    at_line_end = any(BROKEN.search(x) for x in (quote, found))
    return {"as_in_source": found, **({"line_end_hyphen": True} if at_line_end else {})}


def checked_quote(quote, source):
    """One quote as the record keeps it, and what `find_quote` said. The first place found is the one kept, with
    how many there are, so a person can see that the words stand in more than one."""
    got = find_quote(quote, source)
    if not got["places"]:
        return None, got
    start, end = got["places"][0]
    found = source[start:end]
    if len(found) > MAX_FOUND:
        why = f"the words stand spread over more than {MAX_FOUND} characters of the source. Quote a shorter part"
        return None, dict(got, places=[], why=why)
    item = {"text": quote, "start": start, "end": end, "places": len(got["places"]), "exact": found == quote}
    return item | ({} if item["exact"] else rests_on(quote, found)), got


def read_source(path):
    """A source file as (text, SHA-256, None), or (None, None, why). The text is the file decoded as UTF-8 with
    nothing changed, line ends included, so an offset counts the same characters everywhere."""
    if not os.path.isfile(path):
        return None, None, "there is no such file"
    try:
        with open(path, "rb") as f:
            raw = f.read(MAX_SOURCE + 1)
        if len(raw) > MAX_SOURCE:
            return (
                None,
                None,
                f"it is larger than {MAX_SOURCE:,} bytes. Save the part quoted as a file of its own",
            )
        return raw.decode("utf-8"), hashlib.sha256(raw).hexdigest(), None
    except OSError as e:
        return None, None, "it cannot be opened: " + str(e.strerror)
    except UnicodeDecodeError:
        return None, None, "it is not plain text in UTF-8"


def readable_by(d, seat_id):
    """What a seat may quote from: what it reads at the start of work, its own workspace, and what its file
    says it may read. The answer to a check says where a match stopped, so checking a file a seat may not
    read would tell it what the file holds."""
    seat = load_seat(d, seat_id)
    may = seat.get("may_read")
    return (
        ["MAP.md", "BOUNDARIES.json", "COMPASS.json", "PRIORITIES.json", "WORKING-KNOWLEDGE.md"]
        + [f"roles/{seat.get('role')}.json", f"seats/{seat_id}.json", f"actions/{seat_id}.json"]
        + [workspace_of(d, seat_id)]
        + [x for x in (may if isinstance(may, list) else []) if isinstance(x, str) and x.strip()]
    )


def unquotable(d, path, seat_id=None):
    """Why a file may not be quoted from, or None. Links and `..` are resolved first. A quote is read by seats
    once it is in the record, so what is closed to seats is refused to a person too."""
    if has_control(path):
        return "its name holds a character that does not print"
    root, real = os.path.realpath(d), resolved(d, path)
    if not contained(real, root) or real == root:
        return "it is not a file inside the business folder"
    closed = [z for z in boundaries_of(d).get("closed") or [] if isinstance(z, str) and z.strip()]
    for z in closed + ["evaluations", "record"]:
        if contained(real, resolved(d, z), fold=True):
            return f"it is inside '{clean(z, 200)}', which is closed to every seat"
    if seat_id is not None and not any(contained(real, resolved(d, x)) for x in readable_by(d, seat_id)):
        return (
            f"'{seat_id}' may quote only from what it reads at the start of work, its own workspace and what its "
            f"file lists under may_read (seats/{seat_id}.json)"
        )
    return None


def checked_quotes(d, quotes, source, seat_id=None, said_by=None, at=None):
    """The checked quotes an entry carries, or a refusal that says where the match stopped. Nothing records a
    quote that was not found. Only the quotes, the file's name and hash, and the offsets are kept."""
    if not quotes and not source and not said_by and not at:
        return None
    if not quotes or not source:
        fail("a quote is checked against its source: give --quote and --source together")
    if len(quotes) > MAX_QUOTES or any(len(q) > MAX_QUOTE for q in quotes):
        fail(f"give at most {MAX_QUOTES} quotes, each of at most {MAX_QUOTE} characters")
    held = unquotable(d, source, seat_id)
    text, digest_, why = (None, None, held) if held else read_source(resolved(d, source))
    if why:
        fail(f"'{clean(source, 200)}' cannot be quoted from: {why}")
    kept = []
    for q in quotes:
        item, got = checked_quote(q, text)
        if not item:
            where = ""
            if got["matched"]:
                end = shown(got["matched"][-80:])
                where = f". It matches as far as {end}, which ends at character {got['stopped']} of the file"
            fail(
                f"nothing is recorded, because {shown(q, 120)} does not check: {got['why']}{where}. Give the words as "
                "they stand in the file, or propose the lesson without the quote"
            )
        kept.append(item)
    out = {
        "checked": True,
        "rule": RULE,
        "source": os.path.relpath(resolved(d, source), os.path.realpath(d)),
        "source_hash": digest_,
        "quotes": kept,
    }
    out.update({k: clean(v, 100) for k, v in (("said_by", said_by), ("at", at)) if v})
    return out


def quote_state(d, e):
    """How an entry's checked quotes stand now: `holds`, `changed` (the file is not the one checked), `absent`,
    `other` (checked under a rule this kit does not have) or `false` (the file is the one checked and the
    entry's account of it is wrong, or cannot be read). None where the entry has none, or they were erased."""
    q = e.get("quoted")
    if q is None or "quoted" in (e.get("erased") or {}):
        return None
    if not isinstance(q, dict) or not isinstance(q.get("source"), str) or q.get("checked") is not True:
        return "false"
    items = q.get("quotes")
    if not isinstance(items, list) or not items or len(items) > MAX_QUOTES:
        return "false"
    if not all(isinstance(x, dict) and isinstance(x.get("text"), str) for x in items):
        return "false"
    if q.get("rule") != RULE:
        return "other"
    real = resolved(d, q["source"])
    if not contained(real, os.path.realpath(d)):
        return "absent"
    text, found, why = read_source(real)
    if why:
        return "absent"
    if found != q.get("source_hash"):
        return "changed"
    return "holds" if all(still_there(x, text) for x in items) else "false"


STATES = {
    "holds": "found there again now",
    "changed": "the file has changed since, so it is not re-checked",
    "absent": "source not present, not re-checked",
    "other": "checked under a rule this kit does not have, so it is not re-checked",
    "false": "DOES NOT CHECK: the entry's account of the file is wrong. Do not rely on it",
}


def quote_lines(d, e):
    """What a person is shown under a lesson that carries checked quotes, so that checked words are told apart
    from the proposer's own."""
    state = quote_state(d, e)
    if state is None:
        return []
    if state == "false":
        return ["Quote " + STATES[state]]
    q = e["quoted"]
    out = []
    for x in q["quotes"]:
        start, end, places = (clean(x.get(k), 12) for k in ("start", "end", "places"))
        more = f", the first of {places} places" if places != "1" else ""
        out.append(
            f"Quote checked word for word in '{clean(q['source'], 200)}', characters {start} to {end}{more} "
            f"({STATES[state]}): {shown(x['text'])}"
        )
        if x.get("as_in_source"):
            out.append(
                f"The source differs in characters the check tolerates: {spelled_out(x['as_in_source'])}"
            )
        if x.get("line_end_hyphen"):
            out.append(
                "This rests on a hyphen at the end of a line, which may break one word or belong to it. Read the "
                "source to see which word was meant."
            )
    told = [f"{w} {clean(q[k], 100)}" for k, w in (("said_by", "said by"), ("at", "at")) if q.get(k)]
    if told:
        words = ", ".join(told).replace("[", "(").replace("]", ")")
        out.append(f"Stated by the proposer and not checked: [{words}]")
    if e.get("seat") and contained(resolved(d, q["source"]), resolved(d, workspace_of(d, e["seat"]))):
        out.append("The source is in the seat's own workspace, where the seat can write.")
    return out + [
        "The check shows the words are in the file. The rest of the lesson is the proposer's wording."
    ]


def say_quotes(d, e, indent):
    for line in quote_lines(d, e):
        print(indent + line)


def quote_faults(d, rec):
    """For `validate`: each entry whose checked quote is not in the very file it was checked against."""
    return [
        f"record: {e['id']} ({e['type']}) says a quote was checked, and it does not check against its source. "
        "The decider may remove it with `erase --field quoted`"
        for e in rec
        if quote_state(d, e) == "false"
    ]


def quote_notices(d, rec):
    """For `validate`: each checked quote that could not be looked at again. A file may be changed or cleared
    away for good reasons, by a seat too, so this is told and is not a fault."""
    return [
        f"record: {e['id']} ({e['type']}), quote from {clean(e['quoted']['source'], 200)}: {STATES[state]}"
        for e in rec
        for state in [quote_state(d, e)]
        if state in ("changed", "absent", "other")
    ]
