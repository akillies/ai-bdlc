# Extending the kit

| Status | Version | Date |
|:--|:--|:--|
| Reference implementation | 0.6 | 1 December 2026 |

There are three ways to add to the kit. None of them needs a change to `bdlc.py`.

| To add | Make | Where | Example |
|---|---|---|---|
| Roles, kinds of task, vocabulary for a line of business | A pack: one JSON file | `kit/domains/`, or any path given to `--domain` | `domains/field-service.json` |
| A connection to another system | An adapter: a small program that calls the kit's commands | `kit/adapters/<name>/` | `adapters/ai-sdlc/` |
| New files, rules, commands, or inputs to the score | A layer: one Python module | `kit/layers/<name>.py` | `layers/direction.py` |

## Layers

Copy `layers/_template.py`, rename it without the underscore, and keep the functions you need. Every one is optional.

| Function | Called when | Returns |
|---|---|---|
| `register(core, cmd)` | The kit starts | Nothing. Adds commands |
| `validate(core, d, errs)` | `validate`, `conformance`, and before a document is saved | Nothing. Appends problems to `errs` |
| `watch(core, d)` | The scheduled check | Flags, as sentences |
| `score(core, d, item)` | Each item is ranked | A multiplier, and the inputs it covers with where each came from |
| `order(core, d, first, ranked, parked)` | After ranking | The three lists, reordered |
| `brief(core, d, people)` | A person's brief | Lines to add |
| `levers(core, d)` | The one-page view | Lines to add |

`bdlc.py layers` lists what is loaded.

A layer's commands are reachable over MCP in person mode through the `layer_command` tool, which supplies the caller's name as `--by`. A layer command that changes anything should therefore take `--by` and check it with `core.person`.

Rules a layer keeps:

1. It writes the record only through `core.append`, and takes a person's name only through `core.person`.
2. A file it introduces has a schema in `kit/schemas/` and is checked in `validate`.
3. A dimension it adds to the score has one source and does not repeat a dimension another layer covers ([direction](../spec/direction.md) §8).
4. Every kind of record entry it writes is declared in its `RECORD_TYPES`, with a one-line description. The kit refuses an undeclared entry.
5. It has tests, and any requirement it implements is listed in `conformance/requirements.json`.
6. Layers load from the kit's own folder, and from any folder the operator names in the `BDLC_LAYERS` environment variable. That is how a private layer is kept outside this repository. A business folder cannot add code, and a seat must not be able to set that variable.

## What is stable

Within a major version: the file schemas in `kit/schemas/`, the format of record entries, the names and arguments of commands and MCP tools, and the layer functions above. Text printed for people may change. A business folder states the specification it was made under in `bdlc.json`, and `migrate` brings an older folder forward.

See [RFC-0014](../rfcs/RFC-0014-kit-architecture-and-stable-contracts.md) for what is still to do.
