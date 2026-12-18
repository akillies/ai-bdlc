#!/usr/bin/env python3
"""Draw the figures of this repository as SVG, one light and one dark file each.

Standard library only. Run from anywhere:  python3 assets/draw.py
Figure 2 is computed from the imports in kit/core, so it cannot drift from the code.
"""

import ast
import os
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
CORE = os.path.join(HERE, "..", "kit", "core")
SANS = "Helvetica Neue, Helvetica, Arial, sans-serif"
MONO = "Menlo, Consolas, Courier New, monospace"
THEMES = {
    "light": {
        "ink": "#14284B",
        "soft": "#55627A",
        "amber": "#D9930A",
        "teal": "#1F7A6C",
        "ground": "#FFFFFF",
    },
    "dark": {"ink": "#EFE7D2", "soft": "#A9B2C3", "amber": "#F2B632", "teal": "#58BFAE", "ground": "#0D1117"},
}
WIDTH = 880
GUTTER = 124


class Sheet:
    """One drawing. Every colour comes from the theme, so a figure is drawn once for both."""

    def __init__(self, theme, height, label):
        self.c = THEMES[theme]
        self.height = height
        self.label = label
        self.parts = []

    def add(self, s):
        self.parts.append(s)

    def text(self, x, y, s, size=12, font=SANS, fill="ink", anchor="start", weight=400, spacing=0):
        self.add(
            f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" font-weight="{weight}" '
            f'letter-spacing="{spacing}" text-anchor="{anchor}" fill="{self.c[fill]}">{escape(s)}</text>'
        )

    def label_at(self, x, y, s, fill="soft", anchor="start", weight=400):
        self.text(x, y, s.upper(), 10, MONO, fill, anchor, weight, 1.4)

    def box(self, x, y, w, h, solid=False, dash=False, fill=None):
        paint = self.c[fill] if fill else self.c["ink"] if solid else "none"
        stroke = self.c[fill] if fill else self.c["ink"]
        dashes = ' stroke-dasharray="4 3"' if dash else ""
        self.add(
            f'<rect x="{x + 0.5}" y="{y + 0.5}" width="{w}" height="{h}" fill="{paint}" '
            f'stroke="{stroke}" stroke-width="1.25"{dashes}/>'
        )

    def rule(self, y, x=0, w=WIDTH):
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="1" fill="{self.c["soft"]}" opacity="0.28"/>')

    def flow(self, points, arrow=True, dash=False, mark=True):
        """A line of flow in the accent colour, starting at a square mark and ending at an arrow."""
        path = " ".join(f"{x},{y}" for x, y in points)
        end = ' marker-end="url(#head)"' if arrow else ""
        dashes = ' stroke-dasharray="4 3"' if dash else ""
        self.add(
            f'<polyline points="{path}" fill="none" stroke="{self.c["teal"]}" stroke-width="1.75"{end}{dashes}/>'
        )
        if mark:
            x, y = points[0]
            self.add(f'<rect x="{x - 3}" y="{y - 3}" width="6" height="6" fill="{self.c["amber"]}"/>')

    def svg(self):
        head = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{self.height}" '
            f'viewBox="0 0 {WIDTH + 1} {self.height}" role="img" aria-label="{escape(self.label)}">\n'
            f'<defs><marker id="head" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" '
            f'orient="auto"><path d="M0,0.5 L8,4 L0,7.5 z" fill="{self.c["teal"]}"/></marker></defs>\n'
        )
        return head + "\n".join(self.parts) + "\n</svg>\n"


