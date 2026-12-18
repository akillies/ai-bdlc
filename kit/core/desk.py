# SPDX-License-Identifier: Apache-2.0
"""The desk: a desktop in a browser on this machine, through which a person sets a business up and runs it.

The page keeps no state. It reads what this server reads from the folder and the record. Every write
names an action from one closed table, and the server builds the command line itself and runs
bdlc.py as a separate process, so the rules, the lock, the record and signed acts are the same by this
route as by any other. Whoever starts the server acts as the person it was started for."""

import hmac
import http.server
import json
import os
import secrets
import shlex
import shutil
import subprocess
import sys
import urllib.parse

from .adoption import conformance, stage
from .approvals import risk_line, waited
from .base import KIT, clean, fail, load, people, policy, seat_text, seats
from .deskfields import DeskRefusal, desk_checked, desk_fields, line_packs
from .documents import compass_gaps
from .gate import acting_for, open_asks
from .learning import waiting
from .levers import levers_html, state
from .record import pending, read_record, stopped_seats
from .rights import waiting_on
from .terminal import (
    desk_complete,
    desk_config_path,
    desk_connect,
    desk_connections,
    desk_prompt,
    desk_proposal,
    place_refusal,
)

DESK_TOOL = os.path.join(KIT, "bdlc.py")
DESK_PAGES = os.path.join(KIT, "desk")
DESK_FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/desk.css": ("desk.css", "text/css; charset=utf-8"),
    "/desk.js": ("desk.js", "text/javascript; charset=utf-8"),
}
DESK_CSP = (
    "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-src 'self'; "
    "base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
)
LEVERS_CSP = "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'self'"
DESK_LEVELS = {0: "not yet conforming", 1: "Compass", 2: "Record", 3: "Governed", 4: "Compounding"}
DESK_MAX_BODY = 262144


def is_folder(d):
    return any(os.path.exists(os.path.join(d, f)) for f in ("bdlc.json", "COMPASS.json"))


def _opt(f, *names):
    """Optional fields as `--flag=value`. Written with `=`, a value that begins with a dash stays a value."""
    return [
        ("--" + n.replace("_", "-")) if f[n] is True else f"--{n.replace('_', '-')}={f[n]}"
        for n in names
        if n in f
    ]


def _init(f, me):
    if f["size"] == "one":
        if f.get("kinds"):
            raise DeskRefusal("The smallest start comes without a line of business. You can add one later.")
        return ["init", f"--name={f['name']}", "--lite", f"--owner={me}"]
    if not f.get("kinds"):
        raise DeskRefusal("Choose at least one kind of business.")
    return ["init", f"--name={f['name']}", *[f"--domain={k}" for k in f["kinds"]], f"--owner={me}"]


def _compass(f, me):
    if not f:
        raise DeskRefusal("Give at least one answer.")
    many = {"who": "who", "offer": "offer", "wont": "wont", "bets": "bet"}
    out = ["compass", f"--by={me}", *_opt(f, "why")]
    for field, flag in many.items():
        out += [f"--{flag}={x}" for x in f.get(field, [])]
    return out + _opt(f, "money_measure", "trust_measure")


def _stop(resume):
    def argv(f, me):
        if ("seat" in f) == ("all" in f):
            raise DeskRefusal("Name one seat, or choose all of them.")
        return ["stop", *_opt(f, "seat", "all"), *(["--resume"] if resume else []), f"--by={me}"]

    return argv


