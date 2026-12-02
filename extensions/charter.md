# AI-BDLC Charter

> **Extension.** Informative. Not part of the core specification ([spec/spec.md](../spec/spec.md)). A fuller treatment or a proposal for a later version. Where it says MUST, read it as what a later version may require, and not as a conformance requirement today.

Version 0.6. The mission, scope, principles and conformance levels of AI-BDLC. Read this before the specification.

## Mission

Give any business a clear, auditable way to decide what to do next across every function, to hand work to AI agents safely as trust is earned, and to measure whether the change improves the bottom line without spending client trust.

## Scope

In scope:
- The Compass: a versioned statement of purpose, ideal client, offers, boundaries, direction and measures.
- A cross-function priority method covering delivery, sales, marketing, finance, operations and people.
- Business economics for ranking work: cash, capacity and the trust account.
- Evaluations for every function: cases, a written standard and an independent scorer for each kind of task handed to agents.
- Checkpoints and graduated autonomy for agents.
- Tribal knowledge: a register of the unwritten knowledge the business depends on, who holds it, and how it is captured, credited and kept current.
- A role map: role packs and handoff contracts for every function, so agents attach to the organisation the business already has.
- A bridge to AI-SDLC: shared autonomy levels, a shared record and memory, and a chain of command for conflicts between the two.
- The decision record: provenance for agent actions and human approvals.
- A staged pathway from owner-dependent operation to system-run operation, with return-on-investment checkpoints.
- Profiles for services, software and physical-product businesses.
- A regulatory overlay that tightens defaults for regulated industries, and allowances for business variations (nonprofits, cooperatives, franchises, public companies, solo operators, marketplaces and others).
- People, accountability and continuity: staff voice, reviewer quality, client disclosure, departures, model changes and change of ownership.

Out of scope:
- Specific agent platforms, models or vendors.
- Legal, tax, accounting or regulatory advice.
- Fully autonomous operation without accountable people. AI-BDLC requires a named accountable person for every agent seat.
- Replacing an existing management system. AI-BDLC is designed to feed one.

## Non-goals

- Reducing headcount as a target, and assessing people. The framework governs agent seats and measures capacity redirected, cycle time, quality and cash. It does not pretend that staffing stays the same: an adopter states in advance how it will treat roles that change (see [spec/people.md](people.md) §2).
- Cold outbound at volume. The revenue scout annex is limited to existing relationships in this version.
- A single score that hides its inputs. Every ranking can be explained from its parts.

## Design principles

| # | Principle | What it means in practice |
|---|---|---|
| P1 | People decide, agents propose | External sends, prices, contracts and commitments stay with people until an agent earns more on the record |
| P2 | Deterministic first | Money, capacity, checkpoint states and trust arithmetic are calculated, never estimated by a model |
| P3 | Evidence for every judgment | Model-derived scores are bucketed, cite their evidence and are checked against people |
| P4 | Every measure has a counter-measure | No optimised number stands alone |
| P5 | Earned, not granted | Agents start as observers or juniors, gain autonomy one task category at a time from recorded evidence, and are demoted automatically when the evidence turns. Least autonomy applies: the lowest level sufficient for the function |
| P6 | One memory, many uses | One company memory serves the Compass, the priority list, the record and the agents |
| P7 | The proposer does not score itself | Inputs to a ranking come from data or from a separate scorer |
| P8 | Fail closed | When a checkpoint cannot be evaluated, the work waits |
| P9 | Open and portable | Open formats, vendor-neutral adapters, exportable at any time. The business owns its memory, its record, its identity and its decisions, and no vendor or model holds them |
| P10 | Works alongside what exists | Feeds EOS, Scaling Up, OKRs or an in-house rhythm |
| P11 | Proportionate | Running the framework MUST cost less than it returns. A business SHOULD keep framework upkeep under a stated share of total hours, and every rule SHOULD be reviewed for whether it still earns its place |
| P12 | People are not capacity alone | Staff are consulted, can see and contest their own metrics, and freed capacity is not a dismissal metric (see spec/people.md) |
| P13 | Evaluated before trusted | Autonomy in a kind of task requires a passed evaluation set and a shadow run. People hold the cases outside what has been tested (see spec/evaluations.md) |
| P14 | The system prompts people | Work is prepared before a person arrives; every question carries a purpose and a recommendation; every answer is kept as guidance (see spec/operating-rhythm.md) |
| P15 | Same parts at every size | One person with a personal agent and a fifty-thousand-person enterprise use the same Compass, levels, record and rules, with more or less formality (see spec/scale.md) |
| P16 | Attention is the scarce resource | The framework is fitted to the person. Decisions are sorted, batched and ready to make, each person sets how they tap into the stream, and the flow slows when a person is overloaded (see spec/human-interface.md) |

## Conformance levels

Conformance levels (1 to 4) describe how much of the framework a business has adopted. They are separate from autonomy levels (0 to 3), which describe what one agent seat may do.

| Level | A business at this level has |
|---|---|
| Level 1: Compass | A current, approved Compass and a weekly priority review |
| Level 2: Record | Level 1, plus a decision record for agent actions and approvals, the cash and hours scoreboard, and an orientation set with an approved boundaries file |
| Level 3: Governed | Level 2, plus checkpoints, evaluation sets, graduated autonomy, paired counter-measures, the security and privacy rules, and zones enforced outside the agent |
| Level 4: Compounding | Level 3, plus measured return on each automation and a periodic re-validation cycle |

In this earlier document MUST, SHOULD and MAY mark what was proposed as a requirement. The requirements that bind are in the specification.

## Standards alignment

AI-BDLC is designed so that an adopter can map it to ISO/IEC 42001 and the NIST AI Risk Management Framework (a published mapping is planned), and builds on AGENTS.md, the Model Context Protocol, OpenTelemetry generative-AI conventions (version pinned, as they remain in development) and W3C PROV. It also builds on Agent2Agent and Agent Skills where agents deal with each other or load playbooks. Mapping is not certification. Sources are in [docs/references.md](../docs/references.md).

## Licence

Apache License 2.0, the licence AI-SDLC also uses. See [LICENSE](../LICENSE) and [NOTICE](../NOTICE).
