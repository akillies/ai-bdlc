# Changelog

Changes to the specification. Changes to normative requirements are listed first in each entry.

## Unreleased

- Needle, the desk's helper, is redrawn larger and rounder, with large eyes that look where its marker points, a blink and a smile.
- The README and AGENTS.md each say where to start: a row for an owner who is not technical, a table that picks between the paper steps, the desk and the command line, the `--lite` form for a small business, and a table from kind of business to line pack.
- `brief` names the founding documents nobody has approved yet, where it used to say that nothing needed the person.
- `init` refuses `--lite` together with `--domain`, where it used to ignore `--lite` without saying so.
- `desk` says plainly when its port is in use.
- A kind in the ontology may carry a description, other names and the source it was drafted from (`description`, `also_called`, `source`), and `validate` checks `ONTOLOGY.json` against a schema. `ontology propose --from` proposes many kinds from a file and approves none. An adapter proposes the terms in an NVIDIA Auto Ontology export as kinds and reports what has since changed at the source. Kit only, files written before this stay valid, and no requirement changes.

## 0.8.2 (2026-12-18)

Additions to the reference kit: signed acts, and a desk for a person who does not use the command line. The specification is unchanged at 0.8, no requirement changes, and no folder needs `migrate`. Both additions do nothing until a person turns them on.

- Signed acts, off by default. With `"signed_acts": true` in `policy.json`, an act by a person is accepted only with a signature made by a key registered for that person, and each entry the act writes keeps the signed statement and the signature (`signed`, `signature`). The signatures are OpenSSH's, made and checked by `ssh-keygen -Y sign` and `-Y verify`. The kit stays standard library only, holds no cryptography of its own and never opens a private key. The key is named by `BDLC_SIGNING_KEY` and is kept outside the folder.
- `keys` registers a person's public key, lists the keys in force and ends the requirement. Keys are record entries (`key_registered`). The first key in a folder is the decider's own and is taken on trust at its first use. A person's first key is registered by the holder of that first key, and a later one by the person, signed with a key they already have, or by the holder of the first key.
- An act without a valid signature is refused before anything changes, and the refusal is recorded (`unsigned_act`). Every act by a person is refused where `ssh-keygen` is not installed.
- `verify` checks every signature in the record against the keys in force when each entry was written. The gate checks the entries a request rests on, and `promote` checks a seat's evidence and approvals, so an approval or a promotion typed into the record file gives a seat nothing. `validate` reports a person who decides or approves and has no key.
- Once a key is registered the record keeps the requirement, and changing `policy.json` does not lift it. The holder of the first key ends it with `keys --end` (`signing_ended`).
- The record's form is unchanged at 3. Three kinds of entry are added: `key_registered`, `signing_ended` and `unsigned_act`. A signature, its statement and a registered public key are never erased.
- Over MCP the person server signs only when the key can be used without a prompt. Otherwise it refuses the act and gives the command the person runs from a terminal. Seat mode is unchanged.
- The limits are stated in the kit's README: an unencrypted key or an unlocked agent within the seat's reach gives no protection, a signature proves the key was used and nothing about what the person read, and without an anchor a record rewritten whole can lose its signing history.
- Where a folder requires signed acts, `validate` reports a record with no anchor, and an anchor kept inside the business folder. The anchor stays a choice of the deployment: the kit sets no default, because a file the seats' account can write protects nothing, and a default outside the folder would not travel with it.
- With the policy off, nothing is asked and nothing is added to the record.
- `desk` serves a desktop in a browser on this machine, for a person who does not use the command line: Setup, one question per screen, then the brief, the levers, the record, a check, people, compute and the stop. It is started for one named person and acts as that person. The page keeps no state, and every write names an action from a closed table and runs a kit command as a separate process, so no rule is applied differently by this route. It binds to 127.0.0.1, needs a token made at each start, and loads nothing from elsewhere.
- The desk has an assistant that runs on compute the business names for itself. The kit still holds no model and no key. The assistant has no tools, may propose one of a short list of setup steps for the person to run, and cannot propose an approval, a signature, a resume or a lever. Nothing is sent to a place the boundaries do not declare, and a key is read from an environment variable at the moment of a call and never stored or shown.
- The desk manages several places a model may run, each with its address, wire protocol, the models offered there and its key. One protocol is built in, and a second is one entry in a table. A key may be typed into the page. It is kept in the operating system's credential store, handed over on standard input, or else in a file only this account reads, or it stays in an environment variable. It is never returned to the page and never written to the business folder or the record.
- The desk enters each MCP server a seat may use in the register of what the business depends on, with the person who answers for it, and writes for each seat an MCP client configuration and a starting hook map. That hook map refuses every tool until a person writes a rule for it.
- A small helper sits on the desktop, a brass compass called Needle. A press gives one next step worked out by rule from the folder's state, with no model. Where a model is connected it also takes a question and hands it to the AI Terminal. It can be hidden, and the choice is remembered on the machine.
- An entry in the register may say what it touches, whether it reaches outside the business and which seats may use it (`owns --touches`, `--outside`, `--seat`). `owns change` alters an entry and leaves it in place. `validate` reports a seat named there that does not exist. Entries written before this are read as before. No requirement changes.
- `place` declares a place inference may run, in the boundaries, as a recorded change that clears their approval. Before this the only way was to rewrite the boundaries with `put`. No requirement changes.
- A guide to a first sitting at the desk, with pictures, and the desk shown in the README. The commands the desk shows name the folder as it was typed when the desk was started. An open balloon no longer covers the buttons of Setup.
- Two further proposals, RFC-0038 on profiles and RFC-0039 on bands for decision rights, both in draft.
- The script that draws the figures reads a module's imports as the kit's test does, and Figure 2 shows the new modules.

