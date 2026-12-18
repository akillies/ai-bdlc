# SPDX-License-Identifier: Apache-2.0
"""What the desk keeps about this machine, outside every business folder: its settings file, and keys.

A key is kept in the operating system's own credential store where one can be reached without putting
the secret on a command line. Otherwise it is kept in a file only this account can read, or it stays in
an environment variable and only the variable's name is kept. A key is read at the moment of a call. It
is never returned to the page, never written to a business folder or a record, and never logged."""

import json
import os
import re
import shutil
import subprocess
import sys

from .base import load, now, save

DESK_CONFIG_ENV = "BDLC_DESK_CONFIG"
DESK_KEYSTORE_ENV = "BDLC_DESK_KEYSTORE"  # names one store, where a machine should not use its first choice
KEY_SERVICE = "ai-bdlc-desk"
KEY_LABEL = re.compile(r"[a-z0-9][a-z0-9_.-]{0,47}")
KEY_STORES = {
    "keychain": "the keychain of this computer's account",
    "secret-tool": "the credential store of this computer's account",
    "file": "a file on this computer that this account can read",
    "env": "an environment variable, set by whoever runs this computer",
}


def desk_config_path():
    """The file that holds this machine's settings for the desk, outside every business folder."""
    stated = os.environ.get(DESK_CONFIG_ENV)
    if stated:
        return os.path.abspath(stated)
    home = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(home, "ai-bdlc", "desk.json")


def desk_config():
    """The settings as kept, or an empty set where the file is missing or cannot be read."""
    path = desk_config_path()
    try:
        held = load(path) if os.path.exists(path) else {}
    except (OSError, ValueError):
        return {}
    return held if isinstance(held, dict) else {}


def desk_config_change(change, folder=None):
    """Apply one change to the settings file and keep it readable by this account only. `change` is given
    the whole settings, or one folder's part of them. Returns a refusal or None."""
    path = desk_config_path()
    if folder and os.path.commonpath([os.path.realpath(path), os.path.realpath(folder)]) == os.path.realpath(
        folder
    ):
        return f"The desk's settings file has to live outside your business folder. Set {DESK_CONFIG_ENV}."
    try:
        held = load(path) if os.path.exists(path) else {}
    except (OSError, ValueError):
        return f"The desk's settings file at {path} cannot be read. Correct it or remove it, then try again."
    if not isinstance(held, dict) or not isinstance(held.setdefault("folders", {}), dict):
        return f"The desk's settings file at {path} is not in the form the desk writes. Correct or remove it."
    part = held["folders"].setdefault(os.path.realpath(folder), {}) if folder else held
    if not isinstance(part, dict):
        return f"The desk's settings file at {path} is not in the form the desk writes. Correct or remove it."
    change(part)
    os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
    save(path, held)
    os.chmod(path, 0o600)
    return None


def desk_settings(d):
    """This machine's settings for one business folder: its connections, its tools, its preferences."""
    mine = (desk_config().get("folders") or {}).get(os.path.realpath(d))
    return mine if isinstance(mine, dict) else {}


def key_file_path():
    return os.path.join(os.path.dirname(desk_config_path()), "desk-keys.json")


def key_store_default():
    """The first store this machine offers that takes a secret without a command line."""
    stated = os.environ.get(DESK_KEYSTORE_ENV)
    if stated in ("keychain", "secret-tool", "file"):
        return stated
    if sys.platform == "darwin" and shutil.which("security"):
        return "keychain"
    if shutil.which("secret-tool"):
        return "secret-tool"
    return "file"


def _tool(argv, feed=None):
    """Run one credential tool. The secret, where there is one, goes in on standard input only."""
    try:
        p = subprocess.run(argv, input=feed, capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return 1, ""
    return p.returncode, p.stdout


def _file_keys():
    path = key_file_path()
    try:
        held = load(path) if os.path.exists(path) else {}
    except (OSError, ValueError):
        return {}
    return held if isinstance(held, dict) else {}


def _file_write(held):
    path = key_file_path()
    os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)  # never readable by anyone else
    with os.fdopen(fd, "w") as f:
        f.write(json.dumps(held, indent=2) + "\n")
    os.chmod(path, 0o600)


