# Direction: the Business Priority Algorithm

| Status | Version | Date |
|:--|:--|:--|
| Normative, optional layer | 0.6 | 1 December 2026 |

The core specification ranks this week's work on one list. This layer connects that list to the year: position, targets, goals, shares of effort, the score, allocation, and the return on each lever.

A business with no written plan is held to none of it (R-DIR-4). The layer loads the way a pack does: when the files are present, the rules apply.

The keywords MUST, SHOULD and MAY are used as in [spec.md §1.2](spec.md). Every requirement here is tested; the tests are listed in [`conformance/requirements.json`](../conformance/requirements.json).

## 1. The loop

```mermaid
%%{init: {'theme': 'neutral'}}%%
flowchart LR
  P[Purpose<br/>why we are in business] --> S[Signals<br/>customers, market, competitors]
  S --> O[Position<br/>value proposition, advantage,<br/>market and share]
  O --> T[Targets<br/>sustain first, then grow]
  T --> G[Goals and shares<br/>year to week]
  G --> C[Constraint<br/>where effort counts]
  C --> R[Ranked work<br/>today]
  R --> M[Metabolism<br/>cost and return by lever]
  M --> S
  M --> T
```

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
- **Economics.** Revenue at the current rate, the cost to run, cash, the runway floor and the average sale.
- **The chain.** The stages a sale passes through, for example attention, proposals and delivery. Each has a lever, a monthly capacity and the share that passes to the next stage.

- **R-DIR-1 (T).** The position MUST be a governed document, changed and approved only by a listed person. A goal MAY name the advantage it builds, and that advantage MUST be listed in the position.

## 5. Targets

- **R-DIR-2 (T).** The implementation MUST derive the target as the larger of the cost to run and the chosen share of the serviceable market, and MUST report one of three modes:

**Table 2.** Modes

| Mode | When | What it means |
|---|---|---|
| Survive | Runway is below its floor | Cash comes first. Funding growth and research as planned needs a declared emergency or a recorded reason |
| Sustain | Revenue does not cover the cost to run, or no larger target is stated | Close the gap, hold what works |
| Grow | The business covers its costs and has chosen a larger share | Effort goes to the gap between the present share and the target |

In survive mode a plan that still funds growth and research MUST be flagged until a listed person declares an emergency with an end date.

- **R-DIR-3 (T).** The implementation MUST work the target backward through the chain into what each stage must produce each month and each week, and MUST name the constraint: the stage whose required volume is highest against its capacity.

Example. A target of 1,200,000 at 12,000 a sale is 8.3 sales a month. At one proposal in two, that is 16.7 proposals. At one enquiry in four, 66.7 enquiries. If the firm can write twelve proposals a month, proposals are the constraint.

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
- **R-DIR-10 (T).** The list MUST be ordered by portfolio, largest share first, and by priority within each.

The shares are set by a person. The specification does not say what they should be.

## 8. The score

Within a portfolio, items are ranked by:

```
priority = purpose fit                       stated; zero stops the item
         × value per unit of the constraint  stated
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
| Focus | The item's lever against the constraint: at it 1.5, upstream of it 0.75, elsewhere 1.0 | 0.75 to 1.5 |
| Entropy tax | The share of the owner's decision cap already waiting on them, halved | 0 to 0.5 |
| Calibration | The proposer's realized value over forecast value across at least three closed forecasts | 0.7 to 1.3 |

The factors multiply, so each answers one question from one source.

**Table 5.** The ten dimensions, each with one question and one source

| Dimension | The one question it answers | Its only source |
|---|---|---|
| Purpose fit | Is this ours to do? | The Compass, judged by a person |
| Value | What is it worth, per unit of what is scarce? | The proposer's forecast |
| Customer voice | Are customers asking for it now? | Customer signals |
| Market force | Is the market or a competitor making it urgent? | Market and competitor signals |
| Advantage | Does it leave us harder to copy? | The position's advantages, through the goal |
| Focus | Is it where the business is constrained? | The selling chain |
| Capacity | Can the work be done? | People, skills and tools, judged by a person |
| Entropy tax | Can it be decided? | The owner's waiting decisions |
| Team judgment | What do we know that the numbers do not? | People other than the proposer, bounded |
| Calibration | How far should the forecast be believed? | The proposer's closed forecasts |

- **R-DIR-11 (T).** A source MUST NOT move more than one dimension. A signal moves customer voice or market force, never both. An item that states the units of the constraint it consumes has the constraint counted in its value, and focus MUST then be neutral.

- **R-DIR-12 (T).** These inputs MUST be computed from the record where the record supports it. A person MAY state customer voice, market force, entropy tax or calibration for an item. The ranked output MUST show, for each input, its value and where it came from.
- **R-DIR-13 (T).** Where a constraint is binding, an item on the constraint's lever MUST be weighted above, and an item on a lever upstream of it below, an otherwise equal item elsewhere. An item whose goal builds a listed, unexpired advantage MUST be weighted above an otherwise equal item that builds none.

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

A signal is a reading with a source and a safe band: cash, trust, brand impression, quality and defects, complaints, customer voice, pipeline, market, competition.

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

AI-SDLC ranks product work with a multiplicative score of its own. This layer follows its form on purpose: factors multiply, a zero on purpose or capacity stops an item, human judgment is bounded, and forecasts are calibrated against outcomes. It differs in scope. The product algorithm ranks inside an allocation someone else made. This one makes the allocation: it derives the target, divides effort before ranking, finds the constraint and measures the return. Where both run in one company, an item sent to engineering carries its goal with it ([bridge](ai-sdlc-bridge.md)).

## 17. Lineage

Each part has a known ancestor. Value per unit of the constraint, and subordinating other work to it, is the theory of constraints. A protected share for research is the explore and exploit trade-off stated as a rule. A bet with a kill criterion is a real option. Goals that name their parents are strategy deployment. Bands on vital signs are statistical process control. Structural advantage is the oldest idea in strategy. 

## 18. What would show this layer is wrong

- Businesses that use it show no smaller gap between intended and actual effort after two quarters than before.
- Owners override the computed inputs on most items, which would mean the record does not carry what the score needs.
- The research floor is breached by declared emergency in most quarters, which would mean the floor is decoration.
- Effort moved to the named constraint does not raise what the chain produces, which would mean the chain is the wrong picture of how the business sells.
