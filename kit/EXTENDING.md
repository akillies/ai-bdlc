# Extending the kit

| Status | Version | Date |
|:--|:--|:--|
| Reference implementation | 0.8 | 15 December 2026 |

There are three ways to add to the kit. None of them needs a change to the core. How the core itself is put together is in [Architecture](ARCHITECTURE.md).

| To add | Make | Where | Example |
|---|---|---|---|
| Roles, kinds of task, vocabulary for a line of business | A pack: one JSON file, written by hand or by `pack FOLDER export` from a running business | `kit/domains/`, or any path given to `--domain` | `domains/field-service.json` |
| A connection to another system | An adapter: a small program that calls the kit's commands | `kit/adapters/<name>/` | `adapters/ai-sdlc/` |
| New files, rules, commands, or inputs to the score | A layer: one Python module | `kit/layers/<name>.py` | `layers/direction.py` |

## Layers

Copy `layers/_template.py`, rename it without the underscore, and keep the functions you need. Every one is optional.

| Function | Called when | Returns |
|---|---|---|
| `register(core, cmd)` | The kit starts | Nothing. Adds commands |
| `validate(core, d, errs)` | `validate`, `conformance`, and before a document is saved | Nothing. Appends problems to `errs` |
| `watch(core, d)` | The scheduled check | Flags, as sentences |
| `caution(core, d, request)` | The gate decides on a request | Nothing, or a decision and a reason: `deny`, `person_does`, `person_leads` or `needs_approval`. It can make the gate more cautious and never less |
| `score(core, d, item)` | Each item is ranked | A multiplier, and the inputs it covers with where each came from |
| `order(core, d, first, ranked, parked)` | After ranking | The three lists, reordered |
| `consumes(core, d, item)` | Each item is ranked | True where the item uses a binding constraint (a scarce unit such as hours or a licence), so that it is compared with the others that do by yield per unit. Without a layer that says so, no item is |
| `notes(core, d)` | `rank` prints the list | A list of sentences printed above the list as `NOTE:` lines |
| `brief(core, d, people)` | A person's brief | Lines to add |
| `levers(core, d)` | The one-page view | Lines to add |

`bdlc.py layers` lists what is loaded. Loaded is not applied: a layer's functions run on a folder only when that folder declares the layer in `bdlc.json`. A new folder declares every layer the kit has when it is made, and the person who decides adds one later with `bdlc.py modules FOLDER --declare NAME --by NAME`. A folder made before modules were declared runs under whatever is loaded. A layer MAY state a `VERSION`, and a folder that declares the layer with a version whose first number differs is refused.

A layer states its record types in `RECORD_TYPES`, a dictionary from the name of each kind of entry to one line saying what it is. The kit refuses an entry of a kind nobody declared. A layer also states its `VERSION` as a string such as `"1.0"`; the first number is the one a folder's declaration is checked against.

The `log` command accepts a fixed set of types and does not read a layer's `RECORD_TYPES`. A layer therefore writes its own entries from its own commands: register a command with `register`, take `--by` and check it with `core.person`, and call `core.append(d, "your_type", ...)`. The record accepts the entry because the type is declared. A person reaches that command over MCP through `layer_command`.

A layer keeps values of its own in a file only under `ext`, beneath a name with a namespace (`org.example.field`). The kit keeps `ext` and reads nothing in it.

A layer's commands are reachable over MCP in person mode through the `layer_command` tool, which supplies the caller's name as `--by`. A layer command that changes anything should therefore take `--by` and check it with `core.person`.

Rules a layer keeps:

1. It writes the record only through `core.append`, and takes a person's name only through `core.person`.
2. A file it introduces has a schema in `kit/schemas/` and is checked in `validate`.
3. A dimension it adds to the score has one source and does not repeat a dimension another layer covers ([direction](../spec/direction.md) §8).
4. Every kind of record entry it writes is declared in its `RECORD_TYPES`, with a one-line description. The kit refuses an undeclared entry.
5. It has tests, and any requirement it implements is listed in `conformance/requirements.json`.
6. Layers load from the kit's own folder, and from any folder the operator names in the `BDLC_LAYERS` environment variable. That is how a private layer is kept outside this repository. A business folder cannot add code, and a seat must not be able to set that variable.

## What a layer may call

A layer receives the core as one object and does not import it. These names are kept stable within a major version, and a test fails if one goes missing:

| Name | Use |
|---|---|
| `load(path)`, `save(path, obj)` | Read and write a JSON file |
| `validate_file(path, schema, errs)` | Check a file against a schema in `kit/schemas/` |
| `append(d, type, **fields)`, `read_record(d)`, `pending(rec)`, `open_asks(rec)` | Write to and read the decision record |
| `person(d, name, action)`, `people(d)` | Check a named person; list people |
| `seats(d)`, `seat_path(d, seat)` | List seats; find a seat's file |
| `policy(d)`, `DEFAULT_POLICY` | The thresholds in force |
| `now()`, `ts(text)` | The clock, and a time read from a record entry |
| `clean(text, limit)` | Make text from a file safe to print |
| `fail(message)` | Refuse, with one sentence a person can act on |

Anything else on the object is internal and may move.

## What is stable

Within a major version: the file schemas in `kit/schemas/`, the format of record entries, the names and arguments of commands and MCP tools, and the layer functions above. Text printed for people may change. A business folder states the specification it was made under in `bdlc.json`, with the modules it is run under (`modules`, a list of layer names; `init` writes the layers loaded at the time). A kit that lacks a declared module refuses the folder and names it. A folder from an earlier kit declares none and is read as before. `migrate` brings an older folder forward.

See [RFC-0014](../rfcs/RFC-0014-kit-architecture-and-contracts.md) for what is still to do.
