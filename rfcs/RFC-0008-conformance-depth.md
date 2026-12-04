# RFC-0008: Conformance depth and an independent suite

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-01
- **Affects:** conformance/; kit/tests/; spec/spec.md §14

## Problem

Every requirement names a test, and a claim-by-claim check found that some tests exercise only part of what the requirement says: figures such as the 30 and 14 day cooldowns, the 90 day revalidation, the person cap, and several refusals. The suite is also written against the kit's own command line, so a second implementation cannot run it.

## Proposal

1. For each requirement, list its clauses and the assertion that covers each.
2. Close the gaps the check listed for R-AUT-16, R-EVL-6, R-AUT-3, R-MET-1, R-RES-3, R-CTX-3, R-ROL-6, R-AUT-9, R-PRI-1 and R-REC-6.
3. Express the behavioural tests as fixtures: a folder, a sequence of calls, the expected decisions.
4. Run the suite on every change and publish the result with each tagged version.

## Alternatives considered

Rename the top level to 'passes the listed tests'. Accurate but weaker. Keep the suite tied to the kit. Set aside: a specification with one implementation is hard to tell from a product.

## Effect on conformance

The Full level becomes harder to meet. The kit must pass before the change lands.

## Effect on AI-SDLC parity

AI-SDLC's conformance levels and fixtures are the model.

## Evidence

The falsification pass found 43 of 58 tested requirements fully exercised and 15 partly. Five of those have since been closed.
