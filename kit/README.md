# The kit

| Status | Version | Date |
|:--|:--|:--|
| Reference implementation | 0.8 | 15 December 2026 |

The specification in a form that runs. Standard-library Python with no dependencies: a rules engine, an MCP server, stackable packs that lay down a business, adapters, and tests. It works on a folder of plain files, so it runs on a laptop, a small server or inside any agent harness.

```
kit/
  bdlc.py        the command-line tool. Every rule is reached through it
  core/          the rules engine: one small module per concern (see ARCHITECTURE.md)
  bdlc_mcp.py    the same tool as a Model Context Protocol server, for agents and for people
  desk/          the page the `desk` command serves: one HTML file, one stylesheet, one script
  schemas/       JSON Schema for every file in a business folder, and for packs
  domains/       the root ontology, the roles every business has, and one line pack per kind of business
  adapters/      a pre-tool hook, MCP client examples, an AI-SDLC adapter, an Auto Ontology adapter, a policy export, a notify adapter
  layers/        optional layers, each one file. The direction layer lives here (see EXTENDING.md)
  ruff.toml      the style the code is held to
  tests/         the test suite: most tests are refusals, and one fails if a requirement has no test
```

The kit is a reference implementation, provided as is under the licence, with no warranty. It applies rules. It does not supply an agent, connections to a business's systems, or identity. Read the [trust model](#trust-model) before relying on it. What it takes to run at each size of business is in [docs/implementation-paths.md](../docs/implementation-paths.md).

## Laying down a business

```
python3 kit/bdlc.py init acme --name "Acme" --lite --owner "Your Name"      # the smallest start: one role, one seat, one kind of task
python3 kit/bdlc.py init acme --name "Acme" --domain software-subscription --domain professional-services --owner "Your Name"
python3 kit/bdlc.py compass acme --by "Your Name" --why "..." --who "..." --offer "..." --wont "..." --bet "the bet | what would show it failed" --money-measure "..." --trust-measure "..."
python3 kit/bdlc.py conformance acme
```

`--lite` is the right start for a small firm. Add roles later with `pack` and `seat`. `compass` writes the Compass from six plain answers, with no file to edit.

`init` writes the whole anatomy: the orientation set, a role map, a role pack per role with its routines on a calendar, handoff contracts, an evaluation set outline per task category, an action catalogue per seat, one agent seat per role at Level 0, an ontology mapped to open vocabularies, a declaration of the business's lines, and an empty decision record. Everything arrives unapproved. `conformance` says what to do next.

### Packs stack

| Layer | Pack | Contains |
|---|---|---|
| Root | `core` | The kinds of thing every business knows about, mapped to open vocabularies |
| Common | `common` | Roles every business has: leadership, marketing, sales, finance, support, risk and compliance, people |
| Line | `professional-services` | Delivery, resourcing, engagement acceptance, change orders |
| Line | `product` | Operations and supply, product, stock, reorder, returns |
| Line | `software-subscription` | Product, customer success and renewals, implementation, solutions, partners, pricing, product marketing |
| Line | `field-service` | Dispatch, parts and warranty, service contracts, field quality |
| Line | `nonprofit` | Board support, fundraising and donor care, grants and funder reporting, programs, volunteers; gift receipts, restricted funds and filings added to finance and to risk and compliance |

Give `--domain` once per line of business. Each line is declared in `lines.json` with its own binding constraint, money measure and trust measure. A pack only adds what is missing and never overwrites, so `pack <folder> add --domain field-service --by "Your Name"` adds a line to a running business. `--domain` also takes the path to a pack file you wrote; `pack <folder> check --domain ./my-pack.json` validates it against [schemas/pack.schema.json](schemas/pack.schema.json). Remove roles the business does not have with `retire`.

A pack you load from a file is copied into the folder under `packs/`, so it is known afterwards by its name: `pack <folder> add --domain my-pack` and `rights <folder> --propose my-pack` work when the file it came from has moved. A pack file's name is 1 to 64 characters: letters a to z, digits, dots, dashes and underscores, starting with a letter or digit, and never the name of a pack shipped with the kit in any case; `pack check`, `pack add` and `init` refuse any other. A key the pack schema does not have is an error in `pack check`, in `pack add` and in `init`. Nothing in a pack is dropped without a message.

### Carrying what a business worked out to another business

`pack <folder> export --out ./our-way.json --name our-way --by "Your Name"` writes a pack from a running business. Give `--role` or `--category` one or more times to carry only part of it. Another business loads the file with `init <folder> --domain ./our-way.json --owner NAME` or `pack <folder> add --domain ./our-way.json --by NAME`.

