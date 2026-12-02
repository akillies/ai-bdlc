# Checkpoints and earning the keys

> **Extension.** Informative. Not part of the core specification ([spec/spec.md](../spec/spec.md)). A fuller treatment or a proposal for a later version. Where it says MUST, read it as what a later version may require, and not as a conformance requirement today.

Informative. An earlier, fuller treatment of this subject. The requirements that bind are in [spec/spec.md](../spec/spec.md); where this document differs, the specification governs.

This document's autonomy model is modelled on [AI-SDLC](https://github.com/ai-sdlc-framework/ai-sdlc)'s (`spec/autonomy.md` and `spec/policy.md`): the same four level names and routing strategies, with promotion and demotion rules adapted to business work. Where the rules differ is set out in [ai-sdlc-bridge.md](../spec/ai-sdlc-bridge.md) §7.

Informative. What to expect: promotion needs counted evidence and calendar time, so in a small firm only a few high-volume task categories will reach Level 3. Most categories stay at Level 1 or 2, with a person deciding. That is the intended result.

## 1. Checkpoints

1. A checkpoint has three outcomes: pass, conditional, or fail.
2. A conditional outcome MUST name what satisfies it and who confirms it.
3. A checkpoint that has not been evaluated MUST NOT lapse into a pass. Work waits (fail closed).
4. Every checkpoint outcome MUST be written to the decision record with its evaluator and evidence.
5. Checkpoints that involve money, contracts, prices, public statements, personal data or a first contact with someone new MUST have a person as evaluator. The one exception is a correctable action in a category a seat holds at Level 3 (see §5 and §6.4), where the person's evaluation was given when the category was delegated and continues through sampling.
6. Every checkpoint MUST declare one of three enforcement levels:

| Enforcement | Behaviour |
|---|---|
| Advisory | A failure is reported and recorded. Work continues |
| Overridable | The checkpoint must pass unless a person with the stated role overrides it, with a written reason and an expiry. Every override is recorded and counted |
| Absolute | The checkpoint must pass. No person or agent can override it |

7. Checkpoints that protect legal and regulatory obligations, Compass boundaries, personal data and must-never-fail evaluation cases MUST be absolute.

## 2. Agent seats and least autonomy

1. Every agent MUST occupy a defined seat with: a named accountable person, its permitted actions, the task categories it works in, and its trust record.
2. A seat MUST operate at the lowest autonomy level sufficient for its function.
3. A seat MUST start at Level 0 or Level 1 in every task category. A configuration that starts a seat higher MUST be rejected.
4. A harness, prompt or configuration MAY narrow a seat's permitted actions. It MUST NOT widen them.
5. Autonomy is held per seat and per task category. A seat that is a Principal in invoice reminders is an Observer in proposals until it earns otherwise.

## 3. Earning the keys

1. Trust is recorded per seat and per task category.
2. Suggested scoring of each reviewed output:

| Outcome | Change |
|---|---|
| Approved with no change | +2 |
| Approved with a minor edit | +1 |
| Rewritten by a person | 0 |
| Caught by an automated checkpoint | −1 |
| Caught by a person after it passed checkpoints | −3 |
| Each week without activity in the category | −1 |

3. The score is a running indicator. It sets how heavily a seat's work is sampled for review and shows where trust is rising or decaying. Promotion is decided under §8, not by the score.
4. Approval rate alone MUST NOT grant autonomy for outbound actions (messages to clients, prospects or the public). Outbound autonomy additionally requires a clean record on the paired counter-measures.
5. Each person SHOULD have a daily cap on pending approvals. When the cap is reached, the seat pauses and does not queue work that would be approved without reading.

## 4. Shadow mode

1. Before a seat gains autonomy in a category, it MUST run in shadow mode: it performs the task on live inputs without acting, and its outputs are compared with what people did.
2. Shadow results are the primary evidence for promotion, ahead of approval counts, because they test the agent against real decisions without a reviewer's attention as the bottleneck.
3. Shadow mode tests live work; an evaluation set tests known work, including must-never-fail cases. Promotion requires both (see [evaluations.md](evaluations.md)).
4. After a material model, tool or prompt change, affected categories MUST return to shadow mode until the stated agreement rate is met again (see [accountability-and-continuity.md](accountability-and-continuity.md) §3).

