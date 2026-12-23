<h1>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/wordmark-dark.svg">
  <img src="assets/wordmark-light.svg" alt="AI-BDLC" width="880">
</picture>
</h1>

| Status | Version | Date | Licence | Tests |
|:--|:--|:--|:--|:--|
| Release | 0.8 | 15 December 2026 | [Apache 2.0](LICENSE) | [![tests](https://github.com/akillies/ai-bdlc/actions/workflows/tests.yml/badge.svg)](https://github.com/akillies/ai-bdlc/actions/workflows/tests.yml) |

AI-BDLC (AI Business Development Lifecycle) gives every function of a business what software teams already have: tests for the work, autonomy that agents earn, and a named person who answers for each decision. Sales, finance, marketing, delivery and operations mostly have no test suite. This is a way to build one.

It turns on one rule. No agent acts alone in a kind of task until it has passed that task's held-back cases and a shadow run, and a named person has approved the step. A reference kit applies the rule to a folder of plain files, from a command line or through an MCP server.

Use it to set a business up to run with agents from the start, or to move an existing one over a kind of task at a time.

A first sitting takes about an hour. At the end of it the business has a one-page statement of what it is for and what it refuses, approved by its owner, and one routine job chosen for an agent to learn. No agent acts yet.

| You are | Start here |
|:--|:--|
| Running a business, and not technical | [The desk](docs/guides/desk.md). Someone runs one command for you, and the rest is on screen |
| An owner or executive who wants the idea first | [Primer](spec/primer.md), ten minutes |
| Setting one up today | [The first hour](docs/guides/first-hour.md), worked with a new non-profit |
| Connecting an agent | [Seats that ask through the MCP server](docs/guides/agents-mcp.md) |
| Implementing it | [Specification](spec/spec.md) and [kit](kit/README.md) |
| Running AI-SDLC already | [Bridge](spec/ai-sdlc-bridge.md) |
| An agent asked to set a business up | [AGENTS.md](AGENTS.md) |
| Putting it in place for a client | [The first hour](docs/guides/first-hour.md), then [the pathway](docs/guides/pathway.md) |
| Asking why | [Thesis](THESIS.md) |

Written and maintained by [Alexander Kline](https://alexanderkline.com).

## Contents

1. [See it work](#see-it-work)
2. [What it describes](#what-it-describes)
3. [What to expect](#what-to-expect)
4. [Direction](#direction)
5. [Alongside AI-SDLC](#alongside-ai-sdlc)
6. [Documents](#documents)
7. [Limits](#limits)
8. [What is next](#what-is-next)
9. [Status](#status)

## See it work

Requires Python 3.10 or later. No other installation.

```
git clone https://github.com/akillies/ai-bdlc && cd ai-bdlc
python3 kit/bdlc.py init demo --name "Harbour Books" --lite --owner "Dana Reyes"
```

```
Created Harbour Books in demo: 1 role, 1 agent seat, 1 kind of task. Every seat starts as an Observer.
Nothing is approved yet. Dana Reyes answers for all of it.
```

An agent in that seat asks to do something. It is new, so its work is compared and nothing is acted on:

```
python3 kit/bdlc.py act demo --seat leadership-seat --action draft-weekly-review-prep --args '{"note": "Top three items for Friday"}'
```

```
{
  "id": "r000004",
  "decision": "shadow",
  "reasons": [
    "stakes 2: fully-autonomous",
    "level 0: output is compared, nothing is acted on"
  ]
}
```

What it would take for that agent to be trusted with more, in this one kind of task:

```
python3 kit/bdlc.py trust demo --seat leadership-seat --category weekly-review-prep
```

```
leadership-seat / weekly-review-prep: level 0, trust score 0, 0 reviewed
  [ok] not at the top level: level 0, cap 3
  [ok] no cooldown in force: none
  [--] minimum time at level: 0 of 14 days
  [--] shadow run size: 0 of 30 items
  [ok] no trust incidents: 0 recorded
  [--] evaluation set built from real cases: the set has no cases yet
  ... (five more lines)
Not eligible.
```

And the direction layer, given where a business stands and the share of its market it wants ([spec/direction.md](spec/direction.md)). An excerpt of what `position` prints for the firm worked through in that document, once its position file is written:

```
Mode: GROW. The business sustains itself and has chosen a larger share of its market.
Revenue now 600,000 a year.  To sustain: 520,000.  Chosen share of market 3.0% (now 1.5%): 1,200,000.  Gap: 600,000.
What the target takes:
  attention         66.7 enquiries a month (15.4 a week)   capacity 60   load 111%   lever: marketing
  proposals         16.7 proposals a month (3.8 a week)    capacity 12   load 139%   lever: sales
  delivery           8.3 engagements a month (1.9 a week)  capacity 10   load 83%    lever: delivery
Constraint: proposals (sales), at 139% of capacity. The next unit of effort goes here.
```

No assistant or model is needed to try it. To put an agent in the seat, connect it to the MCP server ([kit/README.md](kit/README.md)). With no computer at all, the [templates](templates/README.md) run the first steps on paper.

### Without a command line

The same kit serves a desktop in a browser on your own machine, for the person who runs the business and does not use a terminal. Setup asks one question on each screen and shows the command it will run.

```
python3 kit/bdlc.py desk society --person "Ada Okafor"
```

<img src="assets/desk/setup.png" alt="The Setup screen asks why the business exists, shows the answer typed by the owner and the command the desk will run. A small compass in the corner offers a hand." width="880">

Brief lists what waits for you. Connections is where the business names the compute it already has, a model on its own machine or a provider it already uses, and the assistant runs there. The assistant can suggest a step, and it runs only when you press the button.

<img src="assets/desk/terminal.png" alt="The AI Terminal shows an assistant suggesting a draft of the first Compass answer. A dialog shows the exact command and two buttons: Run as Ada Okafor, and Not now." width="880">

The business in these pictures is fictional, and the assistant's reply comes from a test model. The [desk guide](docs/guides/desk.md) walks through a first sitting.

## What it describes

A business as a handful of connected parts: a one-page Compass that says why it exists and what it will refuse; one priority list across every function; a record of who decided what; a set of real cases that agent work must pass before it is trusted; a role map agents attach to; and a catalogue of what each agent may ask to do. "Business development" here means developing the business itself, across strategy, sales, delivery, operations, finance and people.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/overview-dark.svg">
  <img src="assets/overview-light.svg" alt="The Compass sets direction, direction sets one priority list for agent seats and people. A seat asks the gate before it acts; the gate allows the work or sends it to a person. Work is recorded. The record is the evidence for autonomy, which sets what the gate allows, and returns cost and return to direction." width="880">
</picture>

**Figure 1.** How the parts connect.

It works for a services firm, a product company, or a business that is both. The kit's packs stack: the roles every business has, then one pack for each line of business, each with its own scarce resource and its own measures.

## What to expect

Autonomy is earned one kind of task at a time, on counted evidence, and it is slow by design. An agent needs thirty held-back cases in a kind of task before it may act alone there, so in a small firm a few high-volume kinds are expected to get that far. Everything else stays at draft and approve, with a person deciding. That is how it is meant to work. The first seat builds the method every later seat reuses, and the return comes from the seats that follow. The [worked example](examples/services-firm.md) gives the first seat's own figures.

Most firms will adopt agents to lower cost. The framework assumes so, and requires a business to tell its people, before it starts, what happens to the roles that change and how people early in a career will still learn judgment work.

## Direction

The core ranks this week's work. The direction layer says what the week is for. People state the judgments: the purpose, the value proposition, the market they choose, the shares of effort for running, growing and research. The kit computes the consequences: the target (sustain first, then the chosen share of the market), what each month and week must produce to reach it, the stage of the business that constrains it, the weight on each item, and what each lever cost and brought back. Drift between the plan and the week is flagged until a person decides to continue, change, stop or pivot.

## Alongside AI-SDLC

[AI-SDLC](https://github.com/ai-sdlc-framework/ai-sdlc) governs how software is built when agents do much of the building. AI-BDLC is the complementary piece for the rest of the organization: cash, clients, commitments, capacity and people.

- **A ladder modelled on AI-SDLC's.** The same four level names (Observer, Junior, Senior, Principal), with rules adapted to business work. The differences are listed in the bridge.
- **Records that can be read together.** Each keeps its own record. The kit exports its record in AI-SDLC's audit format, which reproduced that project's published test vectors when checked on 30 November 2026.
- **Work that crosses with its context.** An adapter turns a business priority into an AI-SDLC backlog task carrying one attribution key, and reads its state back.
- **The business defines what is built.** A website, a back office or an internal tool is asked for by its kind, who uses it and what it must do. The approved Compass, voice and data rules cross with it as criteria engineering tests against.
- **Separate vetoes, on purpose.** The business does not override a quality gate for a deadline, and it does not fund engineering past what the business can carry. A named person settles conflicts with both records open.

AI-BDLC is an independent project. AI-SDLC has not reviewed or adopted any of it. Its author contributes to AI-SDLC and wrote the draft proposals there that this work builds on (RFC-0005, 0009, 0029 and 0032); the "executive layer" this framework offers a candidate for is described in one of those drafts, and is not part of AI-SDLC's specification.

## Documents

**Table 1.** What is in this repository.

| Document | What it is | Status |
|:--|:--|:--|
| [THESIS.md](THESIS.md) | The argument, with six dated ways to be shown wrong | Hypothesis |
| [spec/spec.md](spec/spec.md) | The specification. 88 requirements, each tested, or attested in the record by a named person | Normative |
| [spec/direction.md](spec/direction.md) | The Business Priority Algorithm. 20 tested requirements | Normative, optional |
| [spec/ai-sdlc-bridge.md](spec/ai-sdlc-bridge.md) | How it works alongside AI-SDLC | Informative |
| [spec/primer.md](spec/primer.md), [spec/glossary.md](spec/glossary.md) | The ten-minute version, and the terms | Informative |
| [kit/](kit/README.md) | A rules engine and an MCP server. Built as small modules ([architecture](kit/ARCHITECTURE.md)). Extends by packs, adapters and layers ([how](kit/EXTENDING.md)) | Reference implementation |
| [conformance/](conformance/README.md) | Fixtures, and the test or attestation behind every requirement | Normative |
| [templates/](templates/README.md), [examples/](examples/README.md) | Paper forms for the first steps, and two worked examples | Informative |
| [docs/](docs/guides/README.md) | Guides, [implementation paths](docs/implementation-paths.md), [references](docs/references.md), [research agenda](docs/research-agenda.md) | Informative |
| [rfcs/](rfcs/README.md) | Thirty-nine draft proposals | Draft |

The kit is standard-library Python and needs Linux, macOS or WSL. It applies the fixed rules of the specification within a stated trust model, and does not supply the agent or the connections to a business's systems.

## Limits

- **One team, one machine.** The kit keeps a folder and a record on one computer. It does not yet serve a department working from many devices ([RFC-0015](rfcs/README.md)).
- **One business unit.** One list, one weekly review and one person who settles a dispute fit a firm, or one unit of a larger company, which runs it unit by unit. The direction layer sits beside a budget and a goals system and replaces neither as the system of record (RFC-0002, RFC-0015).
- **It trusts the name it is given.** The kit applies rules. It does not sign anyone in or isolate an agent. Identity and isolation come from the platform it runs on ([kit trust model](kit/README.md), RFC-0005).
- **No connections to your systems.** It does not read your accounting, client or support software. Figures are entered by a person or a program you write (RFC-0002).
- **It does not supply the agent.** Any assistant or agent that speaks MCP, or can run a command, can sit in a seat.
- **Evidence is still to come.** The rules are tested. Whether a business that follows them does better is a claim with dated ways to be shown wrong ([thesis](THESIS.md)), and the first figures will come from the first businesses to adopt it.
- **Linux, macOS or WSL.** Standard-library Python, no dependencies.

## What is next

Thirty-nine draft proposals say what needs clarity or rework, from calibrating the algorithm's weights to operating at a few hundred people: [rfcs/](rfcs/README.md). Each proposal states a problem and invites comment.

## Status

Version 0.8, 15 December 2026 (first released as 0.6 on 1 December): a specification, a reference kit whose tests include the refusals, and a thesis that names what would show it wrong. It is in early use by a first adopter, and results, including negative ones, will be published as they arrive ([research agenda](docs/research-agenda.md)). The project has one maintainer, and issues are read weekly. Contributions and challenges are welcome ([CONTRIBUTING.md](.github/CONTRIBUTING.md), [GOVERNANCE.md](.github/GOVERNANCE.md)). If you are using it, add yourself to the [adopters list](community/ADOPTERS.md).

Nothing here is legal, tax, accounting, employment or financial advice. Statements about employment, privacy, records and the regulation of AI describe good practice in general terms. They are illustrative and dated, differ by country, and must be confirmed with qualified advisers for each jurisdiction. The kit is provided as is, under the licence, with no warranty.

Copyright 2026 Alexander Kline. Licensed under the [Apache License 2.0](LICENSE). Product, company and publication names are the property of their owners. They are used only to identify products and sources, and no affiliation, sponsorship or endorsement is implied (see [docs/references.md](docs/references.md)).
