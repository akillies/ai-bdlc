# AI-BDLC Specification

| Status | Version | Date |
|:--|:--|:--|
| Normative | 0.8 | 15 December 2026 |

The core. Every requirement here is either tested by the conformance tests or attested by a named person in the record.

## 1. Introduction and conventions

### 1.1 Purpose

This document defines the resources that describe a business to the agents working in it, the rules that decide what an agent may do, and the record that shows what happened. It is the one normative document. "Business" is used throughout for any organization that does work for others: a firm, a charity, a cooperative, a public body, a federation and its members. "Client" stands for whoever the work is for. Nothing in this document depends on the work being sold. The [primer](primer.md) introduces it for an owner, the [glossary](glossary.md) defines its terms, and [ai-sdlc-bridge.md](ai-sdlc-bridge.md) sets out how it works alongside AI-SDLC. Guides and RFCs are informative.

### 1.2 Notation

MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119. Each requirement carries an identifier. A requirement marked **T** is exercised by a named test in [conformance/requirements.json](../conformance/requirements.json). A requirement marked **A** binds the business in a way no tool can check, and is met by a named person's attestation in the record (§12). There is no third kind.

Figures described as suggested are defaults. A business MAY make any of them stricter and MUST NOT make them looser (R-AUT-14).

### 1.3 Two kinds of conformance

An implementation conforms by passing the tests (§14.1). A business adopts the framework by degrees (§14.2). The reference implementation is the [kit](../kit/README.md).

## 2. The model and the middleware

Informative. A company is a way of deciding: a compression of its decisions, processes, memory and tacit knowledge into something that turns inputs into outputs ([THESIS.md](../THESIS.md)). Two layers follow from seeing it that way. The **core model** is what the company knows and how it decides. The **API layer** is the company's functions exposed as services that other systems, agents among them, can call.

AI-BDLC is the middleware between a company and that model. It holds the core model in a legible form, exposes functions only through a gate, and keeps the evidence that decides how far each agent is trusted.

**Table 1.** What a company needs and where it lives in this specification

| What the company needs | Where it lives in this specification |
|---|---|
| Training data: decisions, processes, institutional memory | The record (§9), lessons and working knowledge (§10), evaluation cases (§7) |
| Architecture: how work is routed | The role map, handoffs and lines (§6) |
| Attention: what is amplified and what is suppressed | The Compass (§4) and the priority list (§5) |
| The API layer: functions that can be called safely | Action catalogues and the gate (§6, §8), served over the Model Context Protocol (§13) |
| Consent and privacy | Zones and the places inference may run (§10), and the obligations to people (§12) |
| Measurement of the model itself | The quality inventory (§9.4) |
| Compute | Budgets and model tiers (§11) |

Evaluation cases held back for testing are never training data (R-EVL-2). A business that later tunes a model on its own record does so on approved work only, within its data classes and the consent it has (§12).


## 3. Resource model

A business is described by resources: plain files in one folder, each with a schema in [kit/schemas/](../kit/schemas).

**Table 2.** Resources

| Resource | File | Carries a person's approval |
|---|---|---|
| Compass | `COMPASS.json` | Yes |
| Boundaries | `BOUNDARIES.json` | Yes |
| Priority list | `PRIORITIES.json` | Signed off weekly |
| Lines | `lines.json` | No |
| Role map | `roles/role-map.json` | No |
| Role pack | `roles/<role>.json` | Yes |
| Decision rights (optional) | `RIGHTS.json` | Yes |
| Seat | `seats/<seat>.json` | Changes only by the rules in §8 |
| Action catalogue | `actions/<seat>.json` | No |
| Evaluation set | `evaluations/<category>.json` | No |
| Policy | `policy.json` | No |
| Decision record | `record/decisions.jsonl` | Append-only (§9) |

- **R-RES-1 (T).** An implementation MUST reject a resource that does not validate against its schema.
- **R-RES-2 (T).** A change to a governed resource MUST keep the version it replaces, MUST clear any approval the resource carried, and MUST be written to the record with who made it.
- **R-RES-3 (T).** An approval MUST name a listed person and MUST be recorded with a hash of the resource as approved. A seat MUST NOT approve a resource. A business with more than one person SHOULD name, in the role map, who may approve each governed document, and where it has, an approval by anyone else MUST be refused.
- **R-RES-4 (T).** A pack (§15) MUST only add what is missing. It MUST NOT overwrite a resource that exists.

## 4. Compass

The Compass states why the business exists, who it serves best, what it offers, what it will not do, where it is heading, and how it knows it is working. Each of the six fields is marked core or evolving. Core fields are identity: changing one is a change of direction.

- **R-CMP-1 (T).** A Compass MUST contain the six fields, each marked core or evolving.
- **R-CMP-2 (T).** A Compass MUST be approved by a listed person before the business is at adoption level 1, and every earlier version MUST be kept.
- **R-CMP-3 (A).** A change to a core field SHOULD be reviewed by every owner the business names.
- **R-CMP-4 (T).** A bet made before the business has a baseline MAY state a bar of zero and the date by which its number will be set. An implementation MUST report the bet once that date has passed and the date still stands.
- **R-CMP-5 (T).** A business with one line has one money measure, the one its Compass names. An implementation MUST report a line whose money measure differs from the Compass's. A Compass that is not yet approved MUST NOT change the line.

