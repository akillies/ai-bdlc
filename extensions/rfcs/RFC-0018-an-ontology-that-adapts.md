# RFC-0018: An ontology that adapts

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-01
- **Affects:** spec/spec.md §9; kit/domains/; kit/bdlc.py `ontology`

## Problem

A business changes what it sells, whom it serves and how it works, and its vocabulary changes with it. An ontology fixed at setup becomes a description of the company as it was. The kit lets a person or a seat propose a kind and a listed person approve, map or retire one, with each change recorded, and it flags a proposal left undecided. That is change by hand. Nothing notices that the business has started talking about something the ontology lacks, or stopped using something it has.

## Proposal

1. **Evidence of drift.** From the record and the files, report: terms that recur in items, lessons, questions and register entries and match no kind; kinds with no instance or reference in a stated period; relations that are used and not declared; and kinds two packs define differently.
2. **Proposals from evidence.** A seat may turn a finding into a proposed kind, with the examples that prompted it and the nearest existing kind. A proposal is data. It changes nothing until a listed person decides.
3. **Four decisions, each recorded.** Approve as new, map to an existing kind (the term becomes a label on it), split one kind into two, or retire with a successor. Retired kinds stay readable so old records still resolve.
4. **Versions.** The ontology carries a version that rises with each decision, and every record entry can be read under the version in force when it was written.
5. **A review on a rhythm.** Proposals and drift findings come to the quarterly review alongside the plan, since a change in what the business names is usually a change in what it does.
6. **Shared learning between businesses.** A kind several adopters add independently is a candidate for the root ontology or a line pack, proposed upstream by RFC. Packs evolve the same way a single business's ontology does.
7. **Mappings stay honest.** Each mapping to an open vocabulary keeps its strength (exact, close, broad, related) and is re-checked when that vocabulary releases a new version.

## Alternatives considered

Let the ontology be rewritten freely by agents. Set aside: the ontology is how people and seats agree on what a word means, and a meaning nobody approved cannot be relied on. Freeze it and extend only by release. Set aside: the business would outgrow it within a year.

## Effect on conformance

Adds requirements that a change to the ontology is decided by a listed person, recorded and versioned, and that retired kinds remain resolvable. The first is already tested.

## Effect on AI-SDLC parity

None directly. AI-SDLC's resource kinds are fixed by its specification. A business ontology has to move faster.

## Evidence

The ontology in this repository grew from 26 kinds to 48 in one pass when the direction layer was added, by hand, after the fact. That is the failure this proposal is meant to prevent.
