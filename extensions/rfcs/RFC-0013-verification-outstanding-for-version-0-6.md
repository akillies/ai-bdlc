# RFC-0013: Verification outstanding for version 0.6

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-01
- **Affects:** AGENTS.md; kit/adapters/claude-code/; kit/domains/; docs/implementation-paths.md

## Problem

Four things in version 0.6 are written and tested in isolation and have not been confirmed in the setting they are meant for.

1. The agent guide's path for an assistant with no shell has not been walked through with a general chat assistant and a non-technical owner.
2. The Claude Code hook passes its tests and has not been run in a live session.
3. The occupation and process codes in the packs' ontology mappings were entered from memory of the public vocabularies and have not been checked against them.
4. The Cedar policy export is illustrative and has not been parsed by a Cedar engine.

## Proposal

1. Run the no-shell path with two general assistants and one owner each, record where the assistant went wrong, and revise AGENTS.md.
2. Run the hook in a live session against a fictional business and publish the transcript of what it allowed and refused.
3. Check every code in `kit/domains/` against its source and remove any that cannot be confirmed.
4. Validate the Cedar output with the reference engine, or label it a sketch in the adapter's README.

## Alternatives considered

Remove the four items until verified. Set aside: each is stated with its limits in the kit README, and removing them hides work that is close.

## Effect on conformance

None.

## Effect on AI-SDLC parity

None.

## Evidence

The MCP server was verified against the official client and one live session. These four have not had the equivalent.