The kit's MCP server reports version 0.8.2. Tests: 211.

## 0.8.1 (2026-12-15)

A correction to the reference kit. The specification is unchanged at 0.8, no requirement changes, and no folder needs `migrate`.

- The screen for secrets (R-REC-9) also refuses a field whose name ends in a secret's name, as `portal_password` or `client_api_key` does, and a secret stated in a sentence as "the password is ...". Before this, such a request could be allowed and written to the record. No requirement changes.
- `stop` and `stop --resume` write nothing to the record when the seat is already in the state asked for, and say so. Before this, resuming a running seat added a second `resume` entry.
- A date shown from a record entry, and the week an entry is counted in, is the local date, as the date in `brief` already was. The record itself keeps UTC. Before this, an entry made in the evening west of Greenwich could be shown with the next day's date.
- A guide to connecting an agent as a seat through the MCP server (`docs/guides/agents-mcp.md`): starting the server, how a seat is named, a request that is allowed, one that is held and one that is refused, with the record entry each leaves, and what the server does not do.

## 0.8 (2026-12-15)

For any organization, with decision rights and the seams a later version builds on. A folder made with 0.7 works as it is; `migrate` marks it as 0.8. Ten requirements added, 88 in all, and 20 more in the optional direction layer.

- For any organization. The specification states that "business" means any organization that does work for others, and nothing depends on the work being sold. A business that does not sell its work leaves Stage 0 on a written commitment from an outside party (`attest first-commitment`) in place of a first payment (R-ADO-1, widened).
- Reach is written `one_party` and `many_parties`. `one_client` and `many_clients` are still accepted and mean the same.
- A business that lists one person confirms its own stated figures, the record says on each act that the person was alone, and the confirmation stops counting when a second person is listed (R-PRI-3, widened).
- A business folder declares its modules in `bdlc.json`, and a kit that lacks one refuses the folder and names it (R-EXT-1, new). Effect on conformance: one requirement added.
- Decision rights. A business may state, for each kind of decision, who proposes, who decides, who must agree, who gives input, who carries it out and who is told, in one governed file (`RIGHTS.json`). Exactly one listed person decides each, and a seat or a role is never named to decide or to agree (R-DEC-1, new). Where a row names a task category, a seat's request in it goes to the person named to decide, and an approval releases it only when everyone named as one who must agree has agreed to that exact request. One objection stops it (R-DEC-2, new; `agree`, record type `agreement`). The table takes effect only as the person who decides for the business last approved it (R-DEC-3, new; `sign rights`). A business that states none is read as before. Effect on conformance: three requirements added.
- The table can be read in the schemes an organization already uses: RACI, RASCI, RAPID, DACI, DARE and MOCHA (`rights --as`). The mappings are informative data in `kit/schemas/decision-schemes.json`, each with a note on what it loses, and are described in a new guide.
- A folder that declares its modules is run under exactly those. A module the kit has loaded and the folder has not declared changes nothing there, and its commands are refused. The person who decides declares a module with `modules --declare`, and the record keeps it (R-EXT-1, strengthened; record type `module_declared`). A layer placed in the kit or named in `BDLC_LAYERS` after a folder was made no longer applies to that folder until it is declared there.
- The folder's mark states its contract and kind (`apiVersion`, `kind`), a kit that does not know them refuses the folder, and `validate` reports a name the mark does not have. `profile` and `unit` are reserved in the mark.
- Any object in a governed file may carry `ext` for values of the business's own. Each name under it carries a namespace, `validate` reports one that does not, and the kit keeps `ext` when it rewrites a file (R-EXT-3, new). Effect on conformance: one requirement added.
- The names a record form keeps and leaves readable are published as data in `kit/schemas/record-form.json`. No hash changes.
- Each requirement in `conformance/requirements.json` names its family, its module and when it applies.
- A line pack for a non-profit organization or charity (`--domain nonprofit`): board support, fundraising and donor care, grants and funder reporting, programs and volunteers, with gift receipts, restricted funds and regulatory filings added to the common finance and risk roles. It states no country's law. Where a check depends on a regulator's rule, the organization names its own source of truth in the evaluation set.
- A pack may offer rows for the decision rights (`decisions` in the pack schema). A row names roles and never a person. `rights --propose PACK --by NAME` adds the rows the table lacks, with the person who decides for the business named to decide each, and the table then waits for approval like any other change. Nothing is added when a folder is made.
- A first-hour guide (`docs/guides/first-hour.md`) takes a new organization from nothing to a signed purpose and signed decision rights, worked with a fictional national non-profit.
- A module may make the gate more cautious about a request and never less (R-EXT-2, new; the `caution` function of a layer). Effect on conformance: one requirement added.
- `validate` reports a name in `policy.json` that the kit does not read, so a misspelt figure no longer looks set. A value of the business's own goes under `ext`.
- An action may state its `standing` and `subject_effect` from closed lists. They are recorded and read by no rule yet.
- The record's third form reserves thirteen names for work that reaches or comes from a party outside the business. No rule reads them yet.
- `statement` prints a one-page conformance statement from the folder and its record: the level reached, what is missing, who decides, what a person has approved and attested, and the hash of the last record entry. It is an account and not an audit.
- The levers page (`levers --html`, `hud`) is drawn as a 1992 desktop: windows, bevels and one typeface, in plain CSS with no script and no image. It shows what it showed before.
- The third form also reserves `span`, `rule_version` and `base_model`, for an account of a copy made from the record. No rule reads them yet, and no hash changes.
- Skill fill. `briefcase --suggest` lists the skills on offer that a role does not hold, from the shared skills and the kit's packs, and `briefcase --add` puts one in the role's briefcase, where it waits for the pack to be approved again. A seat cannot add one (R-ROL-8, strengthened).
- A skill may state the size of model it needs and the model version it was last proved on. A skill proved on another model than the one in use is reported each week.
- A skill may have a benchmark of real tasks with known good answers. It is reported as due for a bake off whenever the model changes, and a bake off scores the skill in use against any rewrite on every case and names the one that did best (R-EVL-6, strengthened; `bakeoff`).
- A routine may name the routines whose output it starts from, in its own role or another, and a link to a routine that does not exist is refused (`follows`).
- Shared skills in [community/skills/](community/skills/README.md), with the Dimmer as the first: it shapes what a seat says to a person by the hour of that person's day.
- Ten draft RFCs from field evidence, RFC-0019 to RFC-0028.
- The record has a third form. An entry is hashed under a prefix of its own, a record never returns to an earlier form, and an entry with text missing verifies only when a later entry says who removed it. An erasure now removes any key or number a seat supplied in free form, and the digest the record keeps of a request is salted, with the salt erased when the request is (R-REC-7, strengthened). Records written under the earlier forms verify as before.
- A secret is refused in every kind of entry, and contact details in every kind that carries what a seat wrote, by one check inside the write to the record (R-REC-8 and R-REC-9, strengthened).
- Whether a seat is stopped and what its budgets are is read from the record, so a change to the seat's own file neither resumes it nor raises a budget. A seat asks for itself only. A loop that changes one detail each time is stopped, and requests past the hourly limit leave one entry an hour (R-MET-4, strengthened; `set tokens_per_day`, `max_same_action_per_hour`).
- Stage 0 is read from the record. It is left with a Compass that is approved and unchanged, the decider's own attestations, and a case from real work (R-ADO-1, strengthened).
- A seat is handed its role pack and the table of where things are written as a person last approved them. A change that waits for approval adds nothing to a seat's instructions and takes nothing from them (R-ROL-8 and R-CTX-5, strengthened).
- A Compass that is not yet approved changes no other file. The line takes its money measure when the Compass is approved, as a recorded change (R-CMP-5, strengthened).
- Earlier versions of evaluation sets are kept inside the closed folder. `migrate` moves any that an earlier kit left under `history/` (R-EVL-2, strengthened).
- A bake off is recorded by a named person and counts only for the cases and the wording it was run on. A result is a literal pass or fail for each case (R-EVL-6, strengthened; `bakeoff --by`).
- A bake off is a guard against a skill getting worse, and no longer a contest of raw rates. The skill in use keeps its place unless a variant wins an exact paired test on the cases where the two differ, with a correction when several variants are offered. Every rate is printed with its interval. A pass on fewer than 20 decision cases, on fewer than three runs of each, or with a lower bound under the floor is reported as checked and not as proved. A benchmark may mark a case as one the skill must pass, and a case as one for development, which decides nothing. Cases that have chosen between variants three times give no more proof until fresh ones are added. A new model is compared with the last on the same cases, and a clear fall is flagged. A skill is proved for a model in a place. The record keeps the result of every case on every run (R-EVL-6, strengthened; `min_skill_cases_proved`, `min_runs_per_case`, `max_decisions_per_case_set`).
- A benchmark can be written out one case to a line for an evaluation tool, by a named person, and the record says so (`bakeoff --export`).
- An evaluation is recorded by a named person, and its entry keeps the result of each case, a digest of the set and the interval on the rate (`eval --by`).
- The week is an object of the core. A week belongs to one briefcase, a seat's or a person's, and is counted by the calendar. A listed person closes it with a retro (keep, change, correct) and a carry forward, and the record keeps a digest of both. A carry forward is capped, an item carried past three weeks is done, parked or left behind, and a seat's entry file shows what was carried as the person closed it. A carry forward changed after its close reaches no seat (R-RHY-1 and R-RHY-2, new; `week draft`, `week close`, `week open`; `max_carry_items_person`, `max_carry_items_seat`, `max_weeks_carried`).
- Leaving behind is a recorded decision with a reason. A lesson left behind leaves the guidance, the seat is told not to bring it back, a later proposal of the same thing is shown with the reason, and accepting it is recorded as a reversal (R-RHY-3, new; `lessons leave`).
- A monthly check reports, from the record, whether each lesson accepted was corrected again afterwards. A role's week is rolled up by routine, item and lesson and never by person, a person's retro and carry forward stay theirs, and people's hours that rest on fewer than three people are not shown above the person (R-RHY-4, new; `week month`, `week show`).
- A correction teaches by whichever command it is recorded, lessons that wait are in the accountable person's brief and are flagged after seven days, a proposal that repeats an earlier lesson names it, and accepted guidance is printed in the seat's entry file (R-LRN-2, strengthened; `log review --reason`, `lesson_max_age_days`).
- The carry forward note counts one calendar week, takes `--week`, lists the lessons that wait, and is never written over once it exists. Signing the priority list sets the week it is for.
- A figure stated looser than the specification allows is reported by `validate`, by name, with the figure that applies in its place. Until now it was replaced without a word (R-AUT-14, strengthened).

## 0.7 (2026-12-03)

From field evidence. A folder made with 0.6 works as it is; `migrate` marks it as 0.7. Entries already in its record cannot be erased, and every entry written from now on can. Eight requirements added and one strengthened, 78 in all.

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
