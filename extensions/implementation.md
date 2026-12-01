# Implementation: what has to be in place

> **Extension.** Informative. Not part of the core specification ([spec/spec.md](../spec/spec.md)). A fuller treatment or a proposal for a later version. Where it says MUST, read it as what a later version may require, and not as a conformance requirement today.

Informative, with minimum requirements marked normative. Written for the team that will wire AI-BDLC into a real organisation, from a ten-person firm to an enterprise.

## 1. The eight hooks

A business can adopt the Compass and the weekly meeting with a document and a spreadsheet. Conformance Level 2 needs the first five in their smallest form, and Level 3 needs all eight. Each is listed with the smallest version that works and the version an enterprise will need.

| Hook | What it does | Smallest version | Enterprise version |
|---|---|---|---|
| 1. Identity | Gives every person and every agent seat one identity, with its role and limits | A role map file and separate credentials per seat | The corporate directory, with seats as non-human identities and short-lived, scoped credentials |
| 2. Systems of record | Lets seats read the facts: ledger, client records, time, tickets, stock, calendar | Read-only exports on a schedule | Governed connectors with per-seat scopes and data classes enforced at the source |
| 3. The event log | Captures what happens as events in one envelope | An append-only file per domain | A durable log with schema registry, replay and retention rules |
| 4. The knowledge store | Holds the Compass, role packs, playbooks, facts and decisions, built from the log | Folders of approved documents with an index | The store described in §2 |
| 5. The decision record | Records who or what did what, on what basis, under which rule, at what cost | A structured log written by every seat | An immutable record, exportable in W3C PROV, with telemetry in pinned OpenTelemetry conventions |
| 6. The evaluation harness | Runs evaluation sets and shadow comparisons, and stores results | A spreadsheet of cases and a script | A registry of sets with owners, versions, held-out cases, scheduled runs and drift alerts |
| 7. The approval surface | Puts decisions in front of the right person, with the evidence | A daily message with approve, edit and reject | A queue in the tools people already use, with caps, sampling and disclosed test items |
| 8. Limits and the stop | Enforces spend, volume and permission limits, and stops a seat at once | A spending cap and a switch per seat | Policy enforcement at the gateway, automatic demotion, and a tested stop for every seat and for all seats |

Minimum requirements:

1. A seat MUST NOT act on a system it reaches with a person's credentials.
2. Limits and the stop MUST be enforced outside the agent, where the agent cannot change them.
3. The stop MUST be tested on a schedule.
4. No hook may be implemented in a way that prevents export of the business's own data in open formats (Charter P9).

## 2. The knowledge store

The company memory in [provenance-and-memory.md](provenance-and-memory.md) can begin as folders. How a seat loads from it, where it may write and how a session closes are set out in [portable-context.md](portable-context.md). At scale it becomes a store with a definite shape. The shape matters more than the product chosen.

1. **A log and its views.** Events are written once to an append-only log. Everything people and agents read (the client list, the pipeline, the scoreboard, the role packs) is a view built from the log and can be rebuilt from it. This is what makes the memory auditable and portable.
2. **An ontology that grows by approval.** The store names the kinds of thing the business knows about (clients, offers, deals, people, roles, commitments, decisions, playbooks, signals, outcomes) and how they relate. Agents may propose a new kind or a new fact. A person approves it before it is treated as settled.
3. **Facts carry time.** Every fact records when it became true, when it stopped being true, when the business learned it, and when it was superseded. A store that cannot answer "what did we believe on that date, and why" cannot support an audit or a fair evaluation.
4. **Raw material becomes method.** Signals become records, records become patterns, patterns become playbooks, and playbooks become evaluation sets. Each step is a promotion with a person's approval. The store keeps what people rejected, edited and ignored, because that evidence cannot be recovered later.
5. **Privacy classes at the level of the fact.** Each fact carries its data class and reach. Retrieval respects them for every seat, including seats that read across functions.
6. **Context at the moment of need.** Seats draw a ranked, dated, cited slice of the store when they claim a task or reach a decision, within a budget. Retrieval quality is itself evaluated.
7. **One place to read from.** Where the business also runs AI-SDLC, engineering context is readable alongside business context, with each framework's record kept under its own rules (see [ai-sdlc-bridge.md](../spec/ai-sdlc-bridge.md) §6).

## 3. Who does what

| Role in the adoption | Responsible for |
|---|---|
| Sponsor (owner, chief executive or a named executive) | The Compass, the decision to adopt, risk acceptance |
| Operating-model owner | The role map, the pathway, the weekly meeting, proportionality |
| Function owners | Role packs and evaluation sets for their function; promotion approvals |
| Platform or engineering | The eight hooks |
| Record custodian (outside platform or engineering) | The integrity of the decision record and custody of its keys |
| Risk, legal and compliance | The regulatory pack, data classes, incident handling, and a stop they can use without engineering |
| Staff representatives | Consultation, and review of how people's data is used (see [people.md](people.md)) |

In an enterprise, AI-BDLC's controls sit across the three lines: function owners run evaluations and approvals (first line), risk and compliance own the packs and the limits (second line), and audit works from the decision record (third line).

## 4. A sequence that works

| Phase | Outcome | Conformance |
|---|---|---|
| 0. Compass | An approved Compass, a role map and a weekly meeting | Level 1 |
| 1. Record | Read-only connections, the event log, the decision record, the scoreboard. Seats observe only | Level 2 |
| 2. First function | One function chosen for payback and low stakes. Role pack, evaluation sets, shadow runs. Seats reach Junior | Towards Level 3 |
| 3. Earned autonomy | First seats promoted to Senior and Principal in narrow categories. Demotion and the stop tested in live conditions | Level 3 |
| 4. Across functions | Remaining functions, handoff contracts between them, interstitial seats | Level 3 |
| 5. Compounding | Return measured on every automation. Evaluation sets fed by incidents. The store becomes the firm's main operating asset | Level 4 |

A small firm can reach phase 2 in a quarter. In an enterprise the pace is set by procurement, privacy assessment and staff consultation more than by the build, and each of those has to finish before a seat observes live work. The work with people that runs beside every phase is set out in [change.md](change.md).

## 5. The reference kit

The repository carries a reference kit ([../kit/](../kit/README.md)): schemas for every file, domain packs that preload a business from open standards ([../docs/open-standards.md](open-standards.md)), and one tool that applies the fixed rules of this specification to a folder of plain files. It covers hooks 1, 3, 4, 5, 6, 7 and 8 in their smallest form. Hook 2, the connection to systems of record, belongs to the adopter.

1. The kit is one conforming implementation. Others are welcome, and a port is conformant when it passes the kit's end-to-end scenario against the same schemas.
2. What it takes to run at each size of business, with the technology available now, is set out in [../docs/implementation-paths.md](../docs/implementation-paths.md). The shape of a hosted deployment, with the same parts in managed services, is described in [../kit/adapters/README.md](../kit/adapters/README.md).
3. Which requirements the kit enforces, which it structures, and which stay with people is listed in [../docs/traceability.md](traceability.md).

## 6. What to hand an enterprise

For a large organisation the package is: this specification; the kit as the working reference; the [thesis](../THESIS.md) for the executive conversation; the [bridge](../spec/ai-sdlc-bridge.md) for the technology organisation; the [regulatory overlay](regulated.md) for risk and legal; the [role map](roles-and-seats.md) for function heads; and the [research agenda](../docs/research-agenda.md) as the account of what is and is not yet proven.
