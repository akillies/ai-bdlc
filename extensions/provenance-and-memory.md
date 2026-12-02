# The decision record and company memory

> **Extension.** Informative. Not part of the core specification ([spec/spec.md](../spec/spec.md)). A fuller treatment or a proposal for a later version. Where it says MUST, read it as what a later version may require, and not as a conformance requirement today.

Informative. An earlier, fuller treatment of this subject. The requirements that bind are in [spec/spec.md](../spec/spec.md); where this document differs, the specification governs.

## 1. Company memory

1. A conforming business MUST keep one company memory holding the Compass, the decision record, playbooks and business facts.
2. Anything the business treats as settled fact MUST be approved by a person. Agents MAY propose entries and mark them inferred.
3. Every entry MUST carry its source, date, confidence and approver (where approved).
4. The memory MUST be exportable in open formats (for example Markdown, JSON or YAML, and database dumps) and MUST NOT depend on a single vendor.
5. The memory SHOULD keep an independent second copy and SHOULD be restored in a test at least quarterly.

## 2. The decision record

1. Every agent action, checkpoint outcome, approval, override and Compass change MUST be written to an append-only record.
2. Each record MUST include: what happened; who or what did it (person or agent seat); what it was based on (inputs and evidence); which rule or permission allowed it; for an agent, the model and version the provider reports; the cost (time, compute, money); and the time.
3. Records SHOULD use the W3C PROV model (entity, activity, agent) so they can be exchanged and audited.
4. Agent activity SHOULD also be emitted using the OpenTelemetry generative-AI conventions, with the convention version pinned, since those conventions remain in development.
5. Reports MUST be generated from the record and MUST NOT change it. A report cannot claim something the record does not show.

## 3. Cost and attribution

1. Every agent run and model call MUST record its cost.
2. Work that leads to revenue SHOULD carry one attribution key from first signal to cash received, so return on agent spend can be measured.
3. Revenue MUST be credited on cash received, not on pipeline.

## 4. Approvals as learning

1. Every correction a person makes to a seat's work (an edit, a rewrite, a rejection, an error caught) SHOULD be captured with its reason at the moment it is made.
2. Each captured reason MUST be held as a proposed lesson until a person accepts or declines it. An accepted lesson enters the role pack's guidance and the working knowledge file, with its source, and every later run of that role reads it.
3. A seat MAY propose a lesson. A seat MUST NOT accept one.
4. The number of open lessons, and the time they wait, SHOULD be visible beside the decisions waiting on people. A business that corrects its agents and never keeps the correction is paying for the same mistake repeatedly.

Informative. Every approval, edit and rejection is evidence of how the business judges work. Recorded consistently, it calibrates the priority list, drives the trust record, and shows where a playbook needs rewriting. It also means a rubber-stamp approver teaches the system the wrong lesson, which is why approval caps and blind re-scoring exist.

## 5. From raw material to method

1. The memory SHOULD promote knowledge in steps: a signal becomes a record, records become a pattern, a pattern becomes a playbook, and a playbook gains an evaluation set. Each step needs a person's approval.
2. Facts MUST carry four times: when the fact became true, when it stopped being true, when the business recorded it, and when the record was superseded. Superseded facts are kept.
3. What people rejected, edited or ignored MUST be kept alongside what they approved.
4. The shape of the store at scale is described in [implementation.md](implementation.md) §2.

## 6. Relationship to AI-SDLC

A business running both keeps each framework's record under its own integrity rules and MUST be able to join them through a shared identity scheme and one attribution key, so the Compass and the priority list inform engineering work, and engineering outcomes feed back into the business record. See [ai-sdlc-bridge.md](../spec/ai-sdlc-bridge.md) §6.
