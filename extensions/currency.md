# Cash, hours and the trust account

> **Extension.** Informative. Not part of the core specification ([spec/spec.md](../spec/spec.md)). A fuller treatment or a proposal for a later version. Where it says MUST, read it as what a later version may require, and not as a conformance requirement today.

Informative. An earlier, fuller treatment of this subject. The requirements that bind are in [spec/spec.md](../spec/spec.md); where this document differs, the specification governs.

## 1. Purpose

Unlike work (a client deliverable, an invoice chase, a marketing post, a hire) needs one scale to be ranked. This section defines that scale and the counter-measure that protects it.

## 2. Contribution: the base unit

1. The base unit for ranking MUST be contribution in dollars (or the firm's currency). In this specification "contribution" means expected net value: expected cash in less cash out, weighted by likelihood and discounted. It is not the accounting term contribution margin, which is used here only under that full name.
2. Contribution = Σ (cash in − cash out) × probability of success, discounted at the firm's hurdle rate over a stated horizon.
3. Suggested defaults for a small business: a twelve-month horizon and an annual hurdle rate of 20 to 30 percent. A business with an approved cost of capital uses that rate.
4. Probability of success SHOULD come from the firm's own history (win rates, completion rates). Where fewer than a stated number of observations exist, the item MUST be marked "estimate unknown" and ranked as an option, not a commitment.

## 3. Hours and capacity

1. People's time MUST be valued at its capacity shadow price:
   - when delivery capacity is fully used, an hour is worth its contribution margin (what a billable hour earns after direct cost);
   - when there is slack, an hour is worth about its loaded cost.
2. Agent and tool costs MUST be recorded at metered cost.
3. Hours freed by automation MUST count as value only to the extent they are redeployed to work that earns or saves money. Until measured, the redeployment factor SHOULD default to 0.5.

## 4. Display views

Informative.

- **Runway-days:** contribution ÷ average daily net burn, using a trailing six-month burn so lumpy or seasonal revenue does not whipsaw the view.
- **Margin-days:** for profitable firms (net burn at or below zero), contribution ÷ average daily gross margin.
- **Cash cycle:** for firms with long payment terms, the days between paying for work and being paid for it.

These views help people feel the scale of a decision. They MUST NOT replace contribution as the ranking unit.

## 5. Runway bands

| Band | Typical trigger | Effect on lane shares (suggested) |
|---|---|---|
| Emergency | Under 2 months of runway | Declared by a named person; keep-the-lights-on and collections first; expires automatically |
| Lean | 2 to 6 months | Grow-the-business held at its floor |
| Steady | 6 to 12 months | Default shares |
| Strong | Over 12 months, or profitable with reserves | Grow-the-business share raised |

Thresholds are set by the business and recorded in the Compass's measures.

## 6. The trust account

1. The trust account MUST be built only from externally observable signals. Suggested signals: renewal rate, referrals received, median response time, review or satisfaction scores, commitments missed, complaints and opt-outs.
2. An agent MUST NOT record a trust deposit. It may only read signals.
3. The cost of a trust event SHOULD be estimated as: probability of losing the affected client × that client's annual margin × remaining expected relationship length. This makes withdrawals weigh more than deposits in dollars.
4. Some events are checkpoints, not costs: a privacy breach, a confidential detail sent to the wrong party, a missed contractual commitment, or a public statement that breaks the business's stated boundaries. Any of these MUST stop the responsible agent seat until a person clears it.
5. In multi-line businesses, all lines draw on one shared trust account with a firm-level allowance.

## 7. Return on automation

Informative formula, normative components.

```
annual benefit = (hours freed × redeployment factor × capacity shadow price)
               + value of fewer errors + value of faster cycles

annual cost    = build + compute and tools + oversight + rework
               + re-validation + change management + memory upkeep
               + vendor reserve + energy and carbon cost

payback (months) = one-off cost ÷ monthly net benefit
```

1. Every automation proposal MUST state each component, including oversight (outputs per month × review minutes × reviewer rate) and re-validation (cost × frequency).
2. An automation SHOULD proceed only with a payback period the business states in advance (suggested for a small firm: twelve months or less from the first month of benefit), and SHOULD include a sensitivity run (for example, compute cost up 50 percent and redeployment factor halved).
3. The benefit MUST follow the ramp. A seat earns nothing while it observes, part of the benefit while a person approves every action, and the full benefit only in categories where it acts alone. A proposal that counts a full year of benefit from the first week is wrong.
4. One-off cost MUST include setup: the technical work, the owner's time on the Compass and the first evaluation set, and the approvers' time at each promotion.
5. The return on a seat MUST be measured against a baseline taken before it started (the Observer period), as net value over compute, review time and upkeep together. Return on compute alone ([operating-rhythm.md](operating-rhythm.md) §6) is a flag that prompts a look. It is not the measure of whether a seat pays.
6. Always-on agent activity SHOULD record estimated energy use and emissions alongside its money cost, using the provider's published figures where available.
7. The decision is usually most sensitive to the redeployment factor. A proposal SHOULD name who will fill the freed hours with valuable work.
