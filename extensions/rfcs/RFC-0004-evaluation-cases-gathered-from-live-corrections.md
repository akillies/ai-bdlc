# RFC-0004: Evaluation cases gathered from live corrections

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-01
- **Affects:** spec/spec.md §7, R-EVL-7; kit/bdlc.py

## Problem

Thirty held-back cases are needed before a seat acts alone in a kind of task, and the person who can write them is the busiest expert in the firm. Sets stall at around a dozen. Meanwhile every edit and rejection a person makes on a seat's work is a case with its reason attached, and the kit keeps it only as a proposed lesson.

## Proposal

1. When a person edits or rejects a seat's work with a reason, offer the pair (what the seat produced, what the person wanted, why) as a candidate case in that category's set.
2. A person accepts or declines each candidate, and chooses whether it is held back.
3. Candidates drawn from live work are marked with that origin, and personal data is removed before they are stored.
4. Report, per category, how many cases came from live corrections.

## Alternatives considered

Keep case writing as a separate task. Set aside: it is the hardest ask in the framework. Add corrections to the set automatically. Set aside: a seat could shape its own test by provoking easy corrections, and a person should decide what the standard is.

## Effect on conformance

R-EVL-7 moves from attested to tested.

## Effect on AI-SDLC parity

AI-SDLC's agent evaluations (RFC-0055, under review there) may gather cases the same way.

## Evidence

None yet. The proposal is wrong if harvested cases are too close to what the seat has already seen to work as a held-back test.