_L, _N, _I = ("line", False), ("name", False), ("id", False)
_SEAT_OR_ALL = {"seat": _I, "all": ("flag", False)}
# action: (fields, the command it builds, whether the assistant may propose it, what it does in plain words).
# A command of None is carried out by the desk itself and touches nothing in the business folder.
DESK_ACTIONS = {
    "init": (
        {"name": ("name", True), "size": (("one", "team", "larger"), True), "kinds": ("packs", False)},
        _init,
        False,
        "Create your business folder. Everything in it starts unapproved",
    ),
    "compass": (
        {"why": _L, "who": ("lines", False), "offer": ("lines", False), "wont": ("lines", False)}
        | {"bets": ("bets", False), "money_measure": _L, "trust_measure": _L},
        _compass,
        True,
        "Save these answers as a draft of your Compass. The draft waits for your approval",
    ),
    "sign": (
        {"doc": (("compass", "boundaries", "priorities"), True), "reason": _L, "mechanism": _L}
        | {"money": ("number", False), "trust": ("number", False)},
        lambda f, me: ["sign", f["doc"], f"--by={me}", *_opt(f, "reason", "mechanism", "money", "trust")],
        False,
        "Approve this document as it stands, under your name",
    ),
    "people": (
        {"name": ("name", True), "role": _I, "title": _N},
        lambda f, me: ["people", f"--name={f['name']}", f"--by={me}", *_opt(f, "role", "title")],
        True,
        "Add a person to your business",
    ),
    "seat": (
        {"role": ("id", True), "category": ("id", True), "id": _I, "purpose": _L},
        lambda f, me: (
            ["seat", f"--role={f['role']}", f"--category={f['category']}", f"--by={me}"]
            + _opt(f, "id", "purpose")
        ),
        True,
        "Add an agent seat with one kind of task. It starts as an Observer and only watches until people move it up",
    ),
    "place": (
        {"label": ("place", True), "what": ("what", True)},
        lambda f, me: ["place", f"--name={f['label']}", f"--what={f['what']}", f"--by={me}"],
        False,
        "Name a place where AI models may run, in your boundaries",
    ),
    "runs_in": (
        {"seat": ("id", True), "place": ("place", True)},
        lambda f, me: ["set", "runs_in", f"--seat={f['seat']}", f"--value={f['place']}", f"--by={me}"],
        False,
        "Say which place a seat's model runs in",
    ),
    "validate": ({}, lambda f, me: ["validate"], True, "Check every file in your folder"),
    "conformance": (
        {},
        lambda f, me: ["conformance"],
        True,
        "Show the level you have reached and what is missing",
    ),
    "verify": ({}, lambda f, me: ["verify"], True, "Check that the record has not been altered"),
    "brief": ({}, lambda f, me: ["brief", f"--person={me}"], True, "Show what is waiting for you"),
    "approve": (
        {"id": ("ref", True), "outcome": (("approved", "rejected"), True), "reason": _L}
        | {"release": ("flag", False)},
        lambda f, me: (
            ["approve", f"--id={f['id']}", f"--by={me}", f"--outcome={f['outcome']}"]
            + _opt(f, "reason", "release")
        ),
        False,
        "Decide a waiting request",
    ),
    "agree": (
        {"id": ("ref", True), "object": ("flag", False), "reason": _L},
        lambda f, me: ["agree", f["id"], f"--by={me}", *_opt(f, "object", "reason")],
        False,
        "Agree to a waiting request, or object to it",
    ),
    "answer": (
        {"id": ("ref", True), "answer": ("line", True), "reason": _L},
        lambda f, me: [
            "answer",
            f"--id={f['id']}",
            f"--by={me}",
            f"--answer={f['answer']}",
            *_opt(f, "reason"),
        ],
        False,
        "Answer a seat's question",
    ),
    "stop": (_SEAT_OR_ALL, _stop(False), False, "Stop one seat, or all of them, at once"),
    "resume": (_SEAT_OR_ALL, _stop(True), False, "Let a stopped seat run again"),
    "connect": (
        {
            "label": ("place", True),
            "base_url": ("url", True),
            "model": ("model", True),
            "key_env": ("env", False),
        },
        None,
        False,
        "Save how this computer reaches a place. It is kept apart from your business folder",
    ),
    "disconnect": ({"label": ("place", True)}, None, False, "Remove how this computer reaches a place"),
    "test": ({"label": ("place", True)}, None, False, "Send one small request to a place and report back"),
}


def run_kit(d, argv, timeout=120):
    """Run one bdlc.py command as its own process. Returns (exit code, what it printed)."""
    env = dict(os.environ)
    if "SSH_ASKPASS" not in env:
        # Where the folder requires signed acts, the desk signs only if it can without asking, as
        # through ssh-agent. It never waits at a terminal nobody is looking at.
        env.update(SSH_ASKPASS=shutil.which("false") or "/bin/false", SSH_ASKPASS_REQUIRE="force")
    try:
        p = subprocess.run(
            [sys.executable, DESK_TOOL, argv[0], d, *argv[1:]],
            capture_output=True,
            text=True,
            env=env,
            timeout=timeout,
            stdin=subprocess.DEVNULL,
        )
    except subprocess.TimeoutExpired:
        return 1, "The kit took too long to answer and was stopped. Try again."
    out = (p.stdout + (("\n" + p.stderr) if p.stderr.strip() else "")).strip() or "(no output)"
    return p.returncode, out


