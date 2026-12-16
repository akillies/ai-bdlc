# Security and privacy

| Status | Version | Date |
|:--|:--|:--|
| Informative guide | 0.8 | 15 December 2026 |

Practical guidance that goes with the specification. The requirements that bind are in [spec/spec.md](../../spec/spec.md).

> Not legal advice. This guide describes good practice in general terms. Duties under employment, privacy and other law differ by country and change. Confirm what applies to you with qualified advisers.

The kit supplies a small part of what follows: closed paths in the boundaries file, the places that may process each class of data, a register of the standards and law the business watches, a token budget per run and per week, a stop and a stop test, and a check that an approver is a listed person. The rest is for the business to supply in its own systems. Each section says which is which.

## 1. Data classes

1. Each item in the company memory should carry a data class (public, internal, client-confidential or personal). The kit does not label items. It enforces two things: locations the boundaries file closes ([specification](../../spec/spec.md) R-CTX-1), and, where the boundaries name them, the places that may process each class of data (R-CTX-4).
2. Where personal or confidential data must stay on models the business runs itself, the boundaries should say so. Name the places and the classes under `inference` in `BOUNDARIES.json`, state the class each action touches in the seat's action catalogue, and record where each seat runs with `bdlc.py set <folder> runs_in --seat <seat> --value <place> --by <person>`. The gate then refuses an action whose data may not be processed where the seat runs. The kit takes the seat's place from its file and cannot see where a model runs.
3. Client-confidential data should be kept apart per client, and an agent working for one client should not read another client's confidential data. The kit does not isolate a seat. Closed paths are the only mechanism it enforces.
4. Client facts and personal data should not appear in the Compass, in shared playbooks, or in published examples.
5. The decision record is append-only and hash-chained, and a person's details can still be taken out of it. Each entry is chained over a sealed form of its text, so the decider can erase what an entry says with `erase` and the record still verifies, shows that text was removed and by whom, and keeps who decided what. A key or a number a seat supplied in free form goes with the text, and the digest the record keeps of a request cannot be used to confirm a guess at it ([specification](../../spec/spec.md) R-REC-7). Prevention comes first: name the classes of data about outside people in `by_reference` in the boundaries, and the gate refuses a request about them that carries an email address or a telephone number before it is written (R-REC-8). The record applies the same check to every entry that carries what a seat wrote, so no command writes round it. A pattern cannot find a name, so keep contacts in a store built for them and give the record a reference such as `crm:contact:<id>`. Erasure reaches the record and not the copies made earlier: backups, exports and mirrors are the business's to bring into line. An entry written before 0.7 cannot be erased, and one written by 0.7 keeps the names of its fields and its numbers when its text is erased. A password, a key, a token or a one-time code is refused the same way whatever the boundaries say (R-REC-9): the record looks, in every entry, for fields named as secrets and for the common forms of keys and tokens. A secret pasted into ordinary words in a form it does not know can still get past it.
5. Retention periods should be set per class and honoured. The kit does not manage retention. No privacy statute is cited in this framework, and the business should confirm with advisers what erasure and retention rules apply to it.

## 2. Untrusted input

1. Any text or data from outside the business (emails, web pages, reviews, form submissions, documents from third parties) is untrusted input. It is data and carries no authority ([specification](../../spec/spec.md) §10.1).
2. A step that reads outside text should have no tools and no private data. The kit cannot enforce this, so the business sets it up where its agents run.
3. Untrusted input should not directly change a work item's priority inputs, the Compass, weights, targets or recipients. It may create a candidate item, which a person or a trusted seat confirms from independent evidence. A seat cannot record a signal reading ([direction](../../spec/direction.md) R-DIR-17).
4. No step should combine outside text, private data and an outbound connection.

## 3. Outbound rules

