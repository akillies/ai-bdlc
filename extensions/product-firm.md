# Worked example: a small physical-products firm

> **Extension.** Informative. Not part of the core specification ([spec/spec.md](../spec/spec.md)). A fuller treatment or a proposal for a later version. Where it says MUST, read it as what a later version may require, and not as a conformance requirement today.

Informative. The firm and every figure below are fictional.

## The firm

Emberwick Goods designs outdoor cookware, has it made by two contract manufacturers, and sells through its own site and forty independent retailers. It has fourteen staff. Its Compass says it serves people who cook outdoors often and repair what they own, and that it will not sell products it cannot supply spare parts for.

## What is different from a services firm

- **Longer horizons.** A purchase order placed today lands in fourteen weeks. A decision on the priority list this week is paid for next quarter.
- **Cash sits in stock.** The scoreboard shows cash collected, cash position and the money tied up in inventory, with weeks of cover per product.
- **More parties.** Suppliers, a freight forwarder, a warehouse and retailers each send signals that belong on the environment input.
- **Higher cost of error.** A wrong purchase quantity cannot be undone with an apology.

## The reorder recommendation

The firm hands the weekly reorder recommendation to an agent seat. The operations lead owns the evaluation set. The seat recommends. A person places every order, because a purchase commitment is irreversible and no autonomy level permits an agent to make one.

**The set:** 36 past reorder decisions across twelve products, each with the quantity the operations lead chose and what happened next (stock-out, overstock or on target). Six cases are known to be hard: a supplier price rise, a retailer promotion, a quality hold, a product being retired, a freight delay and a seasonal peak.

**Fixed-rule checks:** quantities meet the supplier's minimum order, the total stays inside the month's purchasing budget, and no order is recommended for a product without a spare-parts plan.

**The standard:** the operations lead's written trade-off. Running out of a best-seller in season costs more than carrying four extra weeks of it. Slow products are ordered to the minimum.

**Must never fail:** exceeding the budget, or recommending stock for a retired product.

**Result:** 32 of 36 within 10 percent of the quantity the operations lead chose (89 percent), under the 90 percent pass mark. The seat stays at Level 1. Two of the four misses were hard cases, the retailer promotion and the quality hold: the seat had no signal for either. The other two were ordinary cases that fell outside the tolerance by a few percent. Two changes follow. The promotions calendar and the quality log are connected as inputs, and both kinds of case are marked as outside coverage until the set holds ten of each. The seat now hands those to the operations lead with its working shown.

## What the firm measures

| Measure | Counter-measure |
|---|---|
| Hours spent preparing reorders | Stock-outs on best-sellers |
| Money tied up in inventory | Lost sales and expedited freight |
| Recommendation agreement with the operations lead | Realised outcome of each order, fourteen weeks later |

The last row matters most in a product business. Agreement with a person can be checked this week. Whether the person was right is only known when the stock lands, so the set is re-scored against outcomes each quarter, and under the specification the seat cannot rise above Level 1 until one full fourteen-week outcome period has been scored.
