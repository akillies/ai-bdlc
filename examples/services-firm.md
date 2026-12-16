# Worked example: a ten-person advisory firm

| Status | Version | Date |
|:--|:--|:--|
| Informative, fictional | 0.8 | 15 December 2026 |

In plain terms: a ten-person firm writes its one page, ranks its work, and hands one routine job (chasing overdue invoices) to an agent over five months, with a person approving every message until the record shows the agent can be trusted with first reminders. The first seat is where the method is built: the Compass, the brief, the approval routine and the habit of scoring cases. Those are built once and serve every seat after it, so the return grows from the second seat on. The first seat's own figures are under [What it returns](#what-it-returns-illustrative). A firm starting out should use the simple tiered list in the templates and ignore the scoring shown here until it has the records to support it.

Informative. The firm, its clients and every figure below are fictional. The numbers show how the parts fit together. They are not results.

## The firm

Quillhaven Advisory is a ten-person accounting and advisory practice. Its Compass says it serves owner-managed trades and construction businesses with 10 to 60 staff, and that it does not take one-off tax returns or work in sectors it cannot advise well. Its money number is cash collected each week. Its trust number is client complaints and reversals.

## One week's priority list

| Item | Compass fit | Value | Capacity | Environment | Team judgment | Priority |
|---|---|---|---|---|---|---|
| B. Proposal to a 40-person electrical contractor | 1 | $4,800 | 0.75 | 1.25 | 0 | 4,500 |
| A. Chase $38,000 of overdue invoices | 1 | $3,800 | 1 | 1 | +0.1 | 4,180 |
| D. Webinar for construction owners | 0.75 | $3,000 | 1 | 1 | +0.2 | 2,700 |
| C. Proposal to a large retail chain | 0.25 | $5,250 | 0.5 | 1 | 0 | 656 |
| E. One-off tax return for a walk-in | 0 | $900 | 1 | 1 | 0 | 0 |

Each item names the partner who proposed it. The team judgments on A and D and the tailwind on B were given by a second partner, who is named on the item, and they would not count otherwise ([specification](../spec/spec.md) R-PRI-3).

How the values were calculated:
- **A:** an expected write-off avoided of 5 percent of $38,000 ($1,900), plus a cost of delay of $475 a week over four weeks ($1,900). The $475 is the partner time spent chasing for each further week the work waits: five hours at $95. It leaves out the risk of a write-off, which the first figure already carries.
- **B:** a $24,000 engagement at a 50 percent margin, multiplied by the firm's 40 percent win rate with clients of this kind. A new reporting rule for contractors is the tailwind.
- **C:** a $60,000 engagement at a 35 percent margin, multiplied by a 25 percent win rate. It has the highest value on the list and ranks fourth, because it fits the Compass poorly and the firm lacks half the capacity it needs.
- **E:** sits in the "what we will not do" box, so its Compass fit is zero. It is parked with that reason.

No item states the units of a constraint it consumes, because the firm has not yet named its constraint. Once it has, the items that consume the constraint are compared by their yield per unit of it ([direction](../spec/direction.md) §8).

The quarterly payroll filing due on Friday does not appear in the ranking. It is an obligation, scheduled ahead of everything above.

## Handing off the invoice chase

The firm decides to hand item A's routine part to an agent seat. The practice manager owns the evaluation set.

**The set:** 40 past chases, of which 15 are held back: the seat never sees them and the playbook is never tuned on them. 28 were sent as written, 8 were edited by a person before sending (the edit is kept), and 4 are known to be wrong: a wrong amount, a client with an open dispute, a client on an agreed payment plan, and an invoice already paid.

**Fixed-rule checks:** the amount, due date and contact match the ledger. No message goes to an account marked disputed or on a payment plan.

**The standard:** the practice manager's one-page description of a good chase. It is firm with a client who has paid late three times and gentle with a client of ten years who has missed one invoice.

