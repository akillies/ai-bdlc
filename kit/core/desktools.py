# SPDX-License-Identifier: Apache-2.0
"""The desk's own actions, which change nothing in a business folder, and the tools a business connects.

A tool here is an MCP server a seat may use. That the business depends on it, who answers for it, what
it touches, whether it reaches outside the business and which seats may use it are fields of its entry
in the register of what the business depends on, written through the `owns` command. How this machine
starts or reaches the server is kept with the machine's settings. From the two, and from the seat's
action catalogue, the desk and the `harness` command write, for one seat, the files a harness needs.
The hook map has one rule for each tool a catalogue action names, bound to that action, and refuses
every other tool of every connected server."""

import json
import os
import re
import shlex

from .base import KIT, fail, load, seats
from .binding import catalogue
from .deskfields import DeskRefusal
from .deskkeys import (
    KEY_STORES,
    desk_config_change,
    desk_config_path,
    desk_key_remove,
    desk_key_save,
    desk_keys,
    desk_settings,
    key_file_path,
    key_store_default,
)
from .record import append, read_record
from .signing import signing_required
from .terminal import desk_complete_measured, desk_connect, desk_connections, desk_models, place_refusal
from .zones import READ_TOOLS, WRITE_TOOLS, workspace_of


def _count(n):
    return f"{n} model" if n == 1 else f"{n} models"


def desk_tools(d):
    """The tools the register lists, each with how this machine reaches it where that is known. A tool
    is an entry of the kind `system` whose id begins `mcp-`."""
    path = os.path.join(d, "REGISTER.json")
    here = desk_settings(d).get("tools")
    here = here if isinstance(here, dict) else {}
    out = []
    for x in load(path)["entries"] if os.path.exists(path) else []:
        if x.get("kind") != "system" or not x["id"].startswith("mcp-"):
            continue
        name = x["id"][4:]
        how = here.get(name) if isinstance(here.get(name), dict) else {}
        out.append(
            {
                "name": name,
                "title": x["name"],
                "owner": x["owner"],
                "touches": x.get("touches", ""),
                "outside": x.get("outside") is True,
                "seats": list(x.get("seats") or []),
                "command": how.get("command") or [],
                "url": how.get("url") or "",
                "env": how.get("env") or [],
            }
        )
    return out


def tool_argv(f, me):
    """The `owns` command that enters a tool in the register, with what it touches and who may use it."""
    if ("command" in f) == ("url" in f):
        raise DeskRefusal("Say how the tool is reached. Give a command, or give a web address.")
    return [
        "owns",
        "add",
        "--kind=system",
        f"--id=mcp-{f['name']}",
        f"--name={f.get('title') or f['name']}",
        f"--owner={f.get('owner') or me}",
        f"--touches={f['touches']}",
        f"--outside={'yes' if f.get('outside') else 'no'}",
        *[f"--seat={s}" for s in f.get("seats") or []],
        f"--by={me}",
    ]


def tool_change_argv(f, me):
    """The `owns` command that changes what the register says of a tool, leaving the entry in place."""
    if "seats" in f and "no_seats" in f:
        raise DeskRefusal("Name the seats that may use it, or say that none may. One of the two.")
    said = [f"--{k}={f[k]}" for k in ("owner", "touches", "outside") if k in f]
    said += [f"--seat={s}" for s in f.get("seats") or []] + (["--seat="] if "no_seats" in f else [])
    if not said:
        raise DeskRefusal("Nothing was changed. Change at least one thing.")
    return ["owns", "change", f"--id=mcp-{f['name']}", *said, f"--by={me}"]


def tool_kept(d, f):
    """After the register has the tool: keep how this machine reaches it. Returns a refusal or None."""
    try:
        how = {"command": shlex.split(f["command"])} if "command" in f else {"url": f["url"]}
    except ValueError:
        return "The command could not be read. Check its quotation marks."
    how["env"] = f.get("env") or []
    return desk_config_change(lambda mine: mine.setdefault("tools", {}).__setitem__(f["name"], how), d)


def tool_dropped(d, f):
    return desk_config_change(lambda mine: mine.get("tools", {}).pop(f["name"], None), d)


# The fields of a catalogue action that a bound rule of the hook map repeats. The hook compares each
# with the catalogue before every call, so a map that has fallen behind is refused.
REPEATED = (
    "category",
    "reach",
    "reversible",
    "correctable",
    "stakes",
    "kind",
    "in_coverage",
    "data_beyond_need",
    "data_class",
    "tokens",
    "moves_money",
)