1. Every external message, post, file or call should pass an outbound check before it leaves the business. The check should cover data class (no confidential or personal data to the wrong party), suppression and consent lists, the business's stated boundaries (what it will not do or say), and any internal names that must not appear externally. The kit's gate decides on level, stakes, reach, coverage, budget and stop state ([specification](../../spec/spec.md) §8.2). It does not check suppression lists, consent lists or internal names, so the business supplies those checks in the tool that actually sends.
2. Until a seat has earned outbound autonomy in a category ([specification](../../spec/spec.md) §8.4), a person should send.
3. Outbound volume should be capped per seat, per day and per recipient, with circuit breakers on bounce, complaint and negative-reply rates. The kit has no such caps. The nearest controls are the decision cap that pauses a seat ([specification](../../spec/spec.md) R-AUT-9) and the token budget ([specification](../../spec/spec.md) R-MET-1). The business sets the rest at its sending tool.

## 4. Spending

1. Always-on agent activity should run under a token budget per run and per week ([specification](../../spec/spec.md) R-MET-1) and, set at the provider, a monthly spending ceiling with an alert before it. The kit counts tokens and does not cap money.
2. Client-funded work may be tracked against separate project budgets.
3. A stop for every agent seat, and one for all seats, should be available to an accountable person and should be tested at least every 90 days (`stop` and `stop-test`). The `conformance` command reports a stale test when it assesses adoption level 3.

## 5. Identity

1. The kit takes the name given with `--by` on trust and does not authenticate anyone. Where approvals matter, run it behind the platform's own sign-in. The specification requires that an approver be a listed person ([specification](../../spec/spec.md) R-RES-3 and R-AUT-10).
2. Agent seats should have their own accounts, distinct from the people they work for.

## 6. Threat model

Principal risks: instructions hidden in inbound content steering agents; poisoned signals or fake demand created by competitors; confidential data leaking between clients or lines; approval fatigue turning review into a rubber stamp; agents inflating their own estimates to rise up the list; an outbound agent damaging reputation or breaching consent rules; vendor changes breaking telemetry or models.

Hidden instructions, cross-client leakage and outbound damage are addressed in §2 and §3, in the limits of what the business supplies. Approval fatigue, self-inflated estimates and unrecorded model changes are addressed in [specification](../../spec/spec.md) R-AUT-9, R-AUT-13 and R-AUT-15. Poisoned signals are limited by [direction](../../spec/direction.md) R-DIR-17. Telemetry and vendor changes are not addressed.

## 7. Standards and law to watch

Rules on AI, privacy and employment change every year. A business should name what it is held to, give each a person who answers for it, and set a date to look again.

1. Each standard or law goes in the register as an obligation with one owner and a review date:

   ```sh
   python3 kit/bdlc.py owns <folder> add --kind obligation --id iso-42001 \
     --name "ISO/IEC 42001:2023, AI management system" \
     --owner "<person>" --review-by 2027-06-01 --by "<person>"
   ```

2. When the review date passes, `watch` and `owns list` report it against the owner until that person has looked and set a new date. The kit does not read the standard or the law, and it cannot say whether the business meets it. It makes sure a named person is asked on a date.
3. Legal, regulatory and contractual obligations are scheduled ahead of ranked work ([specification](../../spec/spec.md) R-PRI-2), so work an obligation creates goes on the priority list as such.

**Table 1.** A starting list, as at December 2026. Which of these binds a business depends on where it operates and what it does.

| What | Covers |
|:--|:--|
| ISO/IEC 42001:2023 | A management system for AI, and the standard a business is certified against |
| ISO/IEC 23894:2023 | Managing AI risk |
| ISO/IEC 42005:2025 | Assessing the effect of an AI system on people and society |
| ISO/IEC 42006:2025 | What a body that audits and certifies under 42001 must meet |
| NIST AI Risk Management Framework 1.0 | A voluntary framework for AI risk, widely used in North America |
| Regulation (EU) 2024/1689, the AI Act | Duties by risk class for anyone placing or using AI systems in the European Union |
| Privacy law where the business and its clients are | Personal data: purpose, notice, access, where it may be processed |
| Employment law where its people work | Monitoring, automated decisions about workers, consultation |

Sources are in the [references](../references.md).