def _local(d, action, f):
    """The three actions the desk carries out itself. None of them writes to the business folder."""
    if place_refusal(d, f["label"]) and action != "disconnect":
        raise DeskRefusal(place_refusal(d, f["label"]))
    if action == "test":
        conn = desk_connections(d).get(f["label"]) or _refuse(
            f"This computer has no connection for '{f['label']}' yet. Add one in Compute."
        )
        ok, text = desk_complete(conn, [{"role": "user", "content": "Reply with the one word: ready"}], 8, 30)
        said = " ".join(text.split())[:200]
        return {"ok": ok, "output": f"The place answered: {said}" if ok else "It did not work. " + said}
    conn = {k: f[k] for k in ("base_url", "model", "key_env") if k in f} if action == "connect" else None
    refusal = desk_connect(d, f["label"], conn)
    if refusal:
        raise DeskRefusal(refusal)
    done = "saved in" if conn else "removed from"
    return {"ok": True, "output": f"The connection for '{f['label']}' was {done} {desk_config_path()}."}


def _refuse(why):
    raise DeskRefusal(why)


def desk_act(d, me, body, preview=False):
    """Carry out one action from the closed table, or with `preview` only say what it would run."""
    action = body.get("action") if isinstance(body, dict) else None
    if not isinstance(action, str) or action not in DESK_ACTIONS:
        raise DeskRefusal("That is not an action the desk carries out.")
    spec, build, offered, says = DESK_ACTIONS[action]
    if body.get("origin") == "assistant" and not offered:
        raise DeskRefusal(
            f"The assistant may not suggest `{action}`. Approving and signing stay with you, and so do seats, compute "
            "and levers. You do those yourself in Brief, in Setup or in the Control Panel."
        )
    if (action == "init") == is_folder(d):
        raise DeskRefusal(
            "This folder already holds a business."
            if action == "init"
            else "Set up your business first. Open Setup."
        )
    f = desk_fields(spec, body.get("fields") or {})
    if build is None:
        return {"ok": True, "command": None, "says": says} if preview else _local(d, action, f)
    argv = build(f, me)
    shown = shlex.join(["python3", "kit/bdlc.py", argv[0], d, *argv[1:]])
    if preview:
        return {"ok": True, "command": shown, "says": says, "action": action, "fields": f}
    code, out = run_kit(d, argv)
    return {"ok": code == 0, "code": code, "command": shown, "output": out}


def _waiting(d, rec, me):
    """What waits for this person, by the same reading as `brief`. What a seat wrote is marked as such."""
    for_ = acting_for(rec, me)

    def asked(e):
        req = e["request"]
        return {
            "id": e["id"],
            "seat": e["seat"],
            "category": e["category"],
            "waited": waited(e),
            "summary": seat_text(req.get("summary", ""), 200),
            "detail": seat_text(req["detail"], 4000) if req.get("detail") else "",
            "risk": risk_line(req),
            "leads": e.get("decision") == "person_leads",
            "held": bool(e.get("held")),
            "approver": e.get("approver"),
        }

    mine = sorted((e for e in pending(rec) if e.get("approver") in for_), key=lambda e: e["ts"])
    asks = sorted((e for e in open_asks(rec) if e["to"] in for_), key=lambda e: e["ts"])
    out = {
        "approvals": [asked(e) for e in mine],
        "agreements": [asked(e) for e in waiting_on(d, rec, for_, policy(d)["approval_valid_hours"])],
        "questions": [
            {
                "id": e["id"],
                "seat": e["seat"],
                "waited": waited(e),
                "question": seat_text(e["question"]),
                "recommendation": seat_text(e["recommendation"]),
                "if_no_answer": seat_text(e["if_no_answer"], 300),
            }
            for e in asks
        ],
        "lessons": [
            {
                "id": e["id"],
                "seat": clean(e.get("seat") or "no seat", 40),
                "text": seat_text(e["text"])
                if str(e.get("by") or "").startswith("seat:")
                else clean(e["text"], 600),
            }
            for e in waiting(d, rec, for_)
        ],
        "hours": policy(d)["approval_valid_hours"],
    }
    out["count"] = sum(len(out[k]) for k in ("approvals", "agreements", "questions", "lessons"))
    return out


