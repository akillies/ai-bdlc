# RFC-0002: Reading the position and signals from systems of record

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-01
- **Affects:** spec/direction.md §4, §12; kit/adapters/

## Problem

Revenue, cost to run, cash, stage capacity and conversion are typed into `POSITION.json` by a person, and signal readings are typed in one at a time. Figures go stale between edits, and the mode, target and constraint are computed from them. A firm whose cash figure is a month old may be told it is in grow mode when it is not.

## Proposal

1. Define a named-source adapter contract: a small program that reads one figure from an accounting, sales or support system and records it with `signal read`, under a source name a person has approved.
2. Let economics fields in the position name a signal as their source, so a fresh reading updates the computed target.
3. Flag a position whose figures are older than a stated period, the way silent signals are flagged.
4. Ship two reference adapters: one for a spreadsheet export, one for a common accounting package.

## Alternatives considered

Keep figures manual and rely on the weekly review. Workable for a firm of ten, and it fails silently. Build direct integrations into the kit. Set aside: the kit applies rules and should not hold credentials.

## Effect on conformance

Adds a requirement that each economics figure carry its source and the date it was read.

## Effect on AI-SDLC parity

None directly. AI-SDLC's cost reports could be one named source.

## Evidence

The smoke test in this repository uses typed figures. The proposal is wrong if firms that adopt the layer keep figures current by hand without trouble.