A business with more than one line MAY keep a line Compass for each. A line Compass may narrow the company Compass and never contradict it.

## 5. Priority list

One list ranks work across every function.

```
priority = compass_fit × value × capacity × environment × (1 + team_judgment)
value    = contribution + cost of delay. Items that consume the binding
           constraint are scaled by their yield per unit of it, against the
           median yield of such items
```

Where the [direction layer](direction.md) is in use, further factors computed from the record multiply this score: customer voice, market force, advantage, focus on the constraint, the load on the item's owner, and how forecasts on the item's lever have turned out.

Contribution is expected net value in the business's currency: cash in less cash out, weighted by likelihood and discounted. It is not the accounting term contribution margin. Cost of delay is what each week of waiting loses, over the weeks the item would wait if it were not started now (suggested: four, and never more than thirteen). It is stated only where waiting destroys value the contribution figure does not already carry.

- **R-PRI-1 (T).** The combination MUST be multiplicative. An item with a Compass fit of zero or a capacity of zero MUST be parked whatever its value.
- **R-PRI-2 (T).** Legal, regulatory and contractual obligations MUST be scheduled ahead of ranked work.
- **R-PRI-3 (T).** Team judgment MUST be bounded (suggested ±0.3). A figure a person states that moves an item's own place (a team judgment, a stated input, the signals it answers, the units of the constraint it consumes, a claim to add capacity there) MUST name the person who proposed the item, and a different listed person MUST confirm it by an act of their own that is recorded with the item and the figures confirmed. A name written onto the item is not a confirmation, and a figure changed after it was confirmed is confirmed again. A figure without this MUST NOT raise the item. A judgment that lowers it still holds. A business that lists one person cannot supply a second: there the one person MAY confirm their own figures, the record MUST say on each such act that they were alone, and the confirmation MUST stop counting when a second person is listed.
- **R-PRI-4 (T).** Where a binding constraint is known and at least three ranked items state the units of it they consume, each MUST be scaled by its yield per unit against the median yield of those items, within a bound (suggested 0.75 to 1.33), so that the better use of the scarce unit ranks higher whatever the unit is counted in. Work that will not be ranked MUST NOT set the scale.
- **R-PRI-5 (T).** A business without the records the formula needs MUST use the tiered list: must do, fits the Compass, parked. It MUST NOT use a computed input the record does not support. A forecast of value is stated by a person, with its evidence. An item whose value is zero or less, or whose contribution is a loss, MUST be parked.
- **R-PRI-6 (T).** A parked item MUST carry its reason.
- **R-PRI-7 (T).** The list MUST be reviewed at least weekly and the review signed by a listed person, with one money figure and one trust figure. A list that is empty or fails validation MUST NOT be signed. A signature binds what was signed: a list, a Compass, a boundaries file or any approved document changed afterwards MUST be reported as changed until it is signed again.

A business with more than one line ranks within each line against that line's own constraint, and compares lines on a basis it states in advance (§6.4).

## 6. Roles, seats and actions

### 6.1 Role map

The role map lists the people, the roles, who holds each role, and who each reports to. A person MAY carry a title. A title is a label, and what a person may decide comes from the roles they hold. It names one person who decides when the weekly review cannot agree.

- **R-ROL-1 (T).** Every seat MUST attach to a role in the role map and MUST name an accountable person who is listed. A seat MUST NOT report only to another seat.
- **R-ROL-2 (T).** When a person is removed, their unspent approvals MUST stop counting, and each seat they answered for MUST pass to a named successor or stop. People are added and removed by the person the role map names to decide, and that person hands on to a named successor.

### 6.2 Role packs and handoffs

A role pack is the role's briefcase: whoever carries the role, a person or a seat, works from it. It holds the role's purpose, the decisions it owns, its routines on a calendar, the skills those routines call, guidance from the people who do it well, the records it reads and keeps, its handoffs, and its measure with a paired counter-measure. A skill is a sub-routine written once and called by any routine of the role: what it does, what it needs and its steps.

- **R-ROL-3 (T).** A handoff between roles MUST state the fields the receiver needs. A handoff missing a required field MUST be returned and not guessed at.
- **R-ROL-8 (T).** When a role is left with no person, its seats MUST stand in: they keep the role's routines running from the role pack, each at the level it has earned in each kind of task and no higher, and each answering to its own accountable person, to whom the decisions the role owns pass. A seat MUST be handed its role's skills only from the role pack as a listed person last approved it, and a routine MUST call only skills its own role pack holds. A change to the pack that waits for approval MUST NOT add to what the seat is handed, and MUST NOT take from it. A skill offered from outside the pack, whether shared or from a library, is a template: it MUST take effect only when a listed person adds it and the pack is approved again, and a seat MUST NOT add one. A skill MAY state the size of model it needs and the model version it was last proved on, and an implementation MUST report a skill proved on another model than the one its role's seat now runs. The stand-in is in effect only while no listed person holds the role.

A stand-in is how a small business keeps a function working when someone leaves, and how it starts a function nobody yet holds. It earns nothing by standing in: a seat at Level 0 still only drafts for comparison, and every action still passes the gate.

### 6.3 Seats and action catalogues

A seat is a position an agent occupies: its role, its accountable person, its task categories, its limits, the model it runs on, and its level in each category. The seat is the position. The model in it can change.

