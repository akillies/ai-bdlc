# Business profiles

> **Extension.** Informative. Not part of the core specification ([spec/spec.md](../spec/spec.md)). A fuller treatment or a proposal for a later version. Where it says MUST, read it as what a later version may require, and not as a conformance requirement today.

Informative, with normative parameters where stated.

The lifecycle is the same for every business. Profiles set the parameters that differ: what limits throughput, how cash moves, what work depends on, which extra checkpoints apply and which outside signals matter.

| | Services | Software product | Physical product |
|---|---|---|---|
| Main constraint | People's delivery capacity | Engineering throughput | Lead times in supply and manufacturing |
| Cash dynamics | Utilisation, billing, collection | Recurring revenue, hosting and compute cost | Inventory and working capital, minimum orders, tooling spend |
| Dependencies | Staffing, client inputs | Code and services | Bill of materials, supplier availability |
| Extra checkpoints | Written acceptance criteria per engagement | Code review and testing (see AI-SDLC) | Design for manufacture, prototype, certification, first-article inspection |
| Key outside signals | Client and market | Users and competitors | Users, competitors, supplier power, commodity prices, logistics, tariffs, regulation |
| Time horizon | Weeks to months | Weeks to quarters | Months to years |

Requirements:
1. A business MUST declare its profile, or one profile per line in a multi-line business.
2. The capacity input in [priority.md](priority.md) MUST be computed from the profile's main constraint.
3. Physical-product businesses MUST model bill-of-materials dependencies in the capacity input and SHOULD include supplier power and input-price signals in the environment input.

## Blended businesses

Many businesses are more than one of these at once: a software company with an implementation practice, a maker of equipment with a field service arm, an advisory firm that also sells a product. Each line has its own economics, and the framework does not ask the business to pretend otherwise.

1. A business with more than one line MUST declare its lines. For each line it states the profile, the binding constraint, one money measure, one trust measure, and the share of shared capacity the line may claim.
2. Work is ranked within a line, against that line's own constraint ([priority.md](priority.md) §3 and §6). The lines are then compared on one stated basis, chosen by the business and written down: for example margin per unit of the pooled constraint, or a fixed allocation set at the quarterly review.
3. Each client has one account owner of record across every line ([compass.md](compass.md) §4). A line reaches another line's client through that owner.
4. Roles that serve every line (leadership, finance, people, risk) are held once. Roles that belong to a line carry its name.
5. A promise made by one line that another line must keep is a commitment, travels in a handoff, and is the first thing to go to the named decider when it cannot be kept ([roles-and-seats.md](roles-and-seats.md) §6).

Informative. In the kit, lines are declared in `lines.json` and each is loaded from a line pack. Packs stack on a common set of roles, and a business can write its own ([../kit/README.md](../kit/README.md)).

Notes:
- **Services:** delivery capacity is usually the binding constraint. Adding sales activity beyond capacity lowers quality and draws on the trust account.
- **Software:** AI-SDLC governs how the product is built; AI-BDLC governs what the business prioritises around it. Both share one company memory.
- **Physical products:** the same lifecycle with more steps, more parties and longer horizons. Decisions made today land months later, so grow-the-business work and scenario planning carry more weight, and working capital tied up in stock belongs in the cash and hours scoreboard.
