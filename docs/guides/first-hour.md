# The first hour

| Status | Version | Date |
|:--|:--|:--|
| Informative guide | 0.8 | 15 December 2026 |

Practical guidance that goes with the specification. The requirements that bind are in [spec/spec.md](../../spec/spec.md).

This guide takes a new organization from nothing to a governed folder in about an hour. The worked example is a new national non-profit, the Northern Reading Society, which is fictional. A firm that sells its work follows the same steps with a different pack.

At the end of the hour the organization has named its people, written and signed its purpose, stated who decides what, and watched one agent seat ask to do something and be told to wait. No agent has acted. That is the intended result: an agent earns the right to act later, on evidence, one kind of task at a time.

## Before starting

You need Python 3.10 or later and a copy of this repository. Nothing else is installed. The commands below are run from the repository's top folder.

Three people are involved in the example. Use the names of your own.

| Person | Part |
|:--|:--|
| Ada Okafor | Chair of the board. She starts the folder and decides for the organization |
| Chloe Singh | Executive director |
| Ben Tremblay | Treasurer |

Decide where the folder will live before you make it. The folder holds the organization's record, and some organizations are bound by rules on where records are kept. A registered charity in Canada, for example, must keep its books and records at its Canadian address, and the Canada Revenue Agency states that records kept outside Canada and reached electronically from Canada do not meet that rule ([Books and records](https://www.canada.ca/en/revenue-agency/services/charities-giving/charities/operating-a-registered-charity/books-records.html)). Check the rule that applies to you. The folder is plain files, so it can live wherever the rule requires.

## 1. Make the folder (5 minutes)

```
python3 kit/bdlc.py init society --name "Northern Reading Society" --domain nonprofit --owner "Ada Okafor"
```

```
Created Northern Reading Society in society: 12 roles, 12 agent seats, 32 kinds of task. Every seat starts as an Observer.
Nothing is approved yet. Ada Okafor answers for all of it.
```

The `nonprofit` pack lays down five roles: board support, fundraising and donor care, grants and funder reporting, programs, and volunteers. It is laid over the roles every organization has, such as leadership, finance, and risk and compliance, and it adds gift receipts, restricted funds and regulatory filings to those. Each role has one agent seat, and every seat starts at the lowest level, where it may only watch and draft.

The pack states no country's law. Where a check depends on a regulator's rule, such as what a donation receipt must contain, the organization names its own source for that rule later, when it fills in the evaluation set for that kind of task.

## 2. Remove what you do not have (5 minutes)

The common roles are written for any organization, and two of them rarely fit a non-profit. Retire a role you do not have. Nothing is deleted: the record keeps what was there.

```
python3 kit/bdlc.py retire society --role sales --by "Ada Okafor" --reason "nothing is sold"
python3 kit/bdlc.py retire society --role support --by "Ada Okafor" --reason "no clients after a sale"
```

Keep `marketing` if the organization communicates with the public, which most do.

## 3. Name the people (5 minutes)

```
python3 kit/bdlc.py people society --name "Chloe Singh" --title "Executive director" --by "Ada Okafor"
python3 kit/bdlc.py people society --name "Ben Tremblay" --title "Treasurer" --by "Ada Okafor"
```

Only a listed person can approve, decide or agree. An agent seat can do none of these, and the tools refuse a seat that tries.

## 4. Write the purpose and sign it (20 minutes)

The Compass is the first thing every seat reads. It is six short answers. This is the step worth the most time, and the board should see it before it is signed.

```
python3 kit/bdlc.py compass society --by "Ada Okafor" \
  --why "Adults who cannot read well are shut out of work and public life" \
  --who "Adults with low literacy" \
  --offer "Free one-to-one tutoring" \
  --wont "Charge a learner" \
  --bet "Tutoring by video reaches rural learners | Fewer than half of video learners finish a term" \
  --money-measure "Months of operating reserve" \
  --trust-measure "Complaints from learners, donors and funders"
python3 kit/bdlc.py sign society compass --by "Ada Okafor"
```