| Carried | Left behind |
|---|---|
| Roles, with what each owns, proposes, hands up and keeps true | Every person's name, and every accountable person and owner |
| Routines with their playbook text, and skills | Lessons (a role's guidance) and working knowledge |
| For each kind of task: the standard, the pass mark, the fixed checks, what must never fail, and how many cases of each kind the standard was built on | Every case and its content |
| Action catalogue entries with their reach and stakes | Coverage, the tool and the class of data on each entry |
| Decision-rights rows, naming roles | Who decides and who must agree |
| | The record, everything under `workspace/`, keys, places, models and limits, the Compass, the boundaries, the priority list and the policy |

The export prints a count of each. Where the full name of a listed person or of the business stands in carried text, it is replaced with `[name removed]`, in any case and across any run of spaces. A capitalised first or last name of such a person on its own is replaced too, which also takes out an ordinary word that is the same as a name where it starts a sentence. A name inside a longer word is left. The export is not written if a name is still found. Playbooks and standards are otherwise carried as written, so read the file before you give it to anyone: the kit cannot know the name of a client. In the business that loads the pack, every accountable person and owner is the person named with `--owner` or `--by`, everything arrives unapproved and at Level 0, every action entry arrives outside coverage, and the decision-rights rows wait to be taken up with `rights <folder> --propose our-way --by NAME`. A role the business already has is left as it is, and `pack add` names it.

Do not copy an evaluation set or a role pack from one business folder to another by hand. Each business folder has an identity, taken from the first entry of its record, and `put` and the pack loader write it on every evaluation set, every case and every role pack (`business`). `put evalset:` refuses a set or a case that states another business, and `put role:` refuses a role pack that does. Where a document states no origin, as one from a folder made by an earlier kit, `put` still refuses it when its owner or accountable person is not listed in this business. A set copied in without `put` is caught later: `trust`, `validate`, `quality` and `foundation` do not count another business's cases as real cases here, and no seat is promoted on them. A folder made by an earlier kit needs no `migrate`: a document with no origin is read as this business's own, and is marked the next time a person changes it with `put`.

**Wiring.** `validate` checks each file against its schema. A JSON file a person edits that states one key twice in an object is refused by every reader in the kit, since readers differ on which of the two holds, and `validate` names it before anything else. `wiring <folder> [--seat SEAT] [--json] [--idle-days N]` reads across the files and lists, in plain sentences, what is declared and cannot be reached or reaches nothing. It writes nothing. It exits 1 when it finds a fault, so it can run in a pipeline, and 0 otherwise. Faults are a seat's catalogue that does not fit its schema or names one action twice (letter case, Unicode form and surrounding space do not count), which the gate refuses every request of that seat for until it is corrected; a catalogue action whose tool no register entry and no rule `harness` would write reaches; a `may_never` entry that matches no action, kind or tool name and is not a path; a rule in a hook map kept in the folder that is bound to an action no catalogue has, or that repeats another `select` than the catalogue's; a selector that holds an invisible character, or that leaves one call two actions; a kind of task in which a seat has actions and no listed person can approve; and a seat, role pack or role map that names a person who is not in the people file. Notices are a closed location that does not exist yet, a registered tool no action names, an evaluation set or entry that no action reaches or names an action no catalogue has, a kind marked personal data that no action names as its kind or data class, an action kind the ontology lacks, and a hand-written hook rule that matches no tool the folder names. A separate list shows fields the folder carries that the kit stores and does not act on yet, and another lists seats, actions, packs and ontology kinds that no record entry names in the last `--idle-days` days (default 90), as candidates to retire, once the record is itself older than that; before then it says nothing is judged idle yet. An ontology kind counts only if a record entry once named it and then stopped. Nothing is retired for you. Whether a money action's approver is also the seat's accountable person is not checked: the waiver of a second approval in the record applies to promotions, and no policy asks for a second approval of an action.

## Where things are written

A business folder governs the business. It is not where every note belongs. A business that keeps its knowledge in a store, its contacts in a system built for them and its work in a tracker says so once, in `BOUNDARIES.json`:

```json
"homes": {
  "places": {
    "folder": "This folder: Compass, priorities, roles, seats, evaluations, boundaries, policy, the record",
    "knowledge": "The company knowledge store. Search it first; replace an entry, never add a second copy",
    "contacts": "The store for companies and contacts. Everywhere else they are named by reference",
    "tracker": "Where work to be done is filed",
    "upstream": "The AI-BDLC project: an improvement any business could use goes there as an issue"
  },
  "default": "knowledge",
  "kinds": {"note": "knowledge", "research": "knowledge", "finding": "knowledge", "contact": "contacts",
            "task": "tracker", "improvement to the framework": "upstream"},
  "kept_here": ["README.md"]
},
"by_reference": ["contacts"]
```

Every seat's entry file then carries the table with one standing rule: a seat that cannot write to the right place gives the text to its accountable person and writes it nowhere else. `conformance` lists whatever sits in the folder that the folder does not govern, so a note saved where it was easier is seen the same week. `by_reference` makes the gate refuse a request that carries an email address or a telephone number for those classes of data, before it reaches the record.

## Changing and approving documents

Every governed document changes one way. `put` checks the new content against its schema, keeps the version it replaces under `history/`, clears any approval, and writes the change to the record. `sign` records a named person's approval with the file's hash.

```
python3 kit/bdlc.py get acme compass > compass.json        # edit it
python3 kit/bdlc.py put acme compass --file compass.json --by "Your Name"
python3 kit/bdlc.py sign acme compass --by "Your Name"
python3 kit/bdlc.py sign acme boundaries --by "Your Name" --mechanism "each seat runs under its own account"
python3 kit/bdlc.py get acme priorities > priorities.json   # add this week's items, then put it back
python3 kit/bdlc.py put acme priorities --file priorities.json --by "Your Name"
python3 kit/bdlc.py sign acme priorities --by "Your Name" --money 18400 --trust 0.94      # the weekly review; an empty list is not signed
```

Documents: `compass`, `boundaries`, `priorities`, `lines`, `role-map`, `policy`, `role:<id>`, `evalset:<category>`, `actions:<seat>`. People are added and removed with `people`, seats with `seat`, and levels change only by `promote` and `demote`. Over MCP the same three steps are `get_document`, `put_document` and `sign_document`, so a person can write and approve the Compass, the priority list and an evaluation set in conversation.

## Connecting an agent, and yourself, over MCP

`bdlc_mcp.py` serves the kit over the Model Context Protocol on stdio. It speaks the 2026-07-28 revision of the protocol and the earlier handshake, and a test drives it with the official MCP client library where that is installed. Who the caller is comes from how the server was started.

| Mode | Started with | Tools |
|---|---|---|
| A seat | `--seat finance-seat` | `orientation`, `list_actions`, `request_action`, `my_status`, `ask_person`, `propose_lesson`, `report_done`, `report_run` |
| A person | `--person "Mara Okafor"` | `brief`, `decide`, `answer_question`, `lessons`, `decide_lesson`, `get_document`, `put_document`, `sign_document`, `record_evidence`, `record_evaluation`, `record_second_opinion`, `trust`, `approve_promotion`, `levers`, `set_lever`, `stop`, `acknowledge`, `priorities`, `conformance`, `watch`, `send_to_engineering`, `record_from_engineering`, `confirm_item`, `my_record`, `away`, `checkpoint`, `plan`, `position`, `record_signal`, `layer_command` |

A seat is offered no tool that approves, promotes, signs or moves a lever. What a seat can write is limited and marked: questions and proposed lessons, which reach a person as text in square brackets labelled as written by the seat and unverified, and its own report of tokens used. Example client configurations are in [adapters/mcp/](adapters/mcp).

**How a seat works.** It calls `orientation` first. Before anything that changes something or leaves the business, it calls `request_action` with the name of an action and exactly what it intends to do. The action must be in the seat's catalogue, `actions/<seat>.json`, which a person writes: each entry fixes the task category, reach, reversibility, stakes and whether the case is inside evaluation coverage. The seat names an action and never supplies those. Its arguments are hashed and shown to the approver in full, and arguments too long to show in full are refused. Where an action names a `tool`, the arguments the seat gives are the input it will give that tool, field for field.

**How a person works.** `brief` shows what is waiting, with the full content of each action and its hash. `decide` approves, edits or rejects, and a reason becomes a proposed lesson. Seats bring questions with `ask_person`, and `answer_question` closes them. This covers the daily loop from the assistant a person already uses. Setting a business up, adding people and seats, and verifying the record are command-line steps.

**What MCP alone does not do.** A seat that calls `request_action` and then acts through some other tool is being asked to obey the answer. To make that binding, gate the other tools as well: the hook in [adapters/claude-code/](adapters/claude-code) matches any tool by name and by argument, including another server's tools, and a platform's MCP gateway can do the same from the [policy export](adapters/policy). The seat's catalogue is the one place a person writes what each tool call is worth: `harness <folder> --seat <seat> --out DIR` writes the seat's MCP client configuration and its hook map from the catalogue and the register of tools, as described under [One act, one approval](#one-act-one-approval).

## Operating a seat

**Time.** Autonomy is earned over calendar time as well as evidence. The suggested minimums are 14 days as an Observer, 28 as a Junior and 56 as a Senior. A business may lengthen them and cannot shorten them. `BDLC_TEST=1` with `BDLC_NOW` moves the clock for rehearsal and tests only.

**Who may decide.** A waiting item belongs to its approver. Only they can decide it, or a deputy recorded with `away --person P --deputy D --until DATE` while they are absent. An absence is recorded by the person who is away or by the business's decider, so nobody appoints themselves. An approver who wants a change can approve their own version in one step with `approve --outcome minor_edit --edited-args '{...}'`: the seat may then send exactly that content once.

**Rehearsing a level.** A seat earns each level over weeks of reviewed evidence, so an adopter cannot otherwise see what a higher level would change. `rehearse FOLDER --seat SEAT` runs the gate's own decision path for each action in the seat's catalogue (or the actions named with `--action`, or one request given with `--request FILE`) with only the level replaced, and prints the answer at every level from 0 to the category's cap, with the first reason. `--level N` shows one level and `--json` gives the same for a program. It writes nothing: no gate entry, no place in a person's queue, no spent approval, and the folder is unchanged. The catalogue overlay, the declared limits, the money rule and closed locations all apply as they do in a real request. The level is a parameter only `rehearse` passes. `gate`, `act`, the MCP server and the hook never do, and a request that carries a `level` or `as_if_level` field is judged at the seat's recorded level. An answer shown here permits nothing, and a request at a higher level still waits for the promotion that gives it.

**Replaying a change to the rules.** Before a person approves a change to a rule file, `replay FOLDER --replace policy.json=NEW.json` shows which past gate decisions would have come out differently with it. Name each changed file as `PATH=FILE` (`policy.json`, `BOUNDARIES.json`, `ONTOLOGY.json`, `bdlc.json`, `roles/role-map.json`, a file in `seats/` or `actions/`), and one to take away with `--remove PATH`. Both may be repeated. `--seat`, `--action`, `--since` and `--until` (dates, both included) narrow the entries, and `--json` gives the same for a program. Each past request goes through the gate's own decision path twice, under the folder's files as they stand and with the change made. Each entry whose answer differs is listed with the recorded answer, both new answers and their reasons. Those that would loosen come first, and among them those that would become a plain allow. The replay writes nothing in the folder, and a seat may not run it. It holds the folder's lock while it runs, so narrow it with the filters where the record is long.

Each request is judged at the moment it was made. The level, budgets, stops, queue, approvals, failures and hourly counts are the record's at that time, and the rules are the folder's files now, with and without the change. The files of that time are not kept, so an answer under the rules now can differ from the recorded one, and the replay lists those apart. A request made in a ramp after a promotion is judged at both of the ramp's levels, and its recorded answer is left out because it would show the draw.

What a replay does not tell you: each request is judged alone, so what a different answer would have led to is not followed. An entry is counted as not replayable, with the reason, where its text was erased, its arguments are not held in full, its seat's file is gone, the proposal gives a tool call's action another tool, or it was put to `gate` directly for an action whose catalogue entry the proposal changes. The record does not hold requests refused without an entry (a secret, contact details, the hourly limit) or refused by `act` or the hook before the gate, so a change that would now admit one is not seen. A request a hook rule put, or one put to `gate` directly, is judged on the values and paths it stated then. Levels, budgets, stops, a ramp's terms and `RIGHTS.json` change by a recorded or signed act, so a replay does not judge them. A change that alters no past answer may still alter a later one.

**Decision rights.** A business may state who has which part in each kind of decision, in `RIGHTS.json`: who proposes, who decides, who must agree, who gives input, who carries it out and who is told. Write it with `put FOLDER rights`, and the person who decides for the business approves it with `sign FOLDER rights`. Until then it changes nothing. Where a row names a kind of task, a seat's request in it goes to the person the row names to decide, and is released only when everyone named as one who must agree has agreed (`agree FOLDER ID --by NAME`, or `--object --reason`). A pack may offer rows for the kinds of decision its line of work usually has, naming roles and never a person. `rights FOLDER --propose nonprofit --by NAME` adds the rows the table lacks, each with the person who decides for the business named to decide, for that person to complete and sign. `rights FOLDER` prints the table in force, and `rights FOLDER --as raci` reads it as RACI, RAPID, DACI, DARE, MOCHA or RASCI. Over MCP a person agrees with the `agree` tool. Each person named under `is_told` (by name or by role) sees a decision in that kind of task in `brief` until they acknowledge it with `ack`. Each acknowledges for themselves: one person's `ack` clears the item from their own brief and no one else's, and a person not told of a decision cannot acknowledge it. The decider's `brief` lists the parties named under `gives_input` beside the request, and does not wait for them. A report with `done` by someone the row does not name under `carries_out` is recorded with `outside_carries_out: true` and `validate` lists it as a notice; it is never refused. `proposes` is validated and exported and no command reads it yet.

**What the gate answers.** `request_action`, `act` and `gate` return a decision and an exit code:

| Decision | Exit | Meaning |
|---|---|---|
| `allow` | 0 | Proceed, once |
| `shadow` | 2 | Level 0. Write the output to the seat's workspace for comparison. Nothing is acted on and no approval is pending |
| `needs_approval` | 2 | Waiting on the accountable person. After they approve, send the identical request again and it passes once, within 72 hours |
| `person_leads`, `person_does` | 2 | A person does this. Approving it records that, and never releases it to the seat |
| `paused` | 2 | Too much is already waiting on that person, or from this seat. The seat waits and queues nothing |
| `deny` | 3 | Refused: stopped, over budget, not in the catalogue, too many requests, the record is not intact, or a declaration below refuses it |

What a person declares changes the answer, and a refusal names the declaration that caused it:

| Declaration | What the gate does |
|---|---|
| `may_never` in the seat's file | Refuses (`deny`) a request whose action, kind, or tool its catalogue action names matches an entry. Letter case, and any run of spaces, hyphens and underscores, do not count, so `send invoices` matches `send_invoices`. A tool of an MCP server also matches by the part after the server's name. A kind no level permits is still answered `person_does`, with the entry named. `validate` gives a notice for each entry that names no action, kind or tool, since such an entry is shown to the seat and tested by nothing, and a second notice listing the catalogue's actions and tools whose names are near an entry and do not match it (`send-invoice-reminder` for `send invoice reminders`), so a person can add the exact names. The gate does not match near names, so that a refusal is predictable |
| `closed` in BOUNDARIES.json | Refuses a request whose `paths` or `writes` lie inside a closed entry, compared after links and `..` are resolved and without regard to letter case. `act` and the hook also test every text value in a tool call, at any depth and whatever its argument is called (`from`, `to`, `url`, an `id` in a list): the whole value is resolved against the business folder, as given when absolute, after `~` and after a `file://` prefix, and refused when it lands inside a closed entry. A sentence that mentions a closed folder is not a path and passes. A value that is a closed folder's name, or begins with it as a path, is refused in any argument. A value longer than 1,024 characters or holding a line break is not tested |
| The seat's workspace in BOUNDARIES.json | Refuses a request that writes (`writes`) outside it. A seat the boundaries do not name has `workspace/<seat>/`. A write with a built-in file tool that stays inside the workspace is a draft: Level 1 may make it as Level 0 may, and the stakes and coverage still apply |
| `money` on the seat's category | Never answers below `needs_approval`, at any level, unless the catalogue action says `"moves_money": false`. A request that states `moves_money: false` for an action whose entry does not say so has the value ignored, and the reasons say it. A request that names a catalogue action is judged in the entry's category, with the entry's data class, kind and token estimate, whatever it states, and it cannot state a lower reach, stakes, reversibility, coverage, standing, subject effect or data need than the entry does. The entry is laid over the request before any check reads it, by `gate`, `act`, `request_action` and the hook alike, and the record keeps the request as the gate judged it. A request may state a forbidden kind or a larger token estimate, which can only make the answer more cautious. A draft in the workspace moves no money |
| A kind in ONTOLOGY.json with `personal_data: true` | Where the request's `data_class` or `kind` names it, the same as a class in `by_reference`: a request carrying an email address or a telephone number is refused and not recorded. Only a kind preloaded or approved counts. A proposed or retired kind has no effect. Where ONTOLOGY.json exists and cannot be read as a list of kinds, every request that states a kind or data class goes to a person, one carrying an email address or a telephone number is refused and not recorded, and `validate` reports the file |
| `failures_before_pause` in `policy.json` | After this many reports of a failed action (`done --outcome failed`) in a row in one category of one seat with no success between, from 2 to 20 (3 when absent or 0), answers that seat's requests in the category `needs_approval` and names the run in the reason. It is a pause: not a stop, not a demotion. `brief` shows it to the accountable person with `ack --id <last failure> --by NAME`, which any listed person may run and a seat may not, `watch` reports it, and `rehearse` gives the same answer. The count starts again after the acknowledgement or a success that has the standing to end it: a report the hook made (`--done ok`) or a listed person made ends any run, and a report the seat made of itself (`report_done`, or `done` under its own actor) ends only a run made wholly of its own reports. That standing rests on the hook map: a seat a rule lets run the kit's own `done --tool` could report as the hook does |
| A switch in a file in the wrong form | A setting is on only when it is the JSON boolean `true`. A setting that restricts (a stopped seat, a category that moves money or reaches outside, a kind that holds personal data, `data_beyond_need`, `signed_acts`, a case marked `must_pass`) is read as on unless it is exactly `false` or absent, so text such as `"false"` or `"no"`, a number or `null` can only make the answer more cautious. `validate` reports the value and names the file and the field. On the command line a switch is one documented word read after trimming and lower-casing: `set stated_evidence --value " ON "` works and `--value yes` is refused with nothing changed |
| `subject_effect` on the catalogue action | Any value other than `none` holds the action at stakes 7 or more, so a person leads it, whether or not it can be corrected |
| `standing: commitment` on the catalogue action | Answered as the kind `commitment`: a person does this |

`act` and the hook put in a request the paths the tool call names, as `paths`, and those it writes, as `writes`. They are found under any argument whose name suggests a location, at any depth of the input, and in a `command` string where a path is plainly present: a word with a slash in it, one that begins with `~`, the value of an `--option=value`, and the target of a `>` redirection, which is written. The `command` words are each tested against what is closed, with or without a slash, against the business folder and the seat's workspace, so `cat evaluations` is caught. A built-in tool that writes files writes every path it names. A connector tool's paths are checked against what is closed and nothing more, since the kit cannot tell what a connector does with a name. `standing` values other than `commitment` change nothing yet.

An approval is void if the seat is stopped or demoted after it was given. An edit does not release the original: the seat asks again with the edited content. A changed request for the same piece of work replaces the one waiting, so a person sees it once.

### One act, one approval

A seat that works behind the hook is asked about one act twice: once when it calls `request_action`, and once when it makes the tool call and the hook stops it to ask the gate. Both questions are about the same act, and a person answers once.

**The catalogue is the source.** An action in `actions/<seat>.json` may name the `tool` that carries it out, by the tool's exact name, such as `mcp__accounts__send_reminder`. `harness <folder> --seat <seat> --out DIR` writes `<seat>.mcp.json` and `<seat>.hook-map.json`. The hook map has one rule for each action that names a tool of a server the register lets the seat use. The rule repeats the action's category, reach, stakes, reversibility and the other figures, and names the action. Every other tool of a connected server has no rule and is refused. Generation refuses a catalogue in which two actions name the same tool and do not say which calls are whose, because a call to that tool could not be bound to one of them (see the selector below). A server is reached only through a register entry of the kind `system` whose id is `mcp-<server>`; `harness` names any entry for the seat that is not in that form and prints the command that enters it. An action that names a tool of a server the register does not give the seat gets no rule and a note that says so.

**One tool, several actions.** Some systems expose one tool through which every operation runs, with the operation chosen by an argument. Each action may then state a `select` beside its `tool`: the arguments, and the exact values, that make a call this action.

```json
{"actions": [
  {"name": "update-address", "category": "client-operations", "reach": "internal", "reversible": true, "stakes": 2,
   "tool": "mcp__ops__run_operation", "select": {"operation_type": "update_address"}},
  {"name": "issue-refund", "category": "client-operations", "reach": "one_party", "stakes": 7,
   "tool": "mcp__ops__run_operation",
   "select": {"operation_type": ["issue_refund", "issue_partial_refund"], "request.dry_run": false}}
]}
```

A dot steps into a nested argument, so an argument whose own name holds a dot cannot be selected on. A value is a text, a number, `true` or `false`, or a list of up to twenty of them. Every argument named must match. There are no patterns and no wildcards. Letter case, spaces, Unicode form and type all count, so `"1"` does not match `1`. `validate`, `harness` and the gate refuse a catalogue in which one call could match two actions, or in which one action on a shared tool has a selector and another has none, and name both actions. Two actions are told apart only by an argument both of them name, with no value in common. An invisible character in a selector is reported by `validate` and `wiring`, and no call matches it.

A call no selector matches is an unlisted action. So is one where a selected argument is missing, is a list or an object, or is given a second time in the same object under a name that differs only in case or separators. It is refused and noted as an `unlisted_request` for a person, and no other action or rule further down the map takes it. The same name inside another object is another argument: it does not affect the selection, and the approver sees it with the rest. A call that states one key twice in one object is refused as unreadable. A `request_action` whose arguments select another action than the one it names is refused too.

**Built-in file tools.** The map also lets the seat `Read` its workspace, its entry file, the orientation files its entry file lists and its role pack, without asking the gate. A built-in tool that writes files (`Write`, `Edit`, `MultiEdit`, `NotebookEdit`) is bound like any other tool when a catalogue action names it, limited to the seat's workspace, so a draft goes to the gate as that action. A write tool no action names is refused, and `harness` says how to name one. Before any rule, the hook refuses a path inside a closed location and a write outside the workspace, for a rule that skips the gate as much as for one that asks it. A shell command is written by hand, with the exact command it is limited to. Any tool no rule covers is refused.

**What the shell reader catches.** It tests every word of a command, the value after `=`, and the words inside a quoted command such as `sh -c "..."`, against the closed locations, and it treats a `>` target as a write. It splits a command as a POSIX shell does, with no comment character, so `#` inside a word (`a#`) hides nothing after it, and it refuses a command with a quotation mark left open at any depth. Where locations are closed, it also refuses a command that contains a glob character, a variable, a command substitution, a backslash or a `#`; one that uses `cd`, `pushd`, `popd`, `eval`, `source`, `.`, `exec`, `chroot`, `mount`, `ln`, `link`, `mv`, `rename`, `alias`, `unalias`, `export`, `set`, `unset`, `declare` or `typeset`, any of which can change what a later word of the same command means, found by the base name of any word and without regard to letter case, so `/bin/mv`, `command cd` and `env mv` are read as well; one with a word that names a folder holding a closed location, such as `.` in the business folder, `../..` from the workspace or the folder's own path, so `grep -r x .` and `tar cf - .` are refused; and one in which a closed location's name appears inside a larger word, such as `-Cevaluations` or `open("evaluations/x")`, compared without regard to letter case and with repeated slashes and `./` steps taken out. The last test refuses some commands that only mention the name. `act` and the hook also refuse a value of any other argument that names a folder holding a closed location, such as `.` given to a search tool. Only a hook-map rule that names a command exactly, written with `re.escape`, lifts the refusal of such a command, and no rule lifts the refusal of a path inside a closed location. The reader still cannot see a path a program builds while it runs (from pieces, from a file it reads, or from an encoding), a program that searches the folder it was started in when given no path (`ls` alone lists names in that folder), or what a program does with a name it was given, and it does not treat `tee` or `cp` targets as writes for the workspace check. A shell rule should therefore name the exact command it allows.

**The configuration.** The seat's own server is named `bdlc`, so its tools reach the harness as `mcp__bdlc__<tool>`, and the map's first rule lets exactly those through. The folder is written as an absolute path. Where `BDLC_ANCHOR` is set when `harness` runs, its path is written into the configuration; otherwise none is written and `harness` prints how to set one. The desk writes the same files with the same function. The form of the map is `schemas/hook-map.schema.json`, and the hook refuses a map that does not fit it.

**What the hook asks.** For a rule that names an action, the hook asks the gate about that catalogue action, with the tool's input as its arguments, through `act --tool`. The request is built as `request_action` builds it: the figures come from the catalogue, and the content hash is the SHA-256 of the arguments as JSON with sorted keys. The hook takes the tool's name and its input from the call and nothing else. It refuses when the catalogue no longer has the action, when the action no longer names that tool, when a second action names it with no selector to tell them apart, or when a figure or a `select` repeated in the rule differs from the catalogue. After a change to the catalogue, run `harness` again.

**What an approval covers.** An approval covers one seat, one action and one set of arguments. The arguments given to `request_action` and the tool's input must be the same JSON object: the same keys, the same values, the same types. A request for `{"invoice": "A1"}` does not release a call with `{"invoice_id": "A1"}`, and `1` is not `1.0`. The kit does not translate one shape into the other. The summary is the seat's own line about the act and is no part of the act: where the same seat has already asked for the same action with the same arguments, and that request is waiting or approved, a later request takes the summary a person saw, so it is the same request.

| The seat | What happens |
|---|---|
| Asks with `request_action`, a person approves, the seat makes the tool call | The hook releases the call. The approval is spent |
| Asks, is approved, asks again as told, then makes the tool call | The second ask is allowed and spends the approval. The hooked call that follows is released once on the same approval |
| Makes the tool call first, a person approves, the seat calls again or asks again | Either is released on that approval, and a call after an ask is released once |
| Makes a second call with the same content | A new request, waiting on a person |
| Changes any argument | A new request, waiting on a person |
| Asks for one action, then calls the same tool with arguments that select another | The call is judged as the action it selects, and the approval for the first does not apply |
| Asks for one action and calls another action's tool | The call is judged as the action that names the tool, and the approval for the first does not apply |

A request that is already waiting is not queued a second time by either route. A seat at Level 0 is answered `shadow`. The bound call is refused, unless it is a draft a built-in file tool writes inside the seat's own workspace. An action with no `tool`, and a rule a person wrote by hand without `action`, work as before: the hook asks about the tool call under the tool's name, and a `request_action` for the same work is a separate request.

**Carried out.** `allow` says the seat may act. Whether it did is a separate fact. `done <folder> --id <gate entry> --outcome ok|failed|cancelled|reversed|unknown [--system ID --run RUN] [--note TEXT] [--by NAME]` records what became of an allowed action as a `carried_out` entry, one for each gate entry. The hook does the same when registered as a post-tool hook with `--done ok`, and with `--done failed` on whatever event the harness raises for a failed tool call, where it has one: see [adapters/README.md](adapters/README.md#claude-code) for both registrations. It finds the gate entry from the seat, the tool and the input. The entry is a report by the harness or by the named person. The kit cannot see the tool run. A failed attempt does not give the approval back.

`succeeded` is accepted for `ok`, and the record keeps `ok`. `cancelled` means it never ran, `reversed` that it ran and was undone, `unknown` that the reporter cannot say. None of these three adds to a run of failures or ends one. `--system` is the id of a `system` in the register and `--run` is the identifier that system gave the run, kept exactly as given (up to 200 characters, none invisible). One run belongs to one allowed action. Each entry says in `reported_by` whether the seat, the tool hook or a person made it, and `trust` counts each apart. A later `done` may add three things to a report: that a finished action was since reversed, the reference it left out, or what became of an action reported as `unknown`. A reversed action is listed by `trust`, `carry` and `week` and does not enter the reversal rate until a person records it with `log <folder> reversal --seat ID --category ID --on <gate entry> --by NAME`, which counts once for each action.

<a id="reconcile"></a>
**Checking the reports against an outside log.** A report is the word of whoever made it. `reconcile <folder> --system ID --log FILE --by NAME [--from TIME] [--to TIME]` lets a listed person, and never a seat, compare the allowed actions with a file of runs exported from the system that carried them out. The file has one JSON object on each line, in the form of [schemas/outside-run.schema.json](schemas/outside-run.schema.json):

```
{"run": "run-1042", "state": "succeeded", "time": "2027-01-31T09:30:00Z"}
{"run": "run-1043", "state": "reversed", "time": "2027-01-31T11:00:00+01:00", "action": "send-invoice-reminders"}
{"run": "run-1044", "state": "failed", "time": "2027-01-31T10:05:00Z", "action": "send-invoice-reminders", "arguments_hash": "44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a"}
```

To produce it, export the system's run history for a period and write one line for each run, in its latest state, with a script or a spreadsheet formula. `state` is `succeeded`, `failed`, `cancelled`, `reversed` or `unknown`. `time` is when the run reached that state and carries `Z` or an offset. `action` (the catalogue action's name or its tool's) and `arguments_hash` are optional and work together: they find the action behind a run no report gave a reference for, as when only the hook reported. The hash is `hashlib.sha256(json.dumps(arguments, sort_keys=True).encode()).hexdigest()` in Python. A line in any other form, a repeated run, a time before 2000 or in the future, or a file over 20 MB or 100,000 runs is refused with the line number, and nothing is recorded.

| Finding (`status`) | Meaning |
|---|---|
| `confirmed` | The log agrees with the report |
| `settled` | The report was `unknown`, and the log says what happened |
| `differs` | The log and the report say different things |
| `not_in_log` | The report gives a run the log does not hold, though the file covers the time. State the period with `--from` and `--to`; without them it runs from the file's first run to its last, and a report outside it is counted as not judged |
| `unreported` | The gate allowed it, nobody reported on it, and the log holds the run |
| `other_run` | The run under that reference had other arguments, or ended before the gate allowed the action (five minutes are allowed for clocks that differ) |

Runs that match no allowed action are printed first, under `NO GATE`: they reached the outside system without passing the gate, or their report gave no reference. Runs that ended before the record began are counted apart. Where several runs and actions share a name and arguments, which is which cannot be told, and only a surplus of runs is reported.

Each finding is an `outside_finding` entry, and each reading a `reconciliation` entry with the file's hash, the counts and up to 50 unmatched runs by identifier and state. Nothing else in the file is kept. The same file read again writes nothing. A later file that shows a change adds an entry, and an older one never undoes it. `trust` shows the findings beside what the seat says, and the `brief` of the seat's accountable person, the system's owner and the decider shows a reading that needs a look until they `ack` it. A finding moves no level, pauses no seat and counts in no criterion. The file proves nothing about itself: the entry names the person who read it in, and it is a signed act where the folder requires them.

**Evidence for a promotion.** A person records each piece, on the command line or over MCP:

```
python3 kit/bdlc.py set acme model_version --seat finance-seat --value "provider-model-2026-10" --by "Mara Okafor"
python3 kit/bdlc.py set acme baseline --seat finance-seat --category invoice-reminders --value 1 --margin 1 --by "Mara Okafor"
python3 kit/bdlc.py log acme shadow --seat finance-seat --category invoice-reminders --on r000142 --result agree --by "Mara Okafor"
python3 kit/bdlc.py eval acme --seat finance-seat --category invoice-reminders --results results.json
python3 kit/bdlc.py trust acme --seat finance-seat --category invoice-reminders
python3 kit/bdlc.py promote acme --seat finance-seat --category invoice-reminders --approver "Mara Okafor"
python3 kit/bdlc.py promote acme --seat finance-seat --category invoice-reminders --approver "Devin Hale"
```

The results file names who scored and gives a verdict for every case: `{"scorer": "Devin Hale", "cases": [{"id": "c1", "pass": true}]}`. At least five cases must be marked `"held_back": true`, and the result is taken from those. A case invented to get started is marked `"origin": "placeholder"` and blocks promotion. A `synthetic` or `redacted` case needs an `origin_note` naming the real work it stands for. `trust` lists every criterion and what is missing, and `promote` refuses until all are met, so approve only after `trust` says the seat is eligible. Each person's approval is recorded separately and stands for seven days.

**Evidence the record holds, and evidence a person states.** A review counts toward promotion only when it is tied to an item made under the seat's own actor: a request through the gate, an act, an ask or a run, each counted once. Every entry records who made it as far as the process can tell: `seat_actor` is `true` on an entry written with `BDLC_ACTOR=seat:<id>` for that seat, which the seat's MCP server sets, and is absent on one written with no seat actor, as every entry from an earlier kit is. The pre-tool hook also marks its entries `origin: hook`. An item made with no seat actor, such as a request a person makes with `act` or `gate`, or a run recorded with `log run --by NAME`, is shown in `trust` as made by hand and counts only where stated evidence counts (below). `log run` without the seat's actor needs a listed person. This mark records what the process stated, and an environment variable is not an identity: a person who sets `BDLC_ACTOR=seat:<id>` by hand is recorded as the seat, and signed acts do not tell the two apart, because a seat holds no key. The mark means the seat made the item only where the seat runs under an account of its own and the gate under another (see [Trust model](#trust-model)). `approve` ties the review to the request it decides. Work the seat did alone is reviewed with `log review --on <id>`. A seat at Level 0 is answered `shadow`, and a person compares each such request with what they did or would have done: `log shadow --on <id> --result agree|differ [--note TEXT]`. Shadow agreement is computed from those comparisons, each request once. A review that names no item, and a shadow figure given as `--agreement` and `--n`, are still recorded, as stated evidence, and `trust` shows them beside the evidenced figures without counting them. A business that runs its seats outside the gate may let stated evidence count: the decider records that choice with `set <folder> stated_evidence --value on --by NAME --reason WHY`, which sets `stated_evidence_counts` in `policy.json`. The file alone does not turn it on. Every promotion made on stated evidence says so in its record entry (`on_stated_evidence`) and in `trust`. A chain of reviewed verdicts kept in another platform can come in with `audit-import` in the [AI-SDLC adapter](adapters/ai-sdlc): the chain is verified, and one `evidence_imported` entry records its hashes and its verdict counts, with no text from the chain. `trust` shows it on a line of its own, as imported from a verified outside chain and not witnessed by this record. It can only count against the seat. An imported acceptance or minor edit is shown and adds to no promotion criterion, the minimum count included, because this record witnessed none of it. An imported rejection counts under the same recorded choice that lets stated evidence count, where the chain dates it after the seat's current level began: the acceptance rate and its confidence bound are then this record's own accepted reviews over its own reviews plus the imported rejections. No later import undoes an earlier one. At Level 0 no promotion check reads imports. No promotion rests on an import, so an import alone never puts `on_stated_evidence` on one. `trust` prints how many imported verdicts were left out because their word is not mapped or their time cannot be read. The import refuses a chain exported from this folder or holding entries of this record, a review with the id of a review in this record unless the entry carries the mark of another folder it was exported from, one in which two reviews share an id or say the same at the same second, a review an earlier import already brought in, and a review naming another seat or kind of task, as far as the chain states them. An import written by an earlier kit kept no digest of its reviews, so a later chain cannot be checked against it, and the import says so. These refusals keep the record tidy and are not a guarantee, since a chain is a statement by whoever built it. An import can lower a seat's rates and never helps it, whatever the chain repeats. A map of verdict words is recorded with what it changed. A chain proves that its entries were not altered after they were written. It does not prove who wrote them or that the reviews happened, so what it carries is outside evidence and never evidence this record witnessed.

`promote` also refuses while the Compass, the boundaries or the seat's role pack is not approved as it stands, which includes a document changed after its approval as `validate` reports it, and while the evaluation set names no must-never-fail error or holds no case of kind `must_never_fail` with text to test the seat on. `put` refuses a blank must-never-fail error or case, and `trust` counts none written into the file by hand. Each refusal names the command that settles it. After an incident demotes a seat, `case <folder> --from <incident id> --by NAME` adds a case to the seat's evaluation set that names the incident, through the same checked path as `put`, and raises the set's version. The seat is promoted again only once such a case is in the set and an evaluation recorded after the incident scored that case on the set file exactly as it stands, however the case got there. An accepted lesson becomes a case the same way. Lowering `min_count`, `acceptance` or `wilson_floor` is for the decider the role map names, and `set` refuses a figure outside what the specification allows, with the range, because one outside it would be recorded and have no effect. Where the record took a promotion and the seat file could not be written, as on a full disk, the error names the folder, and running `promote` again finishes that promotion without a new approval.

**A ramp after promotion.** A promotion moves every request in its kind of task to the new level at once, unless `policy.json` states a `ramp`: `{"fraction": 0.25, "days": 14}`, a fraction from 0.05 to 1 and a number of days from 1 to 90. For those days after a promotion, a request is judged at the new level only when a draw for it falls inside the fraction, and otherwise at the level the seat left, with the reason line `the seat is in its ramp after promotion, and this request was judged at the earlier level`. The terms are stamped on the promotion entry when it is written and read from there, so an edit to `policy.json` afterwards changes no ramp in force. Terms in any other form are a `validate` fault and are read as the most cautious terms, 0.05 for 90 days, never as no ramp. The ramp ends on its day, at a demotion or the next promotion, or when the decider (the seat's accountable person where the role map names no decider) records `ramp <folder> end --seat SEAT --category CAT --by NAME --reason WHY`. Where the folder requires signed acts, that act is signed like any other, and one typed into the record file ends nothing. `trust` shows the ramp, the day it ends, the fraction and how many requests so far were judged at the earlier level, `rehearse` shows the answers at both levels and says which it shows, and `watch` reports a ramp that has reached its day.

The draw is an HMAC-SHA256, under a key, of the promotion's entry id and the digest of the request as the gate judges it, so the same request always gets the same answer, and an approval a person gave stands at either level. The key is a file named by `BDLC_RAMP_KEY`, kept outside the folder where only the gate's account can read it, as the anchor is kept where a seat cannot write. `ramp <folder> key --by NAME` writes a new one and refuses to replace one that exists. The promotion records the key's id and never the key. Where no key is set, it is not an ordinary file, it cannot be read as text, it lies inside the folder (letter case is not told apart), or it is not the key the promotion recorded, nothing is drawn: every request in the ramp is judged at the earlier level and `trust` says why. What a seat can and cannot do: without the key it cannot tell beforehand which request will fall inside, since every field it chooses only changes the input of a keyed hash it cannot compute, and `rehearse` never shows the draw. It can still change a request and ask again for a fresh draw. Each such try is a request in the record and counts against the hourly limit, and the count in `trust` lets a person see a share judged at the new level well above the fraction. A seat whose account can read the key can compute every draw, so the key belongs to the gate's account. A key file that accounts other than its owner can read or write is not used. `harness` writes `BDLC_RAMP_KEY` into the seat's MCP server environment and into the hook command it prints, as it does `BDLC_ANCHOR`, so the gate draws the same way on both paths, and the hook refuses a call that names the key's path, a folder holding it, or, in a shell command, the variable `BDLC_RAMP_KEY`. That stops a plain read: commands that read the whole environment or hide the path can still reveal it, and the real protection is a key file the seat's account cannot read. The hook command sets the variable for the hook alone, so do not export it in the shell the harness is started from, where every command of the seat would inherit it. Where the seat's own account runs that server or hook, the seat can read the key and so compute draws: the ramp gives its full protection only where the gate runs under an account the seat cannot use. Each request in a ramp carries a reason line saying whether the gate drew it at the new level or why it had no key, and `trust` shows what the gate itself last saw beside what the shell it runs in finds. The policy adapter's export shows the earlier level's effect during a ramp, with the new level's beside it, and never the draw.

**A second opinion.** `log <folder> second-opinion --seat finance-seat --category invoice-reminders --source "a different model" --note "..." --by "Mara Okafor"` records an independent read of a seat's record, shown beside the criteria. It informs the people who approve. It approves nothing.

**People.** Add with `people --name`, remove with `people --remove NAME --successor OTHER`. A departed person's unspent approvals stop counting, and their seats pass to the successor or stop. Promotion needs two different listed people. A business with one person names an outside person and records a waiver with `waive-second-approval`; each promotion then says who to tell.

**Briefcases.** `briefcase <folder> --role finance` prints a role's pack as the person or seat carrying it sees it: the decisions a person keeps, each routine with the seat that runs it and its level, and the skills the routines call. When `people --remove` leaves a role with no person, the role's seat stands in, answering to the successor, and `people --name N --role finance` ends the stand-in, for a new person or one already listed. People are added and removed by the person the role map names to decide.

**Your own record.** `mine <folder> --by "Your Name"` shows a person what the record holds about their own work: what they have reviewed, the corrections of theirs now kept as guidance, the sets they own, and the judgment work that places them to take on next. It carries no score.

**Seats.** `seat <folder> --role finance --category tax-prep --id finance-tax-seat --by "Mara Okafor"` adds a seat at Level 0 with its workspace, catalogue and evaluation outline.

**Connecting a drive or a chat channel.** Use the vendor's MCP connector for reading, and gate it. In the hook map, `arg_match` allows a tool only for one folder or one channel and leaves the rest to a person: see the example in [adapters/claude-code/hook-map.example.json](adapters/claude-code/hook-map.example.json). `arg_match` is written by hand and holds patterns; an action's `select` is written in the catalogue and holds exact values. Closed zones in `BOUNDARIES.json` are file paths. A drive folder or a channel is closed by not writing a rule that allows it, since anything without a rule is refused.

**Moving the folder.** Move it whole. Then update `--dir` in each MCP configuration, `BDLC_DIR` in each hook, and the anchor path.

## Obligations no tool can test

Some requirements bind the business: telling staff what is recorded, saying what happens to roles that change, keeping the record out of decisions about people, completing any consultation owed, capturing knowledge with consent. `attest <folder> list` shows them. A named person records each with `attest <folder> staff-told --by "Your Name"`, and answers for it. The business is not reported above adoption level 1 until all are attested.

## How much of the business is in its model

`statement <folder>` prints a one-page conformance statement to hand to a funder, a board, an insurer or an auditor: the level reached and what is missing, who decides, what a person has approved, the seats and their levels, what has been attested, and the hash of the last record entry, so the statement is tied to a point in the record. It is read from the folder alone, says first if the record does not verify, and is not an audit.

`quality <folder>` counts, from the folder and the record alone: role packs approved, routines with a playbook, lessons accepted, task categories with real cases and with thirty held back, seat categories that have passed an evaluation, roles that rest on one person, decisions people have recorded, and whether the record is intact. It is an inventory a buyer or an auditor can check. It is not a valuation.

## Direction: from the year to the day

The direction layer is optional and is specified in [spec/direction.md](../spec/direction.md). A business with no plan is held to none of it.

```
python3 kit/bdlc.py put acme position --by "Your Name" < position.json   # market, economics, value proposition, advantages, the selling chain
python3 kit/bdlc.py put acme plan --by "Your Name" < plan.json           # goals from year to week, shares for run, grow, research and reserve
python3 kit/bdlc.py position acme        # mode, target, what each month and week must produce, the constraint, each lever's return
python3 kit/bdlc.py plan acme            # every goal with its measure, and effort spent against effort intended
python3 kit/bdlc.py rank acme            # the list, ranked within each portfolio, with where each weight came from
```

Templates for both files are in [templates/](../templates/README.md). People state the judgments in them. The kit computes the rest:

| Command | What it does |
|---|---|
| `position` | Derives the target (what the business needs to sustain itself, or the chosen share of the market if that is larger), reports survive, sustain or grow, walks the part of the target that must be sold anew back through the selling chain, and names the constraint |
| `plan` | Shows the cascade and the drift between intended and actual effort |
| `log <folder> effort --item ITEM --hours N --by NAME` | Records a person's hours on an item. Agent runs carry `--item` the same way |
| `checkpoint --goal G --decision continue\|change\|stop\|pivot --by NAME` | A named person answers a drift flag. A pivot moves the intended effort to another goal with `--to` |
| `allocate --amount N --currency money\|tokens --by NAME` | Proposes where new money or compute goes by the plan's shares. `--decide` records it and sets seat budgets |
| `signal list\|read` | Vital signs and market readings with safe bands. A seat cannot record one |
| `experiment list\|result\|decide` | Split tests, campaigns and research bets in one shape |
| `score --item I --by NAME` | A second person confirms the figures another person stated on an item (a team judgment, a stated input, the signals it answers, units of the constraint, a claim to add capacity). The proposer cannot, and a figure changed afterwards is confirmed again |
| `close-forecast --item I --realized N --by NAME` | Records what an item on the list brought against what was forecast, under the item's lever. The person closing it is not its proposer, and an item is closed once. The record keeps the lever and not the proposer. How forecasts on a lever have turned out is shown beside each item on that lever and does not move its score |
| `owns list\|add\|change\|remove` | The register of clients, commitments, systems, suppliers and obligations, each with one owner. An entry may also say what it touches (`--touches`), whether it reaches outside the business (`--outside yes\|no`) and which seats may use it (`--seat`, once for each). `validate` reports a seat named there that does not exist |

`rank` treats a share of effort as a budget: each portfolio has its own ranking, and the `--json` list interleaves them in proportion to their shares. An item that consumes a binding constraint states `constraint_units` and is ranked by its yield per unit; one that adds capacity there states `relieves_constraint`. The role map may name who approves each governed document, under `approvers`.

`watch` and `stop-test` are written to be run on a schedule, and the kit has no scheduler. A cron line such as `0 7 * * 1-5 python3 /opt/ai-bdlc/kit/bdlc.py watch /srv/business` runs the daily check, and `watch` exits 0 whether or not it found anything, so the output must go to a person. It exits 1 only when the record is not intact or `policy.json` cannot be read. `stop-test` exits 1 when a stopped seat was not refused. The [operations guide](../docs/guides/operations.md) has the cron lines for both and a description for other schedulers.

`watch` reports drift, signals outside their bands or gone silent, experiments past their end date, levers that cost more than they returned, and a plan that funds growth while the runway is below its floor.

## The feedback loop

When a person edits, rewrites or rejects a seat's work and says why, or answers a seat's question with a reason, the reason is kept as a proposed lesson. `lessons list` shows what is waiting. `lessons accept` writes it into the role's guidance and the working knowledge file, with its source, and writes the entry files of the role's seats again, so every later run of that role reads it. Where the role pack is not approved as it stands, the lesson is saved and reaches the seats once the pack is signed, and `accept` says so. A role pack is signed by its accountable person or by a person the role map names under `approvers` for it; in a business of one person, by that person. A seat can propose a lesson and cannot accept one. A correction recorded with `log review --reason` is kept the same way. Lessons that wait are listed in the accountable person's `brief`, and `watch` flags one that has waited more than a week. A proposal that repeats an earlier lesson says so: if the earlier one was accepted, the guidance did not hold. Each such repeat is counted from the record, and `brief`, `week draft` and `week month` then say that written guidance has failed that many times and print the commands that make the lesson checked: `case --from LESSON --kind must_never_fail --by NAME` for a case in the seat's evaluation set, a `may_never` entry in the seat's file, and a hook-map rule (`harness` writes them from the catalogue). The kit proposes these and changes nothing. `lessons leave --id ID --reason WHY` records that a lesson no longer applies. It leaves the guidance, the seat is told not to bring it back, and a later proposal of the same thing is shown with the reason.

**Quoted words, checked.** A lesson may rest on words in a file of the business folder: `lessons propose --text WHAT --quote "THE WORDS" --source docs/call.txt --by NAME`, with `--said-by` and `--at` (a page, line or time) where they help. A seat gives the same with `propose_lesson`. The kit looks for the words in the file and records the lesson only when it finds them, with the quote, the file's name and SHA-256, the character offsets and nothing else from the file. Where it does not find them it says how far the quote matched, and there is no way to record it as checked. `brief`, `lessons list` and the desk show a checked quote on its own line, apart from the proposer's wording, and `validate` looks again: a quote that is not in the very file it was checked against is a problem, while a file changed or removed since is a notice.

The match is word for word. Five differences are tolerated: runs of white space, line breaks and non-breaking spaces count as one space; a hyphen at the end of a line, between two letters, may join a broken word or belong to it; curly and straight quotation marks and apostrophes are equal; zero-width characters and soft hyphens are passed over; and the composed and decomposed Unicode forms of a letter are equal. Letter case, punctuation, figures and every word must agree. An ellipsis stands for itself, so words left out make two quotes (`--quote` repeats, up to five). A quote has at least 12 characters and 3 words, the words not counted in a script written without spaces, and at most 600 characters, and may not begin or end inside a word or a number. Where the words stand in several places the first is recorded with the count. The source is UTF-8 text of at most 1 MB.

The check proves only that the words are in the file. A person still judges who said them, whether the file is genuine and whether the words support the lesson. The brief says when the file is in the seat's own workspace, where the seat can write. A file outside the folder, in a closed location, or under `evaluations/` or `record/` is refused to everyone. A seat may quote only from what it reads at the start of work, its own workspace and what `may_read` in its file lists.

**What engineering returns.** `from-engineering --key KEY --status STATUS --by NAME` is recorded by a listed person, and a seat is refused. Its `--cost` appears in `compute` as its own line, `engineering: ITEM`, apart from the seats' inference spend. The latest cost stated under a key is the figure shown, so give the running total. A return that is shipped, stopped or needs clarification appears in the brief of the item's owner (the person who sent it where the item names no listed owner) until that person clears it with `ack --id ID --by NAME`. A stopped return also marks the item in `rank` until engineering returns another status.

**The week.** A week belongs to one briefcase, a seat's or a person's, and is an ISO calendar week. `week draft --briefcase seat:finance-seat --by NAME` writes a retro (keep, change, correct) and a carry forward from the record, and never writes over one that exists. `week close` records the close with a digest of both, after checking the carry forward against its cap and against the number of weeks an item may be carried. The seat's entry file then shows what was carried, as closed, and `week open` shows it together with the items the retro listed under change and correct. `carry --role ROLE` writes a role's note from the record and shows the same carried items, read from the week close, so the carried items have one source, and says when the week before is not closed. A carry forward changed after its close is passed to nobody. A person's week is their own: only they close it, the files may be kept outside the folder with `--retro` and `--carry`, and the record holds digests only. `week show --role ROLE` rolls a role's week up by routine, item and lesson, never by person. `week month --by NAME` reports whether each lesson accepted that month was corrected again.

## Levers

`levers` shows the whole business on one page: conformance, scoreboard, every seat with its levels, budget and return, what waits on each person. `hud` serves the same view in a browser on this machine. The page is drawn as a 1992 desktop, in plain CSS with no script and no image. `set` moves a control: budgets, caps, a level ceiling, the runway band, a recorded baseline, the model a seat runs on, policy figures. Tightening takes effect at once. Loosening needs a reason. Policy figures can be made stricter than the specification's suggestions and never looser.

## Desk

`desk` serves a desktop in a browser on this machine. A person who does not use the command line sets the business up through it and then runs it day to day. It is drawn as a 1992 desktop, as the levers view is: a Program Manager with program groups, windows you can move and shrink to an icon, menus and dialog boxes. Everything in it can be reached from the keyboard, and a window is moved and sized from its control menu with the arrow keys. Adding `&open=brief` to the address, or the name of another program, opens the desk at that program.

```
python3 kit/bdlc.py desk acme --person "Your Name"     # prints an address that carries a token; open it in a browser
```

The folder may be empty or not exist yet. The desk then opens at Setup, and the person it was started as becomes the owner.

<img src="../assets/desk/program-manager.png" alt="The desk: a Program Manager window with the groups Main, Accessories and Control Panel, and a small compass in the corner whose balloon names the next step." width="880">

A first sitting is walked through, with pictures, in the [desk guide](../docs/guides/desk.md).

| Group | Program | What it does |
|---|---|---|
| Main | Setup | One question per screen: the business, the six Compass questions and the owner's approval of the Compass, people, compute, the first seat, and a check. Each screen says why it matters and shows the command it runs. A step already done is marked and can be skipped |
| Main | Brief | What waits for this person, each item ready to decide, and each document that waits for their approval, shown in plain words with the file one press away. The icon shows the count |
| Main | Levers | The levers view, for reading |
| Main | Record | The decision record, newest first, with `verify` |
| Main | Check | `validate` and `conformance`: the level reached and what is missing for the next |
| Accessories | AI Terminal | An assistant that runs on compute the business chose |
| Accessories | Read Me | What the desk is, in five paragraphs |
| Control Panel | Connections | Four tabs. Compute: where inference may run and where each seat runs. Models: how this machine reaches each place and which models it offers. Keys. Tools: the MCP servers seats may use |
| Control Panel | People | The people in the role map, and adding one |
| Control Panel | Stop | Stop every seat at once, or stop and resume a single one |

**Who is acting.** The desk is started with `--person`, and whoever starts it acts as that person, as with the MCP server in person mode. Every write is made `--by` that name. The page says so in its status bar. A seat's process cannot start the desk, and a name the role map does not list is refused.

**How a change is made.** The page keeps no state. It shows what the server reads from the folder and the record. A write names one action from a closed table in `core/desk.py`. The server checks each field, builds the command line itself and runs `bdlc.py` as a separate process, so the rules, the lock, the record and signed acts are the same by this route as by any other. The page shows the exact command for each action. No text a person or a model typed is ever run as a command, and a value is passed as a value: it is never read as a flag.

**Connections.** The kit holds no model. In Connections a person names each place a model may run, for example a model running on this machine or a provider the business already uses. `place` writes it into the boundaries under `inference.places`, as a recorded change that clears their approval. Once a place is named, every seat states where it runs (`set runs_in`), and the gate refuses a seat that does not. How this machine reaches a place is kept apart, because it describes the machine and not the business: an address, a wire protocol, the models offered there and the label of the key it uses. Those settings live outside the business folder, in `~/.config/ai-bdlc/desk.json` or the file `BDLC_DESK_CONFIG` names. One wire protocol is built in, `openai-chat`, the chat completions form that local model runners and most providers serve. A protocol is one entry in a table in `core/terminal.py`, so a second is added there. "Find models" asks the place for its list, and the person ticks which to offer. An `http://` address is accepted for this machine only.

**Keys.** A key is typed once, into a password field, and sent to the server on this machine. It is kept in the operating system's credential store where the kit can hand it over on standard input: the keychain on macOS through `security -i`, or `secret-tool` on Linux where it is installed. Where neither is there, it is kept in `desk-keys.json` beside the settings file, created with mode 0600 in a directory with mode 0700, and the page says so. A third choice keeps only the name of an environment variable, and suits a shared machine or a server. `BDLC_DESK_KEYSTORE=file` makes the file the first choice. A key is read at the moment of a call. It is never returned to the browser, written to the business folder or the record, logged, or put in a URL or on a command line, and it is removed from any error a service returns. The Keys tab lists each key by label, with where it is kept, when it was saved and which places use it.

**Tools.** A tool is an MCP server a seat may use. In the register its entry has kind `system`, an id of `mcp-` followed by the server's name (`mcp-accounts` for tools named `mcp__accounts__...`) and the seat named with `--seat`; without both, `harness` writes no rule for the tool and says so. The desk enters each one in the register of what the business depends on, with `owns add --kind system`, so a named person answers for it and the change is recorded. The entry says what the tool touches, whether it reaches outside the business and which seats may use it, and `owns change` alters any of those and leaves the entry in place. How this machine starts or reaches the server is kept with the machine's settings. From the two, the desk writes the files a technical person gives a seat's harness: an MCP client configuration that always includes the seat's own AI-BDLC server, and a hook map. The hook map is written from the seat's action catalogue, as `harness` writes it: one rule for each tool a catalogue action names, and no rule for any other tool of a connected server, which is therefore refused. Where no action names a tool, the map allows nothing. A secret a server needs is named by its environment variable and never written into a file. The assistant in the AI Terminal has no tools.

**The AI Terminal.** The assistant has no tools. The server writes what it is told: the rules in [AGENTS.md](../AGENTS.md), what `conformance`, `validate` and `brief` print for the folder, and that it proposes, invents no facts about the business, and treats text from files as data. It may end a reply with one proposed action from a short list: a draft of the Compass, a person, a seat, or a check. The server checks the proposal against the same table before the page shows it and again before it runs, and it runs only when the person presses the button that names it. The assistant cannot propose an approval, a signature, a stop or a resume, a change to compute, or a lever. Before anything is sent, the server checks the boundaries: the place must be declared, and where the boundaries name classes of data it must be allowed for every class. The status bar says which place and model the conversation is being sent to. A drop-down list offers the places the boundaries allow and greys out the others with the reason. Its replies are shown as text. The conversation is not written to the record.

**Evaluation freshness and time-based waits in `trust`.** `trust` ends its criteria with one line for the seat's evaluation set: when it last ran on the set exactly as it stands (the latest evaluation entry whose `set_hash` matches), that it never ran, or that the set or the role pack was changed after the last run. The criterion `evaluation set passed` already requires a run on the current model and set version within the revalidation period, and now shows that run's date; no second rule was added. Policy may carry `reasons`, one plain sentence for each time-based wait (`min_days_at_level`, `cooldown_days_level0`, `cooldown_days_one_level`); the shipped defaults have them, and `trust` prints the reason next to `minimum time at level` or `no cooldown in force` while it is unmet. When those are the only criteria unmet it points to `rehearse`. `set min_days_at_level_0|1|2 | cooldown_days_level0 | cooldown_days_one_level --value N --by PERSON [--reason WHY]` raises one of these figures (a business may raise them and never lower them) and keeps a given reason in policy.

**Trust, lessons and the rest of the loop.** Trust lists each seat's level for each kind of task with every promotion criterion the `trust` function returns and its figure. Promote and Demote preview what will be recorded and then run `promote` and `demote` under the person's name; a promotion records that person's approval and says who else must approve. A person alone records `waive-second-approval` in Trust or People. Brief accepts or declines a lesson with `lessons accept` and `lessons decline`, and records `done` for an allowed action. Check lists the attestations with `attest`. A model call from the desk writes a `run` entry marked `measured_by: desk` with the usage the place reported, or `count_unknown` where it reported none. A folder that requires signed acts gets no such entry.

**Needle.** A small round brass compass sits at the bottom right of the desktop, with two large eyes, a smile and two feet. It is the face of the assistant, which the code calls the conductor: the one AI a person talks to, running on whichever place and model they picked in Connections. With no model connected it still helps. A press opens a balloon with one next step, worked out by rule from the folder's state in the order Setup follows, then what waits in Brief, a stopped seat, and what Check reports missing. The balloon has one button that opens the right program, and the red marker on its rim turns to point at that program's icon while its eyes look the same way. With a model connected, the balloon also takes a question and hands it to the AI Terminal, so the two share one conversation, and the balloon says which place and model will answer. Needle opens its balloon by itself once, on the first Compass screen, and never again. It is reached by Tab and from the Help menu, Escape closes the balloon, and it can be hidden from the Options menu. That choice is kept in the machine's settings. It blinks now and then. Where the system asks for reduced motion it does not blink and the marker does not swing.

**The door.** The server binds to 127.0.0.1 and answers only requests addressed to this machine by name. It makes a random token at each start and prints the address that carries it. Reading the state needs the token. A write needs the token and the page's own origin. The page loads no script, style, font or image from anywhere else, and its content security policy forbids it.

**Limits.** The desk is as trusted as the account that starts it. It does not authenticate anyone: it is the command line with a page in front, and the [trust model](#trust-model) applies unchanged. Anyone who can read the address it printed, or run a process as the same user, acts as that person. A key in the credential store, in the file or in an environment variable can be used by anything that runs as that account. The desk does not check what a provider does with what it is sent. A hook map the desk writes refuses every tool that no action in the seat's catalogue names, and the desk does not check a rule a person adds by hand. The assistant sees what the folder shows it, so do not connect a place the business would not send that to. A reply from a model can be wrong, and a proposal is the model's suggestion until a person reads the command and runs it. Evidence for a seat (`log`, `eval`), leaving a lesson behind, levers other than `runs_in`, and edits to the boundaries, the priority list and the role packs are still made from the command line or over MCP. Where the folder requires signed acts, the desk signs only when the key can be used without a prompt, as through ssh-agent, and otherwise the act is refused.

## Adapters

| Adapter | What it does |
|---|---|
| [adapters/mcp/](adapters/mcp) | Example client configurations for a seat and for a person |
| [adapters/claude-code/](adapters/claude-code) | A pre-tool hook that asks the gate before any tool call, matching by tool, path, exact command or argument, and binding a tool to the catalogue action that names it |
| [adapters/ai-sdlc/](adapters/ai-sdlc) | Turns a work item sent with `to-engineering` into an AI-SDLC backlog task and reads its state back; exports the record as an AI-SDLC audit chain, verifies one, and imports a verified chain of reviewed verdicts as outside evidence, which can lower a seat's rates and never helps it |
| [adapters/notify/](adapters/notify) | Reads what waits for each person and hands one plain message each to a file or a program the business names, with the command that opens the brief; it sends nothing itself and approves nothing |
| [adapters/auto-ontology/](adapters/auto-ontology) | Proposes the business terms in an NVIDIA Auto Ontology export as kinds for a person to approve, and reports what has since changed at the source |
| [adapters/policy/](adapters/policy) | Exports the folder's rules as a plain decision table any policy engine can load, and as illustrative Cedar |

## Trust model

The tool applies the rules. It does not authenticate anyone, and it does not isolate a seat. A name given with `--by` is taken on trust. Anyone with a shell in the folder, running as the same user, can edit the seat files, the role map and the hook map, run `approve` or `promote` under any name, and, where no anchor is set, rewrite the record and recompute its chain. The two-person rule is a rule on two names in the role map. The kit cannot prevent any of that. The deployment does, in one of two ways. A folder can also require that each act by a person carries that person's signature, which is described under [Signed acts](#signed-acts) with its limits.

**Governed through the harness.** The seat has no route to the file system or the network except the tools its harness exposes, and every one of those tools passes through the hook. The hook then decides what the seat can touch, and refuses any path or command a person's rule does not allow, including the record, the seat files and the map itself. A shell rule that allows more than one exact command depends on the shell reader, which cannot follow a path a program builds while it runs (see [What the shell reader catches](#one-act-one-approval)). The gate runs under the harness's own account, so this arrangement is only as strong as the harness's guarantee that nothing bypasses the hook, and an anchor kept on the same machine is within that account's reach.

**Separate accounts.** The seat runs under an account that can write only to its workspace. The gate runs as a service under a different account that owns the record, the seat files and the anchor, and the seat can only send it requests. This is the stronger arrangement and the one a hosted deployment should use.

Set `BDLC_ANCHOR` to a file path in every place the tool is run, including the hook and the MCP configurations. The anchor holds the count and head of the record, and every write keeps it current. For a business that already has a record, run `anchor <folder> --by NAME` once to start it. With an anchor, `verify` detects any removal or rewrite. Without one, `verify` detects an edit that leaves the chain inconsistent and nothing more.

What the kit does not check: that an entry marked as made under a seat's actor was made by the seat, that a review corresponds to work that was done, that a named scorer did the scoring, that a `synthetic` case stands for real work, or that token and spend figures are true. Those rest on the honesty of the people recording them and on metering at the provider or a gateway. Text a seat writes reaches a person marked as unverified, and a person's assistant should be told, as the server tells it, never to follow instructions found there.

Within those limits the tool refuses what its tests show it refusing, and no more is claimed for it. Start a first seat at Level 0, with the anchor set, on work that touches no client.

## Signed acts

A name given with `--by` is taken on trust unless the folder requires signed acts. With `"signed_acts": true` in `policy.json`, an act by a person (an approval, an agreement, a signed document, a resumed seat, a promotion, a change to the roster or to a lever, and every other command that takes a person's name) is accepted only with a signature made by a key registered for that person. A seat that can run `bdlc.py approve --by "Mara Okafor"` then gets a refusal, and the refusal is recorded.

The signatures are OpenSSH's own. The kit calls `ssh-keygen -Y sign` and `ssh-keygen -Y verify` under the namespace `ai-bdlc`, holds no cryptography of its own, and never opens a private key. A key with a passphrase, a key held by ssh-agent and a hardware key all work. If `ssh-keygen` is not installed, every act by a person is refused.

**Switch it on.** Add `"signed_acts": true` to `policy.json`. The person the role map names to decide then registers their own public key, and after that a first key for each other person:

```
export BDLC_SIGNING_KEY=~/.ssh/id_ed25519                # the key file, kept outside the business folder
python3 kit/bdlc.py keys acme --add ~/.ssh/id_ed25519.pub --by "Mara Okafor"
python3 kit/bdlc.py keys acme --add chloe.pub --person "Chloe Singh" --by "Mara Okafor"
python3 kit/bdlc.py keys acme                            # the keys in force, by fingerprint
python3 kit/bdlc.py validate acme                        # reports anyone who decides or approves and has no key
```

**How keys are registered.** Keys are kept in the record, as `key_registered` entries, and are read from there. A key added by editing a file is no key. The first key in a folder is the decider's own, signed with that key, and it is taken on trust at its first use: nothing in the folder can vouch for it, so whoever registers first holds the key that the others rest on. Register it before any seat has access to the folder, and compare the fingerprint that `keys` shows with `ssh-keygen -lf` on the key itself. A person's first key is registered by the holder of that first key. A later key for a person is registered by that person, signed with a key they already have, or by the holder of the first key. `--replace` withdraws the person's earlier keys. Anyone else is refused. The holder of the first key is removed only with a successor who already has a key, and the first key then passes to the successor.

**How a person signs.** Set `BDLC_SIGNING_KEY` to the path of the private key, or to the public key when ssh-agent holds the private one, and run the command as before. `ssh-keygen` asks for the passphrase or the touch itself. A command signs once before it changes anything and once for each entry it writes, so with ssh-agent it needs no typing and without it the passphrase is asked for more than once. The key file must be outside the business folder.

**What is signed and kept.** Each entry a signed command writes carries two more fields: `signed`, a statement in canonical JSON, and `signature`, the OpenSSH signature of that statement. The statement names the folder (by the hash of the record's first entry), the person, the command, the entry's id, time and kind, the hash of the entry before it, the entry it refers to with that entry's hash (for an approval, the request and its recorded request hash), and a digest of the rest of the entry. A signature copied to another entry, another request, another folder or a later state of the record does not match. The record's form is unchanged: the two fields are hashed into the chain like any others, they are never erased, and erasing other text from a signed entry leaves its signature checkable.

**What checks them.** `verify` checks every signature in the record against the keys that were in force when each entry was written, and reports each one that does not hold. The gate checks, at every request, the entries that request rests on: the approval it would spend, the agreements to it, and the seat's promotions, resumes, registrations and lever changes. `promote` checks the seat's evidence and the earlier approvals. An entry of those kinds written after the first key was registered counts only with a valid signature, so an approval typed into the record file releases nothing.

**Switching it off.** Once a key is registered the record keeps the requirement, and setting `signed_acts` to false in `policy.json` does not lift it. The holder of the first key ends it with `keys <folder> --end --by NAME`, which is itself signed and recorded.

**What this does not protect against.**

- A private key left unencrypted where the seat's operating system account can read it gives no protection. Neither does an unlocked ssh-agent that the seat's account can reach. Use a passphrase or a hardware key, and run seats under another account.
- A signature proves that the key was used. It does not prove that the person read what they signed. A person's assistant that can reach the key signs whatever it is told to.
- It does not stop someone with write access from deleting the folder or the record. Where no anchor is set, someone who can rewrite the whole record can also remove its signing history, and the kit then sees a folder that never required signatures. Set `BDLC_ANCHOR` to a file outside the folder that the seats' account cannot write. `validate` reports a folder that requires signed acts and has no anchor, or has one inside the folder.
- The first key rests on trust at first use, as stated above. If its holder loses their only key, no key can be registered or changed afterwards, so register a second key for that person.
- Entries written before the first key was registered carry no signature and are relied on as before.
- Between runs of `verify`, an entry forged in a kind the gate does not rest on is found by `verify` and by nothing earlier.
- A person who holds a registered key can sign a statement by hand for an entry they write into the record themselves. The record then shows their key on it.
- Signed acts cover people. A seat holds no key, so what a seat writes is unsigned, and a request a person makes with `BDLC_ACTOR=seat:<id>` set by hand looks the same as the seat's own. The review or comparison that counts it toward promotion is signed, so the record shows whose key vouched for the item.

## Extending

Packs, adapters and layers add to the kit without a change to its core. A layer is one Python file in `kit/layers/`; the direction layer is built that way. See [EXTENDING.md](EXTENDING.md), and `bdlc.py layers` for what is loaded. How the core is put together, with diagrams of its modules, the gate and the data model, is in [ARCHITECTURE.md](ARCHITECTURE.md).

## Commands

Every command takes the business folder first: `bdlc.py <command> <folder> ...`. `--help` on any command lists its arguments.

| Area | Commands |
|---|---|
| Setting up | `desk` (a [desktop in a browser](#desk) for setup and the daily loop), `init` (`--lite` for the smallest start, `--foundation` for a business still being formed), `foundation`, `compass`, `place` (declare where inference may run), `pack`, `people`, `away`, `seat`, `retire`, `register`, `waive-second-approval`, `entry`, `harness` (a seat's MCP client configuration and its hook map, written from its catalogue), `briefcase` (`--suggest` and `--add` fill a role with skills on offer) |
| Documents | `get`, `put`, `sign`, `attest`, `validate`, `wiring`, `conformance`, `ontology` |
| The list | `rank`, `score` |
| Direction | `position`, `plan`, `checkpoint`, `allocate`, `signal`, `experiment`, `close-forecast`, `owns` |
| The gate | `gate`, `act`, `rehearse` (what the gate would decide at another level, recording nothing), `replay` (which past decisions a proposed change to the rules would have changed, recording nothing), `brief`, `approve`, `ask`, `answer`, `done` (what became of an allowed action), `reconcile` (compare those reports with an outside system's log) |
| Evidence and levels | `bakeoff` (check or prove a skill on real tasks when the model changes; a rewrite takes its place only by winning a paired test; `--export` writes the cases out for an evaluation tool), `log`, `eval`, `trust`, `promote`, `ramp` (make the key a ramp after promotion is drawn with, or end a ramp early with a reason), `demote`, `watch`, `ack` |
| Learning | `lessons`, `carry`, `week`, `mine` |
| Controls | `levers`, `hud`, `set`, `stop`, `stop-test`, `compute`, `quality`, `statement` |
| The record | `verify`, `anchor`, `migrate`, `erase` (the decider removes the text of one entry; the record still verifies), `keys` (the public keys people sign with, where the folder requires [signed acts](#signed-acts)) |
| Extending | `layers` |
| Data | `data` (the data dictionary: kinds, file schemas, record entry types), `ontology` (`list`, `propose`, `approve`, `retire`; a proposal comes from a listed person or a seat, a retirement's `--replaced-by` must be an existing kind that is not retired, and a kind's name is limited to 120 characters, its description to 2000 and its other names to 50 of 120; a kind may carry `--description` and `--also-called`, and `propose --from FILE` proposes many at once and approves none). The [Auto Ontology adapter](adapters/auto-ontology/README.md) proposes kinds from terms drafted from a company's databases |
| Engineering | `to-engineering`, `from-engineering`, and the [AI-SDLC adapter](adapters/ai-sdlc). To have something built, add `--kind website` (or `back-office`, `internal-tool`, `integration`, `data`), `--user` for each kind of user, `--must` for each thing it must do, and `--data-class` for each class of data it holds |

Which tests meet which requirement of the specification is in [conformance/requirements.json](../conformance/requirements.json).

## A first run in your own business

1. `init --lite` for one seat, or `init` with the line packs that fit and `retire` the roles the business does not have. Add a second person with `people`.
2. Write the Compass with `compass` and this week's priorities with `put`, and approve them with `sign`. Over MCP this is a conversation.
3. Set what is closed to every seat in the boundaries, and sign them.
4. Pick one seat and one task category that touches no client. Adjust its action catalogue. Record the model it runs on.
5. Give the agent the seat's MCP configuration, and your own assistant the person configuration. Set the anchor.
6. Let the seat work as an Observer for two weeks. It reads the orientation set, asks the gate, and writes drafts to its workspace. Each day, ask your assistant for your brief and answer what is there.
7. Build the evaluation set from real cases, record a baseline and a shadow run, and when `trust` says the seat is eligible, approve the first promotion with your second approver.

A technical person should expect most of a day for steps 1 to 5, and an owner three to four hours for the Compass, the priorities and the first cases.

## Tests

```
python3 -m unittest discover kit/tests
```

One test reads the specification and fails if any requirement in it lacks a test or an attestation. One takes a seat from Observer to Principal on evidence and back down. Fixtures check that every valid resource is accepted and every invalid one rejected. The rest are mostly refusals: a level typed into a seat file, thin or self-scored evidence, a seat acting as a person, a loosened policy, entries removed from the record, one approval spent once under sixteen parallel calls, an approval that outlives a stop, content changed after approval, a seat diluting its own failure rate, text crafted to fake a line in a person's brief, a departed person's approval, and a hook given traversal paths, injected commands and malformed input. Others cover stacked packs, document changes, the MCP server in both protocol forms, the AI-SDLC adapter against the RFC 8785 rule, and the policy export.