# The name the seat's own AI-BDLC server has in the MCP configuration `harness` writes. Its tools reach the
# harness as `mcp__bdlc__<tool>`, and the hook map lets exactly those through.
SERVER = "bdlc"

# The files a seat's entry file tells it to read first, relative to the business folder.
ORIENTATION = ("MAP.md", "BOUNDARIES.json", "COMPASS.json", "PRIORITIES.json", "WORKING-KNOWLEDGE.md")


def register_cmd(seat, server="<server>"):
    """The command that enters a server in the register with this seat named, as a person types it."""
    return (
        f"`bdlc.py owns <folder> add --kind=system --id=mcp-{server} --name=<title> --owner=<person> "
        f"--touches=<what it touches> --outside=yes|no --seat={seat} --by=<person>`"
    )


def bound_rules(d, seat, mine):
    """One rule of the hook map for each action of the seat's catalogue that names a tool. The catalogue
    is the one place a person writes category, reach, stakes and reversibility; the rule repeats them and
    names the action. Returns the rules, and a note for each action whose tool is left refused. A
    catalogue that cannot be bound to tools without a guess is refused."""
    actions, why = catalogue(d, seat)
    if why:
        raise DeskRefusal(f"The hook map for '{seat}' was not written: {why}.")
    rules, notes, by_tool = [], [], {}
    for x in actions:
        tool = x.get("tool")
        if tool is None:
            continue
        said = f"The hook map for '{seat}' was not written. The action '{x['name']}' names the tool '{tool}'"
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", tool):
            raise DeskRefusal(f"{said}, which is not a plain tool name. Give the tool's exact name.")
        if tool in by_tool and "select" not in x:  # `catalogue` has refused selectors that overlap
            raise DeskRefusal(
                f"{said}, and so does the action '{by_tool[tool]}'. A call to that tool could not be bound "
                "to one of them. Give each tool to one action, or give each action a `select` that states "
                "which calls are its own."
            )
        by_tool[tool] = x["name"]
        figures = {k: x[k] for k in ("select", *REPEATED) if k in x}
        if tool in WRITE_TOOLS:  # a built-in tool that writes files, limited to the seat's workspace
            where = workspace_of(d, seat).rstrip("/")
            rules.append({"tool": re.escape(tool), "action": x["name"], "path_prefix": where, **figures})
            continue
        if tool in READ_TOOLS:  # reading past the workspace and the orientation files, as the gate says
            rules.append({"tool": re.escape(tool), "action": x["name"], **figures})
            continue
        if tool.startswith(f"mcp__{SERVER}__") or not any(
            tool.startswith(f"mcp__{t['name']}__") and tool != f"mcp__{t['name']}__" for t in mine
        ):
            server = tool.split("__")[1] if tool.startswith("mcp__") and tool.count("__") >= 2 else "<server>"
            notes.append(
                f"The action '{x['name']}' names the tool '{tool}', which is not a tool of a server the "
                "register lets this seat use. No rule was written for it, so the hook refuses it. Enter the "
                f"server in the register with this seat named: {register_cmd(seat, server)}. A tool of the "
                f"server '{server}' is reached only through a register entry whose id is 'mcp-{server}'. A "
                "rule for another built-in tool is written by hand, with the exact command it is limited to."
            )
            continue
        rules.append({"tool": re.escape(tool), "action": x["name"], **figures})
    return sorted(rules, key=lambda r: r["tool"]), notes


def file_rules(d, seat, bound):
    """The rules for the harness's built-in file tools. Reading is let through inside the seat's workspace,
    its entry file, the orientation files and its role pack. Writing goes to the gate through the catalogue
    action that names the tool, inside the workspace only. The hook refuses a closed path before any rule,
    and the gate refuses a write outside the workspace. Returns the rules and a note for each write tool
    no action names, which therefore stays refused."""
    role = next((s["role"] for s in seats(d) if s["id"] == seat), None)
    readable = [workspace_of(d, seat).rstrip("/"), f"entry/{seat}.md", *ORIENTATION]
    if role:
        readable.append(f"roles/{role}.json")
    tools = "|".join(re.escape(t) for t in READ_TOOLS)
    rules = [{"tool": tools, "path_prefix": p, "skip": True} for p in readable]
    named = set(bound.values())
    missing = [t for t in WRITE_TOOLS if t not in named]
    notes = []
    if len(missing) == len(WRITE_TOOLS):
        notes.append(
            f"No action in actions/{seat}.json names a built-in tool that writes files ({', '.join(WRITE_TOOLS)}), "
            "so the seat cannot write in its workspace through them. To let it, give one action the tool, as "
            f'"tool": "Write" on an action such as a draft, and run `harness` again.'
        )
    return rules, notes


