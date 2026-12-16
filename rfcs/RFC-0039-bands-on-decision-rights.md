# RFC-0039: Bands on decision rights

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-15
- **Affects:** spec/spec.md §6.5, §8.3, §9.1; spec/glossary.md (Band, Measure); kit/schemas/decision-rights.schema.json, record-form.json; kit/core/rights.py, gate.py, approvals.py; docs/guides/decision-rights.md; conformance/requirements.json and fixtures
- **Extends:** §6.5 (decision rights, R-DEC-1 to R-DEC-3), RFC-0037 (decision paths, R-DEC-4 to R-DEC-8). Related: R-AUT-4, R-AUT-7, R-ROL-4, RFC-0024 (decision records), RFC-0038 (profiles)

## Problem

A row of the decision rights names one kind of decision and exactly one listed person who decides it (R-DEC-1). No more than one row may cover a task category. The table therefore holds that a kind of decision has one decider whatever its size.

Organizations above a small size do not decide that way. They decide the same kind of decision at different levels according to its size. A manager approves spending up to one limit, a director up to the next, and the board approves anything above that. The arrangement is usually written down as a delegation of authority or a schedule of financial signing limits. It is ordinary in government and in any organization with more than two levels of management.

The table can express this today only by inventing one kind of decision, and one task category, for each level. Take an organization where the operations manager approves purchases up to 5,000, the finance director up to 50,000, and the board chair above that. Its table needs three rows and three categories, such as `purchase-small`, `purchase-medium` and `purchase-large`. Three faults follow.

- The limits appear nowhere as numbers. They are in the names of the categories and in a sentence under `about`, so `validate` cannot tell whether the three rows leave a gap between them or overlap.
- The seat that prepares the purchase must pick the category, and by picking it the seat picks who is asked. A request filed under the small category for a large purchase goes to the manager.
- The record shows which category was used. It does not show the amount that put the request there, so a later reader cannot check that the right person was asked.

## Proposal

MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119 and RFC 8174. Identifiers are provisional.

### Definitions

- **Measure.** The one stated quantity by which a kind of decision is sized: an amount of money, a count, a duration, or a class from an ordered list (for example a risk class).
- **Band.** A range of the measure, with the one listed person who decides a request whose value falls in it.
- **Highest band.** The band with no upper limit, or for a class measure the band that holds the last class in the order.
- **Authority source.** A reference to the written instrument from which a band's decider holds the authority: a bylaw, a policy, a resolution or a delegation instrument.

### Requirements

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-DEC-9 | A row of the decision rights MAY carry bands on exactly one stated measure. The measure MUST state its kind (amount, count, duration or class) and its unit, or for a class its ordered list of classes. Each band MUST name exactly one listed person who decides, and a seat or a role MUST NOT be named. The person the row itself names to decide MUST be the decider of the highest band. | T | `validate` fails a row with bands on two measures, a band decided by `seat:<id>`, and a row whose own decider differs from the highest band's | §6.5, R-DEC-1; `decision-rights.schema.json` |
| R-DEC-10 | The bands of a row MUST be ordered and MUST cover the whole range of the measure with no gap and no overlap. Each band except the highest MUST state its upper limit, the limit is included in the band, each limit MUST be greater than the one before, and the highest band MUST state no upper limit. For a class measure, every class in the list MUST fall in exactly one band and the bands MUST follow the order of the list. An implementation MUST report a row that breaks any of these. | T | `validate` fails bands whose limits are not increasing, a row whose last band has a limit, a class left in no band, and a class named in two | §6.5; `rights.py` |
| R-DEC-11 | Exactly one band MUST apply to a request. A request that states no value for the measure, a value in another unit, a value that cannot be read, or a class that is not in the list MUST be routed to the highest band. | T | Fixture: with limits of 5,000 and 50,000, a request for 5,000 goes to the first band and one for 5,000.01 to the second; a request with no amount, and one stated in another currency, go to the highest | §6.5, R-AUT-4 |
| R-DEC-12 | Where a banded row names a task category, a seat's request in that category that goes to a person MUST go to the decider of the band that applies. A band MAY name people who must agree in addition to those the row names, and R-DEC-2 applies to all of them. The record of the request MUST keep the measure, the unit, the value as stated, the band that applied, and the version of the table in force. These MUST survive an erasure of the request's text, as fields a decision is computed from (R-REC-7). | T | Fixture: the gate entry for a banded request names the band and the value; after the text is erased both remain and the record verifies | §6.5, R-DEC-2, §9.1; `record-form.json` |
| R-DEC-13 | The person asked MUST be shown the value and the band with the request. That person MAY move the request to a higher band, and the move MUST be recorded with both bands. Nobody MAY move a request to a lower band. A request whose value changes after it was routed is a new request and MUST be routed again, and an approval given for the earlier value MUST NOT release it. | T | Fixture: a move to a lower band is refused; an approved request edited from 4,000 to 9,000 is not released and is routed to the second band | §8.3, R-AUT-7, R-AUT-8 |
| R-DEC-14 | A band MAY state its authority source as a reference: the title of the instrument, the clause, and the date from which it is in force. The reference is not the text of the instrument. Where one is stated, an implementation MUST show it to the person asked and MUST keep it with the record of the decision. An implementation MUST NOT present the reference as verified. | T | Fixture: a decision made in a band with a stated source carries the reference in its entry; a band with a source that has no title fails `validate` | §6.5; RFC-0024 |
| R-DEC-15 | For a measure that is an amount or a count, an implementation SHOULD report when the values of one seat's requests under one row, within a stated period (suggested 30 days), sum past the upper limit of the band each was routed by. The report goes to the decider of the next band. It is a report for a person to judge, and it MUST NOT by itself refuse a request or count against a seat. | T | Fixture: three requests of 2,000 in one week against a 5,000 limit produce one report to the second band's decider, and none of the three is refused | §6.5; `rights.py` |