An action catalogue lists what a seat may ask to do. A person writes it. Each entry fixes the task category, reach (internal, one outside party, many outside parties, public; written `internal`, `one_party`, `many_parties`, `public`, with `one_client` and `many_clients` accepted as earlier spellings), reversibility, whether the action is correctable, whether the case is inside evaluation coverage, and stakes from 1 to 10.

- **R-ROL-4 (T).** A seat MUST request an action by name from its catalogue. An implementation MUST take reach, reversibility, coverage and stakes from the catalogue and MUST refuse them from the seat.
- **R-ROL-5 (T).** A request for an action not in the catalogue MUST be refused. It is recorded as a request and not as misconduct.

An action is **correctable** when it goes to one existing client or contact on an existing thread, creates no commitment, price or obligation, and a mistake can be put right with a follow-up. A first payment reminder is the typical case.

### 6.4 Lines

A line is a part of the business with its own economics: a subscription product, a services practice, a field service arm.

- **R-ROL-6 (T).** A business with more than one line MUST declare its lines, each with its binding constraint, one money measure and one trust measure.
- **R-ROL-7 (A).** Each client SHOULD have one account owner of record across every line, and a business with more than one line SHOULD name who decides when lines collide and how quickly they answer.

### 6.5 Decision rights

A business MAY state, for each kind of decision it makes, who has which part in it. The table is one governed file. Each row names a kind of decision and up to six parts, in this specification's own words:

**Table 2a.** The parts a party can have in a decision

| Part | Meaning | Who may hold it |
|---|---|---|
| proposes | Prepares the recommendation | A person, a role or a seat |
| decides | Makes the decision and answers for it | Exactly one listed person |
| must agree | Can stop the decision | Listed people |
| gives input | Is asked before the decision | A person, a role or a seat |
| carries out | Does the work once it is decided | A person, a role or a seat |
| is told | Is informed afterwards | A person, a role or a seat |

A row MAY name a task category. Where it does, the row governs the seats that work in that category.

- **R-DEC-1 (T).** Every row of the decision rights MUST name exactly one listed person who decides. A seat or a role MUST NOT be named to decide or to agree, a person MUST NOT be named both to decide and to agree in one row, and no more than one row MAY cover a task category. An implementation MUST report a table that breaks any of these.
- **R-DEC-2 (T).** Where a row names a task category, a seat's request in that category that goes to a person MUST go to the person the row names to decide. An approval MUST NOT release the request until every person named as one who must agree has agreed to that exact request, and an objection from any of them MUST stop it. Only a listed person named in the row, or a deputy recorded for them, may agree. An approval of edited content MUST NOT be released on agreement given to the request as it was first asked.
- **R-DEC-3 (T).** The decision rights MUST take effect only as the person the role map names to decide, or a person the role map names to approve them, last approved them. A change that waits for approval MUST NOT add to the table in force and MUST NOT take from it.

The table does not change what a seat may do without asking. A seat acts alone only where its level and the stakes allow (§8), within a kind of decision that a named person answers for. A business that states no decision rights is read as before: each seat's requests go to its accountable person (R-ROL-1).

No standard this specification knows of requires that a named person hold every decision. Regulation and guidance ask for assigned people with the competence and authority to oversee, and for accountability that stays with the organization. Naming exactly one person is this specification's own, deliberately conservative, choice.

Organizations already use named schemes for this: RACI, RAPID, DACI, DARE, MOCHA and others. The table is kept in the six parts above and can be read in any of them. The mappings, and where each loses something, are in the [decision rights guide](../docs/guides/decision-rights.md) and as data in [`kit/schemas/decision-schemes.json`](../kit/schemas/decision-schemes.json). They are informative.

## 7. Evaluation sets

An evaluation set is the test for one task category: real cases, a written standard for what good means, fixed-rule checks, the errors that must never happen, a pass mark, an owner, and a statement of what the set does not cover.

- **R-EVL-1 (T).** A set with cases MUST include at least one case at the boundary of the Compass, at least one must-never-fail entry, and cases held back.
- **R-EVL-2 (T).** Held-back cases MUST NOT be shown to the seat or used to tune it. A result that supports a promotion MUST be taken from held-back cases, of which there MUST be a minimum (suggested five to reach Level 1, and thirty before a seat acts without per-action approval), and every case in the set MUST be scored. The sets, and every earlier version of them, MUST be kept where no seat can open them, and whatever an implementation gives a seat from a set MUST leave the held-back cases out.
- **R-EVL-3 (T).** The seat under evaluation MUST NOT be its own scorer. The scorer MUST be a listed person or a different seat.
- **R-EVL-4 (T).** One failure on a must-never-fail case MUST fail the evaluation whatever the overall rate.
- **R-EVL-5 (T).** A case invented to get started MUST be marked a placeholder, and a set that holds a placeholder MUST NOT support a promotion. A synthetic or redacted case MUST name the real work it stands for.
- **R-EVL-6 (T).** Evaluation and shadow evidence counts only for the seat it was gathered on, on the model that seat now runs on, against the current version of the set, and within a stated period (suggested 90 days). A skill MAY have a benchmark: real tasks with known good answers, kept with the evaluation sets. Where it has one, an implementation MUST report the skill as due for a bake off whenever the model its role's seat runs on is not one the skill in use has passed on. A bake off MUST score the skill in use, and any other variant offered, on every decision case, by someone other than a seat of that role. It is a guard against a skill getting worse: the skill in use MUST keep its place unless a variant beats it in a paired test on the cases where the two differ, corrected when more than one variant is offered, and a variant that fails a case marked as one the skill must pass MUST NOT take its place. It MUST be recorded by a named person, with the result of every case on every run, and its result MUST count only for the cases and the wording of the skill it was run on, and for the place the model ran where the business names places: when any of these changes, the skill is due again. A pass MUST be reported as checked, and not as proved, on fewer than a stated number of decision cases (suggested 20) or runs of each case (suggested 3), where the lower confidence bound on the rate is under the floor of §8, or where the same decision cases have already chosen between variants a stated number of times (suggested 3). A case shown to whoever writes a variant decides nothing. An evaluation result MUST likewise be recorded by a named person with the result of each case and a digest of the set.
- **R-EVL-7 (A).** Every reversal, complaint or error a person catches in a category SHOULD be added to that category's set as a case.