def misnamed(d, seat):
    """Register entries that name this seat and are not in the form `mcp-<server>`, so no server is
    reached through them."""
    path = os.path.join(d, "REGISTER.json")
    entries = load(path).get("entries", []) if os.path.exists(path) else []
    return [
        x["id"]
        for x in entries
        if isinstance(x, dict)
        and seat in (x.get("seats") or [])
        and isinstance(x.get("id"), str)
        and not (x.get("kind") == "system" and x["id"].startswith("mcp-") and len(x["id"]) > 4)
    ]


def gate_env():
    """The variables the gate reads that `harness` writes into the seat's server and its hook, as set here."""
    return {n: os.path.abspath(os.environ[n]) for n in ("BDLC_ANCHOR", "BDLC_RAMP_KEY") if os.environ.get(n)}


def hook_command(d, seat, env, map_path=None):
    """The pre-tool hook's command, with the same anchor and ramp key the seat's server is given, so the
    hook's gate judges as the server's does."""
    hook = os.path.join(KIT, "adapters", "claude-code", "gate-hook.py")
    named = {"BDLC_DIR": os.path.abspath(d), "BDLC_SEAT": seat}
    named["BDLC_HOOK_MAP"] = map_path or f"<where {seat}.hook-map.json is kept>"
    named.update(env)
    return (
        " ".join(f"{k}={shlex.quote(v)}" for k, v in named.items())
        + f" python3 {shlex.quote(hook)} || exit 2"
    )


def desk_harness(d, seat):
    """For one seat, the two files a technical person gives its harness: the MCP client configuration,
    with the seat's own AI-BDLC server always in it, and the hook map, written from the seat's action
    catalogue and the register of tools. The desk and the `harness` command both call this."""
    if seat not in {s["id"] for s in seats(d)}:
        raise DeskRefusal(f"There is no seat called '{seat}'.")
    taken = [t for t in desk_tools(d) if seat in t["seats"] and t["name"] == SERVER]
    mine = [t for t in desk_tools(d) if seat in t["seats"] and t["name"] != SERVER]
    bound, unbound = bound_rules(d, seat, mine)
    files, unwritten = file_rules(d, seat, {r["action"]: r["tool"] for r in bound})
    server = {
        "command": "python3",
        "args": [os.path.join(KIT, "bdlc_mcp.py"), "--dir", os.path.abspath(d), "--seat", seat],
    }
    notes, env = [], gate_env()
    if env:  # the gate reads these; where the seat's own account runs the server, the seat can read them
        server["env"] = env
    if "BDLC_ANCHOR" not in env:
        notes.append(
            "No anchor is set, so none was written. Set BDLC_ANCHOR to a file outside the business folder "
            "that the seat's account cannot write, run `anchor` once, and run `harness` again with it set."
        )
    if "BDLC_RAMP_KEY" in env:
        notes.append(
            "The ramp key's path is written into the server's and the hook's environment, because the gate "
            "draws with it. Where the seat's own account runs them, the seat can read the key and compute "
            "every draw: the ramp gives its full protection only where the gate runs under an account the "
            "seat cannot use. BDLC_RAMP_KEY is set in this shell. Run `unset BDLC_RAMP_KEY` before starting "
            "the harness from it, or every command the seat runs inherits the path."
        )
    servers = {SERVER: server}
    notes += unbound + unwritten
    if taken:
        notes.append(
            f"The register names a server '{SERVER}' for this seat. That name belongs to the seat's own "
            "AI-BDLC server, so the entry was left out. Enter the server under another name."
        )
    for x in misnamed(d, seat):
        notes.append(
            f"The register entry '{x}' names this seat, and its id is not in the form 'mcp-<server>' with the "
            "kind 'system', so no server is reached through it. Enter the server again as "
            f"{register_cmd(seat)}."
        )
    for t in mine:
        if t["command"]:
            servers[t["name"]] = {"command": t["command"][0], "args": t["command"][1:]}
            if t["env"]:  # a secret is named by its variable and never written into the file
                servers[t["name"]]["env"] = {n: "${" + n + "}" for n in t["env"]}
        elif t["url"]:
            servers[t["name"]] = {"type": "http", "url": t["url"]}
        else:
            notes.append(
                f"'{t['name']}' is in the register, and this computer does not know how to reach it."
            )
        if t["env"]:
            notes.append(
                f"'{t['name']}' needs {', '.join(t['env'])} set in the environment the harness runs in. "
                "Check how your harness fills in a variable, since the form differs between them."
            )
    refused = ", ".join(f"mcp__{t['name']}__.*" for t in mine) or "none connected yet"
    hooks = {
        "note": f"The hook map for the seat '{seat}', written from its action catalogue (actions/{seat}.json) "
        "and the register of tools. First matching rule wins. Anything with no rule is refused, so a tool "
        f"of a connected server ({refused}) is refused unless a rule below names it. Each rule that carries "
        "'action' is bound to that action of the catalogue: the hook asks the gate about the action with the "
        "tool's input as its arguments, and the catalogue supplies category, reach, stakes and the rest. "
        "The figures repeated here are compared with the catalogue at every call, and a difference is "
        "refused. A rule with 'select' covers only a call whose arguments hold exactly the values it states, "
        "and a call to that tool that no such rule covers is refused as an unlisted action. To change a figure "
        "or a selector, change the catalogue and write this file again with `harness`. To let the "
        "seat use a tool, name the tool in a catalogue action. Reading is let through inside the seat's "
        "workspace, its entry file, the orientation files and its role pack. A write with a built-in file "
        "tool goes to the gate as the catalogue action that names the tool, inside the workspace only. "
        "Before any rule, the hook refuses a path inside a closed location and a write outside the "
        "workspace. A rule for a shell command or one channel is written by hand: see "
        "kit/adapters/claude-code/hook-map.example.json. Keep this file where the seat cannot write.",
        "rules": [{"tool": f"mcp__{SERVER}__.*", "skip": True}, *files, *bound],
    }
    return {
        "seat": seat,
        "hook_command": hook_command(d, seat, env),
        "mcp": json.dumps({"mcpServers": servers}, indent=2) + "\n",
        "hooks": json.dumps(hooks, indent=2) + "\n",
        "notes": notes,
        "tools": [t["name"] for t in mine],
        "bound": {r["action"]: r["tool"] for r in bound},
    }