def _folder(d, me):
    rec, names = read_record(d), people(d)
    rm = load(os.path.join(d, "roles", "role-map.json"))
    comp, bnd = load(os.path.join(d, "COMPASS.json")), load(os.path.join(d, "BOUNDARIES.json"))
    pri = load(os.path.join(d, "PRIORITIES.json"))
    level, missing = conformance(d)
    halted, rules = stopped_seats(rec), bnd.get("inference") if isinstance(bnd.get("inference"), dict) else {}
    kinds = {}
    for e in rec:
        kinds[e["type"]] = kinds.get(e["type"], 0) + 1
    return {
        "name": rec[0].get("name") if rec and rec[0]["type"] == "init" else "",
        "listed": me in names,
        "decider": rm.get("decider", ""),
        "signed_acts": policy(d).get("signed_acts") is True,
        "compass": {
            "why": comp["why_we_exist"].get("text", ""),
            "who": comp["who_we_serve_best"].get("traits", []),
            "offer": [o.get("name", "") for o in comp["what_we_offer"].get("offers", [])],
            "wont": comp["what_we_will_not_do"].get("items", []),
            "bets": [
                [b.get("bet", ""), b.get("kill_criterion", "")] for b in comp["where_we_are_heading"]["bets"]
            ],
            "money_measure": comp["how_we_know"].get("money_measure", ""),
            "trust_measure": comp["how_we_know"].get("trust_measure", ""),
            "gaps": compass_gaps(comp),
            "approved_by": comp["approval"].get("approved_by", ""),
            "approved_on": comp["approval"].get("approved_on", ""),
        },
        "people": [{"name": p["name"], "title": p.get("title", "")} for p in rm["people"]],
        "roles": [
            {"id": r["id"], "function": r.get("function", ""), "held_by": r["held_by"]} for r in rm["roles"]
        ],
        "places": rules.get("places") or {},
        "classes": rules.get("classes") or {},
        "connections": {
            k: {**{x: v.get(x, "") for x in ("base_url", "model", "key_env")}}
            | {"key_set": bool(v.get("key_env") and os.environ.get(v["key_env"]))}
            for k, v in desk_connections(d).items()
        },
        "seats": [
            {
                "id": s["id"],
                "role": s["role"],
                "accountable": s["accountable_person"],
                "stopped": bool(s.get("stopped")) or s["id"] in halted,
                "runs_in": s["model"].get("runs_in", ""),
                "categories": {c: v["level"] for c, v in s["categories"].items()},
            }
            for s in seats(d)
        ],
        "boundaries": {
            "approved_by": bnd["approval"].get("approved_by", ""),
            "text": json.dumps({k: v for k, v in bnd.items() if k != "approval"}, indent=2),
        },
        "priorities": {
            "items": [clean(i.get("title", i.get("id", "")), 200) for i in pri.get("items", [])],
            "reviewed_by": pri.get("reviewed_by", ""),
            "reviewed_on": pri.get("reviewed_on", ""),
        },
        "conformance": {
            "level": level,
            "name": DESK_LEVELS[level],
            "stage": stage(d, rec),
            "missing": {str(n): missing.get(n, []) for n in (0, 1, 2, 3, 4)},
        },
        "brief": _waiting(d, rec, me) if me in names else {"count": 0},
        "record": {"count": len(rec), "kinds": kinds, "entries": rec[::-1][:200]},
    }


def desk_state(d, me):
    """Everything the page shows, read from the folder and the record at the moment of asking."""
    out = {
        "person": me,
        "dir": d,
        "exists": is_folder(d),
        "packs": line_packs(),
        "config": desk_config_path(),
    }
    if not out["exists"]:
        return out
    try:
        out.update(_folder(d, me))
    except (KeyError, TypeError, AttributeError, ValueError, IndexError, OSError) as e:
        out["fault"] = (
            "A file in this folder is not in the form the kit expects "
            f"({type(e).__name__}: {e}). Open Check, then correct what it reports."
        )
    except SystemExit:  # the kit refused to read the record; its own sentence went to the terminal
        out["fault"] = (
            "The kit could not read this folder's record. Ask whoever runs the kit for you to run verify."
        )
    return out


