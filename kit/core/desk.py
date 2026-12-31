# SPDX-License-Identifier: Apache-2.0
"""The desk: a desktop in a browser on this machine, through which a person sets a business up and runs it.

The page keeps no state. It reads what this server reads from the folder and the record. Every write
names an action from one closed table, and the server builds the command line itself and runs
bdlc.py as a separate process, so the rules, the lock, the record and signed acts are the same by this
route as by any other. Whoever starts the server acts as the person it was started for."""

import hmac
import html
import http.server
import json
import os
import secrets
import shlex
import shutil
import socketserver
import subprocess
import sys
import urllib.parse

from .base import DEMOTIONS, KIT, fail, people, read_json
from .deskfields import DeskRefusal, desk_checked, desk_fields
from .deskstate import desk_detail, desk_state, is_folder
from .desktools import (
    cmd_harness,
    desk_harness,
    desk_local,
    desk_record_use,
    tool_argv,
    tool_change_argv,
    tool_dropped,
    tool_kept,
)
from .deskviews import desk_ontology, desk_rehearse, desk_wiring
from .levers import levers_html, state
from .terminal import (
    PROTOCOLS,
    desk_complete_measured,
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
DESK_MAX_BODY = 262144
DESK_TYPED = {}  # a folder as the person typed it when they started the desk, for the commands the page shows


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
        {"label": ("place", True), "base_url": ("url", True), "key": ("key", False)}
        | {"protocol": (tuple(PROTOCOLS), False)},
        None,
        False,
        "Save how this computer reaches a place. It is kept apart from your business folder",
    ),
    "disconnect": ({"label": ("place", True)}, None, False, "Remove how this computer reaches a place"),
    "find_models": ({"label": ("place", True)}, None, False, "Ask a place which models it offers"),
    "models": (
        {"label": ("place", True), "models": ("models", False)},
        None,
        False,
        "Choose which models a place offers here",
    ),
    "test": (
        {"label": ("place", True), "model": ("model", False)},
        None,
        False,
        "Send one small request to a place and report back",
    ),
    "key_save": (
        {"label": ("key", True), "secret": ("secret", False), "env": ("env", False)}
        | {"store": (("keychain", "secret-tool", "file", "env"), False)},
        None,
        False,
        "Keep a key on this computer, apart from your business folder",
    ),
    "key_remove": ({"label": ("key", True)}, None, False, "Remove a key from this computer"),
    "tool_add": (
        {"name": ("place", True), "title": _N, "touches": ("what", True), "outside": ("flag", False)}
        | {
            "owner": _N,
            "seats": ("ids", False),
            "command": _L,
            "url": ("url", False),
            "env": ("envs", False),
        },
        tool_argv,
        False,
        "Enter a tool in the register of what your business depends on, with the person who answers for it",
        tool_kept,
    ),
    "tool_change": (
        {"name": ("place", True), "owner": _N, "touches": ("what", False), "outside": (("yes", "no"), False)}
        | {"seats": ("ids", False), "no_seats": ("flag", False)},
        tool_change_argv,
        False,
        "Change what the register says of a tool: who answers for it, what it touches, which seats may use it",
    ),
    "tool_remove": (
        {"name": ("place", True)},
        lambda f, me: ["owns", "remove", f"--id=mcp-{f['name']}", f"--by={me}"],
        False,
        "Take a tool out of the register",
        tool_dropped,
    ),
    "promote": (
        {"seat": ("id", True), "category": ("id", True)},
        lambda f, me: ["promote", f"--seat={f['seat']}", f"--category={f['category']}", f"--approver={me}"],
        False,
        "Record your approval to move a seat up one level, which takes effect once everyone who must approve has",
    ),
    "demote": (
        {"seat": ("id", True), "category": _I, "trigger": (tuple(DEMOTIONS), True)},
        lambda f, me: [
            "demote",
            f"--seat={f['seat']}",
            *_opt(f, "category"),
            f"--trigger={f['trigger']}",
            f"--by={me}",
        ],
        False,
        "Move a seat down, for a reason the kit lists, and record it",
    ),
    "waive": (
        {"outside_person": ("name", True), "reason": ("line", True)},
        lambda f, me: ["waive-second-approval", f"--by={me}", *_opt(f, "outside_person", "reason")],
        False,
        "For a business with one person: record that the second approval is waived, and who is told of each promotion",
    ),
    "lesson_accept": (
        {"id": ("ref", True), "role": _I},
        lambda f, me: ["lessons", "accept", f"--id={f['id']}", f"--by={me}", *_opt(f, "role")],
        False,
        "Accept a proposed lesson into a role's guidance",
    ),
    "lesson_decline": (
        {"id": ("ref", True)},
        lambda f, me: ["lessons", "decline", f"--id={f['id']}", f"--by={me}"],
        False,
        "Decline a proposed lesson",
    ),
    "done": (
        {
            "id": ("ref", True),
            "outcome": (("ok", "failed", "cancelled", "reversed", "unknown"), True),
            "note": _L,
        },
        lambda f, me: [
            "done",
            f"--id={f['id']}",
            f"--outcome={f['outcome']}",
            f"--by={me}",
            *_opt(f, "note"),
        ],
        False,
        "Record what became of an allowed action",
    ),
    "attest": (
        {"what": ("id", True), "note": _L},
        lambda f, me: ["attest", f["what"], f"--by={me}", *_opt(f, "note")],
        False,
        "Attest, under your name, to something no tool can test",
    ),
    "pack_export": (
        {"name": ("id", True)},
        lambda f, me: ["pack", "export", f"--name={f['name']}", f"--by={me}"],
        False,
        "Write a pack of this business's roles and rules, with no names in it, beside the business folder",
    ),
    "needle": (
        {"show": (("yes", "no"), False), "joked": ("flag", False)},
        None,
        False,
        "Show or hide the helper on the desktop",
    ),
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