def cmd_harness(a):
    """Write the two files a seat's harness needs, or print them."""
    try:
        got = desk_harness(a.dir, a.seat)
    except DeskRefusal as e:
        fail(str(e))
    if not a.out:
        files = {"mcp": json.loads(got["mcp"]), "hooks": json.loads(got["hooks"]), "notes": got["notes"]}
        files["hook_command"] = got["hook_command"]
        print(json.dumps(files, indent=2))
        return
    os.makedirs(a.out, exist_ok=True)
    for name, text in ((".mcp.json", got["mcp"]), (".hook-map.json", got["hooks"])):
        with open(os.path.join(a.out, a.seat + name), "w") as f:
            f.write(text)
        print("wrote " + os.path.join(a.out, a.seat + name))
    where = os.path.abspath(os.path.join(a.out, a.seat + ".hook-map.json"))
    print("The pre-tool hook's command: " + hook_command(a.dir, a.seat, gate_env(), where))
    n = len(got["bound"])
    print(
        f"{n} tool{'' if n == 1 else 's'} bound to a catalogue action. Every other tool of a connected "
        "server is refused. Keep the hook map where the seat cannot write, and point BDLC_HOOK_MAP at it."
    )
    for note in got["notes"]:
        print("note: " + note)


def desk_key_list(d):
    """Each key by its label: where it is kept, when it was saved and which places use it. Never the key."""
    used = {}
    for label, conn in desk_connections(d).items():
        used.setdefault(conn.get("key") or "", []).append(label)
    return [
        {
            "label": k,
            "store": v.get("store"),
            "where": KEY_STORES.get(v.get("store"), "somewhere the desk does not know")
            + (f" called {v['env']}" if v.get("env") else "")
            + (f" ({key_file_path()})" if v.get("store") == "file" else ""),
            "saved": v.get("saved", ""),
            "used_by": used.get(k, []),
            "ready": v.get("store") != "env" or bool(os.environ.get(v.get("env") or "")),
        }
        for k, v in sorted(desk_keys().items())
    ]


