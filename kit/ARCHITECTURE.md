# Architecture of the kit

| Status | Version | Date |
|:--|:--|:--|
| Reference implementation | 0.8 | 15 December 2026 |

How the kit is put together, for someone who will read, change or build on its code. What the kit does for a business is in the [kit guide](README.md). How to add to it without changing it is in [Extending the kit](EXTENDING.md).

## Contents

1. [Parts](#1-parts)
2. [Modules of the core](#2-modules-of-the-core)
3. [The gate](#3-the-gate)
4. [The data model](#4-the-data-model)
5. [Rules the code keeps](#5-rules-the-code-keeps)

## 1. Parts

The kit has one way in for each kind of caller and one place where rules live. Every caller ends at the same commands, so a rule holds whoever asks.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/figure-1-dark.svg">
  <img src="../assets/figure-1-light.svg" alt="Three kinds of caller reach the kit by the command line, the MCP server or an adapter. The MCP server and the adapters run the command line. The command line calls the core, which reads layers, packs and schemas and writes the business folder and the decision record." width="880">
</picture>

**Figure 1.** The parts of the kit and what calls what.

The MCP server, the adapters and the desk (`bdlc.py desk`, a page served on this machine) run the command line as a separate process. They hold no rules of their own, and a seat reaching the kit through them is refused wherever the command line would refuse it.

## 2. Modules of the core

`core/` is a package of small modules. Each holds one concern and registers its own commands through a `register(cmd)` function, the same function a layer uses. Imports never form a cycle, and a test fails if one appears. Figure 2 places each module on the lowest tier its imports allow, so every import in the core points down the page. The figure is drawn from the imports themselves.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/figure-2-dark.svg">
  <img src="../assets/figure-2-light.svg" alt="The modules of the core arranged in tiers, base at the bottom and cli at the top. Each module sits on the lowest tier its imports allow." width="880">
</picture>

**Figure 2.** The modules of the core by tier. A module imports only from tiers below its own.

**Table 1.** Modules of the core

| Module | Holds | Specification |
|:--|:--|:--|
| `base` | Constants from the specification and the default policy; the clock; reading and writing files; the folder lock; people; the one way a command fails | §8 |
| `schemas` | A small validator for the kit's JSON Schema files | |
| `extend` | Loading layers and calling their hooks | |
| `seal` | The forms a record entry is hashed in, and what an erasure removes and keeps | §9 |
| `screen` | What is never written to the record: a secret, and contact details where people are named by reference | §9.1 |
| `record` | The decision record: append, read, check the chain, anchor, and erasing an entry's text without breaking the chain. Also what the record says of a seat: its levels, its budgets and whether it is stopped | §9 |
| `packs` | Starting a folder; loading and stacking packs | §3 |
| `export` | The `pack` command: adding a pack, checking one, and writing a folder's reusable structure out as a pack | §3 |
| `documents` | Governed documents: get, put, sign, the Compass, attestations, the ontology | §4, §10 |
| `roster` | Seats, people, roles and their briefcases, the stand-in for a role with no person, and the register of what the business depends on | §6 |
| `ranking` | The priority list, and a second person's confirmation of an item's figures | §5 |
| `gate` | Whether a proposed action may proceed; a seat's requests and questions | §8 |
| `selectors` | Which action of the catalogue a tool call is, where one tool carries out several; the one reading the gate, the hook and the views share | §8 |
| `binding` | A seat's request for a catalogue action; the same request put by a pre-tool hook for the tool call the action names, so one approval covers both; what became of an allowed action | §8 |
| `routes` | What a gate entry says of how the request came: its route, tool, level and the hash of the rule files, and what a direct request stated | §8 |
| `replay` | Past requests put through the gate again, by every route each could have taken, at the moment it was made, with and without a proposed change to the rule files. It writes nothing | §8 |
| `outcomes` | What became of an allowed action and who says so: the seat, the tool hook, a person, or an outside system's log; the outside reference of a report | §8 |
| `reconcile` | Comparing the allowed actions with an outside system's log of its runs, and finding runs that passed no gate | §8, §9 |
| `approvals` | A person's brief, and how a waiting item is resolved | §8 |
| `stop` | Stopping seats, and the recorded test that the stop works | §8 |
| `levels` | Evaluations, a seat's record, promotion, demotion, the scheduled watch | §7, §8 |
| `log` | Evidence entered into the record: reviews, runs, outcomes, incidents, effort, handovers | §9 |
| `learning` | Corrections proposed as lessons, accepted or declined by a person; a person's own view of their record | §10, §12 |
| `verbatim` | Words quoted from a file and found there word for word, as a lesson carries them, and the later look at the same file | §10 |
| `metering` | Return on compute by seat, routine or category | §9 |
| `checks` | Validation across the whole folder | §14 |
| `adoption` | The adoption level reached; Stage 0 for a business being formed; the data dictionary; migration | §14 |
| `levers` | One view of the business and every control a person can move | |
| `statement` | A one-page conformance statement, read from the folder and its record | §14 |
| `inventory` | How much of the business is written, tested and portable; a skill's benchmark and its bake off | §7 |
| `stats` | The interval on a rate, the exact paired test, the correction for several comparisons, the interval on a paired difference | §7, §8 |
| `entry` | The entry file a harness reads for a seat; the weekly carry forward note | §10 |
| `week` | The week of a briefcase: draft, close and open; a role's week rolled up by work; the monthly check | §11.1 |
| `engineering` | The handover to and from engineering | §13, [bridge](../spec/ai-sdlc-bridge.md) |
| `signing` | Signed acts, where a folder requires them: the public keys people sign with, the signature each act and each entry carries, made and checked by `ssh-keygen`, and `verify` | §9 |
| `deskkeys` | What the desk keeps about this machine, outside every business folder: its settings file, and keys in the operating system's credential store or a file only this account reads | |
| `terminal` | The desk's assistant: how this machine reaches the places the boundaries declare, the table of wire protocols, what the assistant is told, and the one action it may propose | §10.1 |
| `deskfields` | What the desk accepts from its page: each field of an action, checked before a command is built | |
| `desktools` | The desk's own actions, which change nothing in a business folder; the MCP servers a business connects, entered in the register; the harness files written for a seat | §6 |
| `deskstate` | What the desk's page shows: the folder and its record at the moment of asking | |
| `desk` | A desktop served on this machine for setup and the daily loop: the closed table of actions, each run as a command line in its own process, and the state the page shows | |
| `cli` | Assembles the command line from each module and each layer | |

The package re-exports every public name, so a layer that receives `core` reaches `core.load` or `core.append` without knowing which module holds it. A module and a function never share a name, and a name defined in two modules stops the package loading.

## 3. The gate

Every action a seat proposes passes through one function, `decide` in `core/gate.py`. Its steps run in a fixed order and the first that settles the matter ends it. Anything the caller leaves out is read as the most cautious value.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/figure-3-dark.svg">
  <img src="../assets/figure-3-light.svg" alt="Eight checks in order: admitted, within limits, a kind no level permits, the stakes, Level 0, the more cautious of stakes and level, an earlier approval, and the person's queue. Each shows the verdict it can end on." width="880">
</picture>

**Figure 3.** The order of the gate's checks, the function that holds each, and the verdicts each can end on.

The steps are held in the functions `cautious`, `admit` (with `misplaced`, for where data may be processed), `over_budget`, `from_stakes`, `released` and `queued`, and `decide` combines them. An action a person must lead is never released to the seat by an earlier approval. The command `gate` calls `decide` and writes the result to the record; `stop-test` calls the same function to prove a stopped seat is refused. Each rule has a test on the function that holds it.

## 4. The data model

A business folder is a set of plain files, each with a schema in `schemas/`, and one record. Figure 4 shows the files, what each holds, and the references the kit checks between them. `bdlc.py data --json` prints the same model for a given folder, with every kind of record entry.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/figure-4-dark.svg">
  <img src="../assets/figure-4-light.svg" alt="The files of a business folder in three groups, people and roles, seats and work, and direction, with the decision record. Each card lists what the file holds and what it refers to." width="880">
</picture>

**Figure 4.** Files of a business folder, what each holds and what each refers to. The files with a dashed border belong to the direction layer.

**Table 2.** Where each entity lives

| Entity | File | Schema |
|:--|:--|:--|
| Compass, bets | `COMPASS.json` | `compass` |
| People, roles | `roles/role-map.json` | `role-map` |
| Role pack | `roles/<role>.json` | `role-pack` |
| Seat, categories | `seats/<seat>.json` | `seat` |
| Action catalogue | `actions/<seat>.json` | `actions` |
| Evaluation set, cases | `evaluations/<category>.json` | `evaluation-set` |
| Skill benchmark | `evaluations/skills/<role>.<skill>.json` | `skill-benchmark` |
| Boundaries, zones | `BOUNDARIES.json` | `boundaries` |
| Register | `REGISTER.json` | `register` |
| Priorities, items | `PRIORITIES.json` | `priorities` |
| Policy | `policy.json` | `policy` |
| Position, plan, signals, experiments, voice | `POSITION.json`, `PLAN.json`, `SIGNALS.json`, `EXPERIMENTS.json`, `VOICE.json` | `position`, `plan`, `signals`, `experiments`, `voice` |
| Record entries | `record/decisions.jsonl` | `record-types.json` |

Current state is held in the files. History, evidence and every decision are held in the record, and a seat's level is valid only when its file and the record agree.

## 5. Rules the code keeps

1. **Standard library only.** The kit runs wherever Python 3.10 runs on a POSIX system, with nothing to install.
2. **One writer of the record.** Every entry goes through `append`, which refuses a kind of entry no module or layer has declared. One function changes an entry afterwards: `erase`, which removes text and leaves its seal, so the chain is the same before and after.
3. **One way to refuse.** A command that refuses on a rule calls `fail`, prints one sentence a person can act on, and exits non-zero. A damaged record is refused the same way. A fault the kit did not foresee, most often a file or a date in a form it cannot read, is also answered in one sentence that names the fault and points to `validate`. `BDLC_DEBUG=1` shows the full trace, and each such fault is a defect to report.
4. **A person's name is checked in one place.** A command given `--by` checks it with `person`, which also refuses a process running as a seat. `eval` and `promote`, which take no `--by`, refuse a seat directly.
5. **No code from a business folder.** Layers load from the kit and from folders the operator names, never from the folder being governed.
6. **Imports never form a cycle.** A test fails if one appears.
7. **One style.** `ruff format kit` and `ruff check kit` pass, under the settings in `ruff.toml`. The formatter and linter are tools for contributors; the kit does not need them to run.
8. **Figures are drawn by a script.** `python3 assets/draw.py` redraws the four figures on this page, and Figure 2 from the imports in `core/`. Run it after a change to the modules, the gate or the files.
