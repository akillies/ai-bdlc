# Security and privacy

| Status | Version | Date |
|:--|:--|:--|
| Informative guide | 0.6 | 1 December 2026 |

Practical guidance that goes with the specification. The requirements that bind are in [spec/spec.md](../../spec/spec.md).

> Not legal advice. This guide describes good practice in general terms. Duties under employment, privacy and other law differ by country and change. Confirm what applies to you with qualified advisers.

The kit supplies a small part of what follows: closed paths in the boundaries file, a token budget per run and per week, a stop and a stop test, and a check that an approver is a listed person. The rest is for the business to supply in its own systems. Each section says which is which.

## 1. Data classes

1. Each item in the company memory should carry a data class (public, internal, client-confidential or personal). The kit does not record or enforce classes. A business that needs them keeps them in its own files and closes the confidential locations in the boundaries file ([specification](../../spec/spec.md) R-CTX-1).
2. Client-confidential data should be kept apart per client, and an agent working for one client should not read another client's confidential data. The kit does not isolate a seat. Closed paths are the only mechanism it enforces.
3. Client facts and personal data should not appear in the Compass, in shared playbooks, or in published examples.
4. The decision record is append-only and hash-chained, so a name or fact written into it cannot be removed without breaking verification ([specification](../../spec/spec.md) R-REC-1 and R-REC-3). Record people by an identifier and keep the personal details in a separate file that can be erased. The kit does not do this for the business.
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