def _key_action(d, action, f):
    if action == "key_remove":
        using = [p for p, c in desk_connections(d).items() if c.get("key") == f["label"]]
        if using:
            raise DeskRefusal(
                f"The key '{f['label']}' is used by {', '.join(using)}. Change those places first."
            )
        return desk_key_remove(f["label"])
    if ("secret" in f) == ("env" in f):
        raise DeskRefusal("Type the key, or give the name of the setting that holds it. One of the two.")
    if f.get("store") == "env" and "env" not in f:
        raise DeskRefusal("Give the name of the setting that holds the key.")
    store = f.get("store") if f.get("store") in ("keychain", "secret-tool", "file") else None
    return desk_key_save(f["label"], f.get("secret"), f.get("env"), store)


def desk_record_use(d, me, label, model, usage, routine):
    """Write what one model call from the desk used, as the record keeps a seat's run, marked as measured
    by the desk and not reported by a seat. A count the place did not report is left out and the entry
    says so, and nothing is estimated. Returns a sentence for the person, or "" when nothing needs saying.
    Where the folder requires signed acts the desk cannot sign an entry unattended, so it writes none."""
    try:
        if signing_required(d, read_record(d)):
            return "This folder requires signed acts, so this call's use was not written to the record."
        usage = usage or {"input": None, "output": None, "total": None}
        append(
            d,
            "run",
            measured_by="desk",
            by=me,
            routine=routine,
            place=label,
            model_version=model,
            tokens=usage["total"],
            input_tokens=usage["input"],
            output_tokens=usage["output"],
            count_unknown=True if usage["total"] is None else None,
        )
    except SystemExit:  # the kit refused the write and said why on its own channel
        return "The call was made, but its use could not be written to the record."
    return ""


def desk_local(d, action, f, me=""):
    """The actions the desk carries out itself. Only a test of a place writes to the business folder,
    and what it writes is the use that call measured."""
    if action in ("key_save", "key_remove"):
        text, ok = _key_action(d, action, f)
        return {"ok": ok, "output": text}
    if action == "needle":
        kept = ({"needle": f["show"] == "yes"} if "show" in f else {}) | (
            {"needle_joked": True} if "joked" in f else {}
        )
        refusal = desk_config_change(lambda mine: mine.update(kept), d)
        return {"ok": not refusal, "output": refusal or "Kept."}
    if action != "disconnect" and place_refusal(d, f["label"], declared_only=True):
        raise DeskRefusal(place_refusal(d, f["label"], declared_only=True))
    if action in ("connect", "disconnect"):
        conn = None
        if action == "connect":
            if f.get("key") and f["key"] not in desk_keys():
                raise DeskRefusal(f"There is no key called '{f['key']}' yet. Add it under Keys first.")
            conn = {
                "base_url": f["base_url"],
                "protocol": f.get("protocol") or "openai-chat",
                "key": f.get("key", ""),
            }
        refusal = desk_connect(d, f["label"], conn)
        if refusal:
            raise DeskRefusal(refusal)
        done = "saved in" if conn else "removed from"
        return {"ok": True, "output": f"The connection for '{f['label']}' was {done} {desk_config_path()}."}
    conn = desk_connections(d).get(f["label"])
    if not conn:
        raise DeskRefusal(f"This computer has no connection for '{f['label']}' yet. Add one under Models.")
    if action == "models":
        refusal = desk_connect(d, f["label"], {"models": f.get("models") or []})
        return {
            "ok": not refusal,
            "output": refusal or f"'{f['label']}' now offers {_count(len(f.get('models') or []))}.",
        }
    if action == "find_models":
        ok, found = desk_models(conn)
        if not ok:
            return {"ok": False, "output": "The place did not give a list of models. " + found}
        return {"ok": True, "models": found[:500], "output": f"The place lists {_count(len(found))}."}
    model = f.get("model") or next(iter(conn.get("models") or []), "")
    if not model:
        raise DeskRefusal("Choose at least one model for this place first, so there is one to test.")
    ok, text, usage = desk_complete_measured(
        conn, model, [{"role": "user", "content": "Reply with the one word: ready"}], 8, 30
    )
    said = " ".join(text.split())[:200]
    note = desk_record_use(d, me, f["label"], model, usage, "desk-test") if ok and me else ""
    out = f"The place answered: {said}" if ok else "It did not work. " + said
    return {"ok": ok, "output": out + (" " + note if note else "")}


def desk_store_note():
    """Where a key typed into the page will be kept on this machine, in one plain sentence."""
    store = key_store_default()
    return {
        "store": store,
        "says": f"A key you type here is kept in {KEY_STORES[store]}."
        + (f" The file is {key_file_path()}." if store == "file" else "")
        + " Anything that runs as this account can use it.",
    }
