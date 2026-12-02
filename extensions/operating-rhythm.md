# Operating rhythm: the company comes to its people

> **Extension.** Informative. Not part of the core specification ([spec/spec.md](../spec/spec.md)). A fuller treatment or a proposal for a later version. Where it says MUST, read it as what a later version may require, and not as a conformance requirement today.

Informative. An earlier, fuller treatment of this subject. The requirements that bind are in [spec/spec.md](../spec/spec.md); where this document differs, the specification governs.

## 1. The idea

Informative. In most businesses people push tools. Nothing moves until someone remembers to open the dashboard, write the prompt or chase the thread, and context is rebuilt each time. A business run with agents can turn that round. The work is prepared before a person arrives, questions come with a recommendation attached, and each answer is kept so the same question is not asked twice.

A schedule alone does not achieve this. A job that runs at eight every morning whether or not anything has changed is a timer, and does not meet this requirement. The rhythm described here has five parts, and each is required.

## 2. The loop

| Part | What the business does | Requirement |
|---|---|---|
| Sense | Takes in events from its systems, clients and market | Every source MUST record its last reading. Silence from a source that should have spoken MUST be noticed and reported |
| Want | Holds its purpose and its vital signs | The Compass MUST be loaded whenever a seat starts work. Each vital sign (cash, capacity, trust, obligations due) MUST have a stated safe band |
| Choose | Decides whether anything needs attention, then what comes first | A cheap check MUST run before any costly work. "Nothing to do" is a correct and common result, and MUST be recorded as one |
| Act | Does the work its seats are permitted to do | Within autonomy levels and limits (see [checkpoints-and-autonomy.md](checkpoints-and-autonomy.md)). Initiative means noticing and proposing. It never means crossing a limit |
| Learn | Compares what happened with what was expected | Outcomes MUST be written back to the company memory as guidance, including what people rejected, edited or ignored. A person's correction becomes guidance when a person accepts it (see [provenance-and-memory.md](provenance-and-memory.md) §4) |

## 3. What wakes the work

1. Work starts for one of three reasons: a set time, an event, or a vital sign leaving its safe band.
2. Seats SHOULD rest by default. A seat with nothing to do consumes nothing.
3. When spend approaches its ceiling, the business SHOULD lengthen its cadence and say so, before cutting anything a client depends on.

## 4. Asks

An ask is a question a seat brings to a person.

1. Every ask MUST state the purpose it serves (a Compass field or a commitment), what is being decided, the options, the seat's recommendation with its evidence, and what happens if nobody answers.
2. An ask with no stated purpose MUST be refused by the system before it reaches a person.
3. An ask MUST go to the person who holds the decision in the role map, and to one person where possible.
4. Each person SHOULD have a daily limit on asks. Above it, asks are batched into the next brief unless a vital sign is out of band.
5. Every answer MUST be recorded with who gave it and why. A recurring answer SHOULD be proposed as guidance or as a rule, so the number of asks falls over time. The trend in asks per person is a measure of whether the framework is working.
6. An unanswered ask MUST NOT be treated as approval. Reversible internal actions on silent consent are the only exception (see [checkpoints-and-autonomy.md](checkpoints-and-autonomy.md) §5).

## 5. The brief

1. Each person with decisions to make SHOULD receive one brief at the start of their day: what was done since the last one, what changed in the vital signs, and the decisions waiting, most important first.
2. Routine work SHOULD be done before the brief, so that a person's first hour goes to judgment.
3. The weekly meeting (see [primer.md](../spec/primer.md)) is the brief for the business as a whole.
4. A business SHOULD also hold a monthly operating review and a quarterly review. The monthly review reads each line on its own measures, the counter-measures, and what each seat cost and returned. The quarterly review revisits the Compass's evolving fields, the allocation between lines, and which task categories to open or close to seats.
5. A report to a board, investors or lenders is prepared from the record and signed by a person. No seat signs or sends one.

## 6. Metabolism

Informative, with requirements marked.

A business that runs on agents has a running cost that must be earned back. That cost is physical. Every run spends tokens, tokens are compute, and compute is energy and hardware. What is kept spends storage. What a person has to read spends attention. Budgets on each of these keep what the business consumes in proportion to what it earns.

1. Agent and tool spend MUST have a ceiling set by a person, visible on the scoreboard, and adjustable at any time.
2. Every run MUST carry its cost (see [provenance-and-memory.md](provenance-and-memory.md) §3).
3. Spend SHOULD be reported against what it produced: revenue found or protected, hours redirected, knowledge added to the company memory. A seat whose yield stays below its cost over a stated period is reviewed like any other investment.
4. Work that improves the company memory, the playbooks or the evaluation sets compounds, because every later task starts from it. The priority list SHOULD credit that value, and the weekly meeting SHOULD protect time for it within grow-the-business work.

5. Each seat and each routine SHOULD have a token budget (or the provider's unit of use) per run and per period, set by the accountable person and enforced outside the agent. An overrun MUST be reported.
6. Context is part of the budget. A seat loads what the task needs and no more (see [portable-context.md](portable-context.md) §2). Loading the whole memory for a narrow task is waste, and cost per run makes it visible.
7. Recurring work SHOULD get cheaper. The cost per run of each routine SHOULD be tracked over time. Where the work varies little, the business moves it down: from the most capable model to a smaller one, and from a model to a template or a fixed rule, with the evaluation set rerun at each move. A routine whose cost per run rises while the work stays the same MUST be reviewed.
8. What is stored has a retention rule. Raw events MAY be compacted into views and summaries, provided the decision record and anything an audit needs are kept whole.
9. Energy use is recorded with money cost for always-on activity (see [currency.md](currency.md)).
10. Compute is allocated by impact. Token budgets SHOULD follow the priority list: work with the highest expected contribution gets the most capable models and the largest budgets, and low-stakes routine work gets the least. The scoreboard SHOULD show return on compute for each seat and each routine, as contribution in dollars (see [currency.md](currency.md)) divided by its compute cost, measured on outcomes and not on volume of output. It is a flag for attention. Whether a seat pays is judged on the fuller measure in [currency.md](currency.md) §7, which counts review time and upkeep and compares with a baseline.
11. A seat or routine with a high token spend and no measurable impact over a stated period MUST be brought to the weekly meeting, where it is cut, made cheaper, or kept for a stated reason.

## 7. Change at two speeds

1. The core of the business (the Compass's core fields, the chain of command, the list of decisions no agent may take) changes rarely and SHOULD need two named people.
2. The edges (playbooks, guidance, evaluation cases, cadence) change often, and MAY change on one accountable person's approval.
3. Tightening a limit takes effect at once. Loosening one is deliberate and recorded.
4. Superseded versions are kept. The exception is data the business has a duty to erase (see [security-and-privacy.md](security-and-privacy.md)).
