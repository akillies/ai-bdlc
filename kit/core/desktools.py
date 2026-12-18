# SPDX-License-Identifier: Apache-2.0
"""The desk's own actions, which change nothing in a business folder, and the tools a business connects.

A tool here is an MCP server a seat may use. That the business depends on it, who answers for it, what
it touches, whether it reaches outside the business and which seats may use it are fields of its entry
in the register of what the business depends on, written through the `owns` command. How this machine
starts or reaches the server is kept with the machine's settings. From the two the desk writes, for one
seat, the files a harness needs. The hook map it writes allows nothing: every tool of every connected
server is refused until a person writes a rule for it."""

import json
import os
import shlex

from .base import KIT, load, seats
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
from .terminal import desk_complete, desk_connect, desk_connections, desk_models, place_refusal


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


def desk_harness(d, seat):
    """For one seat, the two files a technical person gives its harness: the MCP client configuration,
    with the seat's own AI-BDLC server always in it, and a hook map to start from."""
    if seat not in {s["id"] for s in seats(d)}:
        raise DeskRefusal(f"There is no seat called '{seat}'.")
    mine = [t for t in desk_tools(d) if seat in t["seats"]]
    servers = {
        "bdlc": {
            "command": "python3",
            "args": [os.path.join(KIT, "bdlc_mcp.py"), "--dir", d, "--seat", seat],
            "env": {"BDLC_ANCHOR": "/path/outside/the/folder/anchor"},
        }
    }
    notes = ["Set BDLC_ANCHOR to a file outside the business folder that the seat's account cannot write."]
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
        "note": f"A starting hook map for the seat '{seat}'. First matching rule wins. Anything with no rule "
        f"is refused, so every tool of every connected server is refused as this file stands ({refused}). "
        "A person adds one rule for each tool the seat may use, with its category, reach, stakes and "
        "whether it is inside evaluation coverage. The seat never supplies those. Keep this file where the "
        "seat cannot write. See kit/adapters/claude-code/hook-map.example.json for the form of a rule.",
        "rules": [{"tool": "mcp__bdlc__.*", "skip": True}],
    }
    return {
        "seat": seat,
        "mcp": json.dumps({"mcpServers": servers}, indent=2) + "\n",
        "hooks": json.dumps(hooks, indent=2) + "\n",
        "notes": notes,
        "tools": [t["name"] for t in mine],
    }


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


def desk_local(d, action, f):
    """The actions the desk carries out itself. None of them writes to the business folder."""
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
    ok, text = desk_complete(
        conn, model, [{"role": "user", "content": "Reply with the one word: ready"}], 8, 30
    )
    said = " ".join(text.split())[:200]
    return {"ok": ok, "output": f"The place answered: {said}" if ok else "It did not work. " + said}


def desk_store_note():
    """Where a key typed into the page will be kept on this machine, in one plain sentence."""
    store = key_store_default()
    return {
        "store": store,
        "says": f"A key you type here is kept in {KEY_STORES[store]}."
        + (f" The file is {key_file_path()}." if store == "file" else "")
        + " Anything that runs as this account can use it.",
    }
