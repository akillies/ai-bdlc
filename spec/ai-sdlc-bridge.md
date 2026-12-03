# Working with AI-SDLC

| Status | Version | Date |
|:--|:--|:--|
| Informative | 0.7 | 3 December 2026 |

Where this document says MUST, the requirement is a condition of AI-BDLC conformance for a business that runs both. Nothing here changes AI-SDLC or places a requirement on it. Where a clean fit would need a change in AI-SDLC, that is a proposal for its own process (§8).

Statements about AI-SDLC were checked against its main branch at commit 1b3bb0d on 2026-11-30. That project moves daily, and this document is re-checked at each release ([RFC-0009](../rfcs/README.md)).

## 1. Two frames

[AI-SDLC](https://github.com/ai-sdlc-framework/ai-sdlc) governs how software is built when agents do much of the building. AI-BDLC covers the rest of the business.

| | AI-SDLC | AI-BDLC |
|---|---|---|
| Sees | The code, the pipeline, readiness, technical risk, the cost of a run | Cash, clients, commitments, capacity across every function, people, regulation, the market |
| Out of view | Whether the business can afford it, who was promised what | Whether the thing is ready, safe and done |
| Makes checkable | "Correct" | "Worth it" |

A draft proposal in AI-SDLC (RFC-0029, status Draft, non-normative, written by this framework's author) describes an executive layer above the product, design and engineering triad: cost posture, budget and strategic direction act on the triad as context and constraint, and specifying that layer is deferred. A second draft by the same author (RFC-0032) lets a disagreement over burst spending escalate to it. AI-BDLC is one independent candidate for that layer. AI-SDLC has not adopted or invited it.

Each framework stays sovereign. The business decides what is worth doing and what it can afford. Engineering decides whether a thing is ready, safe and done. Where they disagree, a named person decides with both records open.

## 2. A ladder modelled on AI-SDLC's

The four level names are AI-SDLC's. The rules attached to them are adapted to business work, and an adopter running both needs to know the differences.

| | AI-SDLC | AI-BDLC |
|---|---|---|
| Scope of trust | Per agent | Per seat and per kind of task |
| Level 2 | Pre-approval only for security-critical changes (autonomy §2.3) | Pre-approval for anything that leaves the business |
| Promotion floor | A minimum task count (the specification's example sets 20 from Level 0 to 1; the project's own policy sets 10) | Thirty reviewed pieces with a lower confidence bound on acceptance, a passed evaluation set and a shadow run. Thirty held-back cases before acting without approval |
| Demotion | Named triggers with a metric, a threshold and a window of executions (autonomy §6.1) | A fixed list with windows in days, including privacy and Compass-boundary triggers |
| Cooldown | Per trigger | Two figures: after a drop to Level 0, and after a drop of one level |
| Reversal measure | `rollback-rate` | Reversal rate |
| Approvers | Roles | Named people |

Trust does not transfer. A seat that is a Principal in code review starts as an Observer in any business category. A security or privacy incident that demotes a seat here SHOULD be mirrored by the adopter as a trigger in that seat's AI-SDLC policy, and the reverse. A change of model that returns a seat to shadow mode here SHOULD trigger AI-SDLC's evaluations for the same agent.

## 3. Two altitudes of one priority

Both frameworks rank with a product of independent factors, so that purpose and feasibility act as vetoes. They work at different altitudes. The [Business Priority Algorithm](direction.md) derives the target, divides effort among running, growing and research, and ranks across every function, including the claim engineering makes on cash and capacity. AI-SDLC's product algorithm ranks engineering work inside that allocation.

| AI-SDLC dimension | AI-BDLC dimension | Note |
|---|---|---|
| Soul alignment | Purpose fit | Zero stops the item at either level |
| Demand pressure | Value, and customer voice | |
| Market force | Market force | Count a signal at one level only |
| Execution reality | Capacity, and focus on the constraint | Zero capacity stops the item |
| Entropy tax | Entropy tax | Here it measures the load on the person who must decide |
| Human curve | Team judgment | Different bounds |
| Calibration | Calibration | Here it is kept by kind of work, never by person, and is reported without moving the score |
| | Advantage | No counterpart |

For an adopter running both:

1. A business item that needs software SHOULD enter AI-SDLC with its goal, purpose fit, contribution, deadline and attribution key attached. AI-SDLC still scores it by its own rules.
2. A market signal SHOULD be counted at one level. If the business has applied it, the adopter SHOULD NOT feed it into AI-SDLC's market force as well, since the two multiply.
3. The adopter SHOULD return to the business record what AI-SDLC produces: the estimate, status changes, realized cost and the outcome. Those close the forecast that calibration is computed from.
4. The adopter MUST NOT use an AI-SDLC priority override to advance an item the business has stopped on purpose fit, and MUST NOT use a business decision to pass an item that has failed an AI-SDLC gate.
5. Items AI-SDLC skips for a low score SHOULD be recorded on the business parked list, so the business can see what was set aside.

## 4. When they conflict

A business running both MUST arrange its decisions so that this order holds.

| Order | Rule | Held by |
|---|---|---|
| 1 | Law, regulation and safety | Counsel and the qualified person the business names |
| 2 | What the Compass says the business will not do | The owner or board |
| 3 | A gate that cannot be overridden, in either framework | The gate's owner |
| 4 | Commitments already made to clients | The client's account owner |
| 5 | The business priority list and its shares | The weekly review |
| 6 | The product ranking inside its allocation | The product owner |

Lines 3 and 4 collide most often: a date promised to a client against a gate that has not passed. The gate holds. The commitment is renegotiated by its owner, and the cause is recorded so the promise is made differently next time.

A seat that meets a conflict it cannot resolve MUST stop the affected work and hand it to its accountable person with both sides stated. A conflict that crosses the two frameworks goes to one named person with authority over both. The decision and its reason MUST be written to the business record. An unresolved conflict stops the work.

## 5. Records

1. Each framework keeps its own record under its own integrity rules. Neither is rewritten to fit the other.
2. The adopter MUST be able to join them: a shared way of naming people and seats, and one attribution key that runs from the business item through the engineering task to the outcome.
3. AI-SDLC's memory boundaries hold. A shared store does not give an engineering agent access to client data.

The kit exports the business record as an AI-SDLC audit chain (its specification §12, schemaVersion 2). The export reproduced that project's published test vectors when checked on 30 November 2026 against its commit 1b3bb0d. The check can be repeated by pointing the kit's test at that fixture. Only final outcomes are exported, because the audit format's decision field has three values.

## 6. Moving in step

An adapter in the kit ([../kit/adapters/](../kit/adapters/README.md)) carries out the file-level steps. AI-SDLC's readiness, review and scoring remain its own.

| Moment | In the business | In engineering |
|---|---|---|
| Setting up | `init` creates the business folder | AI-SDLC's own initialization, in each code repository |
| A priority needs software | A person runs `to-engineering`. The adapter writes a backlog task with the attribution key and a `bdlc` block of business context | The task enters AI-SDLC like any other. The business fields are context for a reader. They are not inputs to its algorithm and satisfy none of its gates |
| The business needs something built: a website, a back office, an internal tool | The same command with a definition: its kind, who uses it, what it must do and the classes of data it holds. The kit adds the approved Compass, voice, value proposition and data rules. The adapter writes what it must do as acceptance criteria and adds the criteria that follow from those documents | The business says what is wanted and what it must fit. AI-SDLC decides how it is built, and its own gates still apply |
| Something ships | The adapter reads the task's status and records it with `from-engineering` under the same key | The pipeline closes the task |
| Trust changes | A demotion for a security or privacy incident | Mirrored by the adopter (§2) |
| The two disagree | The one named decider, with both records open (§4) | |
| Audit | `audit-export` writes the business record as an AI-SDLC audit chain | One verifier reads both |

Three things have no home on the AI-SDLC side today and would need a proposal there: a deadline its algorithm consumes, a budget per task, and an attribution key in its cost ledger.

## 7. Where the two do not yet line up

| AI-SDLC has | AI-BDLC |
|---|---|
| A reconciliation loop that enforces declared state | Not specified. The weekly review is the business-level loop |
| Adapter contracts for trackers, source control and CI | An adapter for AI-SDLC tasks and a policy export. Connections to accounting, client and communication systems are the adopter's |
| A tier of reviewer independence that can be re-derived | Not specified |
| A reference implementation in daily use on its own development | A reference kit going into use at the author's own firm. AI-SDLC's is far more mature |

AI-BDLC covers ground AI-SDLC leaves out by design: the economics of the whole business, duties to people, roles outside engineering, and direction from the year to the week.

## 8. What each could take from the other

Offered as proposals for the receiving project's own process, to be brought with evidence from use.

For AI-SDLC to consider:

1. **Trust per kind of task.** An agent could be a Principal at documentation and a Junior at migrations.
2. **Evaluation and shadow evidence for promotion**, joined to its agent evaluations (RFC-0055, under review there).
3. **A counter-measure for every metric a pipeline optimizes.**
4. **Reversibility and reach as routing inputs.**
5. **A visible parked list**, with a date to look again.

For AI-BDLC to take: a reconciliation loop, a reviewer-independence tier, and the discipline of running the framework on its own development.
