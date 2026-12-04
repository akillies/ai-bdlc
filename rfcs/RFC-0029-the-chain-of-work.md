# RFC-0029: The chain of work: jobs, routines, skills, and the briefcase that carries them

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-03
- **Affects:** spec/spec.md §6.2, §7, §9.3, §10.1 (R-ROL-8, R-EVL-6, R-CTX-5); spec/glossary.md; kit/schemas/role-pack.schema.json, skill-benchmark.schema.json; kit/core/roster.py, inventory.py, metering.py
- **Extends:** RFC-0028 (shared skills), RFC-0021 (promotion for routines already live), RFC-0017 (the knowledge store and retrieval). Related: issue #1 (a coordinating seat)
- **Note:** Parts 1 to 4 of the proposal are in the kit as of this draft. Parts 5 to 9 are proposals.

## Problem

The specification names roles, routines and skills and uses them correctly, and it has never said what each one is or how they relate. Three things follow from that gap.

First, a skill is written against the model of the day. When the model changes by a step, a skill can become dead weight or wrong, and nothing in a business notices until the work degrades. Second, work in a business is a long chain in which people and automations hand to one another, and the framework describes each link without describing the chain. Third, the working memory that lets the chain continue (what was decided, what is in motion, what carries into next week) has to live somewhere durable that the business chooses, and whatever actuates a task has to be able to reach it.

There is a fourth, and it is the one that will matter most. Today the routines in a briefcase know about one another because one person carries them all and weaves between them through the day. That weaving is moving to agents: a conductor that holds the day, splits a piece of work off to other agents, and gives each a combination of skills and a lens to work through. Several agent harnesses already run this way. The specification governs each seat and says nothing yet about the one that conducts them.

**Example.** An outreach routine drafts follow-up messages. A contact routine keeps track of who was last spoken to and about what. The first is far better when it starts from the second. Today nothing records that dependence, so nothing notices when the second stops running and the first carries on from stale ground.

## Definitions

These are offered as the working vocabulary for the specification. Each is stated so that it can be checked against a business folder.

| Term | Definition |
|---|---|
| **Job** | The standing responsibility of a role, as a person would recognize it from a job description. |
| **Routine** | One of the persistent, recurring parts of a job: a bucket of output and decisions that comes round on a calendar or on an event. A role's routines, taken together, are its job description in working form. |
| **Skill** | A sub-routine: a bounded procedure that a routine calls and that helps the routine get finished. A skill is written once and may be called by many routines. |
| **Shared skill** | A skill that is the same for every role, published as a template. It takes effect only inside an approved role pack (RFC-0028). |
| **Briefcase** | A role's pack: purpose, decisions kept by a person, routines, skills, guidance and handoffs. Whoever carries the role, a person or a seat, works from it. |
| **Home** | A durable place the business has chosen for one kind of thing it writes (R-CTX-5). The briefcase's files live in a home the business names. |
| **Actuation** | The carrying out of a routine or a skill by a seat, through the gate, at the level the seat has earned for that kind of task. |
| **Chain** | The ordered dependence between routines, within a role and across roles, including the links where a person hands to a seat or a seat to a person. |
| **Synergy** | The gain when one routine starts from another's output and so does better, or costs less, than it would alone. |
| **Weaving** | Moving between a role's routines through the day while carrying the context from one to the next. A person does it today; a conductor will do more of it. |
| **Lens** | A stated stance a seat works or reviews through: the criteria it applies and what it looks for. The same work passed through two lenses yields two readings. |
| **Conductor** | A seat whose own work is to split a piece of work among other seats, give each the skills and the lens for its part, and bring the results together. Also called a coordinating seat. |
| **Router** | The layer beneath the seats that decides which model, running in which place, serves each call. It is where compute is bought: a managed service that fronts many models, a business's own machines, or its own machines with a cloud provider added for the largest models. |
| **Step change** | A change of model large enough that evidence gathered on the earlier model no longer supports a claim about the later one (R-EVL-6). |
| **Benchmark** | For one skill: real tasks with known good answers, kept where no seat can open them. |
| **Bake off** | A recorded run of a benchmark that scores the skill in use, and any rewrite offered, on every case, and names the one that did best. |
| **Efficiency** | Return on what a routine or skill consumes: tokens, money, and the attention of the people in the chain. |

## Grounding