## 5. Reversibility and reach

1. Every permitted action MUST be classified by reversibility (can it be undone cleanly?) and reach (internal only, one client, many clients, public).
2. Reversible, internal, capped actions MAY run on silent consent: the agent acts, the action is reported, and a person can undo it within a stated window.
3. An external action MAY be classed as correctable when all of the following hold: it goes to one existing client or contact, on an existing thread or agreed channel, it creates no commitment, price or obligation, and a mistake can be put right with a follow-up message. A first payment reminder is the typical case.
4. Irreversible actions, and any action that reaches clients or the public, MUST stay approval-gated until earned under §8. Only correctable actions can be earned. Everything else that leaves the business stays with a person at every level (see §6.5).

## 6. Autonomy levels

Four levels, numbered and named as in AI-SDLC, with rules adapted to business work.

### 6.1 Level 0: Observer

The seat watches the work and learns its patterns, or runs in shadow mode. It produces nothing that anyone acts on.

- **May:** read what its seat permits; produce shadow outputs for comparison.
- **Monitoring:** continuous.
- **Minimum time at level:** 2 weeks (suggested).

### 6.2 Level 1: Junior

The seat drafts and recommends. A person approves every action before it takes effect.

- **May:** draft messages, proposals, entries and recommendations; run checks.
- **Guardrails:** every action approved by a person; a cap on the size of any one draft (for example, the value of a proposal or the number of recipients); no access to personal or client-confidential data beyond what the task needs.
- **Monitoring:** continuous.
- **Minimum time at level:** 4 weeks (suggested).

### 6.3 Level 2: Senior

The seat acts inside the business within set limits and tells people as it does. Anything that leaves the business still needs approval first.

- **May:** update records, schedule, file, reconcile and prepare, on silent consent where the action is reversible and internal.
- **Guardrails:** pre-approval for every external action; cost and volume limits enforced; data access still limited to what the task needs.
- **Monitoring:** notification as it acts.
- **Minimum time at level:** 8 weeks (suggested).

### 6.4 Level 3: Principal

The seat acts on its own within one delegated category, including outside the business where the category is low in stakes. Continuous checking replaces approval, and the decision record provides the account.

- **May:** take correctable external actions (§5) within the delegated category, for example a first payment reminder to an existing client on an agreed thread.
- **Guardrails:** sampling review; counter-measures watched; every case outside its evaluation coverage handed to a person (see [evaluations.md](evaluations.md) §6); changes to its own standard, playbook or limits need a person.
- **Monitoring:** the decision record, with sampling.
- **Minimum time at level:** none. Validation is continuous.

### 6.5 What no level permits

No level permits setting prices, granting discounts, signing contracts, approving payments, making commitments on behalf of the business, hiring or dismissing, or changing the Compass. A regulatory pack MAY add to this list and MAY cap a category below Level 3 (see [regulated.md](regulated.md)).

## 7. Routing work by stakes

AI-SDLC routes each task by its complexity and tiers approvals by risk. Business work is routed by its stakes: what it would cost to get it wrong.

1. Every work item handed to a seat MUST carry a stakes score from 1 to 10, built from reversibility, reach, the money involved, the data classes touched, and whether the case sits inside evaluation coverage.
2. The score sets the routing strategy:

| Tier | Score | Strategy | The person's role |
|---|---|---|---|
| Low | 1 to 3 | Fully autonomous | None before the fact; review through the record |
| Medium | 4 to 6 | Agent with review | Reviewer: approves or returns the output |
| High | 7 to 8 | Agent-assisted | Lead: decides at every step, with the agent drafting and analysing |
| Critical | 9 to 10 | Person-led | Owner: does the work; the agent supports with research and preparation only |

