# The priority list

> **Extension.** Informative. Not part of the core specification ([spec/spec.md](../spec/spec.md)). A fuller treatment or a proposal for a later version. Where it says MUST, read it as what a later version may require, and not as a conformance requirement today.

Informative. An earlier, fuller treatment of this subject. The requirements that bind are in [spec/spec.md](../spec/spec.md); where this document differs, the specification governs.

## 1. Purpose

One ranked list of work across delivery, sales, marketing, finance, operations and people, so the business does the most valuable aligned work it can afford and has capacity for.

## 2. Inputs

Each work item is scored on six inputs. Each input has a defined source and type.

| Input | Question | Source | Type |
|---|---|---|---|
| Compass fit | How well does this serve our purpose and ideal client? | Model judgment against the Compass, with cited evidence | Bucketed: 0, 0.25, 0.5, 0.75, 1 |
| Contribution | What does it bring in or save, adjusted for likelihood and time? | Calculated (see [currency.md](currency.md)) | Dollars |
| Urgency | What does delay cost? | Calculated from deadlines, commitments, contract terms, cost of delay | Dollars per week, or bucketed where no data exists |
| Capacity | Can we do it now? | Calculated from capacity, dependencies and skills | 0 (blocked) or a fraction of required capacity available |
| Environment | Is the market or wider world pressing on this? | Observed signals (competition, regulation, suppliers, economy), tagged and evidenced | Bucketed: 0.5 (headwind) to 1.5 (strong tailwind) |
| Team judgment | What do accountable people know that the data does not? | Recorded votes, overrides and decisions | Bounded modifier |

Requirements:
1. Money, capacity and urgency inputs MUST be calculated from records, not estimated by a model.
2. Every model-derived input MUST be bucketed, MUST cite the evidence it used, and SHOULD be shadow-scored against a human sample each cycle.
3. The agent or person proposing a work item MUST NOT set its own Compass fit, contribution or urgency. These come from records or from a separate scorer.
4. Untrusted input MUST NOT change an item's inputs directly (see [security-and-privacy.md](security-and-privacy.md)).

## 3. Combining the inputs

Informative formula, normative structure.

```
priority = compass_fit × value × capacity × environment × (1 + team_judgment)

value = contribution + urgency_cost_over_horizon      (dollars, discounted)
      ÷ units of the binding constraint consumed      (where the constraint is known)
```

