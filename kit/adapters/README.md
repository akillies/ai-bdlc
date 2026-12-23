# Adapters

How the kit plugs into agent harnesses and hosted deployments. The rule is the same everywhere: the seat proposes, the gate decides, and the gate runs where the agent cannot change it.

## What is here

| Folder | Use |
|---|---|
| [mcp/](mcp) | Client configurations for a seat and for a person |
| [claude-code/](claude-code) | A pre-tool hook that asks the gate before any tool call |
| [ai-sdlc/](ai-sdlc/README.md) | Work items to AI-SDLC backlog tasks and back; the record as an AI-SDLC audit chain |
| [auto-ontology/](auto-ontology/README.md) | Business terms drafted by NVIDIA Auto Ontology, as proposed kinds for a person to approve, and a report of what has since changed at the source |
| [policy/](policy/README.md) | The folder's rules as a decision table for any policy engine, and as illustrative Cedar |

## Over MCP

The widest route. `../bdlc_mcp.py` serves the kit to any MCP-capable client. Copy [mcp/seat.mcp.example.json](mcp/seat.mcp.example.json) into the configuration of the agent that sits in a seat, and [mcp/person.mcp.example.json](mcp/person.mcp.example.json) into your own assistant's. The tools and the way they are used are in the [kit README](../README.md).

Keep the two apart. A seat's configuration carries only `--seat`. The `--person` configuration belongs on the person's own machine or behind their client's sign-in, because whoever starts the server with a person's name acts as that person.

## Any harness

1. Run `bdlc.py entry <folder> --seat <seat>` and give the harness the file it writes, in whatever form the harness reads first (`AGENTS.md`, `CLAUDE.md`, project instructions, a system prompt).
2. Make the gate unavoidable. A harness with a hook that runs before each tool call uses that hook (see `claude-code/`). A harness without one runs the seat behind a wrapper that exposes only gated tools.
3. Treat the gate's `shadow` answer as "write the output to the workspace and stop", and `needs_approval` as "wait, then send the identical request again after a person approves". The request format and every answer are listed in the [kit README](../README.md).
4. Give the seat its own credentials and limit its write access to its workspace at the file system or the platform, not in the prompt.
5. Schedule `bdlc.py watch` and the routines in each role pack with whatever scheduler the platform has.

## Claude Code

`claude-code/gate-hook.py` is a pre-tool-use hook. It maps each tool call to a gate request using `hook-map.json`, calls the gate, and blocks the call unless the gate allows it. It checks every path argument a call carries, resolves each before comparing it, refuses closed zones without regard to letter case, matches the exact command string, can match a connector tool's arguments (`arg_match`, to allow one folder or one channel), rejects a map with an unknown key, refuses a stopped seat, refuses a call too long to show a person in full, and exits with a blocking code on any error it can catch. The `|| exit 2` in the settings line covers the case where the hook cannot start. Each approval is bound to a hash of the tool's full input, so approving one piece of content does not release another at the same path. A person writes the map, including reach, stakes and coverage, and keeps it where the seat cannot write. In this arrangement the gate runs under the harness's account, so the hook is what keeps the seat away from the record. Read the trust model in the [kit README](../README.md) before relying on it. The example map carries no token figures: add `tokens` to a rule, or meter at a gateway, if budgets are to bind. It begins with a rule that lets the seat reach its own AI-BDLC server, which the seat needs in order to ask. Keep the map outside the business folder where the harness allows (`BDLC_HOOK_MAP`). Copy `hook-map.example.json`, adapt it to the seat, and register the hook in the project settings:

```json
{ "hooks": { "PreToolUse": [ { "matcher": "*", "hooks": [ { "type": "command",
  "command": "BDLC_DIR=/path/to/folder BDLC_SEAT=finance-seat BDLC_ANCHOR=/path/outside/the/folder/anchor python3 /path/to/kit/adapters/claude-code/gate-hook.py || exit 2" } ] } ] } }
```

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
