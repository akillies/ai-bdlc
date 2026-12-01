# AI-BDLC Vision

> **Extension.** Informative. Not part of the core specification ([spec/spec.md](../spec/spec.md)). A fuller treatment or a proposal for a later version. Where it says MUST, read it as what a later version may require, and not as a conformance requirement today.

Version 0.6. Why AI-BDLC exists and what it is meant to become. For the argument in full, see [THESIS.md](../THESIS.md).

## Every company is already a model

A company takes in signals (client requests, market changes, cash, competition), routes them through people and processes, and produces outputs (services, products, decisions). Its value lies in that accumulated way of working: what it knows, how it decides, which judgments separate it from competitors. Most of that knowledge lives in people's heads, in inboxes and in habits nobody wrote down.

AI agents can now carry much of the routine routing: status updates, scoping drafts, follow-ups, reporting, reconciliation. A business that captures how it works, writes it down as playbooks, and hands the routine to agents under clear rules gains capacity, speed and consistency. It also gains an asset: an operating model that improves with every engagement and can be inspected, valued and improved.

## Why a framework is needed

The public examples of AI-first companies so far share a pattern. They lead with a mandate or a restructuring, and measure headcount or productivity. Few publish how they decide priorities across functions, how agents earn trust, or what protects quality and reputation while costs fall. The surveys behind this are cited in [docs/positioning.md](positioning.md).

The missing piece is scaffolding: a shared statement of purpose every agent reads, one way to rank unlike work, economics that count every cost, checkpoints that do not lapse, and a record of who decided what.

## Where judgment goes

Agents will take on a growing share of routine work, mainly because it costs less. The work that remains for people is judgment: setting the standard, deciding the cases nobody has decided before, and answering for the result. Engineering teams already work this way, with tests and review as their instruments. Every other function now needs the same. [THESIS.md](../THESIS.md) states this as a hypothesis with the evidence that would disprove it.

## The anatomy of a company

Read as a whole, the specification describes a body, and the picture is useful because bodies fail in recognisable ways: a skeleton with no brain, a fast nervous system with no immune response.

| In a body | In the business |
|---|---|
| Genome | The [Compass](compass.md): core fields that rarely change, and evolving fields that adapt |
| Skeleton | The [role map](roles-and-seats.md) and the chain of command: what holds the shape when everything else moves |
| Skin | [Zones](portable-context.md), [data classes](security-and-privacy.md) and the rule that outside text is data: what separates inside from outside |
| Brain | The [priority list](priority.md) and the people who hold the decisions: what the business chooses |
| Nervous system | The event log, handoffs, questions and [briefs](operating-rhythm.md): how a signal reaches the part that must respond |
| Muscles | The seats that do the work, in opposing pairs: a measure against its [counter-measure](checkpoints-and-autonomy.md), a business veto against an engineering one |
| Circulation | [Cash, hours and compute](currency.md), with one key running from first signal to money received |
| Immune system | [Evaluations](evaluations.md) and demotion: recognising work that does not belong and remembering it, so each incident becomes a case |

Memory and learning are what the whole body does, so they get no row. The more of the business that lives in the structure, the less any one model has to supply, and the more freely a firm can change models. How far that goes is a question for the [research agenda](../docs/research-agenda.md).

The structure works in both directions: an existing business can be written into it, and the outline of a new one can be laid down from it ([kit](README.md)). The files are the structure. Running agents inside it takes the infrastructure set out in [docs/implementation-paths.md](../docs/implementation-paths.md).

## What AI-BDLC should become

1. **The operating layer above agents.** Agent platforms govern agents: identity, permissions, observation. AI-BDLC governs the business those agents serve: purpose, priorities, economics and trust. It runs on any platform.
2. **A path any business can climb.** From an owner who carries everything in their head to a business that runs from its Compass and its playbooks, one checkpoint at a time, with return on investment measured at each step.
3. **A shared language,** so an owner and an engineer can argue about the same thing.
4. **An open standard.** Published openly, improved through a public change process, and written to work alongside AI-SDLC, so a business that builds software can run both.

## What it asks

What does a firm owe the people whose routine work an agent takes, and what should it say to them before it starts? The framework's answer is in [spec/people.md](people.md) and the [statement to staff](../templates/staff-statement.md). Its measure of success is capacity redirected to better work, faster cycles, higher quality and healthier cash, reported beside client trust. People remain accountable for every agent seat and hold every decision an agent has not yet earned.
