# AI-BDLC

**An open framework for running a business with people and AI agents.**

AI-BDLC (AI Business Development Lifecycle) gives every function of a business what software teams already have: tests for the work, autonomy that agents earn, and a named person who answers for each decision. Sales, finance, marketing, delivery and operations mostly have no test suite. This is one.

It turns on one rule. No agent acts alone in a kind of task until it has passed that task's held-back cases and a shadow run, and a named person has approved the step. A reference kit applies the rule to a folder of plain files, from a command line or through an MCP server.

Use it to set a business up to run with agents from the start, or to move an existing one over a kind of task at a time.

Version 0.6, 1 December 2026. Written and maintained by [Alexander Kline](https://alexanderkline.com).

Owners: start with the [primer](spec/primer.md). Implementers: the [specification](spec/spec.md) and the [kit](kit/README.md). Agents: [AGENTS.md](AGENTS.md). The argument behind it is in the [thesis](THESIS.md).

---

## What it describes

A business as a handful of connected parts: a one-page Compass that says why it exists and what it will refuse; one priority list across every function; a record of who decided what; a set of real cases that agent work must pass before it is trusted; a role map agents attach to; and a catalogue of what each agent may ask to do. "Business development" here means developing the business itself, across strategy, sales, delivery, operations, finance and people.

```mermaid
flowchart TB
  C[Compass<br/>why, for whom, what we refuse] --> D[Direction<br/>position, targets, goals, shares]
  D --> L[One priority list]
  L --> S[Agent seats] & H[People]
  S -- asks --> G{Gate}
  G -- allowed --> W[Work]
  G -- needs a person --> H
  H --> W
  W --> R[(Record)]
  R -- evidence --> A[Autonomy<br/>earned per kind of task]
  R -- cost and return --> D
  A --> G
```

| | |
|---|---|
| [THESIS.md](THESIS.md) | The argument, as a hypothesis with six dated ways to lose |
| [spec/spec.md](spec/spec.md) | The specification. 68 requirements, each one tested, or attested in the record by a named person |
| [spec/direction.md](spec/direction.md) | The Business Priority Algorithm. From why the business exists to what is done today, and what comes back. 20 tested requirements. Optional |
| [spec/ai-sdlc-bridge.md](spec/ai-sdlc-bridge.md) | How it works alongside AI-SDLC, and where the two do not yet line up |
| [kit/](kit/README.md) | A rules engine and an MCP server that apply the specification to a folder of plain files. It extends by packs, adapters and layers without a change to its core ([how](kit/EXTENDING.md)) |

It works for a services firm, a product company, or a business that is both. The kit's packs stack: the roles every business has, then one pack for each line of business, each with its own scarce resource and its own measures.

## What to expect

Autonomy is earned one kind of task at a time, on counted evidence, and it is slow by design. An agent needs thirty held-back cases in a kind of task before it may act alone there, so in a small firm a few high-volume kinds are expected to get that far. Everything else stays at draft and approve, with a person deciding. That is how it is meant to work. The worked example shows a first year that roughly breaks even.

Most firms will adopt agents to lower cost. The framework assumes so, and requires a business to tell its people, before it starts, what happens to the roles that change and how people early in a career will still learn judgment work.

## Direction

The core ranks this week's work. The direction layer says what the week is for. People state the judgments: the purpose, the value proposition, the market they choose, the shares of effort for running, growing and research. The kit computes the consequences: the target (sustain first, then the chosen share of the market), what each month and week must produce to reach it, the stage of the business that constrains it, the weight on each item, and what each lever cost and brought back. Drift between the plan and the week is flagged until a person decides to continue, change, stop or pivot.

## Alongside AI-SDLC

[AI-SDLC](https://github.com/ai-sdlc-framework/ai-sdlc) governs how software is built when agents do much of the building. AI-BDLC is the complementary piece for the rest of the organization: cash, clients, commitments, capacity and people.

- **A ladder modelled on AI-SDLC's.** The same four level names (Observer, Junior, Senior, Principal), with rules adapted to business work. The differences are listed in the bridge.
- **Records that can be read together.** Each keeps its own record. The kit exports its record in AI-SDLC's audit format, checked against that project's published test vectors and its three current sample chains.
- **Work that crosses with its context.** An adapter turns a business priority into an AI-SDLC backlog task carrying one attribution key, and reads its state back.
- **Separate vetoes, on purpose.** The business does not override a quality gate for a deadline, and it does not fund engineering past what the business can carry. A named person settles conflicts with both records open.

AI-BDLC is an independent project. AI-SDLC has not reviewed or adopted any of it. Its author contributes to AI-SDLC and wrote the draft proposals there that this work builds on (RFC-0005, 0009, 0029 and 0032); the "executive layer" this framework offers a candidate for is described in one of those drafts, and is not part of AI-SDLC's specification.

## Where to start

| If you are | Read | Then |
|---|---|---|
| An owner or executive | [THESIS.md](THESIS.md), then the ten-minute [primer](spec/primer.md) | The [templates](templates/README.md): a Compass, a priority list and a weekly meeting need a word processor and about four hours in the first week |
| Implementing it | [spec/spec.md](spec/spec.md), [kit/README.md](kit/README.md), [docs/implementation-paths.md](docs/implementation-paths.md) | [conformance/](conformance/README.md) for what an implementation must pass |
| Already running AI-SDLC | [spec/ai-sdlc-bridge.md](spec/ai-sdlc-bridge.md) | [kit/adapters/](kit/adapters/README.md) |
| An agent asked to set a business up | [AGENTS.md](AGENTS.md) | |
| Wanting more depth | [extensions/](extensions/README.md) | Fuller treatments and proposals for later versions. Informative |

To lay down a business folder for a blended company and see what is missing:

```
python3 kit/bdlc.py init my-business --name "My business" --lite --owner "Your Name"      # one role, one seat, one kind of task
python3 kit/bdlc.py init my-business --name "My business" --domain software-subscription --domain professional-services --owner "Your Name"
python3 kit/bdlc.py conformance my-business
```

The kit is standard-library Python and needs Linux, macOS or WSL.

The kit applies the fixed rules of the specification within a stated trust model. It does not supply the agent or the connections to a business's systems.

## Status

Version 0.6: a specification, a reference kit with tests that include the refusals, and a thesis that names what would show it wrong. It is going into use first at the author's own firm, and results, including negative ones, will be published as they arrive ([research agenda](docs/research-agenda.md)). Contributions and challenges are welcome ([CONTRIBUTING.md](CONTRIBUTING.md), [GOVERNANCE.md](GOVERNANCE.md)). If you are using it, add yourself to the [adopters list](community/ADOPTERS.md).

Nothing here is legal, tax, accounting, employment or financial advice. Statements about employment, privacy, records and the regulation of AI describe good practice in general terms. They are illustrative and dated, differ by country, and must be confirmed with qualified advisers for each jurisdiction. The kit is provided as is, under the licence, with no warranty.

Copyright 2026 Alexander Kline. Licensed under the [Apache License 2.0](LICENSE). Product, company and publication names are the property of their owners. They are used only to identify products and sources, and no affiliation, sponsorship or endorsement is implied (see [docs/references.md](docs/references.md)).