**Routines and sub-routines.** March and Simon (1958) described organizations as running on performance programs, and Nelson and Winter (1982) treated routines as the organization's memory, the place where what it knows how to do is kept. Feldman and Pentland (2003) separated a routine's ostensive side (the pattern as understood) from its performative side (what is done on a given day). A role pack holds the first, and the record holds the second. Simon (1962) showed why hierarchies of nearly decomposable parts are the stable way to build anything complex, which is the argument for skills as sub-routines: a skill can be rewritten and tested without disturbing the routine that calls it.

**Which work is routine.** Autor, Levy and Murnane (2003) divided tasks by whether they follow rules that can be written down. Their finding, that technology substitutes for the codifiable share of a job and complements the rest, is the economic basis for handing routines to seats and keeping judgment with people.

**The chain.** Thompson (1967) distinguished pooled, sequential and reciprocal interdependence, and Malone and Crowston (1994) defined coordination as the management of dependencies between activities. A link between routines is a declared dependency in their sense. Milgrom and Roberts (1990) showed that practices which are complementary pay off together and disappoint apart, which is a formal statement of synergy and a warning that routines evaluated one at a time will be undervalued.

**The briefcase.** Clark and Chalmers (1998) argued that an external store counts as part of a person's memory when it is always to hand and trusted. Hutchins (1995) showed cognition distributed across people and artefacts in a working team. A briefcase kept in a home the business owns meets both conditions and belongs to no vendor.

**Decay and comparison.** Sculley et al. (2015) described machine learning systems in which changing anything changes everything. A skill tuned to one model is such a system. A bake off is a controlled comparison on fixed cases (Kohavi, Tang, & Xu, 2020). Because both variants are scored on the same cases, the right test of a difference is one for paired proportions (McNemar, 1947), and with few cases an interval should be reported with the rate (Wilson, 1927).

**The people in the chain.** Human throughput is about ten bits a second (Zheng & Meister, 2025), and attention lingers on unfinished work (Leroy, 2009). Efficiency therefore has to count people's attention, and a chain that closes each week cleanly costs less of it.

## Proposal

MUST, SHOULD and MAY are used as in RFC 2119. Parts 1 to 4 strengthen existing requirements and add no identifier.

**1. Definitions.** Adopt the table above in the glossary. *Landed for Routine, Skill, Benchmark and Bake off.*

**2. Skills are sized and filled.** A skill MAY state the size of model it needs. A skill offered from outside a pack takes effect only when a listed person adds it and the pack is approved again (R-ROL-8). *Landed: `briefcase --suggest`, `briefcase --add`.*

**3. Skills are proved again at each step change.** A skill MAY have a benchmark. It is reported as due whenever the model in use is not one it has passed on, and a bake off chooses between a skill and its rewrite, the skill in use keeping its place on a tie (R-EVL-6). *Landed: `bakeoff`.*

**4. The chain is declared.** A routine MAY name the routines whose output it starts from, in its own role or another. An implementation MUST refuse a link to a routine that does not exist. *Landed: `follows` on a routine.*

**5. The chain is watched.** When a routine that others start from has not run within its cadence, an implementation SHOULD report each routine downstream of it as running on stale ground.

**6. Efficiency is reported along the chain.** Return on compute (§9.3) SHOULD be reportable for a chain as well as for a routine, so that a routine whose value shows only downstream is not judged alone.

**7. The briefcase reaches its home.** Where the boundaries name a home for working memory, a role's weekly carry forward SHOULD be written there, and a seat that actuates a routine SHOULD read it before it begins.

**8. The conductor.** A business MAY name a conductor. Three rules would bind it. A conductor MUST hand a seat only skills from that seat's own approved pack, with a lens stated in the handoff. For any piece of work, the autonomy allowed MUST be that of the lowest level held by a seat that touched it, so that a draft from a seat at Level 0 does not become an action by passing through a conductor that holds a higher level elsewhere. And every split and every joining of results MUST be a recorded handoff (R-ROL-3), so the chain can be read afterwards. This part answers issue #1 in outline and needs an RFC of its own before it is accepted.

**9. The router.** Three things this framework already holds are, together, a routing rule. A skill states the size of model it needs (part 2). The boundaries state which places may process each class of data (R-CTX-4). A bake off states which models a skill has been proved on (part 3). An implementation SHOULD export them as one routing table, as it already exports its rules as a decision table (R-INT-4), so that a router can choose the cheapest model and place that satisfy all three. A router SHOULD NOT move a skill to a model it has not been proved on for any work a seat does without per-action approval. The record SHOULD carry the model and the place that served each run, so that return on compute can be read by skill, by model and by place.

