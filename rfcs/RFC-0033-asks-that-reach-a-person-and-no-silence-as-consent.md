# RFC-0033: Asks that reach a person: an owner and a date on every ask, a weekly sweep, an attention budget, and no silence as consent

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-15
- **Affects:** spec/spec.md §5, §8.3, §10.2, §11.1, §12; spec/glossary.md (Ask, Attention budget); kit/schemas/register.schema.json, policy.schema.json; kit/core/week.py, gate.py, checks.py; conformance/requirements.json
- **Extends:** RFC-0025 R-ROL-12 and R-ROL-13 (the blocker sweep), R-AUT-9 (caps on waiting decisions), RFC-0028 (output load). Related: RFC-0030 R-DEP-8 (one review envelope per person), RFC-0031 R-REC-16

## Problem

The blocker sweep of RFC-0025 raises a blocker with the one person who can clear it. It can only do that for a blocker that has an owner. In field use the costly asks were the ones with no owner, no date, or both: a licence renewal that would have locked a business out of its own records over a holiday, written down in a planning document and owned by nobody; an access token due to expire with no reminder; decisions waiting in prose sections of long documents with no ticket. The sweep could not find them, because nothing marked them as asks.

A second failure ran the other way. To keep work moving, plans proposed that a decision would pass if nobody objected within a few days. For people who give the business a few hours a week, and over holidays, that turns silence into consent.

A third: each part of a system that wanted a person's attention capped itself, and nothing capped the total. A person declaring five hours a week was asked for more minutes than they had.

**Example.** A planning document says "the store licence lapses on 29 December; renew before then". No task holds it. The weekly reminders run only for items tied to the current priority list, and this one is not. The sweep finds nothing. The licence lapses on a public holiday.

## Proposal

MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119 and RFC 8174. Identifiers are provisional.

### Definitions

- **Ask.** Anything that needs a listed person to act, decide or answer, wherever it is written.
- **Attention budget.** The number of messages and minutes a person states the business may ask of them in a day and a week, on the days they work.

### Requirements

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-ASK-1 | Every ask MUST be held in a register the business names in its R-CTX-5 table, with one owner who is a listed person and a date, marked hard (an outside deadline) or soft. An ask found only in a document, a thread or a memory MUST be copied to the register with a link back. | T | `validate` fails a register entry of kind `ask` with no owner or no date | §10.2; `register.schema.json` |
| R-ASK-2 | Reminders MUST run on every dated ask, whether or not it is on the priority list. A hard date that falls inside a period the business has declared quiet MUST have its warnings moved before the period starts. | T | Fixture: a hard date on 29 December with a quiet period from 24 December warns on 23 December at the latest | §5; `week.py` |
| R-ASK-3 | Once a week, on a working day, an implementation MUST list for the business every ask with no owner, every ask with no date, and every ask that has waited on one person past a stated period (suggested seven days), each in one line. It MUST NOT assign an owner itself. | T | Fixture: an ownerless ask appears in the weekly list and is not given an owner | RFC-0025 R-ROL-12 |
| R-ASK-4 | No approval, decision, assignment of ownership or change to a governed file MUST be taken from silence, from the absence of objection, or from the passing of a period. A window that would close inside a declared quiet period MUST pause until it ends. | T | Fixture: a proposal with a three-day objection window and no replies is still open on day four; a window spanning a quiet period is extended by its length | §8.3, R-AUT-10 |
| R-ASK-5 | An ask sent to a person MUST be answerable where it arrives: it states the question, the recommended answer and one line of why, and links the exact record it concerns. | T | Fixture: an ask with no question line or no link is refused at the gate | §12 |
| R-ASK-6 | Each person MAY state an attention budget. The gate MUST hold any message past it to the person's next working day, apart from warnings about safety, money or something that cannot be undone, and MUST NOT send a person more than one message from one routine in one run. | T | Fixture: a sixth message on a day with a budget of five is held to the next working day; a warning about an expiring credential is sent | RFC-0028; `gate.py` |
| R-ASK-7 | For a person who has declared fewer than a stated number of hours a week (suggested eight), an implementation SHOULD offer a light seat: one weekly digest on the person's chosen day, asks only for their own domain and for decisions that need everyone, and a week that closes on a day that suits them. | A | Attested by the person | §11.1, §12 |

### Glossary

Add **Ask**: "Anything that needs a listed person to act, decide or answer. Every ask has one owner and a date."

## Alternatives considered

- **Leave it to the blocker sweep.** Set aside: the sweep raises blockers with their owner, and the asks that cost most had none.
- **Decide on silence after a period, to keep work moving.** Set aside: it binds people who were away, and over a holiday it binds everyone. Moving the warnings earlier and naming the waiting ask in the weekly list keeps work moving without it.
- **Cap each sender separately.** Set aside: the sum of separate caps was more than the person had.

## Effect on conformance

Adds R-ASK-1 to R-ASK-7. Level 1 gains R-ASK-1, R-ASK-3 and R-ASK-4. Level 2 gains R-ASK-2, R-ASK-5 and R-ASK-6. An existing adopter adds owners and dates to the asks it already keeps, and runs the weekly list.

## Effect on AI-SDLC parity

None required. A build ask (a pull request waiting on a reviewer) MAY be held in the same register.

## Evidence

Field evidence from one adopter, a six-founder firm whose people each work 5 to 20 hours a week. Of 145 open tasks, 139 had no assignee. Two expiries (a store licence and an access token) fell inside a holiday quiet period, written in documents and held by no task. Decisions waiting in three long documents had no ticket. Its planning drafts proposed decisions on silence after 48 working hours, which its founder struck; the rule it adopted is R-ASK-4. It then wrote the "no buried asks" rule and a Friday sweep, which are R-ASK-1 and R-ASK-3. The light seat (R-ASK-7) came from a review written from the seat of a founder giving five hours a week.

**What would show this was a mistake.** If the weekly list stays long week after week with no owners taken up, the list is noise and the register is the wrong home; if work waits on paused windows so long that outside deadlines are missed, R-ASK-4 needs a named deputy who can decide in the owner's place.

## References

Bradner, S. (1997). *Key words for use in RFCs to indicate requirement levels* (RFC 2119). IETF. https://doi.org/10.17487/RFC2119

Leiba, B. (2017). *Ambiguity of uppercase vs lowercase in RFC 2119 key words* (RFC 8174). IETF. https://doi.org/10.17487/RFC8174

Mark, G., González, V. M., & Harris, J. (2005). No task left behind? Examining the nature of fragmented work. *Proceedings of CHI 2005*, 321-330. https://doi.org/10.1145/1054972.1055017
