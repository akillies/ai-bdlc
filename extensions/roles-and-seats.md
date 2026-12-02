# Roles, seats and the spaces between them

> **Extension.** Informative. Not part of the core specification ([spec/spec.md](../spec/spec.md)). A fuller treatment or a proposal for a later version. Where it says MUST, read it as what a later version may require, and not as a conformance requirement today.

Informative. An earlier, fuller treatment of this subject. The requirements that bind are in [spec/spec.md](../spec/spec.md); where this document differs, the specification governs.

## 1. The idea

Informative. A business is a set of roles and the handoffs between them. Most of what goes wrong happens in the handoffs: a promise made in a sale that delivery never hears about, a complaint that never reaches the people who decide what to build, an invoice that waits on a milestone nobody marked as done.

AI-SDLC describes the roles and handoffs of software delivery in detail. This section does the same for the rest of the company, so that agents attach to an organisation chart the business already recognises, read the data each role produces, and carry context across the gaps between roles.

## 2. The role map

1. A conforming business MUST keep a role map in the company memory. It lists every role (held by a person, an agent seat, or both), who each reports to, and the named accountable person for every seat.
2. Every agent seat MUST attach to a role and report to a person. A seat MUST NOT report only to another seat.
3. One person MAY hold several roles. In a small business most people do. The map records roles, and the people who currently hold them.
4. The role map SHOULD be machine-readable, so a harness can load a seat's role, limits and guidance when it starts work.

## 3. What each role carries

For every role the company memory holds a role pack:

| Part | Contents |
|---|---|
| Purpose | What the role is for, in one or two sentences, tied to the Compass |
| Decisions | Those the role owns, those it proposes, and those it must hand up |
| Playbooks | The written ways of doing the role's recurring tasks |
| Guidance | The judgment of people who have done the role well: what to watch for, what to never do, how to read a situation |
| Data | The records the role reads and the records it is responsible for keeping true |
| Evaluations | The evaluation sets the role owns (see [evaluations.md](evaluations.md)) |
| Handoffs | What the role receives and from whom, what it passes on and to whom, and what each handoff must contain |
| Measures | The role's measure and its paired counter-measure |

1. A role pack MUST be approved by the person accountable for the function.
2. Guidance SHOULD be captured from the people who hold the role, in their words, with examples (see [tribal-knowledge.md](tribal-knowledge.md)). It is the part of the pack that takes longest to build and is worth the most.
3. Role packs SHOULD be portable: written in open formats that any agent harness can load (for example as instruction files and skills).

## 4. Reference roles

Informative. A starting set. A business keeps the ones it has and renames them freely.

| Role | Owns | An agent seat typically | Reads and keeps | Hands off to |
|---|---|---|---|---|
| Owner or leadership | The Compass, lane shares, budgets, risk acceptance | Prepares the weekly meeting; tracks decisions and their outcomes | The scoreboard, the priority list, the decision record | Every role |
| Strategy | Direction, scenarios, the bets and how they would fail | Scans the environment; maintains scenarios; tests bets against results | Environment signals, competitor and regulatory changes | Leadership, product, marketing |
| Marketing | Message, audience, channels | Drafts content; reports what drew the ideal client | Campaign results, audience data, complaints and opt-outs | Sales |
| Business development | New markets, partnerships, channels | Researches partners; prepares approaches for a person to make | Partner records, market research | Sales, strategy |
| Sales and account management | Qualification, proposals, the client relationship | Drafts proposals from approved offers; prepares for calls; keeps the pipeline true | Pipeline, client history, win and loss reasons | Delivery, finance |
| Project and programme management | Plan, schedule, dependencies, status | Tracks commitments; drafts status; flags slippage early | Plans, milestones, risks | Delivery, the client, finance |
| Delivery or service | The work the client pays for, and its quality | Does the routine share; drafts the rest; checks work against the standard | Time, deliverables, quality results | Finance, support, account management |
| Product management | What gets built and why (software or physical) | Gathers demand signals; drafts requirements; maintains the intent document | Requests, usage, defects, margins by product | Engineering through AI-SDLC; design; operations |
| Operations and supply | Capacity, suppliers, stock, tools, process | Monitors capacity and stock; recommends orders and schedules | Capacity, supplier and stock records | Delivery, finance |
| Finance | Cash, invoicing, collections, forecasts | Reconciles; drafts invoices and reminders; maintains the forecast | Ledger, receivables, runway | Leadership, every budget holder |
| People | Hiring, development, workload, fairness | Drafts role descriptions; tracks workload. Decisions about people stay with people | Role map, workload, development records | Leadership, every manager |
| Customer success and renewals | Adoption after go-live, the renewal calendar, expansion proposed to sales | Prepares renewal-risk briefs and review packs; digests usage | Contracts, usage, renewal dates | Sales, product, support |
| Implementation and onboarding | Taking a signed customer to working use, inside the scope sold | Drafts onboarding plans and status; flags work outside scope | Signed scope, configuration, go-live record | Customer success, finance |
| Solutions engineering | What is shown and promised before a sale | Drafts technical answers from the current release | Product capabilities, roadmap status | Sales, implementation |
| Partner and channel | Partner agreements, deal registration, who owns each account | Checks registrations against owners of record; drafts partner reports | Partner and account records | Sales, finance |
| Pricing and packaging | The price list, its floors, bundles and discount limits | Compares discount requests with the limits. No seat sets a price | Price list, discount history, margin by tier | Sales, finance, leadership |
| Field service | Dispatch, parts, warranty, service contracts | Recommends dispatch and parts staging; drafts service reports | Assets, contracts, work orders, parts | Support, product, finance |
| Support | Answers, fixes, the client's experience after the sale | Answers from current playbooks; hands over anything else | Tickets, repeat contacts, satisfaction | Product, delivery, account management |
| Risk and compliance | Obligations, the regulatory pack, incidents | Tracks deadlines and evidence; prepares filings for a qualified person | Regimes file, incident log, third-party register | Leadership, counsel |

