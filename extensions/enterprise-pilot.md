# A pilot in a large organisation

> **Extension.** Informative. Not part of the core specification ([spec/spec.md](../spec/spec.md)). A fuller treatment or a proposal for a later version. Where it says MUST, read it as what a later version may require, and not as a conformance requirement today.

Informative. One page to decide whether to try this, written for the people who would have to approve it. Fill in the blanks. Everything here is a proposal for the adopter to change.

## What is being tried

One function, and two to four task categories inside it that are frequent, internal and low in stakes. The claim under test: that agents in those categories can be brought to act alone on counted evidence, with every optimised number watched by a counter-measure, and that doing so returns more than it costs.

It is version 0.6 of an open specification. Nothing in it has yet been run at this scale, which is what a pilot is for.

## Who

| Role | Named person |
|---|---|
| Sponsor, who holds the decision to continue | |
| Function owner, accountable for every seat in the pilot | |
| Evaluation set owners, one per category | |
| Second line, who sets limits and can stop any seat without engineering | |
| Platform lead, who loads the rules into the gateway | |
| Staff representative or people lead | |
| Internal audit, reading from the record | |

## What it runs on

| Hook | System used | Owner |
|---|---|---|
| Identity for seats | | |
| Policy on tool calls | | |
| Decision record and audit export | | |
| Evaluation runs | | |
| Approvals | | |
| Model metering and budget | | |

The framework supplies the content loaded into these: categories, levels, the evidence each level needs, limits, and who answers for each seat ([implementation paths](../docs/implementation-paths.md)).

## Ninety days

| Days | What happens | Evidence at the end |
|---|---|---|
| 1 to 15 | Staff told and consulted. Compass for the function. Categories chosen. Standards written. Data classes and closed zones set. Baseline measured | A signed boundaries file, a baseline per category, a statement to staff |
| 16 to 45 | Seats observe. Evaluation sets built from real cases, thirty or more held back. Shadow runs compared with what people did | A passed set and a shadow run per category |
| 46 to 75 | Seats draft; a person approves every action. Corrections become guidance | Acceptance rate with its confidence bound; lessons accepted |
| 76 to 90 | Where the evidence supports it, internal reversible actions proceed with notification. The stop and a demotion are tested live | A decision to extend, widen or end |

## Cost, with a ceiling

| Line | Estimate | Ceiling |
|---|---|---|
| Function owner and set owners' time | hours | |
| Reviewers' time | hours a week | |
| Platform work to load rules and export the record | days | |
| Model and tool spend | | |
| Upkeep of evaluation sets, per quarter | hours | |

Upkeep is capped. If the framework costs more attention than it returns, the pilot is doing too much of it.

## What success is, and what ends it

| | Measure | Counter-measure | Threshold |
|---|---|---|---|
| Primary | Hours returned per seat, against the baseline, net of review and upkeep | Errors, reversals and complaints in the category | |
| Adoption | Share of the category's work passing through the seat | Work done around it | |
| People | Decisions waiting, and how long | Staff trust, asked directly | |

The pilot ends early if a counter-measure worsens beyond its margin for two consecutive weeks, if decisions waiting grow without limit, or if staff trust falls. It is judged at day 90 and again at day 180, on payback computed with the ramp and with setup counted ([currency](currency.md) §7).

## Before it starts

Privacy assessment complete. Staff consultation complete where it is owed. Data residency and retention agreed for the record. An incident path named. Signatures: sponsor, finance, security, risk, people.
