# Notify

A request that needs a person waits in that person's `brief`. A brief nobody opens is a queue that stalls every seat behind it, and a draft sitting in a folder is not a delivery. This adapter reads what waits for each person and hands one short message to whatever the business already uses to reach people.

```
python3 bdlc_notify.py <folder> [--person NAME ...] [--to FILE | --command "PROGRAM ARGS"] [--since STATE_FILE] [--timeout SECONDS]
```

## What a message holds

How many items wait for the person, the age of the oldest, one line for each item with its id and the summary the brief already shows (marked as written by the seat), and the exact command that opens the brief. Nothing else from a request is included, and no key or secret is read or written. At most twenty items are listed; the brief holds the rest.

A message is a pointer back to the kit and nothing more. It approves nothing, and a reply to it is not read. A decision is made only in the kit, by the person it is for, with `approve`, `reject` or the desk.

## Delivery

Delivery is the adopter's own means. The adapter contains no network code, names no service and needs no package.

| Option | What happens |
|---|---|
| none | The messages are printed |
| `--to FILE` | Appends one JSON object per message: `person`, `count`, `oldest` (its `id` and `days`) and `text` |
| `--command "PROGRAM ARGS"` | Runs the program once for each person, without a shell, with the message on standard input and the person's name in `BDLC_NOTIFY_PERSON` (the count is in `BDLC_NOTIFY_COUNT`). It must finish within `--timeout` seconds, 30 by default |

A program that exits non-zero, does not start or runs too long is reported on standard error as `NOT DELIVERED to NAME`, the other people are still told, and the exit code of the adapter is 1. Those items are announced again at the next run.

Two short programs. Each is only an example of the contract.

```sh
#!/bin/sh
# append.sh: keep each message in a local file
{ echo "== $BDLC_NOTIFY_PERSON =="; cat; echo; } >> "$HOME/bdlc-messages.txt"
```

```python
# append.py: the same, in Python
import os, sys

with open(os.path.expanduser("~/bdlc-messages.txt"), "a") as f:
    f.write(f"== {os.environ['BDLC_NOTIFY_PERSON']} ==\n{sys.stdin.read()}\n")
```

```
python3 bdlc_notify.py /srv/business --command "sh /srv/notify/append.sh"
```

Any mail or chat sender the business already has can be the program, provided it reads the message from standard input and finds the person's address or handle from the name. Keep that lookup, and any credential the sender needs, in the sender's own configuration and not in the business folder.

## Told once, reminded late

With `--since STATE_FILE` the adapter keeps the ids it has announced, and when, in that file. A person is told of an item once. An item that is still undecided is announced again only when it has waited longer than `waiting_days_before_flag` in `policy.json` (2 days by default) and the last message about it is at least that old. An item that has been decided drops out of the file. The file is written only for people whose message was delivered.

The state file and the `--to` file must be outside the business folder, and the adapter refuses a path inside it. It writes nothing in the business folder and nothing to the record, so it may run as an account with no write access there. Without `--since`, every person with something waiting is messaged on every run.

## Running it on a schedule

Run it beside `watch`, from the same scheduler, after it:

```
0 7 * * 1-5 BDLC_ANCHOR=/srv/anchor/business.anchor python3 /opt/ai-bdlc/kit/bdlc.py watch /srv/business
5 7 * * 1-5 python3 /opt/ai-bdlc/kit/adapters/notify/bdlc_notify.py /srv/business --since /srv/notify/state.json --command "sh /srv/notify/append.sh"
```

`watch` names each person whose items have waited past the figure, and the decider's own `brief` shows the same line for the others, so a stalled approver is seen by someone else. This adapter is what tells the approver. See [operations](../../../docs/guides/operations.md).

## What it does not do

It has no built-in channel, receives no replies, approves nothing and acts for no one. It reads the record and the people list as `brief` does, and it names a person only as the folder lists them.