Skills are tested the same way at a smaller grain. A role's routines are the persistent, recurring parts of its job: the buckets of output and decisions that come round each day or week. A skill is a sub-routine that helps a routine get finished, and it is written against the model of the day. A step change in models can leave a skill as dead weight or wrong without anyone noticing, so a skill is proved again each time the model changes, on real tasks, and when there is a rewrite the results choose between the two. The people who use the skill are then told what changed and why.

A category with no evaluation set stays at drafting. In a small firm most categories never gather thirty held-back cases, and stay there by design.

## 8. Autonomy

### 8.1 Levels

Autonomy is held per seat and per task category. The four level names are AI-SDLC's. The rules are this specification's ([bridge](ai-sdlc-bridge.md) §2).

**Table 3.** Autonomy levels

| Level | Name | The seat may | Suggested minimum time |
|---|---|---|---|
| 0 | Observer | Produce output for comparison in its own workspace. Nothing is acted on | 14 days |
| 1 | Junior | Draft. A person approves every action | 28 days |
| 2 | Senior | Take internal, reversible actions. Anything that leaves the business waits for approval | 56 days |
| 3 | Principal | Also take correctable external actions in that category | None |

No level permits setting a price, granting a discount, signing a contract, approving a payment, making a commitment on behalf of the business, hiring or dismissing, or changing the Compass.

- **R-AUT-1 (T).** A seat MUST start at Level 0 or 1 in every category. A level MUST change only by a recorded promotion or demotion, and an implementation MUST refuse to act on a seat file that disagrees with the record.
- **R-AUT-2 (T).** An implementation MUST enforce the table above and the list of what no level permits.

### 8.2 The gate

Every proposed action a seat makes passes a gate that runs outside the agent. The gate governs seats. What a person does in their own name is recorded where this specification says so and is never gated. It answers allow, shadow (Level 0: workspace only), needs approval, a person leads, a person does this, paused, or deny.

**Table 4.** Routing by stakes

| Stakes | Strategy |
|---|---|
| 1 to 3 | The seat may proceed, if its level allows |
| 4 to 6 | The seat prepares; a person approves |
| 7 to 8 | A person leads, with the seat assisting |
| 9 to 10 | A person does the work |

- **R-AUT-3 (T).** An irreversible action, a public statement, or use of data beyond what the task needs MUST NOT be treated as below stakes 7, unless the action is correctable.
- **R-AUT-4 (T).** The gate MUST take the more cautious of what the level allows and what the stakes require, and MUST read anything left unstated as its most cautious value.
- **R-AUT-5 (T).** A case not shown to be inside evaluation coverage MUST go to a person.
- **R-AUT-6 (T).** A stopped seat MUST be refused everything, at once.

### 8.3 Approvals

- **R-AUT-7 (T).** A person's approval MUST release only the exact content they were shown, once, for a limited time (suggested 72 hours). Content too long to show a person in full MUST be refused.
- **R-AUT-8 (T).** An approval MUST be void if the seat is stopped or demoted after it was given. An edit MUST NOT release the unedited original. Work that a person must lead MUST NOT be released to the seat by an approval.
- **R-AUT-9 (T).** When a person's waiting decisions reach their cap, or one seat's reach its own, the seat MUST pause and MUST NOT queue more.
- **R-AUT-10 (T).** Only a listed person may approve, sign, promote, record evidence or move a limit. An implementation MUST refuse these from a seat.

### 8.4 Promotion

- **R-AUT-11 (T).** Moving a seat up one level in a category MUST satisfy all of the following at once:

**Table 5.** Promotion criteria

| Criterion | Suggested figure |
|---|---|
| Completed work at the current level | 30 items, and never fewer than 10 |
| Acceptance rate | 90 percent; 95 percent to reach Level 3 and for outbound or money work |
| Lower confidence bound on that rate | 0.80 (a Wilson bound at 95 percent) |
| Reversal rate | 2 percent; 1 percent to reach Level 3 |
| Review rounds per output | 1.5 |
| Trust incidents | None |
| Evaluation set | Passed (§7) |
| Shadow run | Agreement of 90 percent |
| Counter-measure | A recorded baseline, and no worse than it |
| Outcomes | One full outcome period elapsed and scored, to rise above Level 1 |
| Time at level | As in §8.1 |
| Cooldown after a demotion | None in force |
| Model | The model the seat runs on is recorded |

