# Architecture of the kit

| Status | Version | Date |
|:--|:--|:--|
| Reference implementation | 0.6 | 1 December 2026 |

How the kit is put together, for someone who will read, change or build on its code. What the kit does for a business is in the [kit guide](README.md). How to add to it without changing it is in [Extending the kit](EXTENDING.md).

## Contents

1. [Parts](#1-parts)
2. [Modules of the core](#2-modules-of-the-core)
3. [The gate](#3-the-gate)
4. [The data model](#4-the-data-model)
5. [Rules the code keeps](#5-rules-the-code-keeps)

## 1. Parts

The kit has one way in for each kind of caller and one place where rules live. Every caller ends at the same commands, so a rule holds whoever asks.

```mermaid
%%{init: {'theme': 'neutral'}}%%
flowchart TB
  subgraph callers [Callers]
    P[A person at a terminal]
    A[An agent or a person<br/>through an assistant]
    H[An agent harness<br/>before each tool call]
  end
  P --> CLI[bdlc.py<br/>command line]
  A --> MCP[bdlc_mcp.py<br/>MCP server]
  H --> AD[adapters/<br/>hook, AI-SDLC, policy export]
  MCP --> CLI
  AD --> CLI
  CLI --> CORE[core/<br/>the rules, as modules]
  LAYERS[layers/<br/>optional modules] -. hooks .-> CORE
  PACKS[domains/<br/>packs: roles, tasks, vocabulary] --> CORE
  SCHEMAS[schemas/<br/>one per file] --> CORE
  CORE --> F[(Business folder<br/>JSON and Markdown files)]
  CORE --> R[(Decision record<br/>append-only, hash-chained)]
```

**Figure 1.** The parts of the kit and what calls what.

The MCP server and the adapters run the command line as a separate process. They hold no rules of their own, and a seat reaching the kit through them is refused wherever the command line would refuse it.

## 2. Modules of the core

`core/` is a package of small modules. Each holds one concern and registers its own commands through a `register(cmd)` function, the same function a layer uses. Imports never form a cycle, and a test fails if one appears. Figure 2 groups the modules by concern and shows the usual direction of dependence. A few modules reach across a group where the dependence still runs one way: `roster` reads open questions from `gate`, and `levels` rewrites a seat's entry file through `entry`.

```mermaid
%%{init: {'theme': 'neutral'}}%%
flowchart BT
  subgraph foundation [Foundation]
    base[base<br/>constants, clock, files, lock, people]
    schemas[schemas]
    extend[extend<br/>loads layers]
    record[record<br/>the decision record]
  end
  subgraph setup [Setting up]
    packs[packs]
    documents[documents]
    roster[roster]
  end
  subgraph deciding [Deciding]
    ranking[ranking]
    gate[gate]
    approvals[approvals]
    stop[stop]
  end
  subgraph earning [Earning autonomy]
    levels[levels]
    log[log]
    learning[learning]
    metering[metering]
  end
  subgraph seeing [Seeing the whole]
    checks[checks]
    adoption[adoption]
    levers[levers]
    inventory[inventory]
    entry[entry]
    engineering[engineering]
  end
  cli[cli<br/>builds the command line]
  foundation --> setup
  foundation --> deciding
  setup --> deciding
  deciding --> earning
  earning --> seeing
  setup --> seeing
  seeing --> cli
```

**Figure 2.** The modules of the core, grouped by concern. Arrows show the usual direction of dependence.

**Table 1.** Modules of the core

| Module | Holds | Specification |
|:--|:--|:--|
| `base` | Constants from the specification and the default policy; the clock; reading and writing files; the folder lock; people; the one way a command fails | §8 |
| `schemas` | A small validator for the kit's JSON Schema files | |
| `extend` | Loading layers and calling their hooks | |
| `record` | The decision record: append, read, verify, anchor | §9 |
| `packs` | Starting a folder; loading and stacking packs | §3 |
| `documents` | Governed documents: get, put, sign, the Compass, attestations, the ontology | §4, §10 |
| `roster` | Seats, people, roles, and the register of what the business depends on | §6 |
| `ranking` | The priority list | §5 |
| `gate` | Whether a proposed action may proceed; a seat's requests and questions | §8 |
| `approvals` | A person's brief, and how a waiting item is resolved | §8 |
| `stop` | Stopping seats, and the recorded test that the stop works | §8 |
| `levels` | Evaluations, a seat's record, promotion, demotion, the scheduled watch | §7, §8 |
| `log` | Evidence entered into the record: reviews, runs, outcomes, incidents, effort, handovers | §9 |
| `learning` | Corrections proposed as lessons, accepted or declined by a person | §10 |
| `metering` | Return on compute by seat, routine or category | §9 |
| `checks` | Validation across the whole folder | §14 |
| `adoption` | The adoption level reached; the data dictionary; migration | §14 |
| `levers` | One view of the business and every control a person can move | |
| `inventory` | How much of the business is written, tested and portable | |
| `entry` | The entry file a harness reads for a seat; the weekly carry forward note | §10 |
| `engineering` | The handover to and from engineering | §13, [bridge](../spec/ai-sdlc-bridge.md) |
| `cli` | Assembles the command line from each module and each layer | |

The package re-exports every public name, so a layer that receives `core` reaches `core.load` or `core.append` without knowing which module holds it. A module and a function never share a name, and a name defined in two modules stops the package loading.

## 3. The gate

Every action a seat proposes passes through one function, `decide` in `core/gate.py`. Its steps run in a fixed order and the first that settles the matter ends it. Anything the caller leaves out is read as the most cautious value.

```mermaid
%%{init: {'theme': 'neutral'}}%%
flowchart TB
  Q[Request from a seat] --> A{Admitted?<br/>well formed, known seat, record intact,<br/>not stopped, in its work, within rate,<br/>level agrees with the record}
  A -- no --> DENY[deny]
  A -- yes --> B{Within token and<br/>spending limits?}
  B -- no --> DENY
  B -- yes --> K{A kind no level<br/>permits?}
  K -- yes --> PD[person does]
  K -- no --> S[Stakes: the stated figure,<br/>raised to the floor the fixed rules set]
  S --> L0{Level 0?}
  L0 -- yes --> SH[shadow:<br/>compared, never acted on]
  L0 -- no --> M[Take the more cautious of<br/>what the stakes allow and<br/>what the level allows]
  M --> C[An action that would be allowed,<br/>and is not shown to be inside<br/>evaluation coverage, needs approval]
  C --> V{Verdict}
  V -- allow --> ALLOW[allow]
  V -- person does --> PD
  V -- person leads --> W
  V -- needs approval --> E{A person already approved<br/>this exact content, in time,<br/>with no stop or demotion since?}
  E -- yes --> ALLOW
  E -- no --> W{The person's queue}
  W -- this request is already in it --> WAIT[waiting]
  W -- there is room --> HOLD[hold for a person]
  W -- it is full --> PAUSE[paused]
```

**Figure 3.** The order of the gate's checks.

The steps are held in the functions `cautious`, `admit`, `over_budget`, `from_stakes`, `released` and `queued`, and `decide` combines them. An action a person must lead is never released to the seat by an earlier approval. The command `gate` calls `decide` and writes the result to the record; `stop-test` calls the same function to prove a stopped seat is refused. Each rule has a test on the function that holds it.

## 4. The data model

A business folder is a set of plain files, each with a schema in `schemas/`, and one record. Figure 4 shows the files and the references the kit checks between them. `bdlc.py data --json` prints the same model for a given folder, with every kind of record entry.

```mermaid
%%{init: {'theme': 'neutral'}}%%
erDiagram
  COMPASS ||--o{ BET : states
  ROLE_MAP ||--|{ PERSON : lists
  ROLE_MAP ||--|{ ROLE : lists
  ROLE }o--o| PERSON : "reports to"
  ROLE }o--o{ PERSON : "held by"
  ROLE ||--o| ROLE_PACK : "described by"
  ROLE ||--o{ SEAT : "held by"
  PERSON ||--o{ SEAT : "accountable for"
  SEAT ||--|{ CATEGORY : "works in"
  SEAT ||--o| ACTION_CATALOGUE : has
  ACTION_CATALOGUE ||--|{ ACTION : lists
  ACTION }o--|| CATEGORY : "belongs to"
  CATEGORY }o--o| EVALUATION_SET : "tested by"
  EVALUATION_SET ||--o{ CASE : holds
  PERSON ||--o{ EVALUATION_SET : owns
  BOUNDARIES ||--o{ ZONE : closes
  REGISTER ||--o{ REGISTER_ENTRY : lists
  PERSON ||--o{ REGISTER_ENTRY : "answers for"
  PRIORITIES ||--o{ ITEM : ranks
  PLAN ||--o{ GOAL : sets
  GOAL }o--o| GOAL : "sits under"
  GOAL }o--o| BET : "year goal answers to"
  PERSON ||--o{ GOAL : owns
  ITEM }o--o| GOAL : serves
  POSITION ||--o{ ADVANTAGE : lists
  GOAL }o--o| ADVANTAGE : builds
  SIGNALS ||--o{ SIGNAL : tracks
  EXPERIMENTS ||--o{ EXPERIMENT : runs
  PERSON ||--o{ EXPERIMENT : owns
  RECORD ||--o{ ENTRY : chains
  ENTRY }o--o| SEAT : about
  ENTRY }o--o| PERSON : by
  ENTRY }o--o| ENTRY : "refers to"
```

**Figure 4.** Files of a business folder and the references between them. `PLAN`, `POSITION`, `SIGNALS` and `EXPERIMENTS` belong to the direction layer.

**Table 2.** Where each entity lives

| Entity | File | Schema |
|:--|:--|:--|
| Compass, bets | `COMPASS.json` | `compass` |
| People, roles | `roles/role-map.json` | `role-map` |
| Role pack | `roles/<role>.json` | `role-pack` |
| Seat, categories | `seats/<seat>.json` | `seat` |
| Action catalogue | `actions/<seat>.json` | `actions` |
| Evaluation set, cases | `evaluations/<category>.json` | `evaluation-set` |
| Boundaries, zones | `BOUNDARIES.json` | `boundaries` |
| Register | `REGISTER.json` | `register` |
| Priorities, items | `PRIORITIES.json` | `priorities` |
| Policy | `policy.json` | `policy` |
| Position, plan, signals, experiments, voice | `POSITION.json`, `PLAN.json`, `SIGNALS.json`, `EXPERIMENTS.json`, `VOICE.json` | `position`, `plan`, `signals`, `experiments`, `voice` |
| Record entries | `record/decisions.jsonl` | `record-types.json` |

Current state is held in the files. History, evidence and every decision are held in the record, and a seat's level is valid only when its file and the record agree.

## 5. Rules the code keeps

1. **Standard library only.** The kit runs wherever Python 3.10 runs on a POSIX system, with nothing to install.
2. **One writer of the record.** Every entry goes through `append`, which refuses a kind of entry no module or layer has declared.
3. **One way to refuse.** A command that refuses on a rule calls `fail`, prints one sentence a person can act on, and exits non-zero. A damaged record is refused the same way. A fault the kit did not foresee still ends in a Python error, and each one found is a defect to report.
4. **A person's name is checked in one place.** A command given `--by` checks it with `person`, which also refuses a process running as a seat. `eval` and `promote`, which take no `--by`, refuse a seat directly.
5. **No code from a business folder.** Layers load from the kit and from folders the operator names, never from the folder being governed.
6. **Imports never form a cycle.** A test fails if one appears.
7. **One style.** `ruff format kit` and `ruff check kit` pass, under the settings in `ruff.toml`. The formatter and linter are tools for contributors; the kit does not need them to run.