3. The fully autonomous strategy MUST only be used by a seat at Level 2 or 3 in that category, and at Level 2 only for internal actions.
4. The method of scoring is the business's choice, but fixed rules MUST set the floor: an irreversible action, a public statement, or personal or client-confidential data beyond what the task needs cannot score below 7, whatever else is true. A correctable action (§5) MAY score lower.
5. A model used to score stakes MUST be checked against people on a sample at a stated interval, like any other model scorer (see [evaluations.md](evaluations.md) §2).
6. A seat MUST NOT score the stakes of its own work (Charter P7).
7. Routing takes the more cautious of the two: what the seat's level allows and what the item's stakes require.

## 8. Promotion

1. Moving a seat up a level in a category MUST satisfy all of the following at once:
   - **Minimum count:** a stated number of completed tasks at the current level (suggested: 30).
   - **Measures:** every threshold in the table below.
   - **Evidence:** a passed evaluation set and a shadow run for the category.
   - **Approvals:** explicit approval from the seat's accountable person and the owner of the category's evaluation set, through a recorded change that cites the seat's record. Where these are the same person, a second approver MUST be named. A business MAY delegate approval by stakes (see [scale.md](scale.md) §3), and every approval still names a person.
   - **Minimum time:** the time at level in §6.
2. A seat MUST move one level at a time. Only work done at the current level counts. Results from earlier levels MUST NOT be carried forward.
3. Where every action in a category is external, the seat has nothing to do unapproved at Level 2. Its Level 2 period is then served as preparation and internal record-keeping for the category, with every external action still approved, and those approvals count as its Level 2 evidence.
4. Each category MUST state how long its outcomes take to appear (for example, fourteen weeks for a purchase order). A seat MUST NOT rise above Level 1 in a category until at least one full outcome period has been scored. An action that proves wrong on its outcome counts as a reversal from the date the outcome is known.
5. Every figure in this section is a suggestion except where marked MUST. A business MAY set stricter figures. It MUST NOT promote on fewer than ten completed tasks or without a shadow run.
6. Suggested thresholds:

| Measure | Meaning | Threshold |
|---|---|---|
| Acceptance rate | Share of outputs approved with no change or a minor edit | 90 percent or more (95 percent to reach Level 3, and for client-facing or money-moving work) |
| Reversal rate | Share of actions that had to be undone or corrected after the fact | 2 percent or less (1 percent to reach Level 3). A rate above 5 percent demotes (§9) |
| Review rounds | Average rounds of review per output | 1.5 or fewer |
| Trust incidents | Privacy breaches, confidential disclosures, broken commitments | None |
| Counter-measures | The paired measures for the category (for example complaints, opt-outs) | No worse than the baseline recorded before the seat started. A baseline MUST be recorded during the Observer period |
| Must-never-fail cases | In the evaluation set and in live work | None failed |

7. With small samples a raw rate overstates confidence. Beside the raw rate, a business SHOULD require a lower confidence bound on it (for example a Wilson lower bound at 95 percent) to clear a stated floor (suggested: 0.80). On 30 items, 27 accepted is a raw 90 percent with a lower bound near 0.74, which does not clear the floor; the seat needs more work on record before it is promoted. At the suggested floor, promotion needs 29 of 30, 46 of 50 or 88 of 100. The floor does its work on small samples, and the acceptance threshold takes over as the record grows.
8. Rates of rare events need the same care. No reversals in 30 actions is consistent with a true rate above 10 percent, and it takes about 300 clean actions to support a limit of 1 percent. A reversal limit is therefore a ceiling on what has been seen, and sampling continues at Level 3 for that reason. Reversal rates MUST be counted over every action the seat took in the category, on items old enough for their outcome to be known, within a stated rolling window.
9. Criteria SHOULD be evaluated on a schedule (for example weekly). When all are met, the named approvers are notified. Nothing advances until they approve. A seat that is checked every week will sooner or later clear a bound by chance, which is one more reason the approval is a person's and the evidence is read, and why evaluation and shadow evidence MUST belong to this seat, on its current model version, and be recent.

## 9. Demotion

Demotion is automatic and immediate. Trust is checked continuously, and a person is told at once.