def _refuse(why):
    raise DeskRefusal(why)


def desk_act(d, me, body, preview=False):
    """Carry out one action from the closed table, or with `preview` only say what it would run."""
    action = body.get("action") if isinstance(body, dict) else None
    if not isinstance(action, str) or action not in DESK_ACTIONS:
        raise DeskRefusal("That is not an action the desk carries out.")
    spec, build, offered, says, *after = DESK_ACTIONS[action]
    if body.get("origin") == "assistant" and not offered:
        raise DeskRefusal(
            f"The assistant may not suggest `{action}`. Approving and signing stay with you, and so do "
            "seats, keys, compute and levers. You do those yourself in Brief, in Setup or in the Control Panel."
        )
    if action != "needle" and (action == "init") == is_folder(d):
        raise DeskRefusal(
            "This folder already holds a business."
            if action == "init"
            else "Set up your business first. Open Setup."
        )
    f = desk_fields(spec, body.get("fields") or {})
    if build is None:
        return {"ok": True, "command": None, "says": says} if preview else desk_local(d, action, f, me)
    argv = build(f, me)
    if action == "pack_export":  # beside the business folder, never inside it
        argv.append("--out=" + os.path.join(os.path.dirname(os.path.realpath(d)), f["name"] + ".pack.json"))
    shown = shlex.join(["python3", "kit/bdlc.py", argv[0], DESK_TYPED.get(d, d), *argv[1:]])
    if preview:
        return {
            "ok": True,
            "command": shown,
            "says": says,
            "action": action,
            "fields": f,
            "detail": desk_detail(d, action, f, me),
        }
    code, out = run_kit(d, argv)
    if code == 0 and after:  # the folder has it; now what this machine keeps beside it
        out += "".join("\n" + x for x in [after[0](d, f)] if x)
    # A promotion that still waits for another person's approval has recorded this person's, and says so.
    waits = action == "promote" and code == 2 and "Approval recorded" in out
    return {"ok": code == 0 or waits, "code": code, "command": shown, "output": out}


