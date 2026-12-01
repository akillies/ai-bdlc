# RFC-0009: Keeping step with AI-SDLC

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-01
- **Affects:** spec/ai-sdlc-bridge.md; kit/adapters/ai-sdlc/

## Problem

The bridge was checked against one commit of AI-SDLC and that project moves daily. The executive layer this framework offers a candidate for exists there only as a draft proposal. The bridge also uses AI-SDLC terms (enforcement names, overrides) that this specification does not define. The name AI-BDLC was chosen to sit beside AI-SDLC and its maintainers have not been asked.

## Proposal

1. Pin the bridge to a stated AI-SDLC version and re-check it at each release of either.
2. Run the audit export test against AI-SDLC's fixtures in continuous integration and fail loudly when they are absent.
3. Define in this specification, or remove from the bridge, each AI-SDLC term the bridge relies on.
4. Offer the executive-layer interface to AI-SDLC as a proposal there, and ask its maintainers about the name.

## Alternatives considered

Describe the relation loosely and avoid specifics. Set aside: the specifics are what make the pairing usable.

## Effect on conformance

None.

## Effect on AI-SDLC parity

This is the parity question itself. Each change here should name the matching proposal there.

## Evidence

AI-SDLC's main branch moved 18 commits during the last review of this repository.