Each bet is written with what would show it has failed, after the bar. `--who`, `--offer`, `--wont` and `--bet` may each be given more than once.

## 5. State who decides what (15 minutes)

The pack offers twelve kinds of decision a non-profit usually has: purpose and strategy, the annual budget, who may approve what, payments, grant applications, reports to funders, donation receipts, appeals, public statements, who is served, regulatory filings, and accepting volunteers. Take them up:

```
python3 kit/bdlc.py rights society --propose nonprofit --by "Ada Okafor"
```

A pack never names a person, so every row arrives with Ada named to decide. Open `society/RIGHTS.json` and put the right person on each row. Each row's `about` line says who usually decides in organizations of this kind, as a prompt and not as a rule. In the example:

- Chloe decides grant applications, reports to funders, appeals, public statements, payments, who is served and accepting volunteers.
- Ben decides donation receipts.
- Ada keeps purpose and strategy, the annual budget, who may approve what, and regulatory filings, and takes each to the board.
- Ben must agree to every grant application and every report to a funder, because both carry figures he answers for.

A row for grant applications then reads:

```json
{
  "id": "grant-applications",
  "about": "Whether to apply, and what the application commits the organization to. Usually the executive director; the board for a large or new commitment.",
  "category": "grant-application-drafts",
  "decides": "Chloe Singh",
  "must_agree": ["Ben Tremblay"],
  "proposes": ["role:grants"],
  "gives_input": ["role:programs", "role:finance"],
  "carries_out": ["role:grants"],
  "is_told": ["role:board-support"]
}
```

Save the edited file through the tool, so the earlier version is kept and the change is recorded, then sign it:

```
python3 kit/bdlc.py put society rights --by "Ada Okafor" --file society/RIGHTS.json --reason "names set"
python3 kit/bdlc.py sign society rights --by "Ada Okafor"
python3 kit/bdlc.py rights society
```

Exactly one listed person decides each row. A board decides as a body, and the table names the one person who answers for taking the matter to the board and for recording what it decided. Name people who must agree sparingly, because every request of that kind waits for each of them. The [decision rights guide](decision-rights.md) explains the six parts and shows the table read as RACI, RAPID, DACI, DARE or MOCHA.

Until the table is signed it changes nothing. After a later edit, the last signed version stays in force until the new one is signed.

## 6. Watch a seat ask (5 minutes)

An agent connected to the folder asks before it does anything. You can make the same request by hand to see the answer it would get:

```
python3 kit/bdlc.py act society --seat grants-seat --action draft-grant-application-drafts \
  --summary "Draft of the spring application to the provincial literacy fund"
```

```
{
  "id": "r000028",
  "decision": "shadow",
  "reasons": [
    "stakes 2: fully-autonomous",
    "level 0: output is compared, nothing is acted on"
  ]
}
```

The seat is told to shadow. It may write its draft into its own workspace, where a person compares it with what a person would have written, and nothing leaves the organization. The request and the answer are both on the record. The person records the comparison against that request, `log shadow --on <its id> --result agree` or `--result differ`, and shadow agreement is computed from those comparisons, each request once.

A request made by hand, as here, is recorded as made by hand. It shows you the answer the seat would get and does not count toward the seat's level. Only a request the seat makes itself, through its MCP server or the pre-tool hook, counts.

When the seat has earned a higher level for this kind of task, a request that needs a person will go to Chloe, because the table names her, and it will wait for Ben's agreement before it is released.

## 7. See where you stand (5 minutes)

```
python3 kit/bdlc.py validate society
python3 kit/bdlc.py conformance society
python3 kit/bdlc.py verify society
```

`validate` reports anything malformed. `conformance` lists what remains before each level, in order. `verify` checks that the record has not been altered.

## What the hour did not do

It is as useful to know what is still open.

