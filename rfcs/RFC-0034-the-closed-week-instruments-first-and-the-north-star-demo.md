# RFC-0034: The closed week as the forcing step, instruments before learning loops, and a demo of the north star each cycle

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-15
- **Affects:** spec/spec.md §4, §5, §10.3, §11, §11.1; kit/core/week.py, learning.py, checks.py; kit/schemas/compass.schema.json, experiments.schema.json; conformance/requirements.json
- **Extends:** R-RHY-1 to R-RHY-4 (the week), §10.3 (lessons), RFC-0019 (vitals). Related: RFC-0026 (the feedback loop), RFC-0012 (field evidence)

## Problem

The kit already has the week: a person closes it with a retro and a carry forward (R-RHY-1 to R-RHY-4). Three gaps showed in field use.

First, a week can stay open forever. Nothing happens when nobody closes it, so lessons, carry forward and the monthly check (R-RHY-4) have nothing to read. One adopter specified a weekly close in several documents and closed no week through the kit in five weeks.

Second, learning loops were designed before the records they read existed. One adopter designed eleven loops (thumbs into rules, evaluations, retros, decision grading, review learning and others). Only one had a record behind it. The rest would have run on nothing and reported nothing, which looks the same as working.

Third, plans were judged on whether their parts were built, not on whether the business could see the outcome it was built for. Months of parts did not add up to one visible run of the thing the owners wanted.

## Proposal

MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119 and RFC 8174. Identifiers are provisional.

### Definitions

- **Instrument.** A record that a loop or a measure reads: a golden set, a trace, a log of misses, a cost record, an outcome per delivered item.
- **North star.** One sentence in the Compass (§4) describing what the business would see if its plan worked, written so a person can tell from a demonstration whether it happened.

### Requirements

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-RHY-5 | A week not closed by a stated day after it ends (suggested the second working day of the next week) MUST be reported to its accountable person once, as one line, and MUST be shown as unclosed in the roll-up. It MUST NOT be closed by a seat or by default. | T | Fixture: an unclosed week is reported once on the second working day and stays open | §11.1; `week.py` |
| R-RHY-6 | Work SHOULD count as done in a roll-up only once it appears in a closed week. | A | Attested in the weekly review | §11.1 |
| R-LRN-11 | Each learning loop and each measure MUST name the instrument it reads. A loop whose instrument holds no data for a stated period (suggested two weeks) MUST be reported as idle and MUST NOT report results. | T | `validate` fails a loop with no named instrument; a fixture loop over an empty instrument reports idle, not zero | §10.3; `checks.py` |
| R-LRN-12 | A business SHOULD build or switch on the instrument for a loop before the loop itself, and SHOULD record when each instrument first held data. | A | Attested by the accountable person | §10.3 |
| R-CMP-6 | The Compass MAY state a north star. Where it does, each planning cycle (suggested every two weeks) SHOULD end with a demonstration of one end-to-end run toward it on real records, inside the gate's rules, and the record SHOULD keep what was shown, what failed and who watched. | A | Attested; the record entry type `demo` carries the fields | §4; `record-types.json` |
| R-CMP-7 | A demonstration MUST NOT send anything outside the business that the gate would otherwise hold, and MUST say which steps used fixtures. | T | Fixture: a demo entry with no list of fixture steps fails `validate` | §8.2 |

## Alternatives considered

- **Close the week automatically at a set time.** Set aside: a week closed by default carries no retro, and the value of the close is a person reading their week.
- **Build loops and instruments together.** Set aside: in field use the loops were built and the instruments were not, and the loops reported quiet weeks that were really empty ones.
- **Judge plans by parts delivered.** Kept as a secondary measure. A demonstration shows whether the parts meet.

## Effect on conformance

Adds R-RHY-5, R-RHY-6, R-LRN-11, R-LRN-12, R-CMP-6 and R-CMP-7. Level 1 gains R-RHY-5 and R-LRN-11. The rest are attested or Level 2. An existing adopter names the instrument behind each loop it runs.

## Effect on AI-SDLC parity

None. A build pipeline's own measures already name their sources.

## Evidence

Field evidence from one adopter, practice and design. Its own synthesis found that most of what it needed was built and not switched on, and that "instruments come before levers": five instruments that each take a day or less (a golden set of questions, a trace per turn, a log of misses, cost records, the share of work on the earning path) were missing behind eleven designed loops. Its weekly close was specified and never run through the kit's `week.py`. Its owner set a north star ("the system is already finding revenue and tasking agents to set it up, with people steering by judgment") and asked that each sprint end by showing the first visible run of it, inside the send and approval rules.

**What would show this was a mistake.** If unclosed-week reports are ignored for a month at a time, the report is noise and the close belongs on a different day or cadence; if demonstrations become staged runs on fixtures, R-CMP-7's fixture list will show it, and the requirement should be dropped.

## References

Bradner, S. (1997). *Key words for use in RFCs to indicate requirement levels* (RFC 2119). IETF. https://doi.org/10.17487/RFC2119

Leiba, B. (2017). *Ambiguity of uppercase vs lowercase in RFC 2119 key words* (RFC 8174). IETF. https://doi.org/10.17487/RFC8174