## Measurement and reporting

- **Skills.** For each bake off report the number of cases, each variant's rate, and for a rewrite the count of cases on which the two disagreed in each direction. With fewer than thirty cases, report the Wilson interval beside the rate and treat a difference as suggestive.
- **Chains.** Report, for each declared link, how often the downstream routine ran within one cadence of the upstream one.
- **Efficiency.** Report tokens and spend per accepted output, by routine and by skill, and the minutes of a person's review each consumed where the record holds them.

## Alternatives considered

- **Treat a skill as part of its routine and test only the routine.** Set aside because a failure then cannot be located, and a skill shared by five routines would be tested five times or not at all.
- **Retest every skill on a calendar.** Set aside because the cause of decay is a change of model. A calendar retests when nothing has changed and waits when everything has.
- **Infer the chain from the record.** Set aside for now. Declared links are cheap and can be checked. Inference is worth a later look once adopters have records long enough to mine.

## Effect on conformance

Parts 1 to 4 strengthen R-ROL-8 and R-EVL-6 and are tested. Parts 5 to 9 would add requirements when accepted. No adoption level changes.

## Effect on AI-SDLC parity

None. The bridge is not touched.

## Limitations

- A benchmark of a handful of cases can show that a skill is broken. It cannot show that one variant is better than another by a small margin.
- A declared chain is only as true as the person who declared it.
- The conductor in part 8 is described from harnesses in use and from one adopter's plan. It has not been run under this framework's gate.
- The router in part 9 sits outside the kit. The kit can state the rule and read the record; whether a router obeys the table is the platform's to enforce and a person's to attest.
- Synergy between routines is easier to assert than to measure. Part 6 reports along a chain and does not attribute value between its links.
- The definitions come from one adopter's practice and one author's field work. They should be tested against businesses that divide jobs differently.

## Evidence

One adopter, a small firm still being formed, running the kit. Its routines were written from interviews with the people who hold each role. What would show this was a mistake: adopters do not write benchmarks because the cases cost more to gather than a bad skill costs to tolerate; bake offs rarely change which variant is in use; or declared links go stale faster than they are maintained.

## References

Autor, D. H., Levy, F., & Murnane, R. J. (2003). The skill content of recent technological change: An empirical exploration. *The Quarterly Journal of Economics, 118*(4), 1279–1333.

Clark, A., & Chalmers, D. (1998). The extended mind. *Analysis, 58*(1), 7–19.

Feldman, M. S., & Pentland, B. T. (2003). Reconceptualizing organizational routines as a source of flexibility and change. *Administrative Science Quarterly, 48*(1), 94–118.

Hutchins, E. (1995). *Cognition in the wild*. MIT Press.

Kohavi, R., Tang, D., & Xu, Y. (2020). *Trustworthy online controlled experiments: A practical guide to A/B testing*. Cambridge University Press.

Leroy, S. (2009). Why is it so hard to do my work? The challenge of attention residue when switching between work tasks. *Organizational Behavior and Human Decision Processes, 109*(2), 168–181.

Malone, T. W., & Crowston, K. (1994). The interdisciplinary study of coordination. *ACM Computing Surveys, 26*(1), 87–119.

March, J. G., & Simon, H. A. (1958). *Organizations*. Wiley.

McNemar, Q. (1947). Note on the sampling error of the difference between correlated proportions or percentages. *Psychometrika, 12*(2), 153–157.

Milgrom, P., & Roberts, J. (1990). The economics of modern manufacturing: Technology, strategy, and organization. *The American Economic Review, 80*(3), 511–528.

Nelson, R. R., & Winter, S. G. (1982). *An evolutionary theory of economic change*. Harvard University Press.

Sculley, D., Holt, G., Golovin, D., Davydov, E., Phillips, T., Ebner, D., Chaudhary, V., Young, M., Crespo, J.-F., & Dennison, D. (2015). Hidden technical debt in machine learning systems. *Advances in Neural Information Processing Systems, 28*.

Simon, H. A. (1962). The architecture of complexity. *Proceedings of the American Philosophical Society, 106*(6), 467–482.

Thompson, J. D. (1967). *Organizations in action: Social science bases of administrative theory*. McGraw-Hill.

Wilson, E. B. (1927). Probable inference, the law of succession, and statistical inference. *Journal of the American Statistical Association, 22*(158), 209–212.

Zheng, J., & Meister, M. (2025). The unbearable slowness of being: Why do we live at 10 bits/s? *Neuron, 113*(2).