def parts(theme):
    s = Sheet(theme, 404, "The parts of the kit: three kinds of caller, three ways in, one core, two stores.")
    cols = [GUTTER, GUTTER + 258, GUTTER + 516]
    w = 239
    mid = [x + 120 for x in cols]
    for y, name in ((40, "Callers"), (142, "Ways in"), (262, "Rules"), (370, "State")):
        s.label_at(0, y, name)
    for y in (87, 210, 313):
        s.rule(y)
    callers = [
        ("A person", "at a terminal"),
        ("An agent, or a person", "through an assistant"),
        ("An agent harness", "before each tool call"),
    ]
    ways = [
        ("bdlc.py", "command line"),
        ("bdlc_mcp.py", "MCP server"),
        ("adapters/", "hook, AI-SDLC, policy export"),
    ]
    for x, m, (a, b), (name, what) in zip(cols, mid, callers, ways, strict=True):
        s.box(x, 8, w, 56)
        s.text(m, 32, a, 13, anchor="middle", weight=700)
        s.text(m, 50, b, 12, fill="soft", anchor="middle")
        s.flow([(m, 64), (m, 109)])
        s.box(x, 110, w, 56)
        s.text(m, 134, name, 13, MONO, anchor="middle", weight=700)
        s.text(m, 152, what, 12, fill="soft", anchor="middle")
    s.flow([(mid[2], 166), (mid[2], 186), (mid[0], 186)], arrow=False)
    s.flow([(mid[1], 166), (mid[1], 186)], arrow=False)
    s.flow([(mid[0], 166), (mid[0], 225)])
    s.label_at(mid[0] + 16, 201, "run the command line as a separate process")
    core_w = 480
    s.box(GUTTER, 226, core_w, 64, solid=True)
    s.text(GUTTER + 20, 264, "core/", 17, MONO, fill="ground", weight=700)
    s.text(GUTTER + 84, 264, "the rules, as modules. Every caller ends here.", 13, fill="ground")
    feeds = [
        ("layers/", "optional, by hooks", True),
        ("domains/", "roles, tasks, vocabulary", False),
        ("schemas/", "one per file", False),
    ]
    for i, (name, what, dash) in enumerate(feeds):
        y = 226 + i * 23
        s.box(cols[2], y, w, 18, dash=dash)
        s.text(cols[2] + 8, y + 13, name, 10.5, MONO, weight=700)
        s.text(cols[2] + 70, y + 13, what, 10.5, MONO, fill="soft")
        s.flow([(cols[2], y + 9), (GUTTER + core_w + 3, y + 9)], dash=dash, mark=False)
    half = (core_w - 18) // 2
    stores = [
        ("Business folder", "JSON and Markdown files"),
        ("Decision record", "append-only, hash-chained"),
    ]
    for i, (name, what) in enumerate(stores):
        x = GUTTER + i * (half + 18)
        m = x + half // 2
        s.flow([(m, 290), (m, 335)])
        s.box(x, 336, half, 60)
        s.text(m, 362, name, 13, anchor="middle", weight=700)
        s.text(m, 380, what, 12, fill="soft", anchor="middle")
    return s


def tiers():
    """Each module of the core on the lowest tier its imports allow. cli sits on top."""
    imports = {}
    for name in sorted(os.listdir(CORE)):
        if not name.endswith(".py") or name == "__init__.py":
            continue
        with open(os.path.join(CORE, name), encoding="utf-8") as f:
            tree = ast.parse(f.read())
        found = set()
        for node in tree.body:  # imports at the top of the module, as the kit's own test reads them
            if isinstance(node, ast.ImportFrom) and node.level == 1:
                found.update([node.module] if node.module else [a.name for a in node.names])
        imports[name[:-3]] = found
    for found in imports.values():
        found.intersection_update(imports)
    depth = {}

    def tier(name, seen=()):
        if name in seen:
            raise SystemExit(f"imports form a cycle through {name}")
        if name not in depth:
            depth[name] = 1 + max((tier(n, seen + (name,)) for n in imports[name]), default=-1)
        return depth[name]

    rows = {}
    for name in imports:
        if name != "cli":
            rows.setdefault(tier(name), []).append(name)
    return [rows[k] for k in sorted(rows)]


