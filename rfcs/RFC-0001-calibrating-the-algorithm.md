# RFC-0001: Calibrating the Business Priority Algorithm

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-01
- **Affects:** spec/direction.md §5, §7, §8; kit/layers/direction.py

## Problem

The algorithm's weights were chosen by reasoning and have not been measured. Customer voice is 1.5 outside a band, focus is 1.5 for work that adds capacity at the constraint and 0.75 upstream of it, a structural advantage is 1.3, calibration is reported and not yet applied, and cost of delay runs over four weeks. The shares for run, grow, research and reserve are a person's judgment with no guidance on what they should be in each mode. A firm that adopts the layer today cannot tell whether a ranking it disagrees with reflects its business or these constants.

## Proposal

1. Move every weight into `policy.json` with the current values as defaults, so a business can change them with a reason on the record.
2. Record, for each ranked item, the factors that produced its score, and for each closed forecast the realized value. After two quarters, publish the correlation between each factor and realized return.
3. Add a suggested share profile for each mode (survive, sustain, grow), stated as a starting point a person approves, with the source of each figure.
4. Replace the step functions (1.0 or 1.5) with a graded response to how far a signal sits outside its band, if the data supports it.

## Alternatives considered

Leave the constants fixed until evidence arrives. This keeps the layer simple and risks firms rejecting it over a number nobody defends. Learn weights automatically from outcomes. Set aside: a small firm has too few outcomes, and a weight no person chose is a judgment made by the tool.

## Raised in review and not yet resolved

An adversarial review on 1 December 2026 led to corrections in version 0.6: shares treated as budgets, urgency counted once, calibration applied in full, and focus aligned with the theory of constraints. These points from the same review remain open.

1. **The entropy tax follows the owner, whatever the item needs.** It lowers an item when its owner has decisions waiting, even if the item needs no decision from that person, and it can be avoided by naming a different owner. It should apply only to items that need the owner's decision.
2. **Drift changes currency on one logged hour.** Once any hours are logged, effort counted only in tokens leaves the shares. Drift should be computed per currency, or the plan should state which one it uses.
3. **The chain is a simple picture.** It has no notion of how long a sale or a job runs, of seasons, or of the difference between demand and capacity.
4. **Items are ranked as if independent.** A bid that needs a hire first is not visible as such.
5. **Value is not adjusted for risk.** Contribution is weighted by likelihood, and neither the spread of outcomes nor irreversibility reaches the score. Irreversibility is weighed only at the gate.
6. **The position knows cash and runway only.** Receivables, payables and credit lines are not modelled.
7. **Sensitivity.** Stated value varies far more than the adjustments, so a published sensitivity test should show how often an adjustment changes the order.

A second and a third review on 2 December 2026 led to further corrections: a stated figure or link needs a second listed person, forecasts are kept by lever and reported without moving the score, yield on the constraint is compared without regard to the unit and only among ranked work on a binding constraint, a share of effort is a ceiling that Research is exempt from, cash is counted after debt, and a signature binds the file that was signed. These points from them remain open.

8. **What a forecast realized is typed in.** The person closing a forecast enters the figure. It should be taken from the outcomes recorded against the item, the item should be marked done first, and a closure should be correctable with a recorded reason.
9. **A forecast can be changed before it closes.** The forecast is read from the list at closing. It should be fixed when the item first appears on a signed list, and an item that leaves the list with a forecast should be closed or written off.
10. **Places are not effort.** The list has no measure of an item's size, so a share of places is only a proxy for a share of effort. An optional effort figure on each item would let the portfolios be interleaved on effort.
11. **The discount upstream of the constraint is blunt.** It falls on any item on an upstream lever, including one that improves what reaches the constraint. It should fall only on work that adds volume there.
12. **The second person is a name on the item.** Confirmation is a listed name different from the proposer's, typed into the list, and the signed weekly review is what stands behind it. A recorded act by the second person, tied to the figures confirmed, would be stronger. Any listed person can also add a person.
13. **The largest movers are the proposer's.** Contribution, urgency, Compass fit, capacity, the goal served and the lever are stated by the proposer and checked by the weekly review alone. Evidence for a forecast is optional.
14. **When calibration should apply.** It is reported and not applied. Applying it needs realized figures taken from recorded outcomes, a window, a cap on the weight of one closure, and a rule for a lever one person works alone.
15. **Smaller points.** A goal in a portfolio with no share deserves a flag. A firm with negative cash and a profit is told to sustain with no flag. An item's lane is not compared with its portfolio. Ties in the divisor sequence rest on floating-point equality.

## Effect on conformance

R-DIR-12 and R-DIR-13 keep their wording. A requirement is added that every weight be stated in policy and that a change carry a reason.

## Effect on AI-SDLC parity

AI-SDLC's product algorithm faces the same question for its own exponents. A shared method for calibrating both would let a company compare them.

## Evidence

None yet. The first evidence will come from the author's own firm. The proposal is wrong if stated overrides stay rare and rankings are accepted without calibration.