def desk_chat(d, me, body):
    """One turn with the assistant, on the place the person chose. The server writes what the model is
    told, checks where the words go before they leave, and checks anything the model proposes."""
    if not is_folder(d):
        raise DeskRefusal(
            "Set up your business first, in Setup. Then name where AI models may run, in Compute."
        )
    label = desk_checked("place", "place", body.get("place"))
    refusal = place_refusal(d, label)
    if refusal:
        raise DeskRefusal(refusal)
    conn = desk_connections(d).get(label) or _refuse(
        f"This computer has no connection for '{label}' yet. Add one in Compute."
    )
    said = body.get("messages")
    if not isinstance(said, list) or not 0 < len(said) <= 60:
        raise DeskRefusal("This conversation has grown too long to send. Start a new conversation.")
    turns = []
    for m in said:
        ok = (
            isinstance(m, dict)
            and m.get("role") in ("user", "assistant")
            and isinstance(m.get("content"), str)
        )
        if not ok or len(m["content"]) > 12000:
            raise DeskRefusal("The desk could not read that conversation. Start a new one.")
        turns.append({"role": m["role"], "content": m["content"]})
    if turns[-1]["role"] != "user":
        raise DeskRefusal("The desk could not read that conversation. Start a new one.")
    offered = [
        f"- {name}: {says}. Fields: "
        + (", ".join(f"{k}{' (needed)' if need else ''}" for k, (_, need) in spec.items()) or "none")
        for name, (spec, _, may, says) in DESK_ACTIONS.items()
        if may
    ]
    seen = "\n\n".join(
        f"$ bdlc.py {' '.join(argv)}\n{run_kit(d, argv)[1]}"
        for argv in (["conformance"], ["validate"], ["brief", f"--person={me}"])
    )
    ok, text = desk_complete(conn, [{"role": "system", "content": desk_prompt(me, offered, seen)}, *turns])
    if not ok:
        raise DeskRefusal(text)
    reply, proposal, fault = desk_proposal(text)
    out = {"ok": True, "reply": reply, "sent_to": label}
    if proposal:
        try:
            out["proposal"] = desk_act(d, me, {**proposal, "origin": "assistant"}, preview=True)
        except DeskRefusal as e:
            fault = f"The assistant suggested something the desk refused. {e}"
    if fault:
        out["proposal_refused"] = fault
    return out