**Must never fail:** a wrong amount, or any chase to a disputed or payment-plan account.

| Run | Agreement | Must-never-fail cases | Outcome |
|---|---|---|---|
| 1, on the 25 working cases | 22 of 25 (88%) | One failure: chased the payment-plan client | Blocked. The playbook did not check the payment-plan register |
| 2, on the 15 held-back cases | 14 of 15 (93%) | All passed | Passed. The seat moves to a shadow run |

**The path the seat took.** Autonomy is earned one level at a time, and only work at the current level counts.

| Period | Level | What the seat did | Result |
|---|---|---|---|
| Month 1 | 0, Observer | Drafted every chase on live invoices without sending. People sent their own | 52 items. Its draft matched what the person sent in 50 (96 percent). One would have needed reversing (1.9 percent, inside the 2 percent limit for promotion) |
| Month 2 | 1, Junior | Drafted every chase. The practice manager approved each one before it went | 61 drafts. 58 accepted with no change or a minor edit (95 percent). No reversals |
| Months 3 and 4 | 2, Senior | Kept the receivables list current and prepared each week's chases on its own. Every message still approved before sending | 118 drafts. 114 accepted (97 percent). One reversal (under 1 percent) |
| Month 5 onward | 3, Principal, in one category | Sends first reminders itself and reports them | See below |

Fifteen held-back cases supported the move to drafting. Before the seat acted alone the set had grown from live work to 68 cases, 30 of them held back, and the seat passed it again. Each promotion was approved by the practice manager and the managing partner, cited the record above, and was written to the decision record. The lower confidence bound on each acceptance rate was above 0.80, the floor the firm set.

**The category it holds at Level 3:** first reminders, on invoices under 30 days overdue, to existing clients, on the thread the invoice was sent on.

**The edge, kept by people:** invoices over $5,000, anything 30 days or more overdue, any client marked sensitive, and any reply that is more than a payment confirmation. In its first month as a Principal the seat hands over 9 cases. Three of the decisions are added to the evaluation set. The one reversal in the 118 drafts at Level 2 is under one percent as counted, and 118 items cannot establish a one percent rate, so the firm goes on sampling one reminder in five.

## What it returns (illustrative)

The benefit follows the ramp. The seat earns nothing while it observes, about half while a person approves every message, and the full five hours a week only once it sends first reminders itself.

| | Year one | Year two |
|---|---|---|
| Hours freed | Month 1: none. Months 2 to 4: 2.5 hours a week for 13 weeks. Months 5 to 12: 5 hours a week for 31 weeks. Total 187 hours | 5 hours a week for 48 weeks: 240 hours |
| Benefit, at a 0.5 redeployment factor and a $95 shadow price | $8,900 | $11,400 |
| Setup | Three days of technical work and seven hours of the owner's time, at $95: $2,945 | None |
| Running cost | $1,800 tools, plus the time to hold the system (reading the brief, approving, scoring cases, re-validation): 9 hours a week for the 17 weeks of the ramp and 2.5 hours a week for the other 31, 230.5 hours at $95. Total $23,700 | $1,800 tools, plus 2.5 hours a week for 48 weeks at $95: $13,200 |
| Net | About minus $17,700 | About minus $1,800 |

Most of what the first seat costs is fixed: the brief, the approval routine and the habit of scoring cases are built once and serve every later seat, which also reuses the Compass and the harness. The return comes from the seats that follow. Taken alone, the first seat does not cover that cost in its first two years. A firm that expects to run one seat and no more should stay with the paper version. Half the freed hours are not counted at all, because the firm has not yet measured where they went, and the firm names who will use them before it starts. The hours to hold the system are the figure most likely to be wrong, in either direction, and are the first thing the firm measures. The cost lines include the approvers' time at each promotion. They leave out the weekly meeting, which the firm held before the seat existed.

Complaints and reversals in the category are reported beside the cash figure every week. If cash collected rises while complaints rise with it, the seat goes back to drafting.