def modules(theme):
    rows = tiers()
    pitch, chip_w, chip_h, gap = 44, 86, 30, 8
    height = (len(rows) + 1) * pitch + 34
    count = sum(len(r) for r in rows) + 1
    s = Sheet(
        theme, height, f"The {count} modules of the core by tier. Every module imports only from tiers below."
    )

    def row(y, names, tag, solid=False):
        s.label_at(0, y + 19, tag)
        span = len(names) * chip_w + (len(names) - 1) * gap
        x = GUTTER + (WIDTH - GUTTER - span) // 2
        for name in names:
            s.box(x, y, chip_w, chip_h, solid=solid)
            fill = "ground" if solid else "ink"
            s.text(x + chip_w // 2, y + 19, name, 11.5, MONO, fill=fill, anchor="middle", weight=700)
            x += chip_w + gap

    row(4, ["cli"], "Entry", solid=True)
    for i, names in enumerate(reversed(rows)):
        n = len(rows) - 1 - i
        y = 4 + (i + 1) * pitch
        s.rule(y - 7)
        row(y, names, f"Tier {n}", solid=(n == 0))
    foot = 4 + (len(rows) + 1) * pitch + 4
    s.rule(foot - 11)
    s.add(f'<rect x="{GUTTER}" y="{foot}" width="6" height="6" fill="{s.c["amber"]}"/>')
    s.label_at(
        GUTTER + 14, foot + 7, "A module imports only from tiers below its own. cli assembles them all."
    )
    return s


STEPS = [
    (
        "admit",
        "Is the request admitted?",
        [
            "A known seat, the record intact, not stopped, inside its work,",
            "its data allowed where it runs, within its rate, level as recorded.",
        ],
        [("no", "deny", "ink")],
        "yes",
    ),
    ("over_budget", "Is it within its token and spending limits?", [], [("no", "deny", "ink")], "yes"),
    ("", "Is it a kind no level permits?", [], [("yes", "a person does it", None)], "no"),
    (
        "from_stakes",
        "Set the stakes",
        ["The stated figure, raised to the floor the fixed rules set."],
        [],
        "",
    ),
    (
        "",
        "Is the seat at Level 0?",
        ["Level 0 output is compared and never acted on."],
        [("yes", "shadow", None)],
        "no",
    ),
    (
        "",
        "Take the more cautious of the stakes and the level",
        [
            "An action that would be allowed, and is not shown to be",
            "inside evaluation coverage, needs approval.",
        ],
        [("allowed", "allow", "teal"), ("a person does", "a person does it", None)],
        "needs approval, or a person leads",
    ),
    (
        "released",
        "Has a person already approved this?",
        [
            "This exact content, in time, with no stop or demotion since.",
            "Never applies to work a person must lead.",
        ],
        [("yes", "allow", "teal")],
        "no",
    ),
    (
        "queued",
        "A place in the person's queue",
        ["One queue for each person, with a limit for each seat."],
        [
            ("already in it", "waiting", None),
            ("there is room", "hold for a person", None),
            ("it is full", "paused", None),
        ],
        "",
    ),
]


def gate(theme):
    box_w, pill_w, gap = 430, 166, 24
    heights = [max(38 + 16 * len(detail), 28 * len(exits) + 10) for _, _, detail, exits, _ in STEPS]
    height = sum(heights) + gap * (len(STEPS) - 1) + 30
    s = Sheet(theme, height, "The gate's checks in order. The first check that settles the matter ends it.")
    s.label_at(0, 14, "Function")
    s.label_at(WIDTH, 14, "Verdict", anchor="end")
    y = 24
    spine = GUTTER + 40
    for i, ((fn, title, detail, exits, onward), h) in enumerate(zip(STEPS, heights, strict=True)):
        s.box(GUTTER, y, box_w, h)
        s.box(GUTTER, y, 22, 22, solid=True)
        s.text(GUTTER + 11.5, y + 16, str(i + 1), 11.5, MONO, fill="ground", anchor="middle", weight=700)
        s.text(GUTTER + 34, y + 23, title, 13.5, weight=700)
        for k, line in enumerate(detail):
            s.text(GUTTER + 34, y + 41 + 16 * k, line, 11.5, fill="soft")
        if fn:
            s.text(0, y + 23, fn, 11, MONO, fill="teal", weight=700)
        top = y + (h - 28 * len(exits)) // 2 + 3
        for k, (answer, verdict, paint) in enumerate(exits):
            py = top + 28 * k
            s.flow([(GUTTER + box_w + 1, py + 11), (WIDTH - pill_w - 2, py + 11)])
            s.label_at(GUTTER + box_w + 12, py + 6, answer)
            s.box(WIDTH - pill_w - 1, py, pill_w, 22, fill=paint)
            s.label_at(
                WIDTH - pill_w // 2 - 1,
                py + 15,
                verdict,
                fill="ground" if paint else "ink",
                anchor="middle",
                weight=700,
            )
        if i < len(STEPS) - 1:
            s.flow([(spine, y + h + 1), (spine, y + h + gap - 1)])
            if onward:
                s.label_at(spine + 12, y + h + 16, onward)
        y += h + gap
    return s


# Each card: name, file, whether it belongs to the direction layer, rows.
# A row is ("holds", ENTITY) or ("ref", TARGET, how), a reference of the entity above it.
MODEL = [
    (
        "People and roles",
        [
            (
                "Role map",
                "roles/role-map.json",
                False,
                [
                    ("holds", "PERSON"),
                    ("holds", "ROLE"),
                    ("ref", "PERSON", "held by"),
                    ("ref", "PERSON", "reports to"),
                    ("ref", "ROLE PACK", "described by"),
                ],
            ),
            ("Role pack", "roles/<role>.json", False, []),
            ("Register", "REGISTER.json", False, [("holds", "ENTRY"), ("ref", "PERSON", "answers for it")]),
        ],
    ),
    (
        "Seats and work",
        [
            (
                "Seat",
                "seats/<seat>.json",
                False,
                [("ref", "ROLE", "holds it"), ("ref", "PERSON", "accountable"), ("holds", "CATEGORY")],
            ),
            (
                "Action catalogue",
                "actions/<seat>.json",
                False,
                [("ref", "SEAT", "one for a seat"), ("holds", "ACTION"), ("ref", "CATEGORY", "belongs to")],
            ),
            (
                "Evaluation set",
                "evaluations/<category>.json",
                False,
                [("ref", "CATEGORY", "tests it"), ("ref", "PERSON", "owner"), ("holds", "CASE")],
            ),
            ("Boundaries", "BOUNDARIES.json", False, [("holds", "ZONE")]),
        ],
    ),
    (
        "Direction",
        [
            ("Compass", "COMPASS.json", False, [("holds", "BET")]),
            ("Priorities", "PRIORITIES.json", False, [("holds", "ITEM"), ("ref", "GOAL", "serves")]),
            (
                "Plan",
                "PLAN.json",
                True,
                [
                    ("holds", "GOAL"),
                    ("ref", "GOAL", "sits under"),
                    ("ref", "BET", "a year goal answers to"),
                    ("ref", "PERSON", "owner"),
                    ("ref", "ADVANTAGE", "builds"),
                ],
            ),
            ("Position", "POSITION.json", True, [("holds", "ADVANTAGE")]),
            ("Signals", "SIGNALS.json", True, [("holds", "SIGNAL")]),
            ("Experiments", "EXPERIMENTS.json", True, [("holds", "EXPERIMENT"), ("ref", "PERSON", "owner")]),
        ],
    ),
]
RECORD = (
    "Decision record",
    "record/decisions.jsonl",
    False,
    [("holds", "ENTRY"), ("ref", "SEAT", "about"), ("ref", "PERSON", "by"), ("ref", "ENTRY", "refers to")],
)


def card_height(rows):
    return 44 + 17 * len(rows) + (8 if rows else 0)


def model(theme):
    col_w, gap = 280, 20
    tall = max(sum(card_height(c[3]) + 10 for c in cards) for _, cards in MODEL)
    first = sum(card_height(c[3]) + 10 for c in MODEL[0][1])
    height = 30 + max(tall, first + 34 + card_height(RECORD[3])) + 30
    s = Sheet(theme, height, "The files of a business folder, what each holds, and what each refers to.")

    def card(x, y, name, file, layer, rows, solid=False):
        h = card_height(rows)
        s.box(x, y, col_w - 1, h, dash=layer)
        if solid:
            s.box(x, y, col_w - 1, 44, solid=True)
        ink, soft = ("ground", "ground") if solid else ("ink", "soft")
        s.text(x + 12, y + 19, name, 13.5, fill=ink, weight=700)
        s.text(x + 12, y + 35, file, 10.5, MONO, fill=soft)
        if rows and not solid:
            s.rule(y + 44, x + 1, col_w - 2)
        inset = 0  # a reference listed under a held entity is indented beneath it
        for k, r in enumerate(rows):
            ry = y + 62 + 17 * k
            if r[0] == "holds":
                inset = 16
                s.add(f'<rect x="{x + 12}" y="{ry - 8}" width="7" height="7" fill="{s.c["amber"]}"/>')
                s.text(x + 28, ry, r[1], 11, MONO, weight=700)
            else:
                s.text(x + 12 + inset, ry, "→", 11, MONO, fill="teal", weight=700)
                s.text(x + 30 + inset, ry, r[1], 11, MONO)
                s.text(x + 122, ry, r[2], 11, fill="soft")
        return y + h + 10

    def heading(x, y, name):
        s.label_at(x, y, name, fill="ink", weight=700)
        s.add(f'<rect x="{x}" y="{y + 6}" width="{col_w}" height="2" fill="{s.c["ink"]}"/>')

    for i, (name, cards) in enumerate(MODEL):
        x = i * (col_w + gap)
        heading(x, 12, name)
        y = 30
        for c in cards:
            y = card(x, y, *c)
        if i == 0:
            heading(x, y + 16, "Record")
            card(x, y + 34, *RECORD, solid=True)
    fy = height - 10
    s.add(f'<rect x="0" y="{fy - 8}" width="7" height="7" fill="{s.c["amber"]}"/>')
    s.label_at(14, fy, "held in the file")
    s.text(160, fy, "→", 11, MONO, fill="teal", weight=700)
    s.label_at(176, fy, "refers to, and the kit checks it")
    s.add(
        f'<rect x="440.5" y="{fy - 9.5}" width="18" height="9" fill="none" stroke="{s.c["ink"]}" '
        f'stroke-width="1.25" stroke-dasharray="4 3"/>'
    )
    s.label_at(466, fy, "direction layer")
    return s


def overview(theme):
    s = Sheet(
        theme,
        344,
        "How the parts connect, from the Compass to the record and back.",
    )
    cols = [GUTTER, GUTTER + 278, GUTTER + 556]
    w = 200
    mid = [x + 100 for x in cols]
    for y, name in ((40, "Direction"), (178, "Work"), (312, "Evidence")):
        s.label_at(0, y, name)

    def node(col, y, name, what, solid=False):
        s.box(cols[col], y, w, 56, solid=solid)
        s.text(mid[col], y + 24, name, 13, fill="ground" if solid else "ink", anchor="middle", weight=700)
        s.text(mid[col], y + 42, what, 11.5, fill="ground" if solid else "soft", anchor="middle")

    node(0, 8, "Compass", "why, for whom, what we refuse")
    node(1, 8, "Direction", "position, targets, goals, shares")
    node(2, 8, "One priority list", "across every function")
    node(2, 118, "Agent seats", "ask before they act")
    node(2, 174, "People", "decide, approve, do")
    node(1, 118, "Gate", "runs outside the agent", solid=True)
    node(0, 118, "Work", "by a seat or a person")
    node(0, 280, "Record", "every decision and its evidence")
    node(1, 280, "Autonomy", "earned per kind of task")
    s.flow([(cols[0] + w, 36), (cols[1] - 1, 36)])
    s.flow([(cols[1] + w, 36), (cols[2] - 1, 36)])
    s.flow([(mid[2], 64), (mid[2], 117)])
    s.flow([(cols[2], 146), (cols[1] + w + 2, 146)])
    s.label_at(cols[1] + w + 28, 140, "asks")
    s.flow([(cols[1], 146), (cols[0] + w + 2, 146)])
    s.label_at(cols[0] + w + 12, 140, "allowed")
    s.flow([(mid[1] + 40, 174), (mid[1] + 40, 202), (cols[2] - 1, 202)])
    s.label_at(mid[1] + 50, 197, "needs a person")
    s.flow([(mid[2], 230), (mid[2], 250), (mid[0] + 40, 250), (mid[0] + 40, 176)])
    s.label_at(mid[0] + 56, 264, "approves, or does it")
    s.flow([(mid[0] - 40, 174), (mid[0] - 40, 279)])
    s.flow([(cols[0] + w, 308), (cols[1] - 1, 308)])
    s.label_at(cols[0] + w + 8, 300, "evidence")
    s.add(f'<rect x="{mid[1] - 46}" y="244" width="12" height="12" fill="{s.c["ground"]}"/>')
    s.flow([(mid[1] - 40, 280), (mid[1] - 40, 176)])
    s.label_at(mid[1] - 28, 272, "the level it has earned")
    s.flow([(cols[0], 308), (104, 308), (104, 86), (mid[1] - 40, 86), (mid[1] - 40, 66)])
    s.label_at(GUTTER + 8, 100, "cost and return")
    return s


LOOP = [
    ("Purpose", "why we are in business", "person"),
    ("Signals", "customers, market, competitors", ""),
    ("Position", "value, advantage, market, share", "person"),
    ("Targets", "sustain first, then grow", "kit"),
    ("Goals and shares", "year to week", "person"),
    ("Constraint", "where effort counts", "kit"),
    ("Ranked work", "today", "kit"),
    ("Metabolism", "cost and return by lever", "kit"),
]


def loop(theme):
    s = Sheet(
        theme,
        222,
        "The loop from purpose to ranked work and back.",
    )
    w, gap = 196, 32
    xs = [i * (w + gap) for i in range(4)]
    place = [(xs[i], 8) for i in range(4)] + [(xs[3 - i], 132) for i in range(4)]
    for (name, what, by), (x, y) in zip(LOOP, place, strict=True):
        s.box(x, y, w, 56)
        if by:
            paint = s.c["amber" if by == "person" else "teal"]
            s.add(f'<rect x="{x + 8}" y="{y + 8}" width="7" height="7" fill="{paint}"/>')
        s.text(x + w // 2, y + 26, name, 13, anchor="middle", weight=700)
        s.text(x + w // 2, y + 44, what, 11.5, fill="soft", anchor="middle")
    for i in range(3):
        s.flow([(xs[i] + w, 36), (xs[i + 1] - 1, 36)])
        s.flow([(xs[3 - i], 160), (xs[2 - i] + w + 2, 160)])
    s.flow([(xs[3] + w // 2 + 40, 64), (xs[3] + w // 2 + 40, 131)])
    s.flow(
        [(xs[0] + w // 2, 132), (xs[0] + w // 2, 98), (xs[3] + w // 2 - 40, 98), (xs[3] + w // 2 - 40, 66)]
    )
    s.flow([(xs[1] + w // 2, 98), (xs[1] + w // 2, 66)], mark=False)
    s.label_at(xs[0] + w // 2 + 12, 112, "cost and return")
    s.add(f'<rect x="0" y="206" width="7" height="7" fill="{s.c["amber"]}"/>')
    s.label_at(14, 214, "a person states it")
    s.add(f'<rect x="190" y="206" width="7" height="7" fill="{s.c["teal"]}"/>')
    s.label_at(204, 214, "the kit computes it")
    return s


FIGURES = {
    "figure-1": parts,
    "figure-2": modules,
    "figure-3": gate,
    "figure-4": model,
    "overview": overview,
    "loop": loop,
}

if __name__ == "__main__":
    for name, draw in FIGURES.items():
        for theme in THEMES:
            with open(os.path.join(HERE, f"{name}-{theme}.svg"), "w", encoding="utf-8") as f:
                f.write(draw(theme).svg())
    print("drew", ", ".join(FIGURES))
