# Direction: the Business Priority Algorithm

| Status | Version | Date |
|:--|:--|:--|
| Normative, optional layer | 0.8 | 15 December 2026 |

The core specification ranks this week's work on one list. This layer connects that list to the year: position, targets, goals, shares of effort, the score, allocation, and the return on each lever.

A business with no written plan is held to none of it (R-DIR-4). The layer applies to a folder that declares it ([spec.md §15](spec.md), R-EXT-1), and a new folder declares it when it is made. A folder made before modules were declared is read as it was: when the files are present, the rules apply.

The keywords MUST, SHOULD and MAY are used as in [spec.md §1.2](spec.md). Every requirement here is tested; the tests are listed in [`conformance/requirements.json`](../conformance/requirements.json).

## 1. The loop

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/loop-dark.svg">
  <img src="../assets/loop-light.svg" alt="Purpose, signals, position, targets, goals and shares, constraint, ranked work and metabolism in a loop. Metabolism returns cost and return to signals and to targets. People state purpose, position, and goals and shares; the kit computes targets, the constraint, ranked work and metabolism." width="880">
</picture>

**Figure 1.** The loop from purpose to ranked work and back.

People state the judgments: purpose, value proposition, the market chosen, the shares of effort. The implementation computes the consequences: the target, the monthly numbers, the constraint, the weight on each item, the return on each lever.

## 2. Resources

**Table 1.** Resources of the direction layer

| File | Holds | Approved by a person |
|---|---|---|
| `COMPASS.json` | Purpose, refusals and bets (core specification §4) | Yes |
| `POSITION.json` | Market, economics, value proposition, advantages, competitors, the selling chain | Yes |
| `PLAN.json` | Goals at four horizons, the shares of effort, the research floor | Yes |
| `SIGNALS.json` | Vital signs and market readings, each with a source and a safe band | No |
| `EXPERIMENTS.json` | Split tests, campaigns and research bets | No |
| `VOICE.json` | Who the business speaks to, how it speaks, and the claims it may make | Yes |
| `REGISTER.json` | What the business depends on, and who answers for each | No |

## 3. Purpose

An item with no fit to the Compass scores zero whatever it would earn (core R-PRI-1). A year goal must answer to a bet in the Compass (R-DIR-5).

## 4. Position

The position states where the business stands and where it could win.

- **Value proposition.** For whom, what the business does for them, unlike which alternative, and because of what.
- **Advantages.** Each is structural or temporary, with its evidence and, where known, the date it is expected to erode. A structural advantage is one a competitor cannot copy quickly: a body of marked cases, a cost position, a relationship that took years.
- **Market.** The part of the market the business can serve, its source, and the share the business has chosen to win by a date.
- **Economics.** Revenue at the current rate, the cost to run, cash, the runway floor and the average sale. Where they apply: the profit the business needs, what it pays its lenders each year, and the part of its revenue that repeats without being sold again.
- **The chain.** The stages a sale passes through, for example attention, proposals and delivery. Each has a lever, a monthly capacity and the share that passes to the next stage.

- **R-DIR-1 (T).** The position MUST be a governed document, changed and approved only by a listed person. A goal MAY name the advantage it builds, and that advantage MUST be listed in the position.

## 5. Targets

- **R-DIR-2 (T).** The implementation MUST derive the target as the larger of what the business needs to sustain itself and the chosen share of the serviceable market, and MUST report one of three modes. To sustain itself a business covers its cost to run, what it pays its lenders, and the profit it has said it needs. A share of a market is one way to state a larger ambition, and a business that states none is not asked for one.

**Table 2.** Modes

| Mode | When | What it means |
|---|---|---|
| Survive | Runway, counted after what lenders are owed, is below its floor | Cash comes first. Funding growth and research as planned needs a declared emergency or a recorded reason |
| Sustain | Revenue does not cover what the business needs to sustain itself, or no larger target is stated | Close the gap, hold what works |
| Grow | The business sustains itself and has chosen a larger share | Effort goes to the gap between the present share and the target |

In survive mode a plan that still funds growth and research MUST be flagged until a listed person declares an emergency with an end date.

- **R-DIR-3 (T).** The implementation MUST work the target backward through the chain into what each stage must produce each month and each week, and MUST name the constraint: the stage whose required volume is highest against its capacity. Revenue that repeats without being sold again MUST be taken off the target first, so that the chain carries only what has to be sold anew.