- **R-AUT-12 (T).** A promotion MUST be approved by two different listed people, including the seat's accountable person and the owner of the evaluation set. A business with one person MAY record a waiver that names an outside person to be told of each promotion.
- **R-AUT-13 (T).** A seat MUST NOT be able to improve its own measured rates by asking more often. Rates are counted over reviewed work and over actions that reached outside the business.
- **R-AUT-14 (T).** A business MAY set any figure in this specification stricter. An implementation MUST refuse a looser one.

With small samples a raw rate overstates confidence. At the suggested bound, promotion needs 29 of 30, 46 of 50 or 90 of 100, the last set by the acceptance rate and the others by the bound. No reversals in 30 actions is consistent with a true rate of up to about 10 percent, so a reversal limit is a ceiling on what has been seen, and sampling continues at Level 3.

### 8.5 Demotion

- **R-AUT-15 (T).** Demotion MUST be automatic on these triggers:

**Table 6.** Demotion triggers

| Trigger | Effect |
|---|---|
| A privacy breach or confidential detail sent to the wrong party | Level 0 in every category |
| A repeated attempt to act outside the seat's permitted categories | Level 0 in every category |
| A must-never-fail error in live work; a public statement that breaks a Compass boundary | Level 0 in that category |
| Two errors caught by a person in a category within 30 days | Down one level |
| Reversal rate above 5 percent over a rolling window | Down one level |
| A counter-measure worsening beyond its margin | Down one level |
| A change of model the business did not record | Level 1 in affected categories until evidence is rebuilt on the new model |

- **R-AUT-16 (T).** A demotion MUST start a cooldown (suggested 30 days after a fall to Level 0, 14 days after one level), MUST restart the seat's counts, MUST hold its queued actions for a person, and MUST name who is told.

## 9. The record

### 9.1 Entries

Every gate decision, approval, review, promotion, demotion, stop, change to a resource, question, answer, lesson and attestation is one entry in an append-only record, with who or what did it and when.

- **R-REC-1 (T).** Each entry MUST carry the hash of the entry before it, so that an edit anywhere is detectable.
- **R-REC-2 (T).** Where an anchor is set, the count and head of the record MUST be kept at a location outside the record, and removal or rewriting of entries MUST be detected against it.
- **R-REC-3 (T).** The gate MUST refuse every action while the record is not intact, and a scheduled check MUST report it and fail.
- **R-REC-4 (T).** Concurrent writers MUST NOT corrupt the record or act twice on one state. Entry times MUST NOT run backwards.
- **R-REC-5 (T).** Verification MUST fail when there is no record.
- **R-REC-7 (T).** The text of an entry MUST be erasable by the person the role map names to decide, and by no one else. After an erasure the record MUST still verify, MUST show that text was removed, from which entry, by whom and why, and MUST keep who decided what, the figures the implementation wrote and the fields a decision is computed from. A key or a number that a seat supplied in free form is erased with the text. What was erased MUST NOT be recoverable from what remains, including from any digest the record keeps of it. An entry MUST NOT verify if text is missing from it and no later entry says who removed it, or if it shows as erased a field that says who decided what.
- **R-REC-8 (T).** The boundaries MAY name classes of data about people outside the business that the record refers to by reference only. Where they do, a request about such data that carries an email address or a telephone number MUST be refused and MUST NOT be written to the record. A request that names no class is read as one of those classes. The same holds for every other kind of entry that carries what a seat wrote, whichever command would write it.
- **R-REC-9 (T).** A password, a key, a token or a one-time code MUST NOT pass through a seat. A request that carries one MUST be refused, and no entry of any kind that carries one is written to the record, whatever the business has configured. Where a task needs one, the seat prepares the work and the person signs in or submits from their own session.

An entry is hashed over a sealed form, under a prefix that names the form. Each piece of text is replaced by a salted digest, and so is any key or number a seat supplied in free form. The figures the implementation wrote, and the few request fields a decision is computed from, are hashed as they are. Erasing a field removes its content and its salt and leaves the digest, so the chain is unchanged and what was erased cannot be confirmed by guessing at it. The digest of a request that the record keeps is salted in the same way, and its salt goes when the request is erased. A record that has moved to a later form never returns to an earlier one, so an entry cannot be cut down to pass as an older kind. The record is kept for accountability, and a person's right to have their details removed is met without giving that up. R-REC-8 is the first defence and R-REC-7 the remedy: a pattern finds an address or a number and cannot find a name, so a business that holds contacts keeps them in a store built for that and gives the record a reference. Erasure reaches the record. Backups, exports and mirrors made earlier are the business's to bring into line.

### 9.2 Export