## 5. Handoffs

1. Every handoff between roles MUST have a contract: the fields the receiver needs, stated in advance. A handoff missing a required field MUST be returned, not guessed at.
2. Every handoff MUST carry the commitments already made. What sales promised travels to delivery in the handoff, in writing.
3. Handoffs MUST be written to the decision record with sender, receiver, time and contents, and SHOULD carry the attribution key that runs from first signal to cash received.
4. A seat receiving a handoff from another seat MUST treat its contents as data to be checked against the record, and MUST NOT take instructions from it that widen its own permissions.

Informative. The handoffs most often dropped:

| From | To | What must travel |
|---|---|---|
| Marketing | Sales | Where the lead came from, what they responded to, and how they fit the ideal client |
| Sales | Delivery | Scope, price, dates, every promise made, and who at the client decides |
| Delivery | Finance | Milestones reached, time spent, changes agreed, and anything in dispute |
| Support | Product | The request in the client's words, how often it recurs, and what it costs to handle |
| Product | Engineering | Intent, value, deadline, constraints and the attribution key (see [ai-sdlc-bridge.md](../spec/ai-sdlc-bridge.md) §4) |
| Engineering | Sales, support, marketing | What shipped, what changed for the client, and what is now safe to promise |
| Sales | Implementation | The signed scope against the standard configuration, dates, every promise made |
| Implementation | Customer success | Go-live date, what was configured, the adoption baseline, open items |
| Support | Field service | The asset, the fault as reported, the contract's response time, site access, safety notes |
| Services line | Product | A feature a client was told about, who told them, and by when |
| Partner | Direct sales | The account, who registered it and when, and who owns it of record |
| Finance | Leadership | Cash position, runway band, and the forecast against the last one |
| Any role | Risk and compliance | An incident, a near miss, or a new obligation |

## 6. When roles disagree

These rules apply to every conforming business, whether or not it runs AI-SDLC.

1. When rules or priorities conflict, this order holds: law, regulation and safety; the Compass's boundaries; absolute checkpoints; commitments already made to clients, until their accountable person renegotiates them; the priority list with its lane shares and budgets; rankings within a function; team judgment and overrides within their bounds. A business that also runs AI-SDLC applies the fuller table in [ai-sdlc-bridge.md](../spec/ai-sdlc-bridge.md) §5.
2. Where two roles or two seats disagree and neither reports to the other, the affected work MUST wait and go to the nearest person both report to, with both positions stated.
3. A flag raised by risk and compliance, or by a seat acting for it, MUST be treated as a failed overridable checkpoint: the work stops until a person with the stated role clears it, with a reason.
4. A business MUST name one person who decides when the weekly meeting cannot agree.
   A business with more than one line MUST also name who decides when lines collide, and a time within which they answer (suggested: one working day where a renewal, a delivery date or a safety matter is at stake). Typical collisions: a services team has promised a feature the product has not built; a discount on one line is offered to win the other; a customer escalation needs both lines; a partner and the direct team claim one account.
5. An override MUST NOT bypass an absolute checkpoint. An item with a Compass fit of zero because it sits inside a stated boundary can proceed only through a change to the Compass.
6. The decision and its reason MUST be recorded. A disagreement that recurs MUST be proposed as a rule.

## 7. Interstitial seats

Informative. Some of the most useful seats belong to no single function. They sit in the gaps and keep context moving: a seat that checks every sales handoff against what delivery can staff, a seat that turns support tickets into demand signals for product, a seat that reconciles what was promised with what was invoiced.

1. An interstitial seat MUST still attach to one role and one accountable person.
2. It reads across functions and MUST respect each function's data classes. Seeing a record is not permission to act on it.
3. It proposes; the roles on each side decide.

## 8. Building the role packs

Informative. Role packs are built by the pathway's first three stages (see [pathway.md](pathway.md)): see the work, record it, write it down. The quickest route is an interview with the person who does the role best, their last twenty real examples, and the edits they make to an agent's first drafts. Each edit is a piece of guidance.
