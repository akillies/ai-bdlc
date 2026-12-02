# RFC-0017: The knowledge store and retrieval

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-01
- **Affects:** spec/spec.md §10, §13; kit/; docs/implementation-paths.md

## Problem

Everything a seat does well depends on the context it is given: the Compass, the role's guidance, accepted lessons, similar past decisions, what was promised to this client. The specification says what a seat reads first and what it may never read. It does not say how a seat finds the three relevant items among ten thousand. In the kit, context is a fixed set of files, which works for a small firm and stops working as the record and the guidance grow. Retrieval is the part that connects the rest, and it is unspecified.

## Proposal

1. **Files stay the source of truth.** The folder and the record are authoritative. Any index is derived from them and can be deleted and rebuilt. An index is never edited directly, and nothing exists only in an index.
2. **One retrieval contract.** An implementation offers `retrieve(seat, query, kinds, limit)`, which returns items with their kind, source, date, approval state and a score. A store that meets the contract can sit behind it: a folder scan, a keyword index, a vector index, or both combined.
3. **Hybrid by default.** Exact terms matter in business text (a client name, an invoice number, a clause), and so does meaning. The reference approach combines keyword ranking with vector similarity and keeps both scores.
4. **Retrieval obeys the boundaries.** A result is filtered by the seat's zones and by the personal-data class of its kind before it is returned. A seat cannot retrieve what it could not read.
5. **Settled and unsettled are marked.** Every result says whether a person approved it. A seat may use unapproved material as a lead and never as authority.
6. **The ontology is the index's schema.** Items are indexed by kind and by their relations, so a query can ask for lessons about this kind of task for this client, and follow a relation from a decision to the facts it rested on.
7. **Retrieval is recorded.** What a seat retrieved for a decision is kept with the decision, so a person can see what it was working from.

A reference layer for the kit: a keyword index built from the folder with no added dependency, and an optional adapter for an external hybrid store.

## Alternatives considered

Leave retrieval to the agent harness. Set aside: the harness does not know the boundaries, the approval state or the ontology, and those are what make retrieval safe. Make a database the source of truth. Set aside: plain files are what make the folder portable, inspectable and durable, and an index over them gives the speed without the lock-in.

## Effect on conformance

Adds requirements under §10 on filtering, approval state and the record of what was retrieved. The choice of store is not constrained.

## Effect on AI-SDLC parity

AI-SDLC keeps agent memory within namespaces. The same contract could serve both, with each framework's boundaries applied to its own results.

## Evidence

None from use. Depends on RFC-0016 for identifiers and the personal-data classes.
