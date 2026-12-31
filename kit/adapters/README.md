# Adapters

How the kit plugs into agent harnesses and hosted deployments. The rule is the same everywhere: the seat proposes, the gate decides, and the gate runs where the agent cannot change it.

## What is here

| Folder | Use |
|---|---|
| [mcp/](mcp) | Client configurations for a seat and for a person |
| [claude-code/](claude-code) | A pre-tool hook that asks the gate before any tool call |
| [ai-sdlc/](ai-sdlc/README.md) | Work items to AI-SDLC backlog tasks and back; the record as an AI-SDLC audit chain, and a verified outside chain of reviews as outside evidence, which can only count against a seat |
| [auto-ontology/](auto-ontology/README.md) | Business terms drafted by NVIDIA Auto Ontology, as proposed kinds for a person to approve, and a report of what has since changed at the source |
| [notify/](notify/README.md) | A short message to each person with work waiting, handed to a file or to a program the business names, with a pointer back to the brief; it approves nothing |
| [policy/](policy/README.md) | The folder's rules as a decision table for any policy engine, and as illustrative Cedar |

## Over MCP

The widest route. `../bdlc_mcp.py` serves the kit to any MCP-capable client. Copy [mcp/seat.mcp.example.json](mcp/seat.mcp.example.json) into the configuration of the agent that sits in a seat, and [mcp/person.mcp.example.json](mcp/person.mcp.example.json) into your own assistant's. The tools and the way they are used are in the [kit README](../README.md).

Keep the two apart. A seat's configuration carries only `--seat`. The `--person` configuration belongs on the person's own machine or behind their client's sign-in, because whoever starts the server with a person's name acts as that person.

## Any harness

1. Run `bdlc.py entry <folder> --seat <seat>` and give the harness the file it writes, in whatever form the harness reads first (`AGENTS.md`, `CLAUDE.md`, project instructions, a system prompt).
2. Make the gate unavoidable. A harness with a hook that runs before each tool call uses that hook (see `claude-code/`). A harness without one runs the seat behind a wrapper that exposes only gated tools.
3. Treat the gate's `shadow` answer as "write the output to the workspace and stop", and `needs_approval` as "wait, then send the identical request again after a person approves". The request format and every answer are listed in the [kit README](../README.md).
4. Where a catalogue action names the tool that carries it out, ask the gate about that action with the tool's input as its arguments (`bdlc.py act <folder> --seat <seat> --action <action> --tool <tool> --args <input as JSON>`). `--action` may be left out, and the catalogue then finds the action from the tool and its arguments. The seat's own request and the tool call are then one request, and a person approves once.
5. Give the seat its own credentials and limit its write access to its workspace at the file system or the platform, not in the prompt.
6. Schedule `bdlc.py watch` and the routines in each role pack with whatever scheduler the platform has.

## Claude Code

`claude-code/gate-hook.py` is a pre-tool-use hook. It maps each tool call to a gate request using `hook-map.json`, calls the gate, and blocks the call unless the gate allows it. It finds every path a call names, at any depth of its input and in a command string, tests every text value of the call and every word of a command against the closed zones whatever the argument is called, refuses a shell command whose words cannot be read with certainty, which changes what a later word means (a link, a move, an alias, a shell setting), which names a folder holding a closed zone (`.` in the business folder) or which holds a closed zone's name inside a larger word, unless a rule names that exact command, refuses any other argument that names a folder holding a closed zone, passes `BDLC_ACTOR=seat:<seat>` to each kit command it runs, resolves each before comparing it, refuses closed zones without regard to letter case, refuses a write outside the seat's workspace, matches the exact command string, can match a connector tool's arguments (`arg_match`, to allow one folder or one channel), refuses a stopped seat, refuses a call too long to show a person in full, and exits with a blocking code on any error it can catch. The `|| exit 2` in the settings line covers the case where the hook cannot start. In this arrangement the gate runs under the harness's account, so the hook is what keeps the seat away from the record. Read the trust model in the [kit README](../README.md) before relying on it.

