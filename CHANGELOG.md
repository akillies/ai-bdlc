# Changelog

Changes to the specification. Changes to normative requirements are listed first in each entry.

## Unreleased

- Skill fill. `briefcase --suggest` lists the skills on offer that a role does not hold, from the shared skills and the kit's packs, and `briefcase --add` puts one in the role's briefcase, where it waits for the pack to be approved again. A seat cannot add one (R-ROL-8, strengthened).
- A skill may state the size of model it needs and the model version it was last proved on. A skill proved on another model than the one in use is reported each week.
- A skill may have a benchmark of real tasks with known good answers. It is reported as due for a bake off whenever the model changes, and a bake off scores the skill in use against any rewrite on every case and names the one that did best (R-EVL-6, strengthened; `bakeoff`).
- A routine may name the routines whose output it starts from, in its own role or another, and a link to a routine that does not exist is refused (`follows`).
- Shared skills in [community/skills/](community/skills/README.md), with the Dimmer as the first: it shapes what a seat says to a person by the hour of that person's day.
- Ten draft RFCs from the first adopter, RFC-0019 to RFC-0028, and RFC-0029, which defines job, routine, skill, chain, conductor and the rest of the working vocabulary and plans what follows.

## 0.7 (2026-12-03)

From the first business to adopt it. A folder made with 0.6 works as it is; `migrate` marks it as 0.7. Entries already in its record cannot be erased, and every entry written from now on can. Eight requirements added and one strengthened, 78 in all.

- A person's details can be taken out of the decision record. Each entry is chained over a sealed form of its text, so the decider can erase what an entry says and the record still verifies, shows that text was removed and by whom, and keeps who decided what and every number (R-REC-7, `erase`). Entries written by 0.6 as first released cannot be erased.
- The boundaries may name classes of data the record refers to by reference only. A request about them that carries an email address or a telephone number is refused before it is written (R-REC-8).
- Stage 0, foundation, for a business still being formed: a Compass, a named decider, formation and a first paying customer attested, and one kind of task with a real case. The decider enters and leaves the stage, and both are recorded (R-ADO-1, `init --foundation`, `foundation`).
- A bet made before there is a baseline may set its bar at zero and give the date its number is due, and the business is told when that date passes (R-CMP-4).
- A business with one line has one money measure. When the Compass names it the line follows, and a difference is reported (R-CMP-5).
- A business says once where each kind of thing is written, and one place for anything in doubt. Every seat is told, with the rule that a seat which cannot write to the right place hands the text to its accountable person and writes it nowhere else. What sits in the folder and does not belong there is reported (R-CTX-5, `homes` in the boundaries).
- The cases a seat is tested on are kept from it by the kit itself: a new folder closes the evaluation sets to every seat, a folder that leaves them open is told, and a seat that asks for a set is given the standard and the teaching cases only (R-EVL-2, strengthened).
- A password, a key, a token or a one-time code never passes through a seat. A request that carries one is refused and is not written to the record (R-REC-9).
- A seat that loops is stopped by the gate: the same request too many times in an hour, or a day's budget passed. Only a person resumes it (R-MET-4, `tokens_per_day`, `max_identical_requests_per_hour`).
- A person may carry a title. It is a label and gives no authority (`people --title`).
- The gate governs seats. What a person does in their own name is never gated.

## 0.6 (2026-12-01)

First public release.

- One core specification, [spec/spec.md](spec/spec.md): 70 requirements, each tested or attested in the record by a named person. Compass, priority list, roles, seats and action catalogues, evaluation sets, four autonomy levels with a gate, approvals, promotion and demotion, the decision record, context and learning, rhythm and metabolism, duties to people, interfaces, conformance.
- The Business Priority Algorithm, [spec/direction.md](spec/direction.md): 20 tested requirements. Position, targets, goals from year to week, shares of effort with a research floor, a score with six computed inputs, allocation, each lever's return, drift and pivots, signals, experiments, voice, ownership. Optional.
- The bridge to AI-SDLC: a ladder modelled on its own, an audit export in its format, an adapter for work that crosses.
- A reference kit in standard-library Python: a rules engine in small modules (`kit/ARCHITECTURE.md`), an MCP server for agent seats and for people, a Claude Code hook, policy and AI-SDLC adapters, and packs for common roles and four lines of business.
- Three ways to extend the kit without changing its core: packs, adapters and layers (`kit/EXTENDING.md`). Each business folder states its specification version and can be migrated.
- Conformance fixtures and a requirement-to-test mapping, with a check that the specification and the mapping agree.
- A figure a person states that moves an item's own place needs a second listed person behind it. How forecasts on a lever turned out is kept by kind of work, never by person, and is reported beside each item without moving its score. Yield on the constraint is compared without regard to the unit. A share of effort is a ceiling. An approval records the hash of what was signed.
- A role's pack is its briefcase: routines, and the skills they call. When a role is left with no person its seat stands in, at the level it has earned, answering to a named person (R-ROL-8).
- A second person confirms an item's figures by a recorded act of their own, tied to those figures. People are added by the decider. An empty list is not signed. The upstream discount falls only on work that adds volume.
- Each person can read what the record shows about their own work and where it places them next (`mine`).
- A mistake in a file or on the command line is answered in one sentence, never a Python trace. A signature binds role packs and the voice file as well. A person who leaves stays the proposer of what they proposed.
- The business defines what engineering builds: a website, a back office or an internal tool is sent with who uses it and what it must do, and the approved Compass, voice and data rules cross with it as acceptance criteria (R-INT-3).
- Where inference runs is governed: the boundaries may name the places that may process each class of data, and the gate refuses an action whose data may not be processed where the seat runs (R-CTX-4).
- What the record shows about a person is used to run the process and to develop that person, never to rate, rank or pay, with stated limits on its use in discipline (R-PPL-3).
- A thesis with six dated ways to be shown wrong, a primer, templates, two worked examples, five practical guides and 18 draft RFCs.
