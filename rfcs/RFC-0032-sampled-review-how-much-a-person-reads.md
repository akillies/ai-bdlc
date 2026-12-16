# RFC-0032: Sampled review: how much of a seat's output a person reads

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-15
- **Affects:** spec/spec.md §7, §8.3, §8.4, §8.5; spec/glossary.md (Review rate); kit/schemas/policy.schema.json; kit/core/levels.py, gate.py, stats.py; conformance/requirements.json
- **Extends:** §8 (autonomy levels), R-AUT-11 and R-AUT-12 (promotion), RFC-0030 R-DEP-4 (output held to the review budget). Related: RFC-0004 (cases from live corrections), RFC-0021 R-AUT-20 (counted units)

## Problem

The levels of §8 say what a seat may do on its own. They do not say how much of what it produces a person must read. In practice those are two questions. A seat at Level 1 that drafts weekly status notes may have had 40 drafts in a row accepted unchanged, and its owner still reads every one, because nothing allows reading fewer. Review time is the scarcest thing in a small business (RFC-0030), and it is spent evenly on work that has earned trust and work that has not.

Businesses then invent their own ladders. One adopter found several ladders across its documents: the framework's levels, several promotion counts and a separate ladder for sampled review. Promotions read different thresholds depending on which document a builder opened.

**Example.** A seat drafts meeting summaries. Its owner has accepted 39 of the last 40 without an edit. Under the current specification the owner must still read every summary. Under this proposal the kind of output moves down a rung: the owner reads one in five, chosen by the implementation, and later one in twenty if the evidence holds. Every summary still passes the gate's checks before it is sent.

## Proposal

MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119 and RFC 8174. Identifiers are provisional.

### Definitions

- **Review rate.** The share of a kind of output that a person reads before or after it is used.
- **Rung.** A stated review rate: `all` (every item), `sampled` (a stated share, suggested one in five), and `spot` (a stated smaller share, suggested one in twenty).

### Requirements

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-REV-1 | Each task category MUST state its review rung, separately from its autonomy level. A change to one MUST NOT change the other. A new category starts at `all`. | T | Fixture: promoting a category's level leaves its rung unchanged | §8 |
| R-REV-2 | A category MAY move down one rung only when the lower bound of the acceptance rate over its recent reviewed units clears a stated bound (suggested Wilson lower bound 0.85 at 95 percent confidence over at least 40 units), counted under R-AUT-20, and a listed person approves the move. | T | Fixture: 39 of 40 accepted (lower bound about 0.87) allows the move with approval; 34 of 40 does not | §8.4; `stats.py` |
| R-REV-3 | The items a person reads at a sampled rung MUST be drawn by the implementation at random, and a seat MUST NOT choose or influence which of its items are read. | T | Fixture: a seat's request to mark an item as sampled is refused | §8.2 |
| R-REV-4 | A rejection or an edit with a reason on a sampled item MUST move the category back to `all` at once, and the move MUST be recorded. Any person may move a category to `all` at any time; only a listed person approving under R-REV-2 may move it down. | T | Fixture: one rejected sample returns the category to `all` | §8.5 |
| R-REV-5 | Items not read MUST still pass every check the gate applies, and MUST be marked as not reviewed wherever a person sees them. | T | Fixture: an unread sampled item without its mark is refused at delivery | §8.2 |
| R-REV-6 | Actions that §8.1 says always need approval MUST stay at `all`, whatever the evidence. | T | Fixture: a move of an always-approve category to `sampled` is refused | §8.1 |
| R-REV-7 | An implementation SHOULD report, per category, the review minutes each rung saves against reading everything, inside the owner's review budget (RFC-0030). | A | Attested by the owner | §11 |

### Glossary

Add **Review rate**: "How much of a kind of output a person reads. It is set per category, by rung, and is separate from the category's autonomy level."

## Alternatives considered

- **Fold the review rate into the autonomy levels.** Set aside: a seat can earn the right to send a routine note on its own (a level) long before anyone should stop reading what it writes, and the reverse also happens.
- **Let owners skim as they see fit.** Set aside: unrecorded skimming is invisible, and a seat cannot tell which items were read, so nothing is learned from the reads.
- **Sample by recency or by size.** Set aside: a seat that can predict which items are read can behave differently on them.

## Effect on conformance

Adds R-REV-1 to R-REV-7. Level 1 gains R-REV-1, R-REV-5 and R-REV-6. Level 2 gains R-REV-2 to R-REV-4. An existing adopter states `all` for every category and changes nothing else until evidence allows a move.

## Effect on AI-SDLC parity

AI-SDLC's review of code changes has its own policy. This RFC does not touch `spec/ai-sdlc-bridge.md`. A matching proposal for sampled review of low-risk build changes is offered to AI-SDLC separately.

## Evidence

Field evidence from a reference adopter (a small, part-time founding team), designed and not yet measured: several competing ladders across its own documents, and review queues that summed past the time its people had. Its design reads every item at first, one in five next and one in twenty at the lowest rung, moving a rung on evidence such as 39 of 40 accepted (Wilson lower bound about 0.87). At one in twenty, an item that took about three minutes to review costs about 0.15 minutes on average. The Wilson interval is the one §8.4 already uses.

**What would show this was a mistake.** If sampled categories show more corrections after use than categories at `all`, at a comparable level, the bound in R-REV-2 is too low or sampling misses the failures that matter, and the rung should be withdrawn.

## References

Bradner, S. (1997). *Key words for use in RFCs to indicate requirement levels* (RFC 2119). IETF. https://doi.org/10.17487/RFC2119

Leiba, B. (2017). *Ambiguity of uppercase vs lowercase in RFC 2119 key words* (RFC 8174). IETF. https://doi.org/10.17487/RFC8174

Wilson, E. B. (1927). Probable inference, the law of succession, and statistical inference. *Journal of the American Statistical Association*, 22(158), 209-212. https://doi.org/10.1080/01621459.1927.10502953
