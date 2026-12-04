# RFC-0027: The AI-native business functions: knowledge, relationships, and work

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-03
- **Affects:** spec/spec.md §3, §5, §6.3, §8.1, §9.1, §9.3, §9.4, §10.1 R-CTX-5, §12 R-PPL-3, §13 R-INT-3; spec/direction.md §4, §6 R-DIR-6, §7; spec/glossary.md; kit/schemas/boundaries.schema.json, actions.schema.json, record-types.json; new kit/schemas/work-item.schema.json and relationship-ref.schema.json; kit/core/gate.py, checks.py, adoption.py, inventory.py; kit/domains/common.json; conformance/requirements.json
- **Answers:** the gap R-CTX-5 opens and leaves open. It names "a knowledge store, a system for contacts, a tracker for work" as homes outside the folder and says nothing of what each must do or how they join
- **Extends:** RFC-0002 (systems of record), RFC-0016 (data model hygiene), RFC-0017 (the knowledge store and retrieval). Defers to draft RFC-0023 (knowledge items), RFC-0024 (decision records), RFC-0025 (the blocker sweep) and RFC-0020 (prepare to submit). Related: issue #1 (a coordinating seat)

## Problem

The folder governs how a business decides: its Compass, priority list, roles, seats, evaluations, boundaries and record (§3). It is deliberately not where the business keeps what it knows, whom it deals with, or the work in progress. R-CTX-5 lets a business name those homes and requires every seat to be told where each kind of thing goes. It does not say what a home must do to be safe for seats to work in, or how the three homes refer to one another.

A live adopter, a small owner-led services firm before its first revenue, showed what happens in that gap. The firm had a governed folder, a knowledge store and a contact store in design. Its work lived in five unjoined lists: a build backlog, a coordinating agent's ledger of requests in chat, a hand-kept file of things only a person could do, a decision catalogue, and the framework's own issue tracker. Four failures followed.

**Example 1 (no joined id).** A request raised in chat became a backlog task, then a code change, then a decision, then a knowledge entry. Each step had its own identifier. No step pointed back, and two numbering schemes produced the same short number for different things, so "number 12" meant two items in one conversation.

**Example 2 (no delivery home).** The contact store's opportunity record ended at a stage called won. Nothing held the engagement that followed: its plan, its milestones, which tasks would go to agents, to the firm's people and to the client's people, or the link from a milestone to the invoice raised against it.

**Example 3 (status by hand).** The coordinating agent's ledger was seeded once and froze within days, because nobody typed updates into it. The work itself (merged changes, answered decisions, replies in threads) carried the status, and nothing read it.

**Example 4 (agent work invisible).** Backlog tasks and ledger entries named human owners only. Most of the work was done by agent seats at a person's direction, and the tracker credited it to whoever opened the session. The trust a seat earns per kind of task (§8.4) had no link to the work items it completed.

### Why general-purpose tools do not settle it

Project and portfolio standards describe initiation, planning, control and benefits with human roles throughout (International Organization for Standardization [ISO], 2020, 2022; Project Management Institute [PMI], 2021). Customer relationship management is framed as a cross-functional process that integrates strategy, channels, information and measurement (Payne & Frow, 2005). Knowledge management treats the creation, storage, transfer and application of knowledge as organizational processes supported by systems (Nonaka, 1994; Alavi & Leidner, 2001). None of these bodies of practice models an assignee that is an agent seat with a level per kind of task, a status that is derived from evidence and confirmed under a gate, or a rule that an agent may prepare a commitment and never make one. Those three properties are what this framework adds, and they are where general tools fall short.

### Failure modes

**Table 1.** Failure modes of ungoverned business functions

| Failure | Mechanism | Consequence |
|---|---|---|
| Parallel lists | Each system grows its own list of work with its own shape | The portfolio view is assembled by hand and is stale on arrival |
| Identifier collision | Local numbering in several systems, no canonical id | Provenance is lost at every hop; people misread which item is meant |
| Copied fields | A contact's details or an invoice amount is copied into a work item | Two versions of the truth; erasure reaches one copy and misses the other (R-REC-7) |
| Reported status | Status is typed by people who gain little from typing it | Status lags reality; the people who benefit are not the people who do the work (Grudin, 1988) |
| Invisible seats | Trackers model human assignees only | A seat's outcomes earn it nothing; or it is promoted without counted evidence |
| Commitment drift | A seat states a date, price or assignment while drafting | The business is bound by something no person agreed to (§8.1) |
| Capacity as surveillance | Availability data is reused to compare or pay people | Honest reporting stops; R-PPL-3 is breached (Ball, 2010; Kellogg et al., 2020) |
| Overcommitment | Work is accepted with no capacity check | Queues and waiting time grow sharply near full load (Kingman, 1961) |

### Definitions

