# From specification to mechanism

> **Extension.** Informative. Not part of the core specification ([spec/spec.md](../spec/spec.md)). A fuller treatment or a proposal for a later version. Where it says MUST, read it as what a later version may require, and not as a conformance requirement today.

Informative. For each part of the specification: what enforces it, and what stays with a person. "Enforced" means the kit refuses or flags a breach and a test covers it, inside the trust model stated in the [kit README](../kit/README.md): the kit applies rules, and the platform supplies identity and isolation. "Structured" means the kit gives the requirement a file, a schema and a place in the record, and a person supplies the judgment. "Guidance" means the requirement is met by people and has no mechanism yet.

| Specification | Requirement | Mechanism | Status |
|---|---|---|---|
| Compass | Six fields, core or evolving, approved by a person, versions kept | `compass` schema; `put` keeps each version; `sign` records the approval with the file's hash | Enforced |
| Compass | Drift review; pivot review by every owner | Recorded by people | Guidance |
| Priority | Multiplicative formula; zero on fit or capacity parks the item; yield per unit of the binding constraint | `rank` | Enforced |
| Priority | Obligations scheduled ahead of ranked work | `rank` | Enforced |
| Priority | Team judgment bounded; proposer does not score | `validate` | Enforced |
| Priority | Tiered mode until the data exists | `rank` in tiered mode | Enforced |
| Priority | Parked list with reason and re-check date | `rank`, `validate` | Enforced |
| Priority | Weekly review with a named decider | `conformance` | Enforced |
| Priority | Blind re-scoring; forecast accountability; override counting | Record fields | Structured |
| Currency | Contribution in dollars; runway band | `PRIORITIES.json`, `set runway_band` | Structured |
| Currency | Trust account from external signals only | `log measure` by a person | Structured |
| Evaluations | Set per category with standard, cases, pass mark, owner | `evaluation-set` schema | Enforced |
| Evaluations | Boundary case, must-never-fail cases, held-back cases | `validate` | Enforced |
| Evaluations | A seat does not score itself; every case scored; results from held-back cases | `eval`. That the named scorer did the scoring is taken on trust | Enforced |
| Evaluations | A must-never-fail failure blocks promotion | `eval`, `trust` | Enforced |
| Evaluations | No autonomy without a passed set | `validate`, `trust`, `conformance` | Enforced |
| Evaluations | Outside coverage goes to a person | `gate` treats a case as outside coverage unless a person's rule says otherwise. The rule is per kind of action, and case-by-case coverage is the adopter's | Structured |
| Evaluations | Scorer models checked against people | Recorded by people | Guidance |
| Autonomy | Seats start at Level 0 or 1; levels change only by recorded promotion or demotion | `register`; levels held in the record; `validate` and `gate` reject a seat file that disagrees | Enforced |
| Autonomy | What each level may do | `gate` | Enforced |
| Autonomy | A seat does not set the stakes of its own work | `act` and the action catalogue a person writes; the MCP server refuses risk inputs from a seat | Enforced |
| Autonomy | What no level permits | `gate` | Enforced |
| Autonomy | Stakes routing with fixed floors; the more cautious rule wins | `gate` | Enforced |
| Autonomy | Approval cap per person; the seat pauses | `gate` | Enforced |
| Autonomy | Promotion: count, rates, confidence bound, time, evaluation and shadow run on this seat and its current model, outcomes scored, recorded baseline, two named approvers | `trust`, `promote` | Enforced |
| Autonomy | A person's approval releases one exact action, shown in full, once, for a limited time, and is void after a stop or demotion | `gate`, `act`, `approve`; the hook binds a hash of the tool input | Enforced |
| Autonomy | Work a person must lead is never released to a seat | `gate` | Enforced |
| Autonomy | A seat cannot improve its own measured rates by asking more often | Reversal rate counts reviewed and outward actions only | Enforced |
| Autonomy | Demotion triggers, cooldown, count reset, queued actions held, notification | `watch`, `demote`, `log incident`, `brief` | Enforced |
| Autonomy | The incident joins the evaluation set before promotion | `trust` | Enforced |
| Autonomy | Unannounced model change returns the seat to Level 1, and evidence is rebuilt on the new model | `watch`, `set model_version`, `trust` | Enforced |
| Autonomy | Policy figures may be made stricter and never looser | `policy.json` is clamped to the suggested figures | Enforced |
| Autonomy | Aftermath: a person decides who is contacted | Notified in the record | Structured |
| Record | Append-only, every action that passes the gate and every approval, who and on what basis | `record/decisions.jsonl` | Enforced |
| Record | Alteration is detectable; removal is detectable against an external anchor | Hash chain, write lock, `BDLC_ANCHOR`; `verify`; the gate refuses while the record is not intact | Enforced |
| Record | Approvals are signed by the person who gave them | Names are taken on trust | Guidance |
| Record | Cost on every run; attribution key | `log`, `to-engineering` | Structured |
| Memory | A person's correction becomes guidance only when a person accepts it | `approve --reason`, `lessons` | Enforced |
| Security | Text a seat writes reaches a person marked as unverified, bounded and on one line | `brief`, `lessons`, the MCP server's instructions | Enforced |
| Record | PROV and OpenTelemetry export | Kind-level mappings only; no exporter yet | Guidance |
| Roles | Role map; every seat reports to a person | `validate` | Enforced |
| Roles | Role pack per role, approved | `role-pack` schema; `put` and `sign` | Enforced |
| Roles | A departed person's approvals lapse; their seats pass on or stop | `people --remove` | Enforced |
| Scale | A business with one person records a waiver and names an outside person | `waive-second-approval` | Enforced |
| Profiles | A blended business declares its lines, each with its own constraint and measures | `lines.json`; stacked packs | Structured |
| Roles | Handoff contract; missing field returned | `log handoff` | Enforced |
| Roles | When roles disagree: order of precedence, named decider | `role-map` decider; order applied by people | Structured |
| Tribal knowledge | Capture, register, promotion to guidance | Role pack guidance; working knowledge file | Structured |
| Rhythm | A cheap check first; "nothing to do" recorded | `watch` | Enforced |
| Rhythm | The brief; asks to the right person with a cap, each with purpose, options, recommendation and default | `brief`, `approve`, `ask`, `answer`; over MCP in person mode | Enforced |
| Rhythm | Spend ceiling, token budgets, overruns reported | `gate`, `watch`, `set`, on figures the harness reports. Metering at the provider or a gateway is the adopter's | Structured |
| Rhythm | Return on compute; spend with no impact goes to the meeting | `compute`, `watch` | Enforced |
| Rhythm | Tightening at once; loosening with a reason | `set` | Enforced |
| Portable context | Orientation set, entry file, zones named | `init`, `entry`, `boundaries` schema | Enforced |
| Portable context | Zones enforced outside the agent | Attested in the boundaries file; done on the platform | Structured |
| Portable context | Carry forward each week | `carry` | Structured |
| Portable context | Routing by model tier | Tier on each seat | Structured |
| Implementation | The stop, tested on a schedule | `stop`, `stop-test`, `conformance`. The test covers the gate; each harness is tested by the adopter | Enforced |
| Implementation | Ontology grows by approval | `ontology` | Enforced |
| Implementation | The rules can be loaded into a policy engine | `bdlc_policy.py table` | Structured |
| Human interface | One view; levers a person can move | `levers`, `set` | Enforced |
| Human interface | Attention budget; generative display | Approval cap; static view | Structured |
| Bridge | Work crosses with its context; a parked item does not cross | `to-engineering` | Enforced |
| Bridge | Results return under one key | `from-engineering` | Enforced |
| Bridge | Chain of command; ladders kept in step across both | Configured by the adopter | Guidance |
| Bridge | The business record is readable by AI-SDLC's audit verifier | `audit-export`, checked against AI-SDLC's published vectors | Enforced |
| Bridge | A work item becomes a backlog task and its state returns | `bdlc_sdlc.py task` and `status` | Enforced |
| Adoption | The work with people: sponsor, consultation, manager preparation, adoption measures | People | Guidance |
| Security and privacy | Untrusted input is data; data classes; outbound rules | Entry file; gate floors on data and reach | Structured |
| People | Protection from misuse of data; consultation | People | Guidance |
| Accountability | Named person per seat; model and version recorded | `seat` schema; `watch` | Enforced |
| Regulated | Regulatory packs; category caps | `set max_level` | Structured |
| Inter-firm | Disclosure and rules between firms | People and contracts | Guidance |
| Decisions | Consequential decisions with options and a record | `log note`; the record | Structured |

Of 74 rows, 48 are enforced, 18 are structured and 8 are guidance. The guidance rows are obligations between people, which a tool should record and should not decide.