**The map.** Write it with `bdlc.py harness <folder> --seat <seat> --out DIR`, which also writes the seat's MCP client configuration. The map begins with a rule that lets the seat reach its own AI-BDLC server, which the seat needs in order to ask. The generated MCP configuration names that server `bdlc`, and the rule lets through exactly `mcp__bdlc__.*`; a configuration that names it otherwise has the seat's own calls refused. Then come rules that let the seat read its workspace, its entry file, its orientation files and its role pack, and one rule for each action in the seat's catalogue that names a `tool` of a server the register lets the seat use, or a built-in tool that writes files, which is limited to the workspace. Any tool with no rule is refused. The form of the file is `../schemas/hook-map.schema.json`. The hook checks the map against it at every call and refuses a map with an unknown key or a value of the wrong type. Keep the map where the seat cannot write, outside the business folder where the harness allows (`BDLC_HOOK_MAP`). `harness` prints the hook's command with the same `BDLC_ANCHOR` and `BDLC_RAMP_KEY` it writes into the seat's MCP server configuration, so the hook's gate and the server's gate judge alike. While a ramp key is set, the hook refuses a call that names the key's path or a folder that holds it, a shell command that names the variable `BDLC_RAMP_KEY`, and a shell command with a glob character, a variable, a command substitution, a backslash or a `#`. That stops a plain read: commands that read the whole environment or hide the path can still reveal it, and the real protection is a key file the seat's account cannot read. The settings line below sets `BDLC_RAMP_KEY` for the hook's own process, so a command the seat runs does not inherit it. Start the harness from a shell where the variable is not set (`unset BDLC_RAMP_KEY` after running `harness`), since a harness started where it is exported hands it to every command. Where the seat's own account runs the hook or the server, the seat can read the key and so compute every draw of the ramp after promotion: that ramp gives its full protection only where the gate runs under an account the seat cannot use.