Example, for a firm with no repeating revenue. A target of 1,200,000 at 12,000 a sale is 8.3 sales a month. At one proposal in two, that is 16.7 proposals. At one enquiry in four, 66.7 enquiries. If the firm can write twelve proposals a month, proposals are the constraint.

The chain is a deliberately simple picture. It treats each stage's capacity as steady, takes no account of how long a sale or a job runs, and reads demand for the business's attention as a capacity like any other. It shows where to look first. A business with long engagements or strong seasons keeps its own forecast beside it ([RFC-0001](../rfcs/RFC-0001-calibrating-the-algorithm.md)).

## 6. Goals

A goal has a horizon (year, quarter, month or week), an owner, one measure with a target, and a parent.

- **R-DIR-4 (T).** The layer MUST be optional. A business folder with no plan MUST validate and operate under the core specification alone.
- **R-DIR-5 (T).** A year goal MUST name a bet in the Compass as its parent. Every other goal MUST name a goal of a longer horizon. A goal MUST be owned by a listed person and MUST carry a measure with a target.
- **R-DIR-6 (T).** Where a plan exists, every item on the priority list MUST name the goal it serves, or state that it serves none by choice: keeping the lights on, an obligation, or unplanned work.
- **R-DIR-7 (T).** When a goal is dropped or moved, items that serve it or any goal beneath it MUST be parked with that reason.

Daily actions are not a fifth horizon. A day's work is the top of the week's list, and each item on it already names its goal.

## 7. Shares of effort

Effort is divided among four portfolios before anything is ranked.

**Table 3.** Portfolios

| Portfolio | Holds |
|---|---|
| Run | Delivering what has been sold and keeping the business operating |
| Grow | Winning more of the work the business already knows how to do |
| Research | Work whose return, if any, comes after this plan's period |
| Reserve | Unallocated, held for what was not foreseen |

- **R-DIR-8 (T).** The shares MUST add up to one.
- **R-DIR-9 (T).** The plan MUST state a floor for research. The research share MUST NOT fall below it unless a listed person has declared an emergency with a reason and an end date.
- **R-DIR-10 (T).** A share of effort is a budget. Items MUST be ranked by priority within their portfolio, and the list MUST be shown by portfolio, each with its share. Where one list is needed, the portfolios MUST be interleaved in proportion to their shares, so that at any point down the list each portfolio holds about its share of the places. A place in one portfolio's ranking says nothing about a place in another's. An item that serves no goal belongs to Run if it keeps the business operating and to Reserve if it was not planned. A share is a ceiling: a portfolio other than Research MUST pass its turn while its best item is worth less than a stated fraction (suggested: one tenth, and never more than a half) of the best item waiting in any portfolio, so that a heading cannot buy a place. Research keeps its turn, because its return falls outside the period and its figures are small by definition. A plan that is not approved, or was changed after it was approved, MUST NOT weigh on the list.

The shares are set by a person. The specification does not say what they should be, and the research floor may be zero: a business that does no research states that and is held to nothing more.

## 8. The score

Within a portfolio, items are ranked by:

```
priority = purpose fit                       stated; zero stops the item
         × value                             stated; work that consumes the constraint
                                             is scaled by its yield against the median
         × customer voice                    computed
         × market force                      computed
         × advantage                         computed
         × focus                             computed
         × capacity                          stated; zero stops the item
         × (1 − entropy tax)                 computed
         × (1 + team judgment)               stated, bounded
         × calibration                       computed
```

Six inputs are computed from the record.

**Table 4.** Computed inputs and their ranges

| Input | Computed from | Range |
|---|---|---|
| Customer voice | A customer signal the item responds to, when it is outside its band | 1.0 to 1.5 |
| Market force | A market or competitor signal the item responds to, when it is outside its band | 0.5 to 1.5 |
| Advantage | The advantage the item's goal builds: structural 1.3, temporary 1.1, none or eroded 1.0 | 1.0 to 1.3 |
| Focus | The item against the constraint: adds capacity at it 1.5, adds volume upstream of it 0.75, otherwise 1.0 | 0.75 to 1.5 |
| Entropy tax | The share of the owner's decision cap already waiting on them, halved | 0 to 0.5 |
| Calibration | Realized value over forecast value for closed forecasts on the item's lever. Reported beside the item and not applied in this version | 1.0 |