def key_put(store, label, secret):
    """Keep one secret in one store. Returns True when it was kept."""
    if store == "keychain":
        # `security -i` reads its commands from standard input, so the secret is on no command line.
        line = f"add-generic-password -U -a {label} -s {KEY_SERVICE} -X {secret.encode().hex()}\n"
        return _tool(["security", "-i"], line)[0] == 0 and key_get(store, label) == secret
    if store == "secret-tool":
        argv = [
            "secret-tool",
            "store",
            "--label=AI-BDLC desk " + label,
            "service",
            KEY_SERVICE,
            "account",
            label,
        ]
        return _tool(argv, secret)[0] == 0
    held = _file_keys()
    held[label] = secret
    _file_write(held)
    return True


def key_get(store, label):
    """One secret from its store, or an empty string."""
    if store == "keychain":
        code, out = _tool(["security", "find-generic-password", "-a", label, "-s", KEY_SERVICE, "-w"])
        return out.rstrip("\n") if code == 0 else ""
    if store == "secret-tool":
        code, out = _tool(["secret-tool", "lookup", "service", KEY_SERVICE, "account", label])
        return out.rstrip("\n") if code == 0 else ""
    held = _file_keys().get(label)
    return held if isinstance(held, str) else ""


def key_drop(store, label):
    if store == "keychain":
        _tool(["security", "delete-generic-password", "-a", label, "-s", KEY_SERVICE])
    elif store == "secret-tool":
        _tool(["secret-tool", "clear", "service", KEY_SERVICE, "account", label])
    elif store == "file" and label in _file_keys():
        _file_write({k: v for k, v in _file_keys().items() if k != label})


def desk_keys():
    """The keys this machine knows, by label: where each is kept and when it was saved. Never the key."""
    held = desk_config().get("keys")
    return {k: v for k, v in held.items() if isinstance(v, dict)} if isinstance(held, dict) else {}


def desk_key_save(label, secret=None, env=None, store=None):
    """Keep a key under a label, or keep the name of the variable that holds it. Returns (text, ok)."""
    old = desk_keys().get(label)
    if env:
        store = "env"
    else:
        store = store if store in ("keychain", "secret-tool", "file") else key_store_default()
        if not key_put(store, label, secret) and store != "file":
            store = "file"  # the credential store would not take it, so say plainly where it went
            key_put(store, label, secret)
    if old and old.get("store") not in (store, "env"):
        key_drop(old["store"], label)
    entry = {"store": store, "saved": now().isoformat()} | ({"env": env} if env else {})
    refusal = desk_config_change(lambda c: c.setdefault("keys", {}).__setitem__(label, entry))
    if refusal:
        return refusal, False
    where = KEY_STORES[store] + (f" called {env}" if env else "")
    extra = f" The file is {key_file_path()}." if store == "file" else ""
    return f"The key '{label}' is kept in {where}.{extra} It will not be shown again.", True


def desk_key_remove(label):
    old = desk_keys().get(label)
    if not old:
        return f"There is no key called '{label}'.", False
    key_drop(old.get("store"), label)
    refusal = desk_config_change(lambda c: c.get("keys", {}).pop(label, None))
    return (refusal, False) if refusal else (f"The key '{label}' was removed from this computer.", True)


def desk_key(label):
    """The key itself, for one call. Returns (key, refusal)."""
    meta = desk_keys().get(label)
    if not meta:
        return "", f"There is no key called '{label}' on this computer. Add it in Connections, under Keys."
    if meta.get("store") == "env":
        key = os.environ.get(meta.get("env") or "", "")
        return key, (
            None
            if key
            else f"The key '{label}' is expected in a setting called {meta.get('env')}, and that setting is "
            "empty for the account that started the desk. Set it and start the desk again."
        )
    key = key_get(meta.get("store"), label)
    return key, (
        None if key else f"The key '{label}' could not be read from where it was kept. Save it again."
    )