**A rule bound to a catalogue action.** A rule that carries `action` names an action of the seat's catalogue. The hook then asks the gate about that action, with the tool's input as its arguments, exactly as the seat's `request_action` does. Category, reach, stakes, reversibility and coverage come from the catalogue. The copies in the rule are compared with the catalogue at every call, and the hook refuses when they differ, when the action no longer names the tool, or when a second action names it with no selector to tell them apart. Where several actions share one tool, each rule also carries the action's `select`, copied from the catalogue. The hook reads it with the function the gate uses, and refuses a call no selector matches as an unlisted action, whatever rules follow. The form of a selector is in the [kit README](../README.md#one-act-one-approval). An approval a person gave to the seat's request releases the call, and an approval given at the hook satisfies the seat's request, once in each case. The arguments must be the same JSON object in both: the kit does not match a request in one shape to a tool input in another. At Level 0 a bound call is refused, unless it is a draft written inside the seat's own workspace. The table of cases is in the [kit README](../README.md#one-act-one-approval).

**A rule written by hand.** Built-in tools, paths, exact commands and `arg_match` rules are written by a person: copy from `hook-map.example.json`. Such a rule carries its own reach, stakes and coverage, which the seat never supplies. Each approval is bound to a hash of the tool's full input, so approving one piece of content does not release another at the same path. A hand-written rule is not tied to a catalogue action, so a `request_action` for the same work is a separate request with its own approval. The example map carries no token figures: add `tokens` to a rule, or meter at a gateway, if budgets are to bind.

**`arg_match` and `select`.** `arg_match` belongs to a rule written by hand. It holds regular expressions, reads top-level text arguments only, and works as it did. `select` is written by `harness` from the catalogue, holds exact values, and is refused in a rule that names no `action`. The first rule that covers a call decides it, so an `arg_match` rule placed above the generated ones takes the calls it matches, under its own figures and with its own approval. Placed below them, it never sees a call to a tool they hold with a selector. Where the choice of operation decides the risk, use `select`, which ties the seat's request and the tool call to one approval.

**What was carried out.** Registered a second time as a post-tool hook with `--done ok`, the same script records that an allowed call ran, as a `carried_out` entry against the gate entry. With `--done failed`, registered on the event your harness raises when a tool call fails, it records the failure. The names of that event differ between harnesses and versions; check yours. Without such a registration a failed call has no report, and its gate entry stays without one. In this mode it blocks nothing and exits 0, or 1 when nothing could be recorded. A call that a `skip` rule let through has no gate entry and nothing is recorded for it. `bdlc.py done` records the same by hand, and with `--by NAME` a listed person corrects a report the seat or the hook got wrong.

Register the hook in the project settings:

```json
{ "hooks": { "PreToolUse": [ { "matcher": "*", "hooks": [ { "type": "command",
  "command": "BDLC_DIR=/path/to/folder BDLC_SEAT=finance-seat BDLC_HOOK_MAP=/path/outside/the/folder/finance-seat.hook-map.json BDLC_ANCHOR=/path/outside/the/folder/anchor BDLC_RAMP_KEY=/path/the/seat/cannot/read/ramp.key python3 /path/to/kit/adapters/claude-code/gate-hook.py || exit 2" } ] } ],
  "PostToolUse": [ { "matcher": "*", "hooks": [ { "type": "command",
  "command": "BDLC_DIR=/path/to/folder BDLC_SEAT=finance-seat BDLC_HOOK_MAP=/path/outside/the/folder/finance-seat.hook-map.json BDLC_ANCHOR=/path/outside/the/folder/anchor BDLC_RAMP_KEY=/path/the/seat/cannot/read/ramp.key python3 /path/to/kit/adapters/claude-code/gate-hook.py --done ok" } ] } ] } }
```

For a failed call, add a third entry of the same form, under the event name your harness uses for a tool call that failed, with `--done failed` in place of `--done ok`. Leave it out where the harness has no such event.

Check the hook contract against the current documentation for your version before relying on it.

## Hosted and edge deployments

A folder of files suits one firm and a handful of seats. A hosted deployment keeps the same parts and the same rules in managed services. The shape that has worked:

| Part | Job | In the kit | On a serverless or edge platform |
|---|---|---|---|
| Event seam | One function every surface calls when state changes | `log` | A shared `emit()` in each service, and signed webhooks from outside tools |
| Queue | Decouples what happened from what responds | none needed | A managed queue |
| Episodic log | Everything that happened, in order, append-only | `record/decisions.jsonl` | An append-only table in a SQL database |
| Entities and facts | The views folded from the log | `ONTOLOGY.json` and the JSON files | Entity, edge and fact tables; a vector index later |
| Capability modules | Each capability declares the events it reads, its schedule and its permissions, in a registry | role packs and seats | A manifest per module. Adding a capability adds a module and never edits the bus |
| Flags | A person switches each module on or off | `stop`, `set` | A key-value store read at run time |
| Heartbeat | A scheduled check that asks whether anything needs attention, and usually answers no | `watch` | A scheduled trigger |
| Live state | The state of one conversation or one tenant | the standing session | A stateful object per conversation or tenant |
| Artifacts | Documents and briefs, by id | `workspace/` | Object storage |
| Tenant isolation | One client's data cannot reach another's | one folder per business | A separate database per tenant, in preference to row filters |

On Cloudflare, for example, these are Workers, Queues, D1, Durable Objects, R2, KV and Cron Triggers. Other platforms have equivalents.

Three rules carry over from the specification and matter most in a hosted deployment:

1. A public-facing service never holds a credential that can write to code or to a system of record. Agents that make such changes run elsewhere, started by a queued event.
2. Inbound webhooks are verified by signature within a short time window, and retries are dropped.
3. Personal data and credentials are scrubbed before anything is stored, and nothing a visitor wrote is kept without consent.

A port of the gate to another language is conformant when it passes the scenario in `../tests/test_bdlc.py` against the same schemas.