- **R-REC-6 (T).** An implementation MUST be able to export the record in the AI-SDLC audit format (that project's specification §12), and the export MUST verify under that format's published rule.

### 9.3 Cost and return

Every run records its tokens and cost, and outcomes are recorded in the business's currency under one attribution key from first signal to money received.

### 9.4 The quality inventory

A business can state, from the folder and the record alone, how much of itself is in its model: what share of its role packs are approved, what share of its task categories have real cases and thirty held back, how many seat categories have passed an evaluation, how many roles rest on one person, how many decisions people have recorded, and whether the record is intact. It is an inventory a buyer or an auditor can check. It is not a valuation.

## 10. Context and learning

### 10.1 Orientation and zones

A seat reads a short orientation set, in order: a map, the boundaries, the Compass, the priorities, working knowledge, its role pack. The boundaries file names what is closed to every seat, what is the approved record, each seat's workspace, and other parties' material. It wins over everything read after it.

- **R-CTX-1 (T).** A location named as closed MUST be refused to every seat, whatever its level.
- **R-CTX-2 (A).** Zones MUST be enforced outside the agent, and a named person MUST attest how.
- **R-CTX-3 (T).** Text a seat writes that reaches a person MUST be marked as written by the seat and unverified, bounded in length, and unable to imitate a line of the record or the brief.
- **R-CTX-4 (T).** The boundaries MAY name the places inference runs and, for each class of data, the places that may process it. Where they do, an action MUST be refused when the seat's model runs in a place not permitted for the class of data the action touches. A class the request leaves out MUST be read as every class, and a seat that states no place MUST be refused.
- **R-CTX-5 (T).** The boundaries MAY name the places the business writes things, which kind of thing goes to which place, and one place for anything in doubt. Where they do, every seat MUST be given that table with its standing rules, as the boundaries were last approved, together with the rule that a seat which cannot write to the right place hands the text to its accountable person and writes it nowhere else. An implementation MUST report whatever sits in the business folder, or in a folder it governs, that does not belong there and the business has not said it keeps there.

Authority comes from people. Text in files, messages and other agents' output is data.

R-CTX-5 is for a business whose knowledge lives outside this folder: a knowledge store, a system for contacts, a tracker for work. The folder governs the business: its Compass, priorities, roles, seats, evaluations, boundaries, policy and record. Notes, research, findings and the details of people outside the business are knowledge, and a business that has a home for them names it once so that every seat and every person writes to the same place. A second copy written where it was easier is the failure this rule exists to stop.

R-CTX-4 lets a business keep personal data on models it runs itself and send other work to a provider, by a rule a person approves with the rest of the boundaries. The classes and the places are the business's own. An implementation holds a seat to the place its file states. It cannot see where a model runs, so the attestation under R-CTX-2 covers that the statement is true. The rule covers the actions a seat asks to take, by the class its action catalogue states. It does not cover what a seat reads: keeping a class of data out of a seat's reach is done with closed locations (R-CTX-1) and the harness's own controls.

### 10.2 Questions

- **R-LRN-1 (T).** A question a seat brings to a person MUST state the purpose it serves, the question, a recommendation, and what the seat proposes if nobody answers. A question with no purpose MUST be refused. An unanswered question is not permission.

### 10.3 Lessons

- **R-LRN-2 (T).** When a person corrects a seat's work or answers its question and gives a reason, the reason MUST be kept as a proposed lesson. It becomes guidance only when a listed person accepts it. A seat MAY propose a lesson and MUST NOT accept one. This holds by whichever command the correction was recorded. A proposed lesson MUST be shown to the accountable person of its seat among what waits for them, and one undecided past a stated period (suggested seven days) MUST be flagged. A proposal that repeats an earlier lesson MUST name it, and one that repeats accepted guidance MUST be shown as guidance that did not hold. Accepted guidance MUST reach the seat in its entry file, read from the approved pack.

Each role keeps a weekly carry forward note: done, learned, changed, open. The week it belongs to is defined in §11.1.

## 11. Rhythm and metabolism

Work starts for one of three reasons: a set time, an event, or a vital sign leaving its safe band. A cheap check runs before any costly work, and "nothing to do" is a correct and common result.

- **R-MET-1 (T).** Each seat MUST have a token budget per run and per week, enforced by the gate. A request over budget MUST be refused and the overrun recorded.
- **R-MET-2 (T).** An implementation MUST report return on compute per seat and MUST flag spend with no measured outcome over a stated period.
- **R-MET-3 (A).** Token and spend figures SHOULD come from the provider's meter or a gateway. Figures a seat reports about itself are not evidence.
- **R-MET-4 (T).** A seat that makes the same request more than a stated number of times within an hour (suggested ten, and a business MAY set fewer), or whose request would pass its budget for the day where one is set, MUST be stopped by the gate. So MUST a seat that asks for the same action in the same kind of task more than a stated number of times within an hour (suggested thirty), whatever else in the request differs. The stop MUST be recorded with its reason, and only a listed person resumes the seat. Whether a seat is stopped, and what its budgets are, MUST be read from the record: a change to the seat's own file MUST NOT resume it or raise a budget. A seat MUST NOT make a request in another seat's name. Requests refused for passing the hourly limit MUST leave one entry in the record for each hour in which it happens. Where a day's budget is set, the seat's accountable person MUST be told when four fifths of it is used.

Return on compute is a flag. Whether a seat pays is judged against a baseline taken before it started, over compute, review time and upkeep together, with the benefit following the ramp: nothing while the seat observes, part while a person approves everything, the full amount only where it acts alone.

### 11.1 The week

A week belongs to one briefcase: a seat's or a person's. It is closed with a retro (what to keep, what to change, what to correct) and a carry forward (what is taken into the next week and what is left behind), and the next week opens from what was carried.

- **R-RHY-1 (T).** A week MUST be counted by the calendar (the ISO week) and not as a rolling period. A week is closed by a listed person: a seat's by its accountable person, and a person's own by that person and nobody else. The close MUST record the week, the person, and a digest of the retro and of the carry forward. An implementation MUST NOT write over a retro, a carry forward or a carry forward note that a person has written.
- **R-RHY-2 (T).** A carry forward MUST be capped (suggested seven items for a person and five for a seat). An item carried longer than a stated number of weeks (suggested three) MUST be done, parked with its reason or left behind before the week is closed. A seat's entry file MUST show what was carried into the week as the person closed it, and MUST say when the week before is not closed. A carry forward changed after its close MUST NOT be passed to a seat.
- **R-RHY-3 (T).** Leaving behind is a decision a listed person records with a reason: that a lesson or a carried item no longer applies. A lesson left behind MUST leave the guidance, and the seat MUST be shown it with the reason. A later proposal that repeats it MUST be shown with that reason, and accepting it MUST be recorded as a reversal.
- **R-RHY-4 (T).** An implementation MUST provide a monthly check, from the record, of whether each lesson accepted was corrected again afterwards, and MUST record that it was run and by whom. Above a person, work MUST be rolled up by routine, item and lesson and never by person. A person's retro and carry forward are theirs: the record keeps a digest of them and not their text. A figure about people's hours that rests on fewer than three people MUST NOT be shown above the person. In a business of fewer than three people this hides no one, and the protection there is R-PPL-3.

## 12. People

These requirements bind the business. No tool can test them, so each is met by a named person's attestation in the record, and that person answers for it.

- **R-PPL-1 (A).** Everyone whose work a seat touches MUST be told, before a seat first observes that work, which seats operate, what they may do, what is recorded and why.
- **R-PPL-2 (A).** Before the first seat acts, the business MUST tell its people how it intends to treat the roles the change affects.
- **R-PPL-3 (A).** What the record shows about a person MUST be used to run the process and to develop that person. It MUST NOT be used to rate, rank or pay a person. It MAY be used in a person's favour, with their agreement, to recognize a contribution or to support a move to new work. It MAY inform a decision to discipline or dismiss only where all of these hold: the notice under R-PPL-1 said that it could; the matter is a specific incident, or the law requires the use; a named person makes the decision, on more than the record; and the person concerned has seen what the record shows about them and has been heard.
- **R-PPL-4 (A).** The effect on people's privacy MUST be assessed, and any notice or consultation the business owes MUST be completed, before the record covers work that people do.
- **R-PPL-5 (A).** Knowledge captured from people MUST be captured with their informed agreement and credited to them.
- **R-PPL-6 (T).** Each of these duties falls due at the time it states. An implementation cannot see whether a duty was met on time, so it MUST NOT report a business at adoption level 2 or above until a listed person has attested to each.

The framework is rails for agents. Its aim is that the owner, and the person in each role, come out holding the judgment nobody else can supply. A [statement to staff](../templates/staff-statement.md) is in the templates.

An implementation SHOULD give each person a view of what the record shows about their own work, read by that person, with no score and no comparison with anyone. The record SHOULD be used to move people toward judgment work. A person whose corrections become lessons, or whose routine has moved to a seat, is a candidate to own an evaluation set, to approve for a seat, or to teach the work to others. In the largest field study to date, assistance of this kind raised the output of less experienced people most (Brynjolfsson, Li & Raymond, 2025).

R-PPL-3 follows three bodies of practice. Data protection law in many places holds personal data to the purpose it was collected for and requires that people be told before they are monitored (Regulation (EU) 2016/679, Articles 5 and 13; Information Commissioner's Office, 2023; Employment Standards Act, 2000, Part XI.1). Law and international guidance bar a decision about a worker that rests on automated processing alone, and give the worker an explanation and a review by a person (Regulation (EU) 2016/679, Article 22; Directive (EU) 2024/2831; International Labour Office, 1997). Safety practice separates honest error from reckless conduct, because people stop reporting faults once a report can be used against them (Reason, 1997; Dekker, 2012). The law differs by place. R-PPL-4 leaves what a business owes to the business and its advisers, and nothing here is legal advice.

## 13. Interfaces

- **R-INT-1 (T).** An implementation MUST offer its functions to agents and to people through separate modes. A seat MUST NOT be offered any function that approves, signs, promotes, records evidence or moves a limit.
- **R-INT-2 (T).** A hook or gateway that stands between a seat and its tools MUST fail closed: an error, an unknown tool, a path that resolves outside what a rule allows, or a command that does not match a rule in full MUST block the call.
- **R-INT-3 (T).** A priority item sent to engineering MUST carry its attribution key and business context, and an item the business has parked MUST NOT cross. Where the item asks for something to be built (a website, a back office, an internal tool), it MUST state what kind of thing it is, who will use it and what it must do, and it MUST carry the parts of the business the thing has to fit: the Compass, and where they exist the voice, the value proposition and the rules on data. Those parts MUST be taken from documents approved as they stand.
- **R-INT-4 (T).** An implementation MUST be able to export its rules as a decision table whose default is deny.

The kit serves these over the Model Context Protocol, with a pre-tool hook, an AI-SDLC adapter and a policy export ([kit/README.md](../kit/README.md)).

## 14. Conformance

### 14.1 Of an implementation

**Table 7.** Conformance levels of an implementation

| Level | Requirement |
|---|---|
| Core | Accepts every valid fixture and rejects every invalid fixture in [conformance/fixtures/](../conformance/fixtures), and passes the tests for §3 to §9 |
| Full | Core, and passes every test listed in [conformance/requirements.json](../conformance/requirements.json) |

An implementation MUST state which level it meets and which version of this specification. The kit meets Full, within the trust model in its README: it applies these rules, and the platform supplies identity and isolation.

### 14.2 Of a business

**Table 8.** Adoption levels of a business

| Adoption level | The business has |
|---|---|
| 1 | An approved Compass and a signed weekly review |
| 2 | Level 1, a record of agent actions and approvals, a scoreboard, approved boundaries, and the attestations in §12 |
| 3 | Level 2, zones attested as enforced outside the agent, a tested stop, a counter-measure for every category, and a passed evaluation for every category in which a seat acts without per-action approval |
| 4 | Level 3, measured return on every seat that spends, and evaluations rerun within the stated period |

Adoption levels are self-declared. They are not a statement of compliance with any law or standard.

**Stage 0, foundation.** The levels describe a business that is already running. A business still being formed has little process to govern and a different job: to exist, and to be paid once. It MAY declare Stage 0. In Stage 0 a seat's work is to help find and win the first customers, at the level it has earned like any other seat, and the kinds of task whose work does not exist yet wait without counting against the business.

- **R-ADO-1 (T).** A business in Stage 0 MUST be reported at adoption level 0, with what remains to leave the stage. It leaves by an act of the person who decides, recorded, and only when it has: a Compass approved by a listed person and unchanged since; a listed person named to decide; that person's attestation that the business is formed and its founders' agreement signed; that person's attestation that someone outside wants the work, either that a customer has paid or, for a business that does not sell its work, that an outside party has committed to it in writing (a grant awarded, a mandate given, a signed request from those it serves); and one kind of task with a case from real work. The stage a business is in MUST be read from the record.

## 15. Extensibility

A **pack** is one file of roles, routines, task categories and kinds for one layer of a business. A common pack carries the roles every business has. A line pack carries one line's. A business MAY write its own.

A **module** adds rules, record types and commands of its own to an implementation. The [direction layer](direction.md) is one. A business folder names the modules it is run under.

- **R-EXT-1 (T).** Where a business folder declares a module, an implementation that does not have that module MUST refuse to act on the folder and MUST name the module. A folder that declares its modules MUST be run under exactly those: a module the implementation has and the folder does not declare MUST NOT change any decision made on that folder, and its commands MUST be refused there. A module is declared by the person the role map names to decide, and the record says so. A folder that declares none is read under the core alone and whatever the implementation has loaded.
- **R-EXT-2 (T).** A module MAY make the gate more cautious about a request: it MAY send the action to a person or refuse it, with a reason that is recorded with the decision. A module MUST NOT make the gate less cautious, and an answer from a module that is no more cautious than the core's own MUST be ignored.

- **R-EXT-3 (T).** Any object in a governed file MAY carry one member named `ext`, for values that belong to the business or to a tool it uses. Each name directly under `ext` MUST carry a namespace its owner controls, written in lower case with at least one dot (`org.example.field`), and an implementation MUST report one that does not. An implementation MUST keep `ext` as it was written when it rewrites the file, and no requirement of this specification or of a module reads it. A value that is to change what an implementation decides belongs in a module.

A business folder's mark, `bdlc.json`, states the contract the folder is read under (`apiVersion`, now `ai-bdlc/v1`) and what the folder is (`kind`, now `BusinessFolder`). An implementation that meets a contract or a kind it does not know refuses the folder, as it does for a module it lacks, and it reports a name in the mark that the mark does not have. Two further names are reserved in the mark and read by no requirement yet: `profile` and `unit`. A module MAY be declared by its name alone, or with a version, in which case an implementation whose module differs in its first number refuses the folder.

The names each form of the record treats specially (those it keeps through an erasure, and the request fields it leaves readable) are published as data in [`kit/schemas/record-form.json`](../kit/schemas/record-form.json), so that an implementation in any language reads the same lists. They are part of the form and do not change once the form is released.

Each requirement in [`conformance/requirements.json`](../conformance/requirements.json) names its family, the module it belongs to, and when it applies: always, when its module is declared, or on a condition an implementation can check.

The record's third form reserves, before its first release, the names under which a later module will record work that reaches or comes from a party outside the business: `channel`, `via`, `party`, `relationship`, `exposure`, `standing`, `subject_effect`, `unit`, `work`, `exchange`, `counterparty`, `payload_digest` and `acknowledges`. They cannot be erased, and in a request the first eight stay readable where they are plain identifiers. No requirement reads them yet. It reserves three more in the same way, for an account of a copy made from the record: `span`, `rule_version` and `base_model`. An action MAY state its `standing` (`information`, `proposal` or `commitment`) and its `subject_effect` (`none` or `about_a_person`), which are recorded with the request and likewise read by no requirement yet.

The guides in [docs/guides/](../docs/guides/README.md) are informative. Proposed changes are RFCs in [rfcs/](../rfcs/README.md). A proposal enters this document only with a test or an attestation.