A row with no bands is read as before. The rule that no more than one row may cover a task category is unchanged, and bands are what make it workable for a decision that is sized.

### What bands do not change

Bands say which person is asked. They do not change whether a person is asked. A seat still acts alone only where its level and the stakes allow (§8), and no band may name a seat. The list of what no level permits, which includes approving a payment and making a commitment on behalf of the business, is untouched: in those kinds of decision every band names a person, and the lowest band is the smallest decision that a person makes.

The value comes with the request. R-ROL-4 has the implementation take reach, reversibility, coverage and stakes from the action catalogue and refuse them from the seat, because a seat that states its own stakes can lower them. The value of a measure cannot come from the catalogue, since it differs with each request. Three provisions answer the same risk. The person asked sees the value with the exact content they approve (R-DEC-13, R-AUT-7). A missing or unreadable value goes to the highest band (R-DEC-11). Requests that together pass a limit are reported (R-DEC-15). Where a business can read the value from a system of record, it SHOULD do so and SHOULD NOT take it from the seat. RFC-0002 covers figures from systems of record.

The bands are part of the governed file. A change to a limit or to a band's decider takes effect only as approved (R-DEC-3), and the record of each decision names the version of the table it was routed under.

### How bands fit with decision paths

RFC-0037 adds decision paths. A path says how a decision is made: by an approved rule, by a seat at its earned level, by a seat proposing and a person confirming, by the row's decider, by a vote, or in a meeting. A band says who decides at a given size. The two answer different questions, and both are recorded for one decision.

- **The order of questions comes first.** R-DEC-4 asks first whether a decision is one-way or carries a hard stake, which includes money past a stated limit, and sends such a decision to a person. Bands apply after that question. They choose the person.
- **Where a path ends on the row's decider,** the decider for a banded row is the decider of the band that applies.
- **Where a path is a vote or a meeting,** the band's decider is the person who answers for the outcome, and the people who vote or meet are those the row and the band name.
- **Where a path is a rule,** R-DEC-6 gives the rule an owner, the row's decider. If both proposals are accepted, R-DEC-6 gains one sentence: for a banded row the owner is the decider of the highest band that the rule's facts can reach, and a rule does not decide a request in a band above its owner's.
- **Moves go one way in both.** R-DEC-5 lets a listed person move a decision to a slower path. R-DEC-13 lets the person asked move a request to a higher band. Neither allows the reverse.
- **One word, one meaning.** A band is a range of a row's measure with a decider. RFC-0037 used the word in R-DEC-6 for the range of a fact within which a rule holds. That text now says "range", so the glossary carries one meaning.

The entry required by R-DEC-5 states the path. The same entry carries the value and the band under R-DEC-12.

### Schema

A row gains one optional member. The example is illustrative.

```json
{
  "id": "purchases",
  "about": "Buying goods or services from a supplier",
  "category": "purchase-approval",
  "proposes": ["seat:procurement"],
  "decides": "Board Chair",
  "bands": {
    "measure": {"id": "amount", "kind": "amount", "unit": "CAD"},
    "steps": [
      {"up_to": 5000, "decides": "Operations Manager"},
      {"up_to": 50000, "decides": "Finance Director", "must_agree": ["Operations Manager"]},
      {
        "decides": "Board Chair",
        "authority": {"title": "Delegation of financial authority", "clause": "4.2", "in_force_from": "2026-01-01"}
      }
    ]
  }
}
```

A class measure lists its classes in order, `"classes": ["low", "moderate", "high"]`, and each step names the last class it holds in place of a number. The names in the example stand for listed people.

### Glossary

