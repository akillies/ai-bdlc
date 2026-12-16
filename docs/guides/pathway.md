# The pathway: from owner-dependent to system-run

| Status | Version | Date |
|:--|:--|:--|
| Informative guide | 0.8 | 15 December 2026 |

Practical guidance that goes with the specification. The requirements that bind are in [spec/spec.md](../../spec/spec.md).

## 1. The idea

Every business already runs on accumulated know-how: how it wins work, delivers it, prices it and keeps clients. Most of that know-how lives in people's heads and in routine coordination: status updates, handoffs, follow-ups, re-keying, reporting. The pathway captures that know-how, writes it down, and hands routine work to agents under clear rules, one checkpoint at a time, with the cost and the result noted at each step.

## 2. The six stages

| Stage | What happens | Output | Measured by |
|---|---|---|---|
| 1. See it | Map how work flows: requests in, coordination steps, outputs; where hours go | A work and decision map; routine coordination identified | Share of hours in routine coordination; cycle times; handoffs |
| 2. Record it | Decisions, documents and outcomes captured in the company memory with their reasons | The decision record and a first Compass | Share of decisions recorded with reasons |
| 3. Write it down | Routine tasks and judgment patterns written as playbooks | A playbook library | How often a playbook reproduces people's outcomes |
| 4. Hand it off | Agents take routine coordination under earned autonomy | Agent seats with trust records | Cycle time; decision latency; share handled within autonomy; reversal rate |
| 5. Offer it | Business functions made available as services clients or partners can use (for example, scoping, onboarding, reporting) | A service layer others can call | Use; revenue or cost moved through it |
| 6. Improve it | Playbooks and agents improve with each engagement and are re-validated when the business or the models change | An operating model that improves with use | Quality of the operating model on audit; resilience to absence (see §4) |

The business measures most of these figures itself, from its own books and records. The kit reports reversal rate and return on compute for seats (see §5).

Stages apply to one process at a time. Invoicing may be at Hand it off while scoping is still at Record it. The specification sets levels of autonomy per seat and per category of work ([specification](../../spec/spec.md) §8.1). It does not define stages, so a business that uses both should decide for itself how they line up. Stage 5 (Offer it) is optional. It opens a new line of business and should be governed as one. It is an aspiration of the pathway: the specification has no requirement and the kit has no feature for services offered to clients.

## 3. Suggested checkpoints between stages

1. A seat should not receive a task category until an evaluation set for it has passed on held-back cases ([specification](../../spec/spec.md) §7 and R-AUT-11). Before that, a playbook should reproduce people's outcomes at a rate the business states in advance.
2. Every Hand it off proposal should state the expected benefit, the cost of the seat's compute, review time and upkeep, and how long until the benefit exceeds them (see [specification](../../spec/spec.md) §11).
3. Each handed-off process should be re-validated on a stated cadence and whenever the model, tools or process change. The specification counts evaluation evidence only for the model a seat now runs on, against the current version of the set, and within a stated period ([specification](../../spec/spec.md) R-EVL-6).
4. A seat that breaches a demotion trigger falls one or more levels ([specification](../../spec/spec.md) R-AUT-15). The business should then treat that process as back at Write it down.

## 4. Measuring the operating model itself

If the operating model is an asset, it needs a quality score.

- **Replay accuracy:** run a playbook on recent past cases and compare its output with what experienced people decided. Report the agreement rate by process.
- **Revealed Compass:** compare who the business served, refused and prioritized (from the decision record) with what the Compass says. A growing gap means the Compass or the behaviour needs attention.
- **Owner-absence test:** choose a process, have its usual holder stay away for a week, and record whether the work still finished and what was asked of the holder. The kit's `away` command records who decides for a person who is away. It does not test whether a process runs.

## 5. Measures reported at every stage

A business should report margin, revenue per person, cash collected and cash cycle, cycle time and decision latency from its own books, beside the kit's reversal rate and return on compute. The kit's weekly scoreboard takes one money figure and one trust figure ([specification](../../spec/spec.md) R-PRI-7). Figures should be reported together, so gains in speed or cost are never shown without their effect on quality and trust.

## 6. Language

These stages describe capacity redirected to more valuable work. What a business intends for the roles that change should be stated to its staff separately and in advance ([specification](../../spec/spec.md) R-PPL-2).

## 7. A first engagement for a small business

- **Week 1:** owner and one operator, a few hours. Write the minimum Compass. Pull recent invoices and a sample of time. List recurring tasks with who does them and for how long. Output: a one-page "how we make money and where hours go" sheet.
- **Month 1:** pick one money leak (overdue invoices, stalled proposals, dormant past clients). Agents draft; a named person approves and sends. Track cash collected and hours saved. Name a champion on the team.
- **Quarter 1:** review the decision record. Most small firms stay at drafting in every category in the first quarter, because promotion needs thirty completed items and a passed evaluation ([specification](../../spec/spec.md) §8.4). Raise autonomy in one category only if its record meets every criterion. Revise the Compass from what rejections taught. Add a second function. Report cash, hours and one trust measure to the whole team. Introduce the full priority list now that there is data for it.