The factors multiply for two reasons: a zero on purpose or capacity stops an item whatever else is true of it, and every other adjustment is a proportion a reader can see and question. Two consequences follow. Stated value varies far more than the adjustments do, so the quality of the forecast matters most, and the adjustments decide between items of similar value. And the factors are not independent by nature: demand, urgency and advantage can each be priced into a forecast. The rule is therefore that a fact is counted once. Where an item's value already carries a factor, that factor is neutral for the item (R-DIR-11).

What the layer can and cannot hold a business to should be plain. The forecast, the fit, the capacity, the goal an item serves and its lever are stated by whoever proposes the item. The layer checks that a second listed person has confirmed, on the record, every figure that moves an item, that each signed document is as it was signed, and that every input and its source is printed in the ranked list the reviewer signs from. It takes the names it is given on trust, as the kit does throughout, and it does not defend a business against a person with access to its files who is set on deceiving colleagues. The control on a forecast is the weekly review, signed by a named person who has seen what moved each item.

Calibration here means the ratio of what past forecasts on a lever realized to what they promised. It is kept by kind of work and never by person ([specification](spec.md) R-PPL-3). In this version it is reported beside each item for the people reviewing the list and does not move the score, because what a forecast realized is entered by hand and a business should see a season of it before it ranks on it ([RFC-0001](../rfcs/RFC-0001-calibrating-the-algorithm.md)). Where one person works a lever alone, the figure describes that person, and the business should show it to them first.

**Table 5.** The ten dimensions, each with one question and its main source

| Dimension | The one question it answers | Its main source |
|---|---|---|
| Purpose fit | Is this ours to do? | The Compass, judged by a person |
| Value | What is it worth, per unit of what is scarce? | The proposer's forecast |
| Customer voice | Are customers asking for it now? | Customer signals |
| Market force | Is the market or a competitor making it urgent? | Market and competitor signals |
| Advantage | Does it leave us harder to copy? | The position's advantages, through the goal |
| Focus | Does it add capacity where the business is constrained? | The selling chain |
| Capacity | Can the work be done? | People, skills and tools, judged by a person |
| Entropy tax | Can it be decided? | The owner's waiting decisions |
| Team judgment | What do we know that the numbers do not? | People other than the proposer, bounded |
| Calibration | How far should the forecast be believed? | Closed forecasts on the item's lever |

- **R-DIR-11 (T).** A fact MUST be counted once. A signal moves customer voice or market force, never both. An item that states the units of the constraint it consumes has the constraint counted in its value, and focus MUST then be neutral. An item that states what each week of waiting costs has urgency counted in its value, and market force MUST NOT then raise it. A headwind still applies. Where an item responds to several signals that move one input, the most cautious applies.

- **R-DIR-12 (T).** These inputs MUST be computed from the record where the record supports it. A person MAY state customer voice, market force or entropy tax for an item, under the rule for stated figures ([specification](spec.md) R-PRI-3). The signals an item answers fall under the same rule. Calibration MUST NOT be stated. The ranked output MUST show, for each input, its value and where it came from. The links an input is computed from (the signal an item responds to, the goal it serves, its lever, its owner) are chosen by whoever proposes the item and are open to the same bias as a forecast. They are part of what the weekly review signs ([specification](spec.md) R-PRI-7).
- **R-DIR-13 (T).** Where a constraint is binding, an item that adds capacity at the constraint MUST be weighted above, and an item that adds volume on a lever upstream of it below, an otherwise equal item elsewhere. Upstream work that improves what reaches the constraint is not weighted down. An item that consumes the constraint MUST state the units of it that it consumes, so that such items are ranked by their yield per unit and silence cannot outrank an estimate. An item that is not on the constraint's lever MUST NOT state them, and while a constraint binds every ranked item MUST name its lever. A position edited after it was approved MUST NOT weigh on the list until it is approved again. An item whose goal builds a listed, unexpired advantage MUST be weighted above an otherwise equal item that builds none.

The levers are product, service, marketing, sales, delivery, operations and research.

## 9. Allocation

Applies when money or compute arrives or leaves: an investment, a large contract, a shortfall.

- **R-DIR-14 (T).** An allocation MUST be proposed by the plan's shares and MUST change nothing until a listed person records the decision with a reason. A seat MUST NOT decide one. An allocation of compute MUST set the weekly budget of each seat in the portfolio it funds.

A role belongs to one portfolio, stated in the role map, and its seats draw their budget from that portfolio's share.

## 10. Metabolism

The record ties hours, tokens and money to items, items to levers, and outcomes to the same items.

