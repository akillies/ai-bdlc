# RFC-0036: Evidence from running the framework on yourself, and learnings that flow back

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-15
- **Affects:** spec/spec.md §9.3, §14.2; .github/CONTRIBUTING.md; rfcs/README.md; kit/core/adoption.py; kit/schemas/record-types.json
- **Extends:** RFC-0012 (field evidence and dated claims), RFC-0026 R-INT-5 and R-INT-6 (proposals from real use, split into a generic and an adopter form)

## Problem

RFC-0012 asks participating businesses to publish quarterly figures. It does not say what an adopter records from the day it starts, so the "before" in a before-and-after is usually lost by the time anyone asks. RFC-0026 lets a seat draft improvements to the framework from real use. It does not say how an adopter's people, rather than its seats, send what they learn, or how the framework tells an adopter what happened to it.

One adopter that wanted to show others what adopting the framework had changed found it could not: it had not kept its starting numbers, and its improvements to the framework sat in its own documents, where nobody else could use them.

## Proposal

MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119 and RFC 8174. Identifiers are provisional.

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-EVD-1 | A business SHOULD record a baseline when it adopts: a dated set of figures it already has (for example hours people put in, work delivered per week, share of work reviewed, time to a first answer, revenue per person-hour), each with its source. | A | Attested; the record entry type `baseline` carries the figures and sources | §9.3; RFC-0012 |
| R-EVD-2 | The same figures SHOULD be re-read on a stated cadence (suggested monthly) from the same sources, so a change can be shown against the baseline. A figure that changes its source MUST say so. | A | Attested | §9.3 |
| R-EVD-3 | Evidence MUST stay inside the business until a listed person decides to publish it. Published evidence MUST follow R-INT-6: no client names, no personal data, no internal agent names. | T | Fixture: an export of evidence marked unpublished is refused | R-INT-6 |
| R-EVD-4 | Where an adopter's practice goes past the specification, the adopter SHOULD file it upstream as an issue labelled `evidence` or as an RFC, in the generic form of R-INT-6, naming what it does, why, the evidence so far and what would show it wrong. | A | Attested; see CONTRIBUTING | R-INT-5 |

## Alternatives considered

- **Leave evidence to the quarterly report of RFC-0012.** Set aside: without a baseline at adoption, the quarterly figures show a level and never a change.
- **Let seats file upstream.** Set aside, as RFC-0026 already does: a person files.

## Effect on conformance

Adds R-EVD-1 to R-EVD-4. Only R-EVD-3 is tested, at Level 1. The rest are attested.

## Effect on AI-SDLC parity

None. The same practice is offered to AI-SDLC separately for build evidence.

## Evidence

Field evidence from a reference adopter (a small, part-time founding team) that runs its own business and build on this framework and on AI-SDLC. It decided to run its own work on both, and to treat its own before-and-after as its main evidence, published only when its people agree. In one review it found several places where its practice had gone past the framework, which became RFC-0029 to RFC-0035 and RFC-0037.

**What would show this was a mistake.** If adopters record baselines and never re-read them, R-EVD-2 should become a check the kit runs.

## References

Bradner, S. (1997). *Key words for use in RFCs to indicate requirement levels* (RFC 2119). IETF. https://doi.org/10.17487/RFC2119