- **Business function.** One of three homes outside the folder that R-CTX-5 names: knowledge, relationships and work. A function is defined by what it holds and the duties it meets, whatever product implements it.
- **System of record.** The one place whose value for a field wins any disagreement with another place. Everything else that shows the field is derived from it and can be rebuilt (Kleppmann, 2017).
- **Knowledge item.** As defined in draft RFC-0023: a unit of working knowledge with authority, scope, an observed date and typed relations.
- **Relationship record.** A record of an organization, a contact (a person outside the business) or an opportunity (a possible piece of business with declared stages).
- **Work item.** As in the glossary, any unit of work that can be ranked, here given one model with a declared kind (R-WRK-1).
- **Engagement.** A work item of kind `engagement`: the delivery of something sold, opened from a won opportunity or by a person's decision, which holds the plan, the milestones and the lattice for that delivery.
- **Milestone.** A work item of kind `milestone`: a dated point in an engagement or project with a stated acceptance condition, against which an invoice may be raised in the accounting system.
- **Lattice.** The assignment of an engagement's items to agent seats, to the business's own people, and to the client's people, declared with the engagement.
- **Assignee.** The owner of a work item: a listed person, or a seat acting in one kind of task with a named accountable person (R-ROL-1).
- **Coordinating seat.** A seat whose kinds of task are planning, updating and unblocking work across roles and functions (issue #1). It holds no level it has not earned in each of those kinds.
- **Canonical id.** The one global identifier of an item, in the form RFC-0016 gives (`<folder>:<kind>:<local id>`), never reused and carrying no meaning a person must keep current.
- **Alias.** An identifier the same item carries in another system (a chat thread, a code repository, a decision catalogue), recorded against the canonical id.
- **Evidence event.** A fact recorded by a system of record that bears on a work item's state: a merged change, an answered decision, a knowledge item written, an invoice paid, a person's reply in a thread.
- **Valid time and record time.** When a fact holds in the world, and when the business recorded it. A store that keeps both is bitemporal (Snodgrass, 1999).
- **Commitment.** A statement that binds the business or a person to a date, price, scope, assignment or submission. §8.1 already bars every level from making one on behalf of the business.
- **Capacity declaration.** A person's own statement of the hours they commit to work in a period, split into billable and non-billable, and of when they are available.
- **Strategy surface.** A view that renders goals, the priority list and work items together, generated from the systems of record and holding no data of its own.
- **Board.** An optional view of work items arranged by state. Like the strategy surface, it is derived.

### Grounding

**Separate functions, joined by reference.** The relational model stores each fact once and refers to it by key, so that an update cannot leave copies in disagreement (Codd, 1970). Domain-driven design draws a boundary around each model and makes the translation between bounded contexts explicit (Evans, 2003). Data-intensive systems separate systems of record from derived data, so that indexes, caches and views can be dropped and rebuilt (Kleppmann, 2017). Together these give the shape proposed here: three functions, each a system of record for its own fields, joined by identifiers, with every view derived. Opaque, stable identifiers that carry no meaning are a mature practice (Davis et al., 2024).

**Time and provenance.** Bitemporal stores separate valid time from record time, which answers both "what was true on that date" and "what did we believe on that date" (Snodgrass, 1999). The W3C PROV family relates entities, the activities that generated them and the agents they are attributed to, including revision (Moreau & Missier, 2013; Lebo et al., 2013). A seat's write stamped with the seat, the accountable person and the trigger is a PROV attribution and association recorded by the implementation.

**Coordination and status.** Coordination is the management of dependencies between activities (Malone & Crowston, 1994). A work function that records `depends_on` and `blocks` relations and an owner for each item makes those dependencies inspectable. Awareness in shared work arises most reliably from the work itself, without separate reports (Dourish & Bellotti, 1992). Groupware fails when the people who must do extra work are not the people who benefit from it (Grudin, 1988), which is the mechanism behind Example 3. Little's law relates the average number of items in progress to throughput and the average time in the system (Little, 1961). With state changes taken from evidence events, time in each state is measured from the work and can be checked against that relation. Product development flow treats queues and cost of delay as the main economic levers on work in progress (Reinertsen, 2009).

**Capacity.** In a single-server queue under heavy traffic, mean waiting time grows in proportion to ρ/(1 − ρ), where ρ is utilization (Kingman, 1961). A person or team committed near 100 percent will see waiting time rise steeply on every new item. This is the queueing reason for a capacity check before new work is accepted and for a ceiling on commitment below full load.

**Commitments and conversation.** The language/action perspective treats work as a network of conversations in which people make requests and promises, and the "conversation for action" as the unit of coordination (Winograd & Flores, 1986; Winograd, 1987). A commitment is an act a person performs in that conversation. A coordinating seat can carry the conversation, gather what is offered and record it. The act of committing stays with a person. Models of automation separate information acquisition, information analysis, decision selection and action implementation, and recommend different levels of automation for each (Parasuraman et al., 2000). This RFC automates acquisition and analysis fully, lets a seat propose a decision, and keeps commitment with a person. Automation that leaves a person only the rare, hard decision without context degrades that person's ability to make it (Bainbridge, 1983), which is why the last click shows the exact content (R-AUT-7).

**Agents as assignees.** Task allocation among autonomous agents has a long history, from announcement and bidding in the contract net protocol (Smith, 1980) onward. Here allocation is decided by people, through the lattice and the priority list, and the agent's standing comes from its level in the kind of task. Each seat reaches only the functions its catalogue names, which is the principle of least privilege (Saltzer & Schroeder, 1975).

**Capacity data and people.** Measures used to allocate rewards or sanctions tend to be distorted by the people measured, and to distort the process they measure (Campbell, 1979). Workplace monitoring and algorithmic control change behaviour and are contested (Ball, 2010; Kellogg et al., 2020). Data protection law holds personal data to the purpose it was collected for and to what that purpose needs, and requires protection by design (Regulation (EU) 2016/679, 2016, Articles 5 and 25). A capacity declaration is therefore collected for one purpose, held by the person it describes, and barred from every other use.

**The portfolio review.** Retrospectives structure a team's review as setting the stage, gathering data, generating insights, deciding what to do, and closing (Derby & Larsen, 2006). Run over a portfolio with data drawn from evidence events, the same structure keeps the weekly review (R-PRI-7) on what moved, what stalled and what to change, and away from blame.

## Proposal

MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119 and RFC 8174 (Bradner, 1997; Leiba, 2017). Identifiers are provisional. Kind T is tested and kind A is attested, as in spec §1.2.

### A. Requirements common to the three functions (R-FUN)

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-FUN-1 | A business that keeps knowledge, relationships or work outside the folder MUST name, in the R-CTX-5 table of its boundaries, one system of record for each such function and the fields it is system of record for. A field MUST have exactly one system of record. | T | `validate` fails a boundaries file in which a field is claimed by two functions, or a function is named with no fields | spec §10.1, R-CTX-5; `boundaries.schema.json` `homes` |
| R-FUN-2 | Every item in a function MUST carry a canonical id in the RFC-0016 form, which MUST NOT be reused after the item is closed or erased. An item MAY carry aliases from other systems. An implementation MUST resolve an alias to its canonical id, and MUST refuse an alias already recorded against another item. | T | Fixture: an alias claimed by two items is refused; resolving any recorded alias returns one canonical id | RFC-0016 §1; `checks.py` |
| R-FUN-3 | Relationship records and work items MUST record valid time and record time separately, and a change MUST supersede the earlier version and keep it readable. Knowledge items follow draft RFC-0023. | T | Fixture: an in-place edit of a work item's due date is refused; a query as of an earlier record time returns the earlier value | spec §9; `work-item.schema.json` |
| R-FUN-4 | A reference from one function to another MUST be by canonical id. A function MUST NOT hold a copy of a field for which another function, or a system of record named under RFC-0002, is the system of record. A view that shows such a field MUST read it at the time of display. | T | `validate` fails a work item that carries a contact's name, address or telephone number, or an invoice amount | spec §9.1 R-REC-8; RFC-0002 |
| R-FUN-5 | Every item MUST carry a data class from the boundaries. Zone and inference rules (R-CTX-1, R-CTX-4) MUST apply to every read and write a seat makes in any function, and retrieval MUST filter by class before results are returned (RFC-0017 §4). | T | Fixture: a seat without the `client-confidential` class is refused a read of an engagement of that class | spec §10.1; RFC-0017 |
| R-FUN-6 | Every write a seat makes to a function MUST record the seat, its accountable person, the kind of task, and the trigger (the request, event or schedule that caused it). These fields MUST be stamped by the implementation and MUST NOT be taken from the seat. | T | Fixture: a write whose payload supplies its own `seat` or `accountable` field has those fields overwritten by the gate, and the attempt is recorded | spec §6.3 R-ROL-4; `gate.py` |
| R-FUN-7 | An action catalogue entry that writes to a function MUST name that function. The gate MUST refuse a write to a function the seat's catalogue does not name. | T | Fixture: a seat whose catalogue names only the work function is refused a write to a relationship record | spec §6.3 R-ROL-5; `actions.schema.json` `function` |
| R-FUN-8 | Personal data held in any function MUST carry a purpose and a retention date, and MUST be erasable by the person the role map names to decide, with erasure reaching every function that refers to it by id. | A | Attested by the decider, with the retention schedule recorded | spec §9.1 R-REC-7; RFC-0016 §6 |

**Rationale.**

- **R-FUN-1.** One system of record per field is the condition under which derived views can be trusted and rebuilt (Codd, 1970; Kleppmann, 2017). R-CTX-5 already names the homes; this makes the table say what each home owns.
- **R-FUN-2.** Example 1. A canonical id with recorded aliases lets a request, a task, a code change and a decision be found from one another, and lets the attribution key (§9.3) run from first signal to money received. Refusing a duplicate alias prevents the collision that produced "number 12".
- **R-FUN-3.** A due date, a stage or an owner that changes in place destroys the evidence that a promise moved. Bitemporal fields answer what was believed at the time a decision was taken (Snodgrass, 1999). Knowledge items already have this design in draft RFC-0023, and this RFC does not restate it.
- **R-FUN-4.** Copies of personal data defeat erasure (R-REC-7), and copies of money figures drift from the accounting system (RFC-0002). Reading at display time keeps every view derived.
- **R-FUN-5.** Classes travel with items so that a seat cannot reach through the work function what it could not read in the relationship function.
- **R-FUN-6.** A model's account of who it is and why it acted is not evidence (R-MET-3 applies the same rule to spend). The stamp is PROV attribution recorded by the implementation (Moreau & Missier, 2013).
- **R-FUN-7.** Least privilege at the level of the function (Saltzer & Schroeder, 1975). A planning seat has no business editing contacts.
- **R-FUN-8.** Purpose limitation and storage limitation (Regulation (EU) 2016/679, 2016, Article 5). Attested, because no tool can see whether the purpose stated is the purpose served.

### B. The knowledge function

This RFC adds no requirement family for knowledge. The entry model, trust, decay, supersede, knowledge roles and search before proposing are in draft RFC-0023; retrieval is in RFC-0017; the ontology is in RFC-0018. Two duties are added through R-FUN: knowledge items carry canonical ids and aliases (R-FUN-2), and a work item or relationship record that rests on a knowledge item cites it by id (R-FUN-4). Where draft RFC-0023 reports the dependants of a superseded item (its R-LRN-5), those dependants include work items that cite it, so that a task built on a finding that has since been replaced is flagged for review.

### C. The relationship function (R-REL)

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-REL-1 | Where a business holds personal data about people outside it, organizations, contacts and opportunities MUST be held in a store separate from the knowledge function and the folder, with its own keys and its own principals. | A | Attested by the decider, naming the store and its principals | spec §9.1 R-REC-8; spec §10.1 R-CTX-2 |
| R-REL-2 | Fields that identify a contact (name, address, telephone number, personal identifiers) MUST be marked protected. A seat MUST receive a contact's canonical id and only the protected fields its action catalogue names for the action in hand, and MUST NOT be able to search on protected fields. | T | Fixture: a seat's search by a contact's telephone number is refused; an action whose catalogue names `email` for sending receives that field and no other | spec §6.3, §10.1; `relationship-ref.schema.json` |
| R-REL-3 | An opportunity MUST move through stages the business declares. Moving an opportunity to a won or lost stage MUST be an act of a listed person. A won opportunity MUST be linkable to exactly one engagement, and the link MUST be recorded on both. | T | Fixture: a seat's move to `won` is refused; a second engagement linked to one won opportunity is refused | spec §8.1, §8.3 R-AUT-10; `work-item.schema.json` `opened_from` |
| R-REL-4 | Invoices, payments and other money records MUST NOT be held in the relationship function. They MUST be referenced from the accounting system of record by id (RFC-0002). | T | `validate` fails a relationship record carrying an amount field that is not a stated forecast | RFC-0002; spec §9.3 |
| R-REL-5 | A seat MAY propose a new relationship record or a change to one. The proposal MUST carry the source of each field (a message, a document, a person's statement) as a reference, and MUST NOT take effect until a listed person or a seat at a level that allows it in that kind of task confirms it. | T | Fixture: a Level 1 seat's new contact remains a proposal until confirmed | spec §8.1, §10.3 |

**Rationale.**

- **R-REL-1.** The specification already says a business that holds contacts keeps them "in a store built for that and gives the record a reference" (§9.1). Separate keys and principals mean a breach of the knowledge store does not expose personal data, and erasure of a contact touches one store. Attested, because separation of storage is a fact about deployment no conformance test can see (as R-CTX-2).
- **R-REL-2.** R-REC-8 refuses addresses and telephone numbers in the record by pattern; it "cannot find a name" (§9.1). Protecting identifying fields at the store and giving seats ids fills that gap at the source. A seat that sends a message needs one address for one action, not search across all contacts.
- **R-REL-3.** Winning is a business outcome with legal and money consequences; §8.1 bars every level from making a commitment on behalf of the business, and a won stage usually records one. One engagement per won opportunity is the joint that Example 2 lacked.
- **R-REL-4.** Money has one system of record, the accounting system. A forecast value on an opportunity is a stated input to the priority list (R-PRI-5) and stays allowed.
- **R-REL-5.** Seats are good at noticing a new contact or a changed role in a message thread, and poor judges of whether a person consented to be recorded. The source reference lets a person check the claim before it stands.

### D. The work function (R-WRK)

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-WRK-1 | Work MUST be held as one item model with a declared kind. The kinds MUST include at least `project`, `engagement`, `milestone`, `task`, `request`, `application`, `obligation` and `human-only`, and a business MAY add kinds. Every item MUST carry an owner, a state, a parent where it has one, a due date where it has one, and typed relations (`depends_on`, `blocks`, `follows_from`). | T | `validate` fails an item with no kind, owner or state, and a relation to an id that does not resolve | spec §3; `work-item.schema.json` |
| R-WRK-2 | The owner of a work item MAY be a listed person or a seat. A seat-owned item MUST name the kind of task, the seat's level in that kind at assignment, and the seat's accountable person. The outcome of a seat-owned item MUST be counted toward that seat's evidence in that kind of task (§8.4). | T | Fixture: a seat-owned item missing its kind of task is refused; closing it writes an outcome entry under the seat and kind | spec §6.3, §8.4, R-ROL-1; `levels.py` |
| R-WRK-3 | Every work item that is ranked MUST name the goal it serves or state that it serves none by choice (R-DIR-6), MUST carry the priority inputs known for it (§5), and if parked MUST carry its reason (R-PRI-6). An item of kind `obligation` MUST carry its due date and a reminder lead time, and MUST be scheduled ahead of ranked work (R-PRI-2). | T | Fixture: an obligation with no due date is refused; a ranked item with no goal and no stated reason is refused | spec §5; direction §6 |
| R-WRK-4 | The state of a work item MUST be derivable from evidence events by declared rules. A state set by hand MUST record who set it and why. A state change a seat proposes from evidence MUST name the event and MUST NOT take effect until a person confirms it, unless the seat's level in the `status-from-evidence` kind of task allows it. | T | Fixture: a merged change cited by a task moves it to `done` by rule; a seat's proposed change at Level 1 waits for confirmation; a hand-set state with no reason is refused | spec §8.1; `checks.py` `status_rules` |
| R-WRK-5 | An engagement MUST declare its lattice: for each item or class of items, whether it goes to a seat, to the business's people, or to the client's people. Client people MUST be named by relationship id (R-REL-2). A change to the lattice MUST be an act of a listed person. | T | Fixture: an engagement with no lattice cannot leave `draft`; a seat's change to the lattice is refused | spec §8.3 R-AUT-10 |
| R-WRK-6 | A seat MUST NOT make a commitment. It MAY prepare one (a plan, a date to a client, a statement of work, an assignment of a person, a submission) through an action that hands the exact content to a listed person, who makes the commitment from their own session. | T | Fixture: a seat's action that sets a client-facing due date is refused at every level; a prepare action yields a draft and no outbound change | spec §8.1; draft RFC-0020 R-AUT-17, R-ROL-9 |
| R-WRK-7 | Every operation on work items that a person can perform MUST be available to that person in plain language through a coordinating seat, under R-ROL-11 of draft RFC-0025. A business MAY offer a strategy surface and a board. Each MUST be derived from the work function, and an edit made through either MUST pass through the same gate, stamps and rules as any other write. | T | Fixture: a state change made on a board writes the same record entry and stamps as one made through the seat; a board holding a field absent from the work function fails `validate` | spec §13 R-INT-1; draft RFC-0025 |
| R-WRK-8 | Who may read a work item MUST be decided by its data class, and not by whether the reader is assigned to it. A business MAY declare an open class for work plans; where it does, every listed person MUST be able to query any item of that class, and a strategy surface MAY render those items as they change. | T | Fixture: a listed person not assigned to a project of the open class retrieves its plan; a project of a restricted class is refused to them | spec §10.1; `boundaries.schema.json` |
| R-WRK-9 | Capacity for a person MUST come only from that person's own capacity declaration: hours committed in a period, split into billable and non-billable, and availability. A coordinating seat MAY gather the declaration in conversation and MUST show the person what it will record before recording it. A person MUST be able to see and correct their own declaration at any time. A seat's capacity is its token budget (R-MET-1). | T | Fixture: a capacity figure for a person written by a seat without the person's confirmation is refused; the person's correction supersedes the earlier figure | spec §11 R-MET-1; spec §12 |
| R-WRK-10 | Capacity declarations MUST be used only to check whether work can be accepted and to plan it. They MUST NOT be used to rate, rank or pay a person, and no view MUST show one person's declaration or utilization beside another's, except the aggregate a capacity check needs. | A | Attested by the decider under R-PPL-3 | spec §12 R-PPL-3 |
| R-WRK-11 | Before a new engagement or project is committed, a capacity check SHOULD be run against the declarations, the lattice and the seats' budgets, and its result recorded with the commitment. A business MAY set a ceiling on committed share; where it does, the check MUST report any person or seat it would carry over the ceiling. | T where a ceiling is set | Fixture: a commitment that takes a declared person over the stated ceiling is reported, and the report is attached to the approval | direction §4; spec §8.3 |
| R-WRK-12 | Items that are blocked, past due or without an evidence event for a stated period MUST be findable by rule, with the one owner who can move each, so that a blocker sweep (draft RFC-0025, R-ROL-12) can read them. | T | Fixture: a task with an unresolved `depends_on` and no event for the stated period is returned by the stale query with its owner | draft RFC-0025 |
| R-WRK-13 | The weekly review of the priority list (R-PRI-7) SHOULD include a review of the work portfolio run as a retrospective: what moved, drawn from evidence events; what stalled and on what; what was learned; and what will change. Changes agreed MUST be recorded as work items or decisions with owners. | A | Attested by the signer of the weekly review | spec §5 R-PRI-7; spec §10.3 |
| R-WRK-14 | A work item sent to engineering MUST carry its canonical id, which the engineering backlog MUST record as an alias, and results returned from engineering MUST be recorded against the same id. | T | Fixture: a `to-engineering` file without the item's canonical id is refused; `from-engineering` with an unknown id is refused | spec §13 R-INT-3; bridge §5 |

**Rationale.**

- **R-WRK-1.** Example 2 and the parallel lists of Table 1. One model with kinds lets build work, client delivery, requests raised in chat, funding applications, obligations and human-only steps be ranked on one list (§5) and swept by one rule. The relations make dependencies explicit, which is what coordination manages (Malone & Crowston, 1994). The kinds are a minimum; adopters name their own.
- **R-WRK-2.** Example 4. Seats become first-class assignees through the structures the framework already has: the seat, the kind of task and the accountable person. Counting outcomes per kind is how trust is earned (§8.4), and a tracker that does not feed it either leaves a seat at Level 0 for ever or invites promotion without evidence.
- **R-WRK-3.** The priority list and the direction layer already require goals, inputs, parked reasons and obligations first. This places those fields on the work item, so the list is read from the work and is not typed beside it.
- **R-WRK-4.** Example 3. Status that people must type goes stale because the people who type it gain least from it (Grudin, 1988); status read from the work is current (Dourish & Bellotti, 1992). Rules come first. Where a rule cannot decide, a seat proposes with the event cited and a person confirms, under the same levels as any other action. A hand-set state remains possible and carries its author.
- **R-WRK-5.** The lattice is the plan for who does what in a delivery, and it is the place where agent, staff and client effort meet. Making it explicit is what lets capacity, contribution and trust be counted for an engagement.
- **R-WRK-6.** §8.1 already bars every level from making a commitment. This applies the bar to the commitments a work function produces daily, and reuses the prepare-to-submit pattern of draft RFC-0020 so that the person sees the exact content (R-AUT-7) and clicks last (Winograd & Flores, 1986; Parasuraman et al., 2000).
- **R-WRK-7.** In a small team, conversation is where work is asked for and promised (Winograd, 1987). A coordinating seat lets people plan and update work without opening a tracker. A board and a strategy surface help people see the whole; they are views, and a write through them is a write like any other, or they become the second copy R-CTX-5 exists to stop.
- **R-WRK-8.** In small teams, open plans let anyone answer "who is on this and what is it waiting for" without asking. Access by class keeps client-confidential and money detail closed while leaving plans open.
- **R-WRK-9.** Capacity is needed and is also personal data about how a person works. Taking it only from the person's own declaration, gathered in conversation and shown back before it is kept, keeps the person in control of it. The billable split is what a services business needs for planning and pricing work, and the person declares it; nothing infers it from activity.
- **R-WRK-10.** R-PPL-3 already bars using the record to rate, rank or pay a person. Capacity data is the most tempting input for doing so, and measures used that way distort what they measure (Campbell, 1979; Kellogg et al., 2020). The bar is attested because no tool can see what a manager does with a figure.
- **R-WRK-11.** Waiting time rises steeply as utilization approaches one (Kingman, 1961), so overcommitment shows up as late delivery spread across all items, far from the item that caused it. A check before commitment is cheap. The ceiling is the business's own figure; the specification does not set one.
- **R-WRK-12.** The blocker sweep in draft RFC-0025 needs a source. This RFC supplies the query and the owner; the sweep's rules on when and whom to tell stay there.
- **R-WRK-13.** A review that asks what moved and what stalled, with data from the work, keeps attention on the system and its next change (Derby & Larsen, 2006). It is attested with the weekly signature, because the conversation cannot be tested.
- **R-WRK-14.** R-INT-3 already carries the attribution key across. Carrying the work item's id as an alias closes the loop for status (R-WRK-4) and for the attribution of cost and return (§9.3).

### E. How the functions link

```
organization (REL) ── contact (REL, protected)
      │
opportunity (REL) ──won──▶ engagement (WRK) ──▶ project (WRK) ──▶ milestones, tasks (WRK)
                                │                                       │
                                ├── lattice: seats · own people · client people (by REL id)
                                │                                       │
                                └── invoices (accounting system, by id) ◀── milestone
work item ── cites ──▶ knowledge item (KNW, RFC-0023)
work item ── cites ──▶ decision (record, RFC-0024)
```

**Figure 1.** The chain of references. Each node names its system of record. Every arrow is a canonical id; no node copies another's fields.

One attribution key runs from the first signal (an opportunity, or a request raised in chat) to money received (§9.3). The engagement joins the relationship function to the work function; the milestone joins the work function to the accounting system.

### F. Seats across the functions

A coordinating seat (issue #1) may plan, update and unblock work, read relationship records within its classes, and propose knowledge items under draft RFC-0023. The common pack SHOULD ship these kinds of task for the work function, each starting at Level 0 (R-AUT-1) with its own evaluation set:

**Table 2.** Kinds of task for the work function

| Kind of task | What the seat does | Highest action at Level 3 | What no level permits |
|---|---|---|---|
| `work-planning` | Drafts a plan for a project or engagement: milestones, tasks, relations, a proposed lattice | Writes the draft plan as items in state `draft` | Committing the plan, a date or an assignment (R-WRK-6) |
| `status-from-evidence` | Reads evidence events and moves items by rule, or proposes moves with the event cited | Applies a proposed move on an internal item | Moving a client-visible milestone to accepted |
| `engagement-setup` | Opens an engagement from a won opportunity with its links, data class and draft lattice | Creates the engagement in `draft` | Linking it to a client contact's protected fields beyond the catalogue |
| `capacity-check` | Gathers capacity declarations in conversation and runs the check of R-WRK-11 | Records a declaration the person has confirmed | Writing a figure the person has not confirmed, or showing one person's figure to another (R-WRK-10) |

Each kind's catalogue entries name the function they write to (R-FUN-7), their reach and their stakes. The blocker sweep is defined in draft RFC-0025 and is not repeated here.

## Measurement and reporting

Additions to the quality inventory (§9.4), each reported with its count *n*:

- **Coverage.** Share of open work items with an owner, a goal (or stated reason) and a data class. Share of seat-owned items that name a kind of task and an accountable person.
- **Derived status.** Share of state changes in a period taken from evidence by rule, proposed by a seat and confirmed, and set by hand. A falling share set by hand is the outcome R-WRK-4 is meant to produce.
- **Freshness.** Median time since the last evidence event for open items, by kind.
- **Linkage.** Share of aliases that resolve to one canonical id; count of refused duplicate aliases.
- **Copies.** Count of fields found outside their system of record (R-FUN-4 failures).
- **Flow.** Items in progress, throughput and time in each state, by kind and portfolio, with the Little's law identity checked over the period as a data-quality test (Little, 1961).
- **Capacity.** Share of people with a current declaration. No per-person figure is reported in the inventory.

## Alternatives considered

- **One store for all three functions.** Simpler to build. Set aside: personal data about people outside the business would share keys and principals with everything else, and erasure would reach further than it should (R-REL-1).
- **A general project tracker with no seat model.** Set aside: it fails R-WRK-2 and R-WRK-4, which are Examples 3 and 4.
- **Keep work in the governed folder.** Set aside: work changes many times a day, the folder is versioned and signed, and client detail placed in it cannot be erased from version history.
- **Leave the functions to adopters, with R-CTX-5 as the only rule.** Set aside: that is the present state, and it produced the five lists of the Problem.
- **Infer capacity from activity (time in tools, messages sent).** Set aside: it is monitoring under another name, it measures activity rather than commitment, and it would turn R-PPL-3 into a promise nobody could check.
- **Let a seat at Level 3 make routine commitments, such as an internal due date.** Set aside for commitments that bind a person or the business. An internal due date a seat proposes and a person accepts is already allowed under R-WRK-4.

## Effect on conformance

Adds R-FUN-1 to R-FUN-8, R-REL-1 to R-REL-5 and R-WRK-1 to R-WRK-14.

**Table 3.** Requirement families and adoption level

| Family | Count | Tested | Attested | Applies from |
|---|---|---|---|---|
| R-FUN | 8 | 7 | 1 | Adoption level 1, for any function named in R-CTX-5 |
| R-REL | 5 | 4 | 1 | Adoption level 2, where personal data about people outside the business is held |
| R-WRK | 14 | 12 | 2 | R-WRK-1 to R-WRK-3 and R-WRK-14 from level 1; the rest from level 2, when the first seat acts on work items |

A business in Stage 0 (R-ADO-1) MAY defer R-REL and R-WRK-5, R-WRK-9 to R-WRK-11 until it leaves the stage.

**Migration.** An adopter inventories its existing lists (backlog, ledgers, hand-kept files) under the freeze-and-inventory procedure of draft RFC-0023 (R-ADO-2), gives each item a canonical id, records its old identifier as an alias, and keeps any existing id guard running until the inventory reaches zero pending. Nothing is re-entered by hand. Items with personal data are split: the data moves to the relationship function, and the work item keeps the id.

## Effect on AI-SDLC parity

R-WRK-14 touches `spec/ai-sdlc-bridge.md` §5. AI-SDLC backlog tasks would carry the business work item's canonical id as an alias, and results returned under `from-engineering` would cite it. A matching proposal SHOULD be filed in AI-SDLC under its own process, so that its backlog schema has a field for an external canonical id. The autonomy levels of Table 2 are earned separately in each framework (bridge §2).

## Threats to validity

The categories follow Wohlin et al. (2012) and Runeson and Höst (2009).

- **Construct validity.** "Status derived from evidence" assumes the events chosen are the right signal of progress. A merged change may not mean a task is done in the sense its requester meant. The measure in R-WRK-4 counts how state changed and says nothing about whether the state was right; a sample of derived changes should be checked by people.
- **Internal validity.** The examples come from one adopter during a period in which several other changes were made at once (new seats, a new knowledge store). The failures attributed to missing joins may partly have other causes, such as the speed of the build.
- **External validity.** The adopter is small, owner-led, services-based and pre-revenue. Larger firms already run trackers and contact systems with their own controls; for them the cost of R-FUN-2 and R-FUN-4 across existing systems may be high, and the gain smaller. Product firms may need kinds this RFC does not list.
- **Conclusion validity.** No measured comparison exists. Every claim that a requirement reduces a failure is a design argument from the cited literature and one case. The measurements above are proposed so that a later RFC can test the claims with counts.
- **Reactivity.** Capacity declarations, once collected, may be shaped by what people think others will see. R-WRK-10 limits use; it cannot remove the effect, and adopters should expect declarations to drift toward what is acceptable to show (Campbell, 1979).

## Limitations

- The minimum kinds (R-WRK-1) are drawn from one services firm. They may be too many for a sole trader and too few for a manufacturer.
- Status rules are declared per business and are not portable. A rule that a merged change closes a task fits software work and fits little else.
- The capacity ceiling is left to each business. The queueing argument shows why a ceiling below full load matters; it does not give the figure.
- Client-visible status is out of scope. The data class on every item (R-FUN-5) keeps it possible, and a later RFC should define it together with the client's interface.

## Open questions

1. Should people's capacity appear in the specification at all, given R-PPL-3, or should R-WRK-9 to R-WRK-11 move to an informative guide?
2. When client-visible status is added, does it belong in the work function as a class, or in a separate interface that reads from it?
3. Is the minimum set of kinds right, and should `request` and `task` merge?
4. Should R-WRK-13 be a requirement, or guidance on how to run the weekly review?

## Evidence

From one live adopter, described generically above: five unjoined lists of work, one coordinating agent's ledger that froze after its seed, a contact store design that ended at a won stage, and repeated identifier collisions in conversation. The adopter's own designs for a knowledge store and a separate contact store already meet most of R-FUN and R-REL; R-WRK is a design not yet in use.

**What would show this was a mistake.** If, after adoption, the share of state changes set by hand does not fall, derived status is not reaching the work and R-WRK-4 adds cost without benefit. If seats rarely own items even where they do the work, the seat model in R-WRK-2 does not fit how people assign work. If adopters keep a second list beside the work function after migration, one item model does not serve them, and the kinds or the interfaces are wrong.

## Acknowledgements

The relationship and knowledge requirements draw on the knowledge store built in the AI-SDLC project, and on a design for holding contacts and opportunities that rests on it. The author contributes to AI-SDLC and took part in the research and development it grew from.

## References

Alavi, M., & Leidner, D. E. (2001). Review: Knowledge management and knowledge management systems: Conceptual foundations and research issues. *MIS Quarterly, 25*(1), 107–136. https://doi.org/10.2307/3250961

Bainbridge, L. (1983). Ironies of automation. *Automatica, 19*(6), 775–779. https://doi.org/10.1016/0005-1098(83)90046-8

Ball, K. (2010). Workplace surveillance: An overview. *Labor History, 51*(1), 87–106. https://doi.org/10.1080/00236561003654776

Bradner, S. (1997). *Key words for use in RFCs to indicate requirement levels* (RFC 2119). Internet Engineering Task Force. https://doi.org/10.17487/RFC2119

Campbell, D. T. (1979). Assessing the impact of planned social change. *Evaluation and Program Planning, 2*(1), 67–90. https://doi.org/10.1016/0149-7189(79)90048-X

Codd, E. F. (1970). A relational model of data for large shared data banks. *Communications of the ACM, 13*(6), 377–387. https://doi.org/10.1145/362384.362685

Davis, K., Peabody, B., & Leach, P. (2024). *Universally unique identifiers (UUIDs)* (RFC 9562). Internet Engineering Task Force. https://doi.org/10.17487/RFC9562

Derby, E., & Larsen, D. (2006). *Agile retrospectives: Making good teams great*. Pragmatic Bookshelf.

Dourish, P., & Bellotti, V. (1992). Awareness and coordination in shared workspaces. In *Proceedings of the 1992 ACM Conference on Computer-Supported Cooperative Work* (pp. 107–114). Association for Computing Machinery. https://doi.org/10.1145/143457.143468

Evans, E. (2003). *Domain-driven design: Tackling complexity in the heart of software*. Addison-Wesley.

Grudin, J. (1988). Why CSCW applications fail: Problems in the design and evaluation of organizational interfaces. In *Proceedings of the 1988 ACM Conference on Computer-Supported Cooperative Work* (pp. 85–93). Association for Computing Machinery. https://doi.org/10.1145/62266.62273

International Organization for Standardization. (2020). *Project, programme and portfolio management: Guidance on project management* (ISO Standard No. 21502:2020). https://www.iso.org/standard/74947.html

International Organization for Standardization. (2022). *Project, programme and portfolio management: Guidance on portfolio management* (ISO Standard No. 21504:2022). https://www.iso.org/standard/82867.html

Kellogg, K. C., Valentine, M. A., & Christin, A. (2020). Algorithms at work: The new contested terrain of control. *Academy of Management Annals, 14*(1), 366–410. https://doi.org/10.5465/annals.2018.0174

Kingman, J. F. C. (1961). The single server queue in heavy traffic. *Mathematical Proceedings of the Cambridge Philosophical Society, 57*(4), 902–904. https://doi.org/10.1017/S0305004100036094

Kleppmann, M. (2017). *Designing data-intensive applications: The big ideas behind reliable, scalable, and maintainable systems*. O'Reilly Media.

Lebo, T., Sahoo, S., & McGuinness, D. (Eds.). (2013). *PROV-O: The PROV ontology* (W3C Recommendation). World Wide Web Consortium. https://www.w3.org/TR/2013/REC-prov-o-20130430/

Leiba, B. (2017). *Ambiguity of uppercase vs lowercase in RFC 2119 key words* (RFC 8174). Internet Engineering Task Force. https://doi.org/10.17487/RFC8174

Little, J. D. C. (1961). A proof for the queuing formula: L = λW. *Operations Research, 9*(3), 383–387. https://doi.org/10.1287/opre.9.3.383

Malone, T. W., & Crowston, K. (1994). The interdisciplinary study of coordination. *ACM Computing Surveys, 26*(1), 87–119. https://doi.org/10.1145/174666.174668

Moreau, L., & Missier, P. (Eds.). (2013). *PROV-DM: The PROV data model* (W3C Recommendation). World Wide Web Consortium. https://www.w3.org/TR/2013/REC-prov-dm-20130430/

Nonaka, I. (1994). A dynamic theory of organizational knowledge creation. *Organization Science, 5*(1), 14–37. https://doi.org/10.1287/orsc.5.1.14

Parasuraman, R., Sheridan, T. B., & Wickens, C. D. (2000). A model for types and levels of human interaction with automation. *IEEE Transactions on Systems, Man, and Cybernetics, Part A: Systems and Humans, 30*(3), 286–297. https://doi.org/10.1109/3468.844354

Payne, A., & Frow, P. (2005). A strategic framework for customer relationship management. *Journal of Marketing, 69*(4), 167–176. https://doi.org/10.1509/jmkg.2005.69.4.167

Project Management Institute. (2021). *A guide to the project management body of knowledge (PMBOK guide)* (7th ed.). Project Management Institute.

Regulation (EU) 2016/679 of the European Parliament and of the Council of 27 April 2016 on the protection of natural persons with regard to the processing of personal data and on the free movement of such data (General Data Protection Regulation). (2016). *Official Journal of the European Union, L 119*, 1–88.

Reinertsen, D. G. (2009). *The principles of product development flow: Second generation lean product development*. Celeritas.

Runeson, P., & Höst, M. (2009). Guidelines for conducting and reporting case study research in software engineering. *Empirical Software Engineering, 14*(2), 131–164. https://doi.org/10.1007/s10664-008-9102-8

Saltzer, J. H., & Schroeder, M. D. (1975). The protection of information in computer systems. *Proceedings of the IEEE, 63*(9), 1278–1308. https://doi.org/10.1109/PROC.1975.9939

Smith, R. G. (1980). The contract net protocol: High-level communication and control in a distributed problem solver. *IEEE Transactions on Computers, C-29*(12), 1104–1113. https://doi.org/10.1109/TC.1980.1675516

Snodgrass, R. T. (1999). *Developing time-oriented database applications in SQL*. Morgan Kaufmann.

Winograd, T. (1987). A language/action perspective on the design of cooperative work. *Human–Computer Interaction, 3*(1), 3–30. https://doi.org/10.1207/s15327051hci0301_2

Winograd, T., & Flores, F. (1986). *Understanding computers and cognition: A new foundation for design*. Ablex.

Wohlin, C., Runeson, P., Höst, M., Ohlsson, M. C., Regnell, B., & Wesslén, A. (2012). *Experimentation in software engineering*. Springer. https://doi.org/10.1007/978-3-642-29044-2

*Note on sources:* each reference was checked on 2026-12-03 against the publisher's record (a DOI lookup or the publisher's or standards body's catalogue page). Page ranges and editions follow those records.