- **R-DIR-15 (T).** The implementation MUST report, for each lever, what it cost in the window and what it brought back, and MUST flag a lever that cost more than it returned.

The return feeds three things: the next change of shares, calibration, and revenue, which moves the mode, the gap and the constraint.

## 11. Drift and pivots

Effort is counted from the record: people's hours where they are logged, agents' tokens otherwise.

- **R-DIR-16 (T).** For each active year and quarter goal, the implementation MUST compare the share of effort intended with the share spent. A gap wider than the plan's margin MUST be flagged, as MUST effort on items that serve no goal, and the flag MUST stand until a listed person records a decision with a reason: continue, change, stop or pivot.

A pivot is drift chosen on purpose, for example towards a market that is more desirable or more attainable. The intended effort moves from the old goal to the new one, work serving the old goal is parked, the plan returns for approval, and the reason is kept as a lesson.

## 12. Signals

A signal is a reading with a source and a safe band: cash, trust, brand impression, quality and defects, complaints, customer voice, pipeline, the share of revenue that comes from the largest client, market, competition.

- **R-DIR-17 (T).** A reading MUST be recorded by a listed person or a named source, never by a seat. A reading outside its band MUST be flagged. A signal with no reading for longer than its stated period MUST be flagged as silent.

## 13. Experiments

A split test, a campaign and a research bet share one shape.

- **R-DIR-18 (T).** An experiment MUST state a hypothesis, its variants, one measure and one counter-measure, a budget, a stop rule, an end date and an owner. An experiment past its end date with no decision MUST be flagged. The decision to keep, change or stop MUST be a listed person's, and what was learned MUST be proposed as a lesson.

The counter-measure is what the experiment must not damage: unsubscribes for an email test, complaints for a pricing test.

## 14. Voice and audience

- **R-DIR-19 (T).** Where the business states who it speaks to, how it speaks and what it may claim, that statement MUST be a governed document: changed only by a listed person, versioned, and approved before a seat relies on it. Each claim MUST name its support.

## 15. Ownership

- **R-DIR-20 (T).** Each client, commitment, system, supplier and obligation the business lists MUST have one listed person as owner. A person MUST NOT be removed while they own a listed entry, a goal or an experiment, unless a successor is named.

## 16. Relation to AI-SDLC's priority algorithm

AI-SDLC ranks product work with a multiplicative score of its own. This layer follows its form on purpose: factors multiply, a zero on purpose or capacity stops an item, human judgment is bounded, and how forecasts turned out is reported against outcomes. It differs in scope. The product algorithm ranks inside an allocation someone else made. This one makes the allocation: it derives the target, divides effort before ranking, finds the constraint and measures the return. Where both run in one company, an item sent to engineering carries its goal with it ([bridge](ai-sdlc-bridge.md)).

## 17. Lineage

Each part has a known ancestor, and the layer claims none of them as new. Rewarding what adds capacity at the constraint is the theory of constraints (Goldratt & Cox, 1984), and ranking the work that consumes it by yield per unit follows from the product-mix argument Goldratt made later (Goldratt, 1990). The discount on work that adds volume upstream of the constraint is this layer's reading of subordination, which in the source limits the release of work to the constraint's pace. Counting what each week of waiting costs borrows cost of delay (Reinertsen, 2009). The layer does not yet weigh the size of a job, so it is not weighted shortest job first. Shares of effort across run, grow and research follow the three horizons (Baghai et al., 1999) and the run, grow and transform split used in budgeting. Goals that name their parents, each with one measure, are objectives and key results (Grove, 1983). A measure paired with a counter-measure is also Grove's. Money beside trust follows the balanced scorecard (Kaplan & Norton, 1992). Working a target back through the stages of a sale is funnel capacity planning. A protected share for research is the explore and exploit trade-off stated as a rule. A bet with a kill criterion is a real option. Bands on vital signs are limits a person sets, in the manner of a specification limit, and are not computed from the process as control limits are. The portfolios are interleaved by the divisor method of Sainte-Laguë and Webster, and a seat's evidence is judged on the Wilson interval.

## 18. What would show this layer is wrong

- Businesses that use it show no smaller gap between intended and actual effort after two quarters than before.
- Owners override the computed inputs on most items, which would mean the record does not carry what the score needs.
- The research floor is breached by declared emergency in most quarters, which would mean the floor is decoration.
- Effort moved to the named constraint does not raise what the chain produces, which would mean the chain is the wrong picture of how the business sells.