1. The combination MUST be multiplicative, so a zero on Compass fit or capacity stops an item regardless of its value. Compass fit and capacity therefore act as vetoes.
2. Legal, regulatory and contractual obligations with deadlines are constraints, not weights. They MUST be scheduled ahead of ranked work and MUST NOT be outranked.
3. Team judgment MUST be bounded (suggested range −0.3 to +0.3). It can raise or lower an item; it cannot create value that the other inputs do not support.
4. Where the business knows its binding constraint (billable hours, a machine, cash, one person's time), value MUST be divided by the units of that constraint the item consumes, so the list ranks by yield per scarce unit and a large job does not outrank a small one on size alone. This follows throughput accounting. Until the constraint is measured, the list ranks on value and says so. A business with more than one line divides by each line's own constraint, and never compares raw scores across lines that are limited by different things.
5. Capacity is a test of whether the work can be staffed now. Zero parks the item. A fraction means only part of it can start this period.
6. Overrides that change an item's rank MUST carry a reason, an owner and an expiry, and MUST be counted per person. An override MUST NOT pass an item that a Compass boundary or an absolute checkpoint has stopped. Three overrides in one direction within a quarter (suggested) MUST trigger a review of the Compass or the weights, led by someone other than the person overriding. Where the owner is the only approver, the outside person named under [scale.md](scale.md) §2 is told.

## 4. Two lanes and the runway band

1. Every work item MUST be tagged keep-the-lights-on or grow-the-business.
2. The firm's runway band (see [currency.md](currency.md)) sets the share of capacity each lane receives.
3. Grow-the-business work MUST keep a minimum share of capacity in every band except a declared emergency. An emergency MUST be declared by a named person and MUST expire automatically after a stated period unless renewed.
4. Band changes SHOULD use hysteresis: the band moves only when cash stays across a threshold for a stated period, so one invoice does not swing the list.
5. When the band changes, work in progress in the reduced lane MUST be paused, finished or stopped by a named person, item by item, with the reason recorded. A business running AI-SDLC passes the new allocation to it as a changed budget (see [ai-sdlc-bridge.md](../spec/ai-sdlc-bridge.md) §4).
6. An emergency, a fast lane and a crisis mode are one mechanism: a declared, time-limited state with a named person and an automatic expiry. The trigger in [currency.md](currency.md) §5 prompts the declaration; a person makes it.
7. The runway band adjusts lane shares only. It MUST NOT also be applied inside the contribution calculation.

## 5. Safeguards

1. **Paired counter-measures.** Every measure the list optimises MUST have a named counter-measure (for example, cash collected paired with client churn, complaints and reversals). A change that improves one while degrading its pair beyond a stated margin MUST be blocked pending review.
2. **Blind re-scoring.** A fixed share of ranked items each cycle SHOULD be re-scored blind by a second scorer or a person. Persistent divergence lowers the trust record of the original scorer.
3. **Forecast accountability.** Every contribution estimate MUST record its author. Realised outcomes MUST be compared with estimates, and an author's measured bias SHOULD discount their future estimates.
4. **Calibration.** Outcomes of completed work MUST be recorded so the weights can be reviewed. A small business with few outcomes SHOULD review weights quarterly by hand. It does not have the data to fit them statistically.

## 6. Multi-line businesses

1. Work is ranked within each line, then shared capacity and cash are allocated across lines.
2. Cross-line allocation SHOULD weight each line by its fit with the company Compass and its contribution, and MUST make a line with strong contribution but weak fit visible as such. The basis on which lines are compared MUST be stated in advance ([profiles.md](profiles.md), blended businesses).
3. Lines MUST state capacity claims in advance and SHOULD be scored on delivery against them.

## 7. Data-poor mode

Many small businesses do not track time, win rates or outcomes well enough to feed the full formula. A business without enough data MUST NOT fake it. Instead it runs a tiered list until the data exists.

1. **Tier 1, must do:** legal and contractual obligations, commitments already made to clients, safety, and cash collection that is overdue. A contractual obligation is a constraint. An informal commitment stays in Tier 1 until the person accountable for the client renegotiates it, and the renegotiation is recorded.
2. **Tier 2, fits the Compass:** work that passes the Compass's "what we will not do" box and fits who we serve best, ordered by the owner using a rough money estimate in buckets (small, medium, large) and a deadline.
3. **Tier 3, everything else:** parked with a reason.

The business moves an input from tiered to calculated once it has the records for it (for example, four weeks of time tracking for capacity, or twenty past proposals for a win rate). The formula in §3 replaces the tiers input by input, not all at once.

## 8. Parked work and re-triage

1. Any item blocked by a zero on Compass fit or capacity MUST be placed on a visible parked list with its reason and a re-check date.
2. Parked items past their re-check date MUST be re-scored automatically, and items parked repeatedly SHOULD be raised at the weekly meeting.
3. A true emergency MAY skip the ranking through a declared fast lane, with a named person and an automatic expiry.

## 9. Breakout scores

Informative. Environment and Compass fit can draw on established strategy frameworks, each producing a bucketed, evidenced sub-score:
- **Wider environment:** signals tagged by PESTEL category (political, economic, social, technological, environmental, legal), with direction and impact on the business's bets. A high-impact signal against a bet creates a review item for a person.
- **Competition:** Porter's five forces (new entrants, client power, supplier power, substitutes, rivalry), fed by observable events. For a services firm, substitutes include clients' own use of AI.
- **Bets:** a small experiment that keeps an option open is scored differently from a commitment. In a lean runway band, options are favoured over commitments.
- **Bottleneck:** following the Theory of Constraints, work that relieves the current binding constraint (capacity, pipeline or cash) is favoured.

## 10. The weekly review

1. A business MUST review the priority list at least weekly. The review covers the top of the list, the scoreboard, the vital signs, and the decisions waiting on people.
2. The business MUST name the person who decides when the review cannot agree.
3. In a business with more than one line or level, each level holds its own review and allocates to the level below (see [scale.md](scale.md) §3).