class DeskDoor(http.server.BaseHTTPRequestHandler):
    """One request to the desk. The folder, the person, the token and the page files are set by `desk_server`."""

    d = me = token = pages = None
    server_version, sys_version = "desk", ""

    def answer(self, code, body, kind="application/json", csp=DESK_CSP):
        body = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        for k, v in (
            ("Content-Type", kind),
            ("Content-Length", str(len(body))),
            ("Content-Security-Policy", csp),
            ("X-Content-Type-Options", "nosniff"),
            ("Referrer-Policy", "no-referrer"),
            ("Cache-Control", "no-store"),
        ):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def refuse(self, code, why):
        self.answer(code, {"ok": False, "why": why})

    def named_right(self):
        """A request that arrives under any name but this machine's own is refused."""
        host, port_ = self.headers.get("Host") or "", self.server.server_address[1]
        return host in (f"127.0.0.1:{port_}", f"localhost:{port_}")

    def holds(self, given):
        return isinstance(given, str) and hmac.compare_digest(given.encode(), self.token.encode())

    def do_GET(self):
        if not self.named_right():
            return self.refuse(403, "This desk answers only on this computer.")
        url = urllib.parse.urlsplit(self.path)
        asked = (urllib.parse.parse_qs(url.query).get("t") or [""])[0]
        if url.path in ("/desk.css", "/desk.js"):
            return self.answer(200, *self.pages[url.path])
        if url.path == "/api/state":
            if not self.holds(self.headers.get("X-Desk-Token")):
                return self.refuse(
                    403,
                    "Open the address the desk printed when it started. It ends with a token this page needs.",
                )
            return self.answer(200, desk_state(self.d, self.me))
        if url.path not in ("/", "/levers"):
            return self.refuse(404, "There is nothing at that address.")
        if not self.holds(asked):
            return self.refuse(
                403,
                "Open the address the desk printed when it started. It ends with a token this page needs.",
            )
        if url.path == "/":
            return self.answer(200, *self.pages["/"])
        try:
            page = (
                levers_html(state(self.d))
                if is_folder(self.d)
                else "<!doctype html><p>Your business is not set up yet.</p>"
            )
        except (KeyError, TypeError, AttributeError, ValueError, IndexError, OSError, SystemExit):
            page = "<!doctype html><p>The levers view cannot be drawn. Open Check to see why.</p>"
        return self.answer(200, page.encode(), "text/html; charset=utf-8", LEVERS_CSP)

    def do_POST(self):
        if not self.named_right():
            return self.refuse(403, "This desk answers only on this computer.")
        if self.headers.get("Origin") != "http://" + self.headers.get("Host"):
            return self.refuse(403, "A change is accepted only from the desk's own page.")
        if not self.holds(self.headers.get("X-Desk-Token")):
            return self.refuse(
                403,
                "Open the address the desk printed when it started. It ends with a token this page needs.",
            )
        size = self.headers.get("Content-Length") or ""
        json_sent = (self.headers.get("Content-Type") or "").split(";")[0].strip() == "application/json"
        if not json_sent or not size.isdigit() or int(size) > DESK_MAX_BODY:
            return self.refuse(400, "The desk could not read that request.")
        try:
            body = json.loads(self.rfile.read(int(size)))
            if not isinstance(body, dict):
                raise ValueError
            if self.path == "/api/act":
                return self.answer(200, desk_act(self.d, self.me, body))
            if self.path == "/api/preview":
                return self.answer(200, desk_act(self.d, self.me, body, preview=True))
            if self.path == "/api/chat":
                return self.answer(200, desk_chat(self.d, self.me, body))
            return self.refuse(404, "There is nothing at that address.")
        except DeskRefusal as e:
            return self.answer(200, {"ok": False, "why": str(e)})
        except ValueError:
            return self.refuse(400, "The desk could not read that request.")

    def log_message(self, *args):  # nothing a person typed, and no address with the token, is logged
        pass


def desk_server(d, me, port, token):
    """The server, bound to this machine only. Page files are read once, here."""
    pages = {}
    for route, (name, kind) in DESK_FILES.items():
        with open(os.path.join(DESK_PAGES, name), "rb") as f:
            pages[route] = (f.read(), kind)
    door = type("Door", (DeskDoor,), {"d": d, "me": me, "token": token, "pages": pages})
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), door)
    server.daemon_threads = True
    return server


def cmd_desk(a):
    """Serve the desk on this machine, for one named person. The folder may not exist yet: the desk then
    opens at Setup, and that person becomes the owner."""
    if os.environ.get("BDLC_ACTOR", "").startswith("seat:"):
        fail("a seat may not open the desk")
    d, me = os.path.abspath(a.dir), (a.person or "").strip()
    if not me or len(me) > 80 or not me.isprintable():
        fail('give --person "Your Name": whoever starts the desk acts as that person')
    if os.path.exists(d) and not os.path.isdir(d):
        fail(f"'{a.dir}' is a file. Give a folder, or a name for a new one")
    if is_folder(d) and me not in people(d):
        fail(f"'{me}' is not a listed person in this business. Listed: {', '.join(people(d)) or 'nobody'}")
    token = secrets.token_urlsafe(24)
    server = desk_server(d, me, a.port, token)
    print(f"http://127.0.0.1:{server.server_address[1]}/?t={token}", flush=True)
    print(f"The desk acts as {me} in {d}. It answers on this machine only. Ctrl-C to stop.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("stopped")


def register(cmd):
    """This module's commands. `cmd(name, function, help)` returns an argparse parser."""
    p = cmd("desk", cmd_desk, "a desktop on this machine for setting a business up and running it")
    p.add_argument("--person", required=True, help="the person the desk acts as")
    p.add_argument("--port", type=int, default=8770)
