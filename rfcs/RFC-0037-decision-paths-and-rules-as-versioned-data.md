# RFC-0037: Decision paths, a routing order, rules held as versioned data, and one stamp on every record

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-15
- **Affects:** spec/spec.md §6.5, §8, §9.1, §10.3; spec/glossary.md (Decision path, Rule); kit/schemas/decision-rights.schema.json, record-types.json; kit/core/rights.py, gate.py, record.py; conformance/requirements.json
- **Extends:** §6.5 (decision rights, R-DEC-1 to R-DEC-3), RFC-0024 (decision records), RFC-0031 R-REC-21 (copies carry their source). Related: RFC-0032 (sampled review), RFC-0026 (the feedback loop)

## Problem

The decision rights (§6.5) say who decides each kind of decision. They do not say how a decision reaches that person, or when no person needs to be asked at all. In field use every decision went to a person, so the same one or two people answered nearly all of them. The fix most businesses reach for, "let the agent decide routine things", has no stated order, so a one-way or outward decision can be treated as routine.

Businesses also keep standing rules in prose ("flag any deal below the floor"), and nothing records which rule decided what, at which version, or when people keep overriding it.

And the record of who did what depends on each writer filling the fields. One adopter found its own people spelled many different ways across its decision events.

## Proposal

MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119 and RFC 8174. Identifiers are provisional.

### Definitions

- **Decision path.** How a decision is made: by an approved rule, by a seat at its earned level, by a seat proposing and a person confirming, by the row's decider, by a vote of listed people, or in a meeting of them.
- **Rule.** A short standing decision a person approved, held as data with a version, run in code where it can be.

### Requirements

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-DEC-4 | A business that states decision rights SHOULD route each decision by a fixed order of questions held as data, and the first question that applies MUST be whether the decision is one-way or carries a hard stake (money past a stated limit, safety, law or privacy, anything sent outside the business, deleting data, or loosening a limit). Such a decision MUST go to a person. | T for the order | Fixture: an outward send covered by an active rule is routed to a person, not to the rule | §6.5, §8 |
| R-DEC-5 | Every decision record MUST state the path it was routed to and the path it ended on. Any listed person MAY move a decision to a slower path, and the move MUST be recorded. | T | Fixture: a decision with no `path` fails `validate`; a person's move up is kept with both paths | §9.1; RFC-0024 |
| R-DEC-6 | A rule MUST be held as data with an id, a version, the facts it reads and their range, its verdict, its owner (the row's decider), the decisions it came from, a status (proposed, shadow, active, retired) and a review date. A decision made by a rule MUST cite the rule id and version. | T | `validate` fails a rule missing a field; a decision citing no rule version is refused | §10.3 |
| R-DEC-7 | A rule MUST NOT become active without a recorded replay against past decisions and a shadow period with its agreement rate. A rule MUST NOT act outside the business, move money or loosen a limit; it MAY hold, flag and tighten. | T | Fixture: activating a rule with no shadow result is refused; a rule whose verdict is a send is refused | §8.2 |
| R-DEC-8 | A rule that people override a stated number of times in a stated period (suggested twice in 30 days), or whose check fires, MUST be proposed for retirement. Retiring is a superseding entry with a reason. | T | Fixture: a second override in 30 days opens a retirement proposal for the owner | RFC-0031 R-REC-19 |
| R-REC-22 | The fields that say who or what made a record (the actor, on whose behalf, when, the run and its cost where a model was used, the job, and the ids it rests on) MUST be filled by the implementation at the point of writing and MUST NOT be typed by the writer. An id the record rests on that does not resolve MUST be refused at the time of writing. | T | Fixture: a write naming its actor by hand stores the authenticated actor instead and keeps the typed name as an alias | §9.1; RFC-0031 R-REC-21 |

## Alternatives considered

- **Send every decision to its row's decider.** Set aside: it is what put the same few people on the critical path.
- **Let a seat decide whatever its level allows, with no order.** Set aside: level says what a seat has earned in a kind of task, not whether this decision is one-way.
- **Keep rules in prose guidance.** Set aside: nobody can tell which rule decided what, or retire one that stopped holding.

## Effect on conformance

Adds R-DEC-4 to R-DEC-8 and R-REC-22. Level 1 gains R-DEC-5 and R-REC-22. Level 2 gains R-DEC-4 and R-DEC-6 to R-DEC-8. A business with no decision rights is unaffected except for R-REC-22.

## Effect on AI-SDLC parity

The record stamp of R-REC-22 SHOULD use the same fields as AI-SDLC's usage records, so a job that crosses into build work joins one record shape. No matching proposal is needed for the business side to adopt this.

## Evidence

Field evidence from a reference adopter (a small, part-time founding team), design built on running practice. Its decision events lived in several unconnected places, with the same people spelled many ways, and nearly every decision went to the same one or two people. Its design routes decisions through a few paths in a fixed order of questions (one-way or hard stake first), and estimates that most decisions would end on the fast paths, with less of a person's time per decision than today. Its rules come from its people's own rulings and from corrections that repeat ("twice makes a rule"). These are estimates from the design, not yet measured. The ordering of questions follows fast-and-frugal trees (Gigerenzer and colleagues).

**What would show this was a mistake.** If people move many decisions to slower paths, the order sends too much to the fast ones; if rules are overridden faster than they are retired, R-DEC-7's shadow period is too short.

## References

Bradner, S. (1997). *Key words for use in RFCs to indicate requirement levels* (RFC 2119). IETF. https://doi.org/10.17487/RFC2119

Gigerenzer, G., Reb, J., & Luan, S. (2022). Smart heuristics for individuals, teams, and organizations. *Annual Review of Organizational Psychology and Organizational Behavior*, 9, 171-198. https://doi.org/10.1146/annurev-orgpsych-012420-090506

Leiba, B. (2017). *Ambiguity of uppercase vs lowercase in RFC 2119 key words* (RFC 8174). IETF. https://doi.org/10.17487/RFC8174