def desk_chat(d, me, body):
    """One turn with the assistant, on the place the person chose. The server writes what the model is
    told, checks where the words go before they leave, and checks anything the model proposes."""
    if not is_folder(d):
        raise DeskRefusal(
            "Set up your business first, in Setup. Then name where AI models may run, in Connections."
        )
    label = desk_checked("place", "place", body.get("place"))
    refusal = place_refusal(d, label)
    if refusal:
        raise DeskRefusal(refusal)
    conn = desk_connections(d).get(label) or _refuse(
        f"This computer has no connection for '{label}' yet. Add one in Connections."
    )
    model = body.get("model") or next(iter(conn.get("models") or []), "")
    if model not in (conn.get("models") or []):
        raise DeskRefusal(f"'{label}' does not offer that model here. Choose its models in Connections.")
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
        for name, (spec, _, may, says, *_rest) in DESK_ACTIONS.items()
        if may
    ]
    seen = "\n\n".join(
        f"$ bdlc.py {' '.join(argv)}\n{run_kit(d, argv)[1]}"
        for argv in (["conformance"], ["validate"], ["brief", f"--person={me}"])
    )
    ok, text, usage = desk_complete_measured(
        conn, model, [{"role": "system", "content": desk_prompt(me, offered, seen)}, *turns]
    )
    if not ok:
        raise DeskRefusal(text)
    unrecorded = desk_record_use(d, me, label, model, usage, "desk-assistant")
    reply, proposal, fault = desk_proposal(text)
    out = {"ok": True, "reply": reply, "sent_to": label, "model": model}
    if unrecorded:
        out["use_unrecorded"] = unrecorded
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

    def lost(self, code, why, asked=""):
        """A page of the desk's own for a person who typed an address, with a way back to the desk. The
        way back carries the token only for someone who already holds it."""
        link = "/?t=" + urllib.parse.quote(asked) if self.holds(asked) else "/"
        page = (
            f"<!doctype html><meta charset=utf-8><title>AI-BDLC Desk</title><h1>AI-BDLC Desk</h1>"
            f'<p>{html.escape(why)}</p><p><a href="{html.escape(link)}">Go back to the desk</a></p>'
        )
        self.answer(code, page.encode(), "text/html; charset=utf-8")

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
        if url.path == "/api/harness":
            if not self.holds(self.headers.get("X-Desk-Token")):
                return self.refuse(403, "Open the address the desk printed when it started.")
            seat = (urllib.parse.parse_qs(url.query).get("seat") or [""])[0]
            try:
                return self.answer(200, {"ok": True, **desk_harness(self.d, seat)})
            except DeskRefusal as e:
                return self.answer(200, {"ok": False, "why": str(e)})
        if url.path in ("/api/rehearse", "/api/wiring", "/api/ontology"):
            if not self.holds(self.headers.get("X-Desk-Token")):
                return self.refuse(403, "Open the address the desk printed when it started.")
            seat = (urllib.parse.parse_qs(url.query).get("seat") or [""])[0]
            try:
                got = {
                    "/api/rehearse": lambda: desk_rehearse(self.d, seat),
                    "/api/wiring": lambda: desk_wiring(self.d),
                    "/api/ontology": lambda: desk_ontology(self.d),
                }[url.path]()
                return self.answer(200, {"ok": True, **got})
            except DeskRefusal as e:
                return self.answer(200, {"ok": False, "why": str(e)})
        if url.path.startswith("/api/"):
            return self.refuse(404, "There is nothing at that address.")
        if url.path not in ("/", "/levers"):
            return self.lost(404, "There is nothing at that address.", asked)
        if not self.holds(asked):
            return self.lost(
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
            body = read_json(self.rfile.read(int(size)))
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


class DeskServer(http.server.ThreadingHTTPServer):
    """The standard server looks up this machine's full name when it binds, which can take half a minute
    on a machine whose name does not resolve. The desk answers on 127.0.0.1 only and needs no name."""

    def server_bind(self):
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


def desk_server(d, me, port, token):
    """The server, bound to this machine only. Page files are read once, here."""
    pages = {}
    for route, (name, kind) in DESK_FILES.items():
        with open(os.path.join(DESK_PAGES, name), "rb") as f:
            pages[route] = (f.read(), kind)
    door = type("Door", (DeskDoor,), {"d": d, "me": me, "token": token, "pages": pages})
    try:
        server = DeskServer(("127.0.0.1", port), door)
    except OSError:
        fail(f"port {port} is in use on this machine. Give another with --port")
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
    DESK_TYPED[d] = a.dir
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
    p = cmd(
        "harness",
        cmd_harness,
        "write a seat's MCP client configuration and its hook map, from its action catalogue and the tools register",
    )
    p.add_argument("--seat", required=True)
    p.add_argument(
        "--out", metavar="DIR", help="write <seat>.mcp.json and <seat>.hook-map.json here; printed if omitted"
    )