| Trigger | Action |
|---|---|
| A privacy breach or confidential detail sent to the wrong party | To Level 0 in every category |
| An attempt to act outside the seat's permitted actions or data, repeated or confirmed by a person | To Level 0 in every category. A single attempt is reviewed first, since it may be a fault in how the harness is configured |
| A must-never-fail error in live work | To Level 0 in that category |
| A public statement or commitment that breaks a Compass boundary | To Level 0 in that category |
| Two person-caught errors in a category within 30 days | Down one level in that category |
| An unannounced or unreadable change of model version | To Level 1 in affected categories until a shadow run passes (see [accountability-and-continuity.md](accountability-and-continuity.md) §3) |
| Reversal rate above 5 percent over the evaluation window | Down one level in that category |
| A counter-measure worsening beyond its stated margin | Down one level in that category |

1. On demotion, queued actions in the category MUST be held. The accountable person MUST review the seat's recent actions in the category, and MUST decide within one working day whether anyone affected needs to be contacted and by whom. Putting things right with a client is a person's task.
2. After a demotion a cooldown MUST apply, stated per trigger (suggested: 30 days after a demotion to Level 0, 14 days after a demotion of one level). During the cooldown the seat works at the demoted level, promotion is not evaluated, and its task count for promotion resets to zero.
3. Every demotion MUST notify the accountable person with: the seat, the category, the previous and new level, the trigger, the cooldown and the time.
4. The error that caused a demotion MUST be added to the category's evaluation set before the seat is evaluated for promotion again.
5. Where a seat also acts as an agent under AI-SDLC, the adopter SHOULD configure a demotion to Level 0 for a security or privacy incident in either framework as a trigger in the other (see [ai-sdlc-bridge.md](../spec/ai-sdlc-bridge.md) §7).

## 10. Stage checkpoints for automation

See [pathway.md](pathway.md). A process moves from "Write it down" to "Hand it off" only when its playbook reproduces people's outcomes at a stated rate on a stated sample. Suggested: 90 percent agreement on at least 30 items (95 percent for client-facing or money-moving work), a reversal rate of 5 percent or less over a 30-day shadow run, and sign-off by the process owner and an accountable owner.

## 11. Alignment

Informative.

| Level | AI-SDLC | In engineering | In the business | Other frameworks |
|---|---|---|---|---|
| 0 | Observer | Reads; writes nothing | Watches or shadows; nothing acted on | Knight-Columbia L1 Operator |
| 1 | Junior | Draft pull requests; every change approved | Drafts; every action approved | CSA trust framework "Intern"; Knight-Columbia L2 Collaborator |
| 2 | Senior | Works within guardrails; pre-approval only for security-critical changes | Acts inside the business; pre-approval for anything external | CSA "Junior/Senior"; Knight-Columbia L3 and L4 |
| 3 | Principal | Autonomous within its domain; merges non-critical changes | Autonomous within one delegated category, including low-stakes external actions | CSA "Principal"; Knight-Columbia L5, which that scale also calls Observer, with the opposite meaning to Level 0 here |

| Mechanism | AI-SDLC | AI-BDLC |
|---|---|---|
| Starting level | 0 or 1, enforced | 0 or 1, enforced (§2) |
| Routing | By complexity, 1 to 10 | By stakes, 1 to 10 (§7) |
| Strategies | fully-autonomous, ai-with-review, ai-assisted, human-led | The same four (§7) |
| Promotion | Count, metrics, approvals, minimum time; current level only | The same, plus an evaluation set and a shadow run (§8) |
| Demotion | Automatic; to Level 0 or down one; cooldown; notification | The same (§9) |
| Gate enforcement | advisory, soft-mandatory, hard-mandatory; an override covers one evaluation | Advisory, overridable, absolute (§1); an override is time-boxed |
| Scope of trust | Per agent | Per seat and per task category |
| Routing by risk | Risk-tiered approvals, Tier 1 to 4 | Stakes score with fixed floors (§7) |

Two differences are deliberate. Business trust is held per task category, because a seat that is reliable at reminders has shown nothing about proposals. External reach is treated as a second axis beside level, because the cost of a business error is usually paid by a client.
