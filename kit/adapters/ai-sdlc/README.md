# AI-SDLC adapter

Carries work and records between a business folder and an AI-SDLC repository. It is independent of the AI-SDLC project: it writes files in formats that project publishes and changes nothing in it. Checked against AI-SDLC's main branch at commit ec87326d9 (2026-12-16). Check the formats against the current release before relying on it.

```
python3 bdlc_sdlc.py task <folder> --key portal-1 --id APP-12 --repo /path/to/code-repo
python3 bdlc_sdlc.py status <folder> --task "/path/to/code-repo/backlog/tasks/APP-12 - client portal.md" --estimate M
python3 bdlc_sdlc.py audit-export <folder> --out audit.jsonl
python3 bdlc_sdlc.py audit-verify audit.jsonl
python3 bdlc_sdlc.py audit-import <folder> --chain audit.jsonl --seat SEAT --category CAT --by NAME [--map words.json [--map-reason REASON]]
```

## A work item becomes a backlog task

`task` reads the file `to-engineering` wrote and writes one backlog task file. Take the task id from the code repository's own tooling. An existing file is never overwritten.

| Business field | Where it goes |
|---|---|
| Attribution key, business item, Compass fit, contribution, deadline, budget, line, sender | A `bdlc` block in the front matter. AI-SDLC keeps unknown front matter and does not score it |
| Title | `title` |
| Intent | The description |
| What it must do, then constraints | Acceptance criteria, one checkbox each, up to twenty. Any beyond twenty go into the description under "Further requirements", none dropped. With none, the task is written with status `Draft` and no checklist, so AI-SDLC's readiness check fails it until a person adds criteria |
| A definition of something to be built (kind, users) | A line saying what is to be built and for whom, and a section of business context: why the business exists, who it serves, what it offers, its value proposition and its voice |
| What the business will not do, the claims it has approved, where each class of data may be processed, its closed locations | Further acceptance criteria, so that fit with the business is tested like anything else |
| Obligation or Tier 1 | `priority: high`; otherwise `medium` |

Business text is copied into the task body. If it contains a phrase that AI-SDLC's readiness check reads as unfinished (for instance "not sure" or "placeholder"), `task` names the phrase so it can be reworded.

The business fields are context for a reader. Compass fit and contribution are not inputs to AI-SDLC's priority algorithm, and they satisfy none of its readiness gates. A deadline or a budget that AI-SDLC acts on would need a proposal to that project.

## Its state comes back

`status` reads the task's front matter and records it with `from-engineering` under the same key:

| Task status | Recorded as |
|---|---|
| `Draft`, `Needs Clarification` | `needs_clarification` |
| `To Do` | `accepted` |
| `In Progress` | `in_progress` |
| `Done` | `shipped` |
| Not dispatchable or blocked, with a reason | `waiting`, with the reason in the note |
| Not dispatchable or blocked, no reason | `stopped` |

A waiting task is held on a precondition and is not stopped. The owner's `brief` shows the reason and does not ask whether to park the item. A `Done` task is shipped even if it still carries a block. A finished task may have moved from `backlog/tasks` to `backlog/completed`; give the original path and `status` looks in the completed folder beside it. Estimate, readiness outcome and cost are read from AI-SDLC's own reports and passed in by a person.

## The record as an audit chain

`audit-export` writes the business decision record as an AI-SDLC audit chain: schemaVersion "2", SHA-256 over the RFC 8785 form of each entry, the first entry carrying no `previousHash`. The implementation reproduces the expected hashes in AI-SDLC's `conformance/audit-chain/fixture.json` and verifies that project's sample chains. Set `AI_SDLC_AUDIT_FIXTURE` to that file's path and the kit's tests check it.

Only final outcomes are exported, because the audit format records decisions that were made: an allowed or refused action, a person's review (an edit is `overridden`), a promotion, a demotion, a stop, an approved document, a moved lever. Holds and questions stay in the business record. Each exported entry carries the id and hash of the entry it came from, so the two can be reconciled. The export is a second file. The business record remains the source.

## An outside chain as evidence

