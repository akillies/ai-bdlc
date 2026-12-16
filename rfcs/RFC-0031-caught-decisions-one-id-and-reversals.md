# RFC-0031: Decisions caught in conversation, one id across homes, and reversals that reach what depends on them

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-15
- **Affects:** spec/spec.md §9.1, §10.2; kit/schemas/record-types.json; kit/core/record.py, checks.py; conformance/requirements.json
- **Extends:** RFC-0024 (decision records), RFC-0027 R-FUN-2 (canonical ids and aliases), RFC-0023 R-LRN-5 (dependants of a superseded item)

## Problem

RFC-0024 fixes what a decision record holds. It assumes decisions are opened on purpose, in one place. In field use most decisions are not. They are made in a chat thread, a meeting, a code review or a vote, and a seat or a person catches them afterwards. One adopter found its decisions in several places that were not joined: rulings in its knowledge store, a decision catalogue, records a chat seat had caught, commitments marked by a reaction, and votes. Most recent rulings had no catalogue id. A decision its people had overturned still read as standing, because nothing recorded the reversal against the original.

Three things are missing: a rule for decisions a seat infers from conversation, one id that every home uses, and a reversal that reaches the work resting on the reversed decision.

## Proposal

MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119 and RFC 8174. Identifiers are provisional.

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-REC-16 | A decision caught from conversation by a seat MUST be recorded as `inferred`, with the words it was caught from and their locator, and MUST NOT count as answered until the decider named in the decision rights (§6.5) confirms it. The confirmation MUST come from the decider in a channel the business has listed as verified for approvals (R-RES-3); a decision spoken in a meeting recording or sent from an unverified channel stays `inferred` until then. An inferred decision MUST NOT become confirmed by the passing of time or because nobody objected. A seat MAY summarize the evidence for a decision and MUST NOT rule on it. | T | Fixture: work gated on an inferred decision is held; after confirmation in a verified channel it proceeds; a decision with no answer after a month is still `inferred` | §9.1, R-REC-11 |
| R-REC-17 | Every decision MUST have one canonical id in the RFC-0016 form, whatever home caught it. Ids given by other homes MUST be recorded as aliases under R-FUN-2, and any alias MUST resolve to the one decision. | T | Fixture: the same decision caught in two homes resolves to one id | RFC-0016 §1; RFC-0027 R-FUN-2 |
| R-REC-18 | A decision MUST state whether it is reversible, and, where it is, what reversing it would cost. | T | Entry-type schema rejects a decision with no `reversible` field | RFC-0024 R-REC-10 |
| R-REC-19 | A reversal MUST be a new decision that supersedes the first, or a withdrawal entry; the first MUST stay readable. Every item, task or decision that cites the reversed decision MUST be reported for review, one question per owner. | T | Fixture: superseding a decision lists each dependant and opens one question for each owner | §10.2; RFC-0023 R-LRN-5 |
| R-REC-20 | Where a business keeps decisions in more than one home, it MUST name one of them, in its R-CTX-5 table, as the system of record for decisions. The others MUST be generated exports of it or intake points that write to it. | T | `validate` fails a boundaries file that names two systems of record for decisions | RFC-0027 R-FUN-1 |
| R-REC-21 | A decision, figure or item copied from one home or system into another MUST carry its canonical id, the home it came from and when it was read. A copy without them MUST be shown as unsourced, and MUST NOT be used as the evidence for another decision. | T | Fixture: a decision record citing an evidence line with no source home or read time fails `validate` | RFC-0002; RFC-0024 |

## Alternatives considered

- **Forbid catching decisions from conversation.** Set aside: people decide in conversation, and the alternative is losing the decision.
- **Confirm a caught decision when nobody objects within a period.** Set aside: silence is not a decision, and a period that lands in a holiday confirms decisions nobody read. The falsifier below sends a late question to the decider's deputy instead.
- **Treat a caught decision as answered.** Set aside: a seat's reading of a thread is not the person's decision (R-AUT-10, RFC-0024 R-REC-15).
- **Leave reversal to free text.** Set aside: the reversed decision keeps reading as standing, which is the field failure this answers.

## Effect on conformance

Adds R-REC-16 to R-REC-21. Level 1 gains R-REC-16 and R-REC-18. Level 2 gains R-REC-17, R-REC-19, R-REC-20 and R-REC-21. An existing adopter maps its decision homes to one system of record and records aliases for existing ids; decisions without a reversibility field are read as irreversible until stated.

## Effect on AI-SDLC parity

AI-SDLC keeps its own decision catalogue for build decisions. Under R-REC-17 a business running both records catalogue ids as aliases. The bridge's rule that cross-framework conflicts are written to the business record (bridge §4) is unchanged.

## Evidence

Field evidence from a reference adopter (a small, part-time founding team): decisions lived in several unconnected places, most recent rulings had no catalogue id, and there was and an overturned decision with no recorded supersede. The same adopter first planned to write each decision to two homes at once, which R-REC-20 refuses unless one is declared an export; and a ruling captured from a voice recording would have bound as if written, which the verified-channel rule in R-REC-16 stops. Copies of rulings and figures between its homes lost their source, which is the reason for R-REC-21.

**What would show this was a mistake.** If confirmation of inferred decisions lags so far that held work piles up, R-REC-16 needs a time limit after which the question goes to the decider's deputy. If reversal questions are routinely dismissed unread, the dependant report is too broad and should list only work not yet delivered.

## References

Bradner, S. (1997). *Key words for use in RFCs to indicate requirement levels* (RFC 2119). IETF. https://doi.org/10.17487/RFC2119

Leiba, B. (2017). *Ambiguity of uppercase vs lowercase in RFC 2119 key words* (RFC 8174). IETF. https://doi.org/10.17487/RFC8174

Nygard, M. (2011). *Documenting architecture decisions*. https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions
