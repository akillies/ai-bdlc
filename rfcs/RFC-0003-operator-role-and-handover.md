# RFC-0003: The operator role, handover and recovery

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-01
- **Affects:** spec/spec.md §6.1; spec/primer.md; kit/README.md

## Problem

Every seat has an accountable person, and nobody is named as holding the system itself: wiring hooks, verifying the record, rebuilding evaluation sets, keeping the anchor. In a small firm that person is often a contractor. When they leave, the firm has a folder it cannot operate.

## Proposal

1. Add an Operator to the role map: one listed person, with a stated weekly time budget and a deputy.
2. Add a handover runbook to the kit: what to check, what to rotate, how to confirm the record is whole.
3. Add a `recover` command that rebuilds every derived state from the folder and the record alone, and reports what cannot be rebuilt.
4. Make conformance level 3 depend on a named Operator and a handover that has been rehearsed once.

## Alternatives considered

Treat the Operator as the owner by default. True in the smallest firms, and it hides the load. Leave it to the adopter. Set aside: the review found this to be the most likely way an adoption stalls.

## Effect on conformance

Adds one requirement at adoption level 3. Existing adopters name a person.

## Effect on AI-SDLC parity

AI-SDLC names an Operator in its own model. The two roles may be held by the same person and should be described the same way.

## Evidence

The operator review in round four estimated eight to ten hours a week during the ramp for a firm of ten.