Add **Band**: "A range of one stated measure on a row of the decision rights, with the one listed person who decides a request whose value falls in it."

Add **Measure**: "The one quantity by which a kind of decision is sized: an amount, a count, a duration or an ordered class."

## Alternatives considered

- **Make no change, and keep one kind of decision per band.** Set aside for the three faults in the Problem section: the limits are not data, the seat chooses the decider by choosing the category, and the record does not hold the value.
- **Allow several rows to cover one task category, each with a condition.** Set aside: it removes the rule in R-DEC-1 that makes the table checkable. Conditions written freely on separate rows can overlap or leave gaps that no validator can find in general. Ordered limits on one measure can be checked completely.
- **Bands on more than one measure at once (amount and risk together).** Set aside for now: the ranges become a grid, and coverage without gap or overlap is harder to state and to read. A business that needs both can define a class measure whose classes combine them. This can be revisited with field evidence.
- **Send a request with no stated value to the lowest band.** Set aside: it rewards leaving the value out. R-AUT-4 already reads anything unstated as its most cautious value.
- **Let a decider send a request down to a lower band.** Set aside: a limit that can be bypassed downward by one person is not a limit. Delegation in the other direction is made by changing the table, which is approved and recorded.
- **Refuse requests that together pass a limit.** Set aside: several small purchases from one supplier are often legitimate. A report to the next decider keeps the judgment with a person.
- **Hold the text of the authority instrument in the table.** Set aside: the instrument belongs to the organization's own records. A reference is enough to find it, and the table stays small.
- **Leave bands to a module.** Set aside: R-EXT-2 lets a module make the gate more cautious, and choosing a different decider is neither more nor less cautious in general. Routing by decision rights is core (R-DEC-2), so its extension belongs in the core.

## Effect on conformance

Adds R-DEC-9 to R-DEC-15, all tested. R-DEC-15 is a SHOULD, because the period and the sum it reports on have not been tried in use. They apply only where a row carries bands, which `conformance/requirements.json` would state as a condition an implementation can check. A business with no decision rights, or with no banded row, is unaffected.

An implementation at Full gains the tests and new fixtures under `conformance/fixtures/` for valid and invalid banded rows. The schema change is additive: every table valid today stays valid. A table with bands is not valid under the present schema, which allows no further members on a row, so an implementation that predates this change rejects it and does not misroute it.

R-DEC-12 asks the record to keep new fields through an erasure. The lists of a record form do not change once the form is released (§15), and the current form keeps none of these names. This proposal therefore takes a new form of the record, which adds `measure`, `unit`, `value`, `band` and `table_version` to the names kept. Entries written under an earlier form are read and verified as before.

An adopter that has split one decision into several categories to imitate bands MAY merge them into one banded row. A seat's levels and evidence are held per task category (§8.1), so a merge needs a stated mapping of the old categories to the new one, approved by the decider. This proposal does not define that mapping.

## Effect on AI-SDLC parity

None required. Decision rights are a business-side table and `spec/ai-sdlc-bridge.md` does not carry them. Where a priority item crosses to engineering under R-INT-3 after a banded decision, the value and the band travel in the decision record and need no new field in the bridge.

## Evidence

This proposal comes from design. No adopter of this specification has yet run banded decision rights, and nothing here is measured. The reference adopter behind RFC-0037 is a small founding team in which one or two people decide nearly everything, so it gives no evidence for or against bands.

The practice the proposal models is long established outside this specification. Organizations with several levels of management write financial signing limits and delegations of authority, and public bodies commonly hold them as formal instruments. The decision rights guide already notes that corporate governance practice reserves stated matters to a board and delegates the rest within limits. That is the reason for R-DEC-14: the limit usually has a written source, and a reader of the record will want to find it.

The design choices that carry risk are the single measure (R-DEC-9), the source of the value (R-DEC-11, R-DEC-13) and the report on sums (R-DEC-15). Each is stated so that field use can test it.

**What would show this was a mistake.** If adopters with banded rows still invent extra categories, one measure is too few. If a large share of requests arrive with no value and go to the highest band, the top decider carries the load that bands were meant to spread, and the value must come from a system of record before bands are useful. If deciders routinely move requests up, the limits are set too high for the people named. If the reports under R-DEC-15 are frequent and never acted on, the period or the rule is wrong and it should be dropped or narrowed. If no adopter larger than a founding team takes up bands, the need was assumed and the proposal should wait for one that asks.

## References

Bradner, S. (1997). *Key words for use in RFCs to indicate requirement levels* (RFC 2119). IETF. https://doi.org/10.17487/RFC2119

Leiba, B. (2017). *Ambiguity of uppercase vs lowercase in RFC 2119 key words* (RFC 8174). IETF. https://doi.org/10.17487/RFC8174