`audit-import` brings in a hash-chained log of reviewed verdicts kept elsewhere. It checks the chain with `audit-verify` first and refuses one that does not verify, naming the first bad entry. It refuses a chain already imported, one whose first or head entry is in a chain imported before, one exported from this business folder (every entry `audit-export` writes carries `details.bdlc.folder`, the hash of the record's first entry), one holding any entry whose `details.bdlc.hash` is the hash of an entry of this record, one holding a review with the id of a review in this record, whatever time it states, unless the entry carries another folder's `details.bdlc.folder`, one in which two reviews are the same, one holding a review an earlier import into this folder already brought in, whichever seat it was for, and one with a review that names another seat (`resource` of `seat/<id>`, or `details.bdlc.seat`) or another kind of task (`category/<id>`, or `details.bdlc.category`) than the ones given. An entry's ids are its `id` and its `details.bdlc.id`, compared without spaces around them, invisible characters, letter case, Unicode form or a leading `bdlc-`. Two reviews are the same where any id of one is an id of the other, or where they say the same with their ids left out and their times read in UTC to the second, so a log that records several reviews in one second has to state what each one reviewed. Every business folder numbers its record alike, so a chain from another folder has to carry that folder's mark: where it does not, export it again there with this kit's `audit-export`. These checks read what the chain states about itself. The folder mark is a statement by whoever built the chain and is not proof, and a chain rewritten in full, with those fields removed or changed, new ids or times, and its hashes computed again, cannot be detected: it can hold this record's own reviews, or one review many times, and it will be imported. The import is the stated claim of the person named, which is why it counts only under the stated-evidence choice, helps only toward the minimum count, and never raises a rate. `--by` must be a listed person and never a seat. Where the folder requires signed acts, the import is an authority act and needs that person's signature like other acts, and an entry of this kind typed into the record without one is reported by `verify` and left out of `trust`. An entry whose counts are not whole numbers from 0 below 1,000,000, whose other fields are not of the type `audit-import` writes, which lacks its first or head hash, or which holds fewer review digests than reviews it counts is reported by `validate` and left out of `trust`, as is one without the signature the folder requires. `erase` never removes those two hashes or the review digests, since they are what stops a second import.

It writes one record entry, `evidence_imported`, holding the chain file's hash, its first and head hashes, the number of entries, the first and last dates, and counts of the entries that are reviews, by outcome: accepted, minor edit, rejected, and unmapped. A review is an entry whose `action` is `review`; its word is `details.bdlc.outcome` where present, else `decision`. A small built-in table maps the common words (approved, allowed, overridden, rejected, denied, declined, changes_requested, request_changes and similar), `--map` lays a JSON file of `"word": "accepted|minor_edit|rejected"` over it, and any other word is counted as unmapped, never as accepted. Where `--map` is given, the entry records the map file's hash and, for each word the map read otherwise than the built-in table, the word, both readings and how many verdicts it changed, and `trust` says so. A map that reads as accepted or minor edit any word the built-in table does not read so, whether the table reads it as rejected or does not hold it, is refused unless `--map-reason` gives a reason, which is recorded (`--override-rejected` is the same option). The kit's own outcomes are read as `trust` reads them: `rewritten`, `caught_auto` and `caught_person` are rejections, and so is `major_edit`. The entry also keeps the mapped verdicts counted by calendar day in UTC (`by_day`) and the number with no readable timestamp (`undated`). A timestamp is read where it is an ISO 8601 date, or a date and a time parted by `T` or a space, ending in `Z`, `z`, an offset such as `+05:00` or `+0500`, or nothing, which is read as UTC. For each review counted by day it keeps digests in `review_digests`: one for each id with the time to the second, and one for what the review says without its ids. They are hashes, and a later chain holding any of them is refused, naming the review and the earlier import. One import takes at most 5,000 such reviews and refuses more, so a longer log is exported and imported in shorter periods. An entry written before digests were kept has none: a later chain cannot be checked against it, and the import names each such entry. A chain that cannot be read (not UTF-8, not JSON, NaN or Infinity, nested too deeply, a missing file, a map that is not an object of outcome words) is refused with one sentence naming the file. No title, comment, name or other text from the chain is copied into the record, because a foreign log may hold personal data or secrets.

`trust` shows imported evidence on a line of its own: imported from a verified outside chain, not witnessed by this record, with the counts and the importer's name. It counts toward promotion only where `stated_evidence_counts` is true in policy and the decider has recorded `set stated_evidence --value on`, the same choice that lets stated evidence count. Then the mapped verdicts dated after the day the seat's current level began, and not after the day of the import, are counted at that level. Only accepted and minor edit verdicts are added to the minimum count. The acceptance rate and its confidence bound are computed from this record's own reviews and the imported rejections: own accepted reviews over all own reviews plus imported rejections. An imported acceptance enters neither, so an import can only lower a rate or leave it as it is, and no later import undoes an earlier one. `trust` says where one lowered them. A minor edit is an acceptance, as it is among own reviews, and every mapped verdict that is not accepted or minor edit is a rejection. The reversal rate and the review rounds are computed from this record's own reviews, since an imported verdict carries no reversal and no rounds. Unmapped and undated verdicts count nowhere, a rejection among them included, and `trust` prints a line with how many were left out. At Level 0 no promotion check reads imported verdicts, since the shadow run decides, so they are shown and not counted there, imported verdicts never count toward the minimum time at a level, and a promotion from Level 1 or above made while any of them counted carries `on_stated_evidence`. With the choice off, nothing about promotion changes. A promotion counts reviews tied to items this seat made in this record, and an imported chain ties to none, so the rule is not weakened.

The reason for the rule: a chain proves that its entries were not altered after they were written. It does not prove who wrote them or that the reviews happened. Imported evidence is therefore weighed as a person's stated evidence is, by a recorded decision, and not as work this record witnessed. Like other evidence it counts from the entry that set the seat's current level, so a chain imported before a level change does not count toward the next level.

## A seat's question as a Decision

A seat's question has the shape of an AI-SDLC Decision: options, a recommended option, a timebox and a fallback. Where a question concerns engineering, open it in the code repository with that project's own decision tooling, scoped to the attribution key. The adapter does not do this for you.
