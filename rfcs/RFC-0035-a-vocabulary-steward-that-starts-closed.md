# RFC-0035: A vocabulary steward that starts with a closed list and grows on measured misfits

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-15
- **Affects:** spec/spec.md §3, §9.1, §10; spec/glossary.md (Misfit, Steward); kit/schemas/record-types.json, policy.schema.json; kit/core/checks.py, record.py; conformance/requirements.json
- **Extends:** RFC-0018 (an ontology that adapts), RFC-0023 (knowledge items, who may write them). Related: RFC-0026 (seats proposing changes), RFC-0016 (data model hygiene)

## Problem

RFC-0018 says how an ontology grows from evidence: drift reports, proposals, four recorded decisions and versions. It does not say where to start, who tends it, how much of a person's time that takes, or what the evidence is before any growth machinery exists.

One adopter designed the whole machine first: kinds, typed fields, domains, decay per kind, aliases for every object, reads as of any date, and a curation seat with its own department and measures. A review found the build far larger than a store of a few thousand entries warranted, when nearly all of them were filed under one generic type. Its own history showed the risk: an earlier adaptive ontology, declared researched, sat unbuilt for months.

The same review found three safety gaps in the design. The curation seat could fetch outside sources, which is a path for data to leave. Aliases it could add without asking could send a message to the wrong place. And permanent ids with full history left no way to erase a person.

## Proposal

MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119 and RFC 8174. Identifiers are provisional.

### Definitions

- **Misfit.** A write that did not fit the vocabulary: a refusal, a write filed under the most generic option while saying what it wanted (a fallback), or a question the store could not answer because the kind it needed does not exist.
- **Steward.** The person accountable for the vocabulary, and any seat that drafts proposals for them.

### Requirements

| Id | Requirement | Kind | Check | Lands in |
|---|---|---|---|---|
| R-VOC-1 | A business SHOULD start with a closed list of kinds (suggested about ten), each with required fields, validated at write time. | A | Attested; the list validates as a schema | §3; RFC-0018 |
| R-VOC-2 | Every misfit MUST be recorded with what the writer wanted, what it was refused or filed under, and when. A fallback MUST be marked as such by the writer. | T | Fixture: a refused write and a write marked as a fallback each leave a misfit entry | §9.1 |
| R-VOC-3 | Proposals under RFC-0018 MUST cite the misfits that prompted them. Machinery beyond the closed list (aliases across systems, reads as of a date, a curation seat that runs on its own) SHOULD wait until the misfit rate passes a stated bound for a stated period (suggested 3 per 100 writes for a month). | T for the citation | Fixture: a proposal with no cited misfit is refused | RFC-0018 |
| R-VOC-4 | No new kind, relation or audience MUST take effect without a listed person's decision. A seat MAY add labels and aliases only where they change no routing, audience or recipient, up to a stated number a week. | T | Fixture: an alias that would change where a message is sent is held for a person | R-AUT-10 |
| R-VOC-5 | Decisions on the vocabulary MUST fit inside the steward's review envelope (RFC-0030 R-DEP-8), and changes that touch every reader (new kinds, merges, retirements) SHOULD be capped across the business (suggested two a month). | T for the envelope | Fixture: a third structural proposal in a month is held to the next | RFC-0030 |
| R-VOC-6 | A seat that tends the vocabulary MUST NOT have a way to send data outside the business, including fetching a source with business data in the request. | T | Fixture: a curation seat's request to fetch an outside address with an entry's text in it is refused | §10.1 |
| R-VOC-7 | A person's id MAY be closed so that every personal field is removed from every version and export while the id stays reserved and is never reused. Reads as of an earlier date MUST return the closed record, never the removed fields. | T | Fixture: after a person's id is closed, an as-of read for a date before the closure returns no personal field | R-REC-7; §12 |

### Glossary

Add **Misfit**: "A write that did not fit the vocabulary, recorded so the vocabulary can be changed from evidence."

## Alternatives considered

- **Design the full registry first.** Set aside: at a few thousand entries the machine costs more than the misfits it would fix, and nobody can see which parts are needed until misfits are recorded.
- **Let the store create kinds automatically above a confidence band.** Set aside as a default: a kind that every reader sees is a change in what the business names, which RFC-0018 already gives to a person. A business MAY allow it at the edges (labels, aliases) under R-VOC-4.
- **Keep full history and never erase.** Set aside: the duties to people (§12) and privacy law require that a person can be removed.

## Effect on conformance

Adds R-VOC-1 to R-VOC-7. Level 1 gains R-VOC-2, R-VOC-4 and R-VOC-6. Level 2 gains R-VOC-3, R-VOC-5 and R-VOC-7. An existing adopter states its current kinds as the closed list and starts recording misfits.

## Effect on AI-SDLC parity

The AI-SDLC knowledge store holds its own vocabulary. A matching proposal (person approval of new kinds, a refusal log readable by a curation role, and erasure of a person's fields) is offered to AI-SDLC separately.

## Evidence

Field evidence from a reference adopter (a small, part-time founding team), design and review. A store of a few thousand entries, nearly all of one generic type, with writers refused by messages that named no valid value. A curation seat specified at great length before any misfit was recorded. Three security findings on that design (an outside fetch, aliases that could misroute a send, no erasure). Caps for structural changes in its own documents that disagreed with each other several times over.

**What would show this was a mistake.** If misfits stay under the bound while people keep asking questions the store cannot answer, the misfit record misses what matters and R-VOC-3's gate is holding back needed work.

## References

Bradner, S. (1997). *Key words for use in RFCs to indicate requirement levels* (RFC 2119). IETF. https://doi.org/10.17487/RFC2119

Leiba, B. (2017). *Ambiguity of uppercase vs lowercase in RFC 2119 key words* (RFC 8174). IETF. https://doi.org/10.17487/RFC8174