- No seat may act. A seat moves up one level at a time, for one kind of task, when a person has filled in that task's evaluation set with real cases and the seat has passed it. The [pathway guide](pathway.md) describes the stages.
- No role pack is approved. Each of the ten remaining roles has a pack that a person reads, corrects and signs.
- The boundaries are not signed. `BOUNDARIES.json` states what a seat may read and write. Read it with particular care where the organization holds information about donors, volunteers or the people it serves, and see the [security and privacy guide](security-and-privacy.md).
- The staff and volunteers have not been told. The [change guide](change.md) covers what to say and when, and `templates/staff-statement.md` is a starting text.
- No agent is connected. The [guide to connecting an agent](agents-mcp.md) does that through the MCP server, and the kit's [README](../../kit/README.md) describes the adapters.

## What earning Level 1 takes

A seat leaves Observer for one kind of task, and only that one, when the record shows enough of its own work compared with a person's. The kit starts from these figures, and a business may set stricter ones in `policy.json` but never looser:

- 30 of the seat's own requests compared one by one with what a person did, with at least 90 percent in agreement;
- 14 days at Level 0;
- an evaluation set for the task built from real cases, with at least 5 cases held back from the seat and one of kind `must_never_fail`, and a passing result scored by someone other than the seat;
- the Compass, the boundaries and the seat's role pack approved as they stand, and a baseline for the task's counter-measure.

Each comparison names the request it is about. `trust` lists every criterion with its figure and what is missing, and `promote` refuses until all are met. It also shows when the evaluation set last ran, gives the reason beside a wait that is only time, and points to `rehearse` when time is all that is left. Two different people approve, here the person the seat answers to and the owner of the evaluation set:

```
python3 kit/bdlc.py log society shadow --seat grants-seat --category grant-application-drafts \
  --on r000031 --result agree --by "Chloe Singh"
python3 kit/bdlc.py trust society --seat grants-seat --category grant-application-drafts
python3 kit/bdlc.py promote society --seat grants-seat --category grant-application-drafts \
  --approver "Ada Okafor" --approver "Chloe Singh"
```

Thirty is a floor, and it does not shrink for work that is rare. A grant application written once a week reaches thirty comparisons in about seven months, and a quarterly report to a funder would take seven and a half years. For work like that the organization has two honest choices. It can keep the seat where it is, drafting while a person decides, which is often the right place for rare work that carries weight. Or Ada, who decides for the organization, can record that evidence a person states counts here, for example a comparison of the seat's drafts against the last thirty reports the organization actually sent:

```
python3 kit/bdlc.py set society stated_evidence --value on --by "Ada Okafor" \
  --reason "funder reports are quarterly; drafts are compared against past reports"
```

The decision is in the record, `trust` shows which figures rest on stated evidence, and a promotion made on it says so in its own entry.

To see what a level would change before the evidence exists, rehearse it. `python3 kit/bdlc.py rehearse society --seat grants-seat` prints, for each action in the seat's catalogue, what the gate would answer at each level from 0 to the category's cap. It records nothing and permits nothing, and the seat stays where it is until `promote`.

A promotion can also take effect in steps. With `"ramp": {"fraction": 0.25, "days": 14}` in `policy.json`, for fourteen days after each promotion about a quarter of the seat's requests in that kind of task are judged at the new level and the rest at the level it left, each with a reason line that says so. Which requests fall inside is drawn with a key kept outside the folder, where the seat cannot read it: set `BDLC_RAMP_KEY` to a file in the same place as the anchor and run `python3 kit/bdlc.py ramp society key --by "Ada Okafor"` once, in a shell the seat's harness is not started from. `trust` shows the ramp and the day it ends, `watch` says when it has ended, and Ada can end it sooner with `ramp society end --seat grants-seat --category grant-application-drafts --by "Ada Okafor" --reason "..."`.

## The same hour for another kind of organization

Replace `--domain nonprofit` with the pack that fits: `professional-services`, `product`, `software-subscription` or `field-service`, or the path to a pack you have written. Give `--domain` once for each line of work. For the smallest possible start, `init --lite` makes one role, one seat and one kind of task. Step 5 applies wherever a pack offers rows for the decision rights. Where it offers none, write the table by hand, as the decision rights guide shows.
