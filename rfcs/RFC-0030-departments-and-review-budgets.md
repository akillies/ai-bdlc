# RFC-0030: Departments, one owner each, and output held to what the owner can review

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-15
- **Affects:** spec/spec.md §6.1, §6.3, §8.3 R-AUT-9, §11; spec/glossary.md (Department); kit/schemas/role-map.schema.json, seat.schema.json; kit/core/gate.py, roster.py; conformance/requirements.json
- **Extends:** R-ROL-1 (every seat has an accountable person), R-AUT-9 (caps on waiting decisions). Related: RFC-0026 (seats that propose changes to their own rules), RFC-0029 (the job)

## Problem

The specification attaches each seat to a role and names an accountable person (R-ROL-1). It does not say how seats are grouped when a business runs many of them, and it caps waiting decisions by count (R-AUT-9) without asking whether a person has the time to read what is waiting.

Two failures follow in field use. First, one general seat came to fill many roles at once, so a single person was the accountable person for nearly everything; at one adopter 231 decisions in a month went through two people. Second, seats produced more work for review than their owners could read. Counting waiting items did not catch it, because a long draft and a one-line answer each counted as one.

Research on multi-agent systems points the same way. The MAST taxonomy (Cemri et al., 2025) finds specification and verification failures the largest groups across seven frameworks, and the remedy it suggests is a written specification per agent and checking that someone actually does.

## Proposal

MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119 and RFC 8174. Identifiers are provisional.

### Definitions

- **Department.** A named group of seats serving one business function, with one owner.
- **Review budget.** The minutes a department's owner states they will spend reviewing its output each week.

### Requirements

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-DEP-1 | A business that runs more than a stated number of seats (suggested five) MUST group them into departments in the role map. Each department MUST have exactly one owner who is a listed person. | T | `validate` fails a role map with six seats and no departments, or a department with no owner or two | §6.1; `role-map.schema.json` |
| R-DEP-2 | A department with no owner MUST run at Level 0 in every category and MUST be reported as a gap until an owner is named. | T | Fixture: removing an owner drops the department's seats to Level 0 | §6.1, R-ROL-2 |
| R-DEP-3 | Each department MUST have a written specification held as data (purpose, kinds of task, inputs, outputs, owner, review budget) that validates before any of its seats runs. | T | Fixture: a seat in a department whose specification fails validation is refused every action | §6.3; `seat.schema.json` |
| R-DEP-4 | Output needing review MUST be held to the owner's review budget divided by the measured median review time for that kind of output. Output past the limit MUST be held and summarized for the owner, and MUST NOT be dropped or sent unreviewed. | T | Fixture: with a 60-minute budget and a 6-minute median, the eleventh item in a week is held and appears in the summary | §8.3, R-AUT-9 |
| R-DEP-5 | The review budget MUST be stated by the owner and MAY be changed only by the owner. Median review time MUST be measured from recorded reviews and MUST NOT be supplied by a seat. | T | Fixture: a seat's attempt to set its department's median is refused | R-AUT-10 |
| R-DEP-6 | A department SHOULD speak to people through one named voice of the business, labelled with the department, so people are not addressed by many seats at once. | A | Attested by the operator | §12 |
| R-DEP-7 | A change a department proposes to its own specification, prompts or tools MUST be handled under RFC-0026. | T | As RFC-0026 | RFC-0026 |

### Glossary

Add **Department**: "A named group of seats serving one business function, with one owner and a weekly review budget."

## Alternatives considered

- **Keep counting waiting items (R-AUT-9 only).** Set aside: a count does not see the size of what waits.
- **Let seats drop work past the cap.** Set aside: dropped work is invisible; held and summarized work can be picked up.
- **One accountable person per seat, no grouping.** Set aside: at a few dozen seats the role map stops being readable, and ownership collects on whoever is listed first.

## Effect on conformance

Adds R-DEP-1 to R-DEP-7. Level 2 gains R-DEP-1 to R-DEP-5. A business under the seat threshold is unaffected. An existing adopter groups its seats, names owners and states review budgets; seats in an ownerless group fall to Level 0 until it does.

## Effect on AI-SDLC parity

None. Departments are a business-side grouping and do not touch `spec/ai-sdlc-bridge.md`.

## Evidence

Field evidence from one adopter: one general seat filled nine roles with two people accountable for almost every decision, and review queues grew past what either could read. Cemri et al. (2025) for the failure groups.

**What would show this was a mistake.** If held output past the review limit is rarely picked up from the summary, the limit is too low or the summaries are not read; if owners routinely raise their budget to clear the hold, the budget is not a real constraint and R-DEP-4 should move to a count again.

## References

Bradner, S. (1997). *Key words for use in RFCs to indicate requirement levels* (RFC 2119). IETF. https://doi.org/10.17487/RFC2119

Cemri, M., Pan, M. Z., Yang, S., et al. (2025). *Why do multi-agent LLM systems fail?* arXiv:2503.13657. https://arxiv.org/abs/2503.13657

Leiba, B. (2017). *Ambiguity of uppercase vs lowercase in RFC 2119 key words* (RFC 8174). IETF. https://doi.org/10.17487/RFC8174
