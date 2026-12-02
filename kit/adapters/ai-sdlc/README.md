# AI-SDLC adapter

Carries work and records between a business folder and an AI-SDLC repository. It is independent of the AI-SDLC project: it writes files in formats that project publishes and changes nothing in it. Read from AI-SDLC's main branch at commit 1b3bb0d (2026-11-30). Check the formats against the current release before relying on it.

```
python3 bdlc_sdlc.py task <folder> --key portal-1 --id APP-12 --repo /path/to/code-repo
python3 bdlc_sdlc.py status <folder> --task "/path/to/code-repo/backlog/tasks/APP-12 - client portal.md" --estimate M
python3 bdlc_sdlc.py audit-export <folder> --out audit.jsonl
python3 bdlc_sdlc.py audit-verify audit.jsonl
```

## A work item becomes a backlog task

`task` reads the file `to-engineering` wrote and writes one backlog task file. Take the task id from the code repository's own tooling. An existing file is never overwritten.

| Business field | Where it goes |
|---|---|
| Attribution key, business item, Compass fit, contribution, deadline, budget, line, sender | A `bdlc` block in the front matter. AI-SDLC keeps unknown front matter and does not score it |
| Title | `title` |
| Intent | The description |
| What it must do, then constraints | Acceptance criteria, one checkbox each. With none, the task says plainly that it is not ready |
| A definition of something to be built (kind, users) | A line saying what is to be built and for whom, and a section of business context: why the business exists, who it serves, what it offers, its value proposition and its voice |
| What the business will not do, the claims it has approved, where each class of data may be processed, its closed locations | Further acceptance criteria, so that fit with the business is tested like anything else |
| Obligation or Tier 1 | `priority: high`; otherwise `medium` |

The business fields are context for a reader. Compass fit and contribution are not inputs to AI-SDLC's priority algorithm, and they satisfy none of its readiness gates. A deadline or a budget that AI-SDLC acts on would need a proposal to that project.

## Its state comes back

`status` reads the task's front matter and records it with `from-engineering` under the same key: `To Do` as accepted, `In Progress` as in progress, `Done` as shipped, and a blocked or non-dispatchable task as stopped. Estimate, readiness outcome and cost are read from AI-SDLC's own reports and passed in by a person.

## The record as an audit chain

`audit-export` writes the business decision record as an AI-SDLC audit chain: schemaVersion "2", SHA-256 over the RFC 8785 form of each entry, the first entry carrying no `previousHash`. The implementation reproduces the expected hashes in AI-SDLC's `conformance/audit-chain/fixture.json` and verifies that project's sample chains. Set `AI_SDLC_AUDIT_FIXTURE` to that file's path and the kit's tests check it.

Only final outcomes are exported, because the audit format records decisions that were made: an allowed or refused action, a person's review (an edit is `overridden`), a promotion, a demotion, a stop, an approved document, a moved lever. Holds and questions stay in the business record. Each exported entry carries the id and hash of the entry it came from, so the two can be reconciled. The export is a second file. The business record remains the source.

## A seat's question as a Decision

A seat's question has the shape of an AI-SDLC Decision: options, a recommended option, a timebox and a fallback. Where a question concerns engineering, open it in the code repository with that project's own decision tooling, scoped to the attribution key. The adapter does not do this for you.
