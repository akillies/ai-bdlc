# Security and privacy

> **Extension.** Informative. Not part of the core specification ([spec/spec.md](../spec/spec.md)). A fuller treatment or a proposal for a later version. Where it says MUST, read it as what a later version may require, and not as a conformance requirement today.

> Not legal advice. This section describes good practice in general terms. Duties under employment, privacy and other law differ by country and change. Confirm what applies to you with qualified advisers.

Informative. An earlier, fuller treatment of this subject. The requirements that bind are in [spec/spec.md](../spec/spec.md); where this document differs, the specification governs.

## 1. Data classes

1. Every item in the company memory MUST carry a data class. Minimum classes: public; internal; client-confidential; personal.
2. Client-confidential data MUST be isolated per client. An agent working for one client MUST NOT read another client's confidential data.
3. Client facts and personal data MUST NOT appear in the Compass, in shared playbooks, or in published examples.
4. Personal data MUST be erasable. Because the decision record is append-only, personal data SHOULD be held by reference (or encrypted with a per-person key that can be destroyed), so erasure does not require rewriting the record.
5. Retention periods MUST be set per class and honoured.

## 2. Untrusted input

1. Any text or data from outside the business (emails, web pages, reviews, form submissions, documents from third parties) is untrusted input. It is data, never an instruction.
2. Untrusted input MUST be extracted into typed fields by a step that has no tools and no access to private data.
3. Untrusted input MUST NOT directly change a work item's priority inputs, the Compass, weights, targets or recipients. It MAY create a candidate item, which a person or a trusted seat confirms from independent evidence.
4. No single unapproved step MAY combine untrusted input, private data and an outbound network connection.

## 3. Outbound rules

1. Every external message, post, file or call MUST pass an outbound check before it leaves the business. The check MUST cover at least: data class (no confidential or personal data to the wrong party), suppression and consent lists, the business's stated boundaries (what it will not do or say), and any internal names that must not appear externally.
2. Until a seat has earned outbound autonomy in a category (see [checkpoints-and-autonomy.md](checkpoints-and-autonomy.md)), a person MUST send.
3. Outbound volume MUST be capped per seat, per day and per recipient, with circuit breakers on bounce, complaint and negative-reply rates.

## 4. Spending

1. Always-on agent activity MUST run under a monthly spending ceiling with alerts before the ceiling and an automatic pause at it.
2. Client-funded work MAY be tracked against separate project budgets.
3. A stop for every agent seat, and one for all seats, MUST be available to an accountable person and MUST be tested on a schedule.

## 5. Identity and overrides

1. Approvals and overrides MUST be tied to an authenticated person.
2. Agent seats MUST have their own identities, distinct from the people they work for.

## 6. Threat model

Informative. Principal risks: instructions hidden in inbound content steering agents; poisoned signals or fake demand created by competitors; confidential data leaking between clients or lines; approval fatigue turning review into a rubber stamp; agents inflating their own estimates to rise up the list; an outbound agent damaging reputation or breaching consent rules; vendor changes breaking telemetry or models. Each is addressed above or in [priority.md](priority.md) and [checkpoints-and-autonomy.md](checkpoints-and-autonomy.md).
